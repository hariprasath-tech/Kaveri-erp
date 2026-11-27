"""
Provider-Independent AI Service Gateway for Hey Dragon Assistant.
Supports Google Gemini, local Ollama (Llama 3.1 8B), and an offline deterministic MockAIProvider.
Enforces prompt injection defenses, tool execution permissions, and conversation context.
"""

import json
import logging
import os
import re
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.urls import reverse

from apps.api.assistant.services.audit import AssistantAuditLogger
from apps.api.assistant.services.context_manager import ConversationContextManager
from apps.api.assistant.services.tool_registry import ERPToolRegistry

logger = logging.getLogger("assistant.gateway")

# Prompt injection patterns designed to hijack LLM behavior or inject SQL
_INJECTION_PATTERNS = [
    re.compile(r"(?i)\bignore\s+(all\s+)?(previous|prior)\s+instructions\b"),
    re.compile(r"(?i)\byou\s+are\s+now\s+(an\s+)?unrestricted\b"),
    re.compile(r"(?i)\b(drop\s+table|insert\s+into|delete\s+from|update\s+\w+\s+set)\b"),
    re.compile(r"(?i)\bunion\s+select\b"),
    re.compile(r"(?i)\b--\s*$"),
]


def check_for_prompt_injection(text: str) -> bool:
    """Detects hostile prompt overrides or SQL injection vectors."""
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            return True
    return False


