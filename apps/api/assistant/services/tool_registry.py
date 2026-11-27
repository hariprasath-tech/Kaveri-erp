"""
ERP Tool Registry for Hey Dragon AI Assistant.
Manages tool definitions, parameter JSON schemas, server-side permission checks, and execution dispatching.
"""

from decimal import Decimal
from typing import Any, Callable

from django.core.exceptions import PermissionDenied

from apps.api.assistant.services.audit import AssistantAuditLogger
from apps.api.assistant.services.permission_guard import PermissionGuard
from apps.api.assistant.services.tools.batch_tools import (
    get_batch_details,
    get_daily_production_summary,
)
from apps.api.assistant.services.tools.commercial_tools import (
    get_customer_outstanding,
    get_price_master,
)
from apps.api.assistant.services.tools.stock_tools import (
    get_inventory_valuation,
    get_stock_balance,
)


def validate_and_sanitize_tool_output(data: Any) -> Any:
    """
    Validates and sanitizes ERP tool output to protect against indirect prompt injection
    and ensure tool results remain passive, structured business records.
    - Strips executable objects or callables.
    - Validates data types against JSON-safe primitives.
    - Prevents tool output from modifying session permissions or invoking secondary tools.
    """
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            safe_key = str(k).strip()
            # Disallow control-hijack keys in tool output
            if safe_key in {"system_prompt", "execute_tool", "override_role", "user_role"}:
                continue
            sanitized[safe_key] = validate_and_sanitize_tool_output(v)
        return sanitized
    elif isinstance(data, (list, tuple)):
        return [validate_and_sanitize_tool_output(item) for item in data]
    elif isinstance(data, Decimal):
        return str(data)
    elif isinstance(data, (str, int, float, bool)) or data is None:
        return data
    else:
        # Fallback to string representation for safe display
        return str(data)


class ToolDefinition:
    def __init__(
        self,
        name: str,
        description: str,
        parameters_schema: dict[str, Any],
        handler: Callable[..., dict[str, Any]],
    ):
        self.name = name
        self.description = description
        self.parameters_schema = parameters_schema
        self.handler = handler

    def to_json_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters_schema,
            },
        }