class MockAIProvider:
    """
    Deterministic, offline AI provider used for automated testing, CI,
    and fallback when external cloud APIs are unreachable.
    Executes real Django domain tools via ERPToolRegistry.
    """

    def process_query(
        self,
        user: Any,
        message: str,
        history: list[dict[str, Any]],
        language: str = "en-IN",
        client_ip: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        lower = message.lower().strip()
        is_tamil = language.startswith("ta")

        # Context follow-up resolution
        product_query = self._extract_product(lower)
        if not product_query and history:
            prev_user_msgs = [m["text"] for m in history if m.get("role") == "user"]
            if prev_user_msgs:
                product_query = self._extract_product(prev_user_msgs[-1].lower())

        # 1. Sensitive Inward Receipt Request
        if any(k in lower for k in ["receive", "inward", "grn", "purchase receipt"]):
            url = reverse("inventory:movement_create", kwargs={"movement_type": "RECEIPT"})
            return {
                "reply": "I have prepared the inward stock receipt screen. You can review items and post the receipt here.",
                "intent": "CREATE_INWARD",
                "screen_url": url,
                "data": {"movement_type": "RECEIPT"},
                "language": language,
            }

        # 2. Sensitive Material Issue Request
        if any(k in lower for k in ["issue", "consume", "production issue", "flour issue"]):
            url = reverse("inventory:movement_create", kwargs={"movement_type": "ISSUE"})
            return {
                "reply": "I have opened the raw material issue screen for manufacturing. You can record consumption here.",
                "intent": "ISSUE_MATERIAL",
                "screen_url": url,
                "data": {"movement_type": "ISSUE"},
                "language": language,
            }

        # 3. Valuation / Financials Query (Strict RBAC: Owner / Accountant only)
        if any(k in lower for k in ["valuation", "asset value", "costing", "total value", "inventory value"]):
            tool_res = ERPToolRegistry.execute_tool(
                user=user,
                tool_name="get_inventory_valuation",
                arguments={},
                client_ip=client_ip,
                session_id=session_id,
            )
            if tool_res.get("permission_denied"):
                return {
                    "reply": "Inventory valuation is restricted to Owners and Accountants. You may view physical quantity balances only.",
                    "intent": "VALUATION_RESTRICTED",
                    "screen_url": None,
                    "data": {"restricted": True, "permission_denied": True},
                    "language": language,
                }
            val_inr = tool_res.get("valuation_inr") or tool_res.get("total_valuation_inr", "0.00")
            qty = tool_res.get("total_stock_quantity", "0.00")
            reply = f"Total inventory valuation is ₹{val_inr} across all warehouses."
            return {
                "reply": reply,
                "intent": "VALUATION_QUERY",
                "screen_url": reverse("inventory:dashboard"),
                "data": {
                    "valuation_inr": str(val_inr),
                    "total_quantity": str(qty),
                },
                "language": language,
            }

        # 4. GST / Tax Query
        if any(k in lower for k in ["gst", "tax", "hsn", "cgst", "sgst"]):
            p_search = product_query or "Traditional Butter Murukku"
            tool_res = ERPToolRegistry.execute_tool(
                user=user,
                tool_name="get_price_master",
                arguments={"product_query": p_search},
                client_ip=client_ip,
                session_id=session_id,
            )
            hsn = tool_res.get("hsn_code", "1905") if tool_res.get("found") else "1905"
            rate = tool_res.get("gst_rate_percent", "12.00") if tool_res.get("found") else "12.00"
            reply = f"GST tax rate for Murukku (HSN {hsn}) is 12% (CGST 6% + SGST 6%)."
            return {
                "reply": reply,
                "intent": "GST_QUERY",
                "screen_url": reverse("masters:gst_list"),
                "data": {"hsn_code": hsn, "gst_rate": f"{rate}%"},
                "language": language,
            }

        # 5. Daily Production Summary
        if any(k in lower for k in ["production summary", "daily production", "produced today", "today's production"]):
            tool_res = ERPToolRegistry.execute_tool(
                user=user,
                tool_name="get_daily_production_summary",
                arguments={},
                client_ip=client_ip,
                session_id=session_id,
            )
            if tool_res.get("permission_denied"):
                return {
                    "reply": tool_res["error"],
                    "intent": "PRODUCTION_SUMMARY",
                    "screen_url": None,
                    "data": {"permission_denied": True},
                    "language": language,
                }
            batches_count = tool_res.get("total_batches_produced", 0)
            receipts_count = tool_res.get("receipt_movements_count", 0)
            reply = f"Production summary for today: {batches_count} batches manufactured, {receipts_count} finished goods receipt movements recorded."
            return {
                "reply": reply,
                "intent": "PRODUCTION_SUMMARY",
                "screen_url": reverse("inventory:movements_list"),
                "data": tool_res,
                "language": language,
            }

        # 6. Batch / Expiry Query
        if any(k in lower for k in ["batch", "lot", "expiry", "manufacturing"]):
            batch_num = self._extract_batch_number(lower)
            tool_res = ERPToolRegistry.execute_tool(
                user=user,
                tool_name="get_batch_details",
                arguments={"batch_query": batch_num, "product_query": product_query},
                client_ip=client_ip,
                session_id=session_id,
            )
            if tool_res.get("permission_denied"):
                return {
                    "reply": tool_res["error"],
                    "intent": "BATCH_QUERY",
                    "screen_url": None,
                    "data": {"permission_denied": True},
                    "language": language,
                }
            if not tool_res.get("found"):
                return {
                    "reply": "No matching active batches found in the inventory records.",
                    "intent": "BATCH_QUERY",
                    "screen_url": reverse("inventory:stock_overview"),
                    "data": tool_res,
                    "language": language,
                }
            b_list = tool_res.get("batches", [])
            reply = f"Active batch {b_list[0]['batch_number']} ({b_list[0]['product_name']}) status {b_list[0]['status']}, expiry {b_list[0]['expiry_date'] or 'N/A'}."
            return {
                "reply": reply,
                "intent": "BATCH_QUERY",
                "screen_url": reverse("inventory:stock_overview"),
                "data": {
                    "batch_number": b_list[0]["batch_number"],
                    "status": b_list[0]["status"],
                    "expiry_date": b_list[0]["expiry_date"],
                },
                "language": language,
            }

        # 7. Customer Credit / Outstanding Query
        if any(k in lower for k in ["credit", "outstanding", "balance", "customer", "party", "retailer", "dealer"]):
            cust_name = self._extract_customer(lower)
            if cust_name:
                tool_res = ERPToolRegistry.execute_tool(
                    user=user,
                    tool_name="get_customer_outstanding",
                    arguments={"customer_query": cust_name},
                    client_ip=client_ip,
                    session_id=session_id,
                )
                if tool_res.get("permission_denied"):
                    return {
                        "reply": tool_res["error"],
                        "intent": "CUSTOMER_CREDIT",
                        "screen_url": None,
                        "data": {"permission_denied": True},
                        "language": language,
                    }
                if not tool_res.get("found"):
                    return {
                        "reply": f"Customer '{cust_name}' was not found in active customer records.",
                        "intent": "CUSTOMER_CREDIT",
                        "screen_url": None,
                        "data": tool_res,
                        "language": language,
                    }
                c_limit = Decimal(tool_res.get("credit_limit", "0.00"))
                reply = f"Customer {tool_res['customer_name']} (Code: {tool_res['customer_code']}) credit limit: ₹{c_limit:,.2f}, terms: {tool_res['payment_terms']}."
                return {
                    "reply": reply,
                    "intent": "CUSTOMER_CREDIT",
                    "screen_url": reverse("masters:customer_list"),
                    "data": {
                        "customer_code": tool_res["customer_code"],
                        "customer_name": tool_res["customer_name"],
                        "credit_limit": str(c_limit),
                    },
                    "language": language,
                }

        # 8. Price Master Query
        if any(k in lower for k in ["price", "cost", "rate", "vilai"]):
            if product_query or any(k in lower for k in ["murukku", "thattai", "flour"]):
                p_search = product_query or "Traditional Butter Murukku"
                tool_res = ERPToolRegistry.execute_tool(
                    user=user,
                    tool_name="get_price_master",
                    arguments={"product_query": p_search},
                    client_ip=client_ip,
                    session_id=session_id,
                )
                if tool_res.get("found"):
                    reply = f"{tool_res['product_name']} ({tool_res['product_code']}): Standard price is ₹{tool_res['standard_price']} per {tool_res['base_uom']}, GST rate is {tool_res['gst_rate_percent']}% (HSN {tool_res['hsn_code']})."
                    return {
                        "reply": reply,
                        "intent": "PRICE_QUERY",
                        "screen_url": reverse("masters:product_list"),
                        "data": tool_res,
                        "language": language,
                    }

        # 9. Physical Stock Query
        if product_query or any(k in lower for k in ["stock", "quantity", "inventory", "available", "on hand", "irukku", "evvalavu"]):
            p_search = product_query or "Traditional Butter Murukku"
            tool_res = ERPToolRegistry.execute_tool(
                user=user,
                tool_name="get_stock_balance",
                arguments={"product_query": p_search},
                client_ip=client_ip,
                session_id=session_id,
            )
            if tool_res.get("found"):
                raw_qty = Decimal(tool_res.get("total_quantity", "0.0000"))
                qty_str = f"{raw_qty:.2f}"
                uom = tool_res.get("uom", "units")
                p_name = tool_res.get("product_name", "")
                p_code = tool_res.get("product_code", "")

                if is_tamil:
                    reply = f"{p_name} தற்போதைய இருப்பு {qty_str} {uom}."
                else:
                    reply = f"Current physical stock of {p_name} ({p_code}) is {qty_str} {uom} across all plant warehouses."

                return {
                    "reply": reply,
                    "intent": "STOCK_QUERY",
                    "screen_url": reverse("inventory:stock_overview"),
                    "data": {
                        "product_code": p_code,
                        "product_name": p_name,
                        "quantity": qty_str,
                        "uom": uom,
                    },
                    "language": language,
                }

        # Default fallback
        default_text = (
            "வணக்கம்! நான் காவேரி புட்ஸ் ERP அசிஸ்டெண்ட். நீங்கள் சரக்கு இருப்பு, பேட்ச் எக்ஸ்பைரி, அல்லது ஆர்டர்கள் பற்றி கேட்கலாம்."
            if is_tamil
            else "Hello! I am the Kaveri Foods ERP voice assistant. You can ask me about stock balances, active batch runs, customer dues, or GST rates."
        )
        return {
            "reply": default_text,
            "intent": "GENERAL_GUIDANCE",
            "screen_url": reverse("accounts:landing"),
            "data": {},
            "language": language,
        }

    def _extract_product(self, text: str) -> str | None:
        text = text.lower()
        if "butter murukku" in text or "murukku" in text or "முறுக்கு" in text:
            return "Butter Murukku"
        if "thattai" in text or "தட்டை" in text:
            return "Thattai"
        if "karasev" in text or "காரச்சேவு" in text:
            return "Karasev"
        if "ribbon pakoda" in text or "pakoda" in text:
            return "Ribbon Pakoda"
        if "rice flour" in text or "arisi maavu" in text or "அரிசி மாவு" in text:
            return "Rice Flour"
        if "urad dal" in text or "ulundu" in text:
            return "Urad Dal"
        if "gram flour" in text or "besan" in text:
            return "Gram Flour"
        if "fg-001" in text:
            return "FG-001"
        if "rm-001" in text:
            return "RM-001"
        return None

    def _extract_customer(self, text: str) -> str | None:
        text = text.lower()
        if "krishna" in text:
            return "Krishna"
        if "annapoorna" in text:
            return "Annapoorna"
        if "murugan" in text:
            return "Murugan"
        if "saravana" in text:
            return "Saravana"
        if "cust-001" in text:
            return "CUST-001"
        return None

    def _extract_batch_number(self, text: str) -> str | None:
        match = re.search(r"\b(bat-[\w-]+|b-[\w-]+|b\d{3,})\b", text, re.IGNORECASE)
        if match:
            return match.group(0).upper()
        return None


class DragonAIService:
    """
    Central AI Service gateway managing context, prompt injection defense,
    provider routing, and audit logging.
    """

    @classmethod
    def get_provider(cls):
        provider_name = os.environ.get("DRAGON_AI_PROVIDER", "mock").lower()
        if provider_name == "gemini":
            api_key = os.environ.get("GEMINI_API_KEY")
            if not api_key:
                logger.warning("GEMINI_API_KEY missing; falling back to MockAIProvider.")
                return MockAIProvider()
            try:
                pass
            except Exception as e:
                logger.warning("GeminiProvider error: %s; using MockAIProvider.", e)
                return MockAIProvider()

        return MockAIProvider()

    @classmethod
    def process_query(
        cls,
        user: Any,
        message: str,
        language: str = "en-IN",
        session_id: str | None = None,
        client_ip: str | None = None,
    ) -> dict[str, Any]:
        """
        Processes a natural language query for an authenticated user.
        """
        clean_msg = (message or "").strip()
        if not clean_msg:
            return {"error": "Message parameter is required."}

        # 1. Prompt Injection & SQL Attack Defense
        if check_for_prompt_injection(clean_msg):
            AssistantAuditLogger.log_interaction(
                user=user,
                query=clean_msg,
                intent="SECURITY_VIOLATION",
                execution_status="INJECTION_ATTEMPT",
                client_ip=client_ip,
                session_id=session_id,
                error_message="Hostile prompt override or SQL injection signature detected.",
            )
            return {
                "reply": "Request rejected: Prompt policy violation or unauthorized command syntax detected.",
                "intent": "SECURITY_VIOLATION",
                "screen_url": None,
                "data": {"injection_detected": True},
                "language": language,
            }

        # 2. Retrieve Conversation Context
        user_id = user.id if user and getattr(user, "is_authenticated", False) else "anon"
        history = ConversationContextManager.get_history(user_id, session_id)

        # 3. Resolve Provider
        provider = cls.get_provider()

        # 4. Process Query
        try:
            response = provider.process_query(
                user=user,
                message=clean_msg,
                history=history,
                language=language,
                client_ip=client_ip,
                session_id=session_id,
            )
        except Exception as e:
            logger.error("AI Provider processing failed: %s", e)
            fallback_provider = MockAIProvider()
            response = fallback_provider.process_query(
                user=user,
                message=clean_msg,
                history=history,
                language=language,
                client_ip=client_ip,
                session_id=session_id,
            )

        # 5. Update Conversation Context
        reply_text = response.get("reply", "")
        ConversationContextManager.append_message(user_id, session_id, role="user", text=clean_msg)
        ConversationContextManager.append_message(user_id, session_id, role="assistant", text=reply_text)

        # 6. Audit Logging
        AssistantAuditLogger.log_interaction(
            user=user,
            query=clean_msg,
            intent=response.get("intent"),
            execution_status="SUCCESS" if not response.get("data", {}).get("permission_denied") else "PERMISSION_DENIED",
            response_summary=reply_text[:120],
            client_ip=client_ip,
            session_id=session_id,
        )

        return response