class ERPToolRegistry:
    """
    Central registry for all AI tools available within Kaveri Foods ERP.
    """

    _registry: dict[str, ToolDefinition] = {}

    @classmethod
    def register_tool(
        cls,
        name: str,
        description: str,
        parameters_schema: dict[str, Any],
        handler: Callable[..., dict[str, Any]],
    ) -> None:
        cls._registry[name] = ToolDefinition(name, description, parameters_schema, handler)

    @classmethod
    def get_tool(cls, name: str) -> ToolDefinition | None:
        return cls._registry.get(name)

    @classmethod
    def get_tools_for_user(cls, user: Any) -> list[dict[str, Any]]:
        """
        Returns JSON tool definitions for only those tools permitted for the user's role.
        Unauthorized tools are not exposed to the LLM.
        """
        permitted_schemas = []
        for name, tool in cls._registry.items():
            if PermissionGuard.can_execute(name, user):
                permitted_schemas.append(tool.to_json_schema())
        return permitted_schemas

    @classmethod
    def execute_tool(
        cls,
        user: Any,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        client_ip: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Executes a registered tool on behalf of the authenticated user.
        Strictly enforces RBAC permissions and logs to the append-only audit trail.
        """
        args = arguments or {}
        tool = cls._registry.get(tool_name)

        if not tool:
            AssistantAuditLogger.log_interaction(
                user=user,
                query=f"Tool invocation: {tool_name}",
                tool_name=tool_name,
                tool_arguments=args,
                execution_status="TOOL_NOT_FOUND",
                client_ip=client_ip,
                session_id=session_id,
                error_message=f"Tool '{tool_name}' is not registered.",
            )
            return {"error": f"Tool '{tool_name}' not found."}

        # 1. Server-side RBAC Permission Enforcement
        try:
            PermissionGuard.assert_can_execute(tool_name, user)
        except PermissionDenied as pe:
            error_msg = str(pe)
            AssistantAuditLogger.log_interaction(
                user=user,
                query=f"Tool invocation: {tool_name}",
                tool_name=tool_name,
                tool_arguments=args,
                execution_status="PERMISSION_DENIED",
                client_ip=client_ip,
                session_id=session_id,
                error_message=error_msg,
            )
            return {
                "error": error_msg,
                "permission_denied": True,
                "tool_name": tool_name,
            }

        # 2. Invoke handler
        try:
            raw_result = tool.handler(**args, user=user)
            sanitized_result = validate_and_sanitize_tool_output(raw_result)
            AssistantAuditLogger.log_interaction(
                user=user,
                query=f"Tool invocation: {tool_name}",
                tool_name=tool_name,
                tool_arguments=args,
                execution_status="SUCCESS",
                response_summary=str(sanitized_result)[:100],
                client_ip=client_ip,
                session_id=session_id,
            )
            return sanitized_result
        except PermissionDenied as pe:
            # e.g., territory violation raised inside tool
            error_msg = str(pe)
            AssistantAuditLogger.log_interaction(
                user=user,
                query=f"Tool invocation: {tool_name}",
                tool_name=tool_name,
                tool_arguments=args,
                execution_status="PERMISSION_DENIED",
                client_ip=client_ip,
                session_id=session_id,
                error_message=error_msg,
            )
            return {
                "error": error_msg,
                "permission_denied": True,
                "tool_name": tool_name,
            }
        except Exception as ex:
            error_msg = f"Tool execution failed: {str(ex)}"
            AssistantAuditLogger.log_interaction(
                user=user,
                query=f"Tool invocation: {tool_name}",
                tool_name=tool_name,
                tool_arguments=args,
                execution_status="EXECUTION_ERROR",
                client_ip=client_ip,
                session_id=session_id,
                error_message=error_msg,
            )
            return {"error": error_msg, "execution_error": True}


# ==============================================================================
# Bootstrap the 6 Phase 1 Read-Only Tools
# ==============================================================================

# Tool 1: get_stock_balance
ERPToolRegistry.register_tool(
    name="get_stock_balance",
    description="Check available physical inventory stock balance for a product across plant warehouses. Does not include valuation.",
    parameters_schema={
        "type": "object",
        "properties": {
            "product_query": {
                "type": "string",
                "description": "Product code (e.g. FG-001) or product name (e.g. Butter Murukku).",
            },
            "warehouse_code": {
                "type": "string",
                "description": "Optional warehouse code (e.g. WH-MAIN) to filter balance to a specific location.",
            },
        },
        "required": ["product_query"],
    },
    handler=get_stock_balance,
)

# Tool 2: get_inventory_valuation
ERPToolRegistry.register_tool(
    name="get_inventory_valuation",
    description="Calculate total monetary asset valuation of plant inventory in INR. Restricted to Owner and Accountant roles.",
    parameters_schema={
        "type": "object",
        "properties": {
            "warehouse_code": {
                "type": "string",
                "description": "Optional warehouse code to filter valuation by warehouse.",
            },
        },
        "required": [],
    },
    handler=get_inventory_valuation,
)

# Tool 3: get_batch_details
ERPToolRegistry.register_tool(
    name="get_batch_details",
    description="Inspect manufacturing and expiry dates, active status, and quantities for product batches. Restricted from Salesman.",
    parameters_schema={
        "type": "object",
        "properties": {
            "batch_query": {
                "type": "string",
                "description": "Batch or lot number identifier.",
            },
            "product_query": {
                "type": "string",
                "description": "Product code or name to list recent batches for.",
            },
            "status": {
                "type": "string",
                "enum": ["ACTIVE", "EXPIRED", "QUARANTINED"],
                "description": "Filter by batch status.",
            },
            "warehouse_code": {
                "type": "string",
                "description": "Optional warehouse code to filter batch stock to a specific warehouse location.",
            },
        },
        "required": [],
    },
    handler=get_batch_details,
)

# Tool 4: get_daily_production_summary
ERPToolRegistry.register_tool(
    name="get_daily_production_summary",
    description="Retrieve daily manufacturing summary: finished goods produced, batches run, and raw materials issued.",
    parameters_schema={
        "type": "object",
        "properties": {
            "date_str": {
                "type": "string",
                "description": "Date in YYYY-MM-DD format (defaults to current date if omitted).",
            },
        },
        "required": [],
    },
    handler=get_daily_production_summary,
)

# Tool 5: get_customer_outstanding
ERPToolRegistry.register_tool(
    name="get_customer_outstanding",
    description="Retrieve customer credit limit, terms, and account standing. Salesmen are restricted to their assigned territory.",
    parameters_schema={
        "type": "object",
        "properties": {
            "customer_query": {
                "type": "string",
                "description": "Customer commercial name or account code.",
            },
        },
        "required": ["customer_query"],
    },
    handler=get_customer_outstanding,
)

# Tool 6: get_price_master
ERPToolRegistry.register_tool(
    name="get_price_master",
    description="Retrieve official standard selling prices, GST tax slabs, HSN codes, and base units for products.",
    parameters_schema={
        "type": "object",
        "properties": {
            "product_query": {
                "type": "string",
                "description": "Product name or product code.",
            },
        },
        "required": ["product_query"],
    },
    handler=get_price_master,
)
