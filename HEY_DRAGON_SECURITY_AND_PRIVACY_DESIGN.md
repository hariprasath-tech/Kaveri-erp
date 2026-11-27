# KAVERI FOODS ERP — HEY DRAGON SECURITY & PRIVACY DESIGN (F3.3)

**Document Version:** 2.0.0 (Enterprise Security Architecture Specification)  
**Status:** Security Design — Submitted for Review  
**Date:** November 22, 2026  
**Audience:** Kaveri Foods Information Security Officer, Auditors, and Engineering Team

---

## 1. CORE SECURITY PRINCIPLES

The Hey Dragon AI voice system adheres to six mandatory security tenets:
1. **Zero Direct Database Access for AI Models:** The LLM never holds a database handle, cannot execute arbitrary SQL queries, and cannot execute ORM write commands.
2. **Strict Server-Side RBAC Enforcement:** Permissions are enforced at the backend tool execution layer, not in client JavaScript or prompt instructions.
3. **Mandatory Human-in-the-Loop Confirmation for Mutations:** No stock balance, purchase order, price, or ledger entry can be modified by voice alone. Every state mutation produces a signed, previewable draft requiring manual user confirmation.
4. **Complete Auditability:** Every AI interaction, tool execution, and confirmed transaction is recorded in an immutable audit ledger.
5. **Ephemeral Audio & Strict Data Sovereignty:** Raw audio is processed in memory and discarded immediately upon transcription. No audio recordings are permanently stored on cloud or edge servers.
6. **Graceful Fault Isolation:** Core ERP operations (order creation, dispatch, inventory ledger, invoicing) remain 100% operational if AI, STT, or TTS services crash or lose connectivity.

---

## 2. AUTHENTICATION & SESSION LIFECYCLE

```mermaid
sequenceDiagram
    autonumber
    actor User as Factory Operator / Salesman
    participant Client as Client App (Web/Win/Android)
    participant Edge as Daphne / Django Channels
    participant AIService as Dragon AI Service
    participant Guard as RBAC Permission Guard
    participant Domain as Django Domain Services
    participant DB as PostgreSQL 16

    User->>Client: Speaks: "Hey Dragon, what is our Butter Murukku stock?"
    Client->>Edge: Connect WSS /ws/assistant/stream/ (Session Cookie / Token)
    Note over Edge: Validates Django Session & User Group
    Edge-->>Client: Connection Accepted (Authenticated as user 'salesman_a')
    Client->>Edge: Streams 16kHz PCM Audio Chunks
    Edge->>AIService: Transcribed Text: "What is Butter Murukku stock?"
    AIService->>AIService: LLM selects tool: get_stock_balance(product='Butter Murukku')
    AIService->>Guard: Verify tool permission (user='salesman_a', tool='get_stock_balance')
    Note over Guard: Checks user groups against Tool Permissions Matrix
    Guard-->>AIService: Permitted (Scoped to Physical Quantity Only)
    AIService->>Domain: InventoryServices.get_product_stock('FG-001')
    Domain->>DB: SELECT balance, warehouse FROM stock_balance WHERE...
    DB-->>Domain: Quantity = 150.00 PKT (Cost = ₹25.00)
    Domain-->>AIService: Strip valuation data (Salesman role masked)
    AIService-->>Edge: Formulate Response: "We have 150 packets in Main Warehouse."
    Edge-->>Client: Stream Response Tokens & Audio
    Client-->>User: Synthesized Speech & UI Card
```

### Authentication Controls:
- **Web Applications:** Authenticated via Django session cookie (`sessionid`) with `HttpOnly`, `SameSite=Lax`, and `Secure` flags.
- **Desktop & Mobile Applications:** Authenticated via standard rotating Django REST framework tokens stored in platform-secure keyrings (Windows Credential Manager / Android EncryptedSharedPreferences).
- **Socket Ingest Authorization:** Django Channels rejects any connection that lacks an authenticated, active Django user object, closing the socket immediately with code `4401 Unauthorized`.

---

## 3. ROLE-BASED ACCESS CONTROL (RBAC) TOOL MATRIX

Every tool exposed to the AI service is governed by the application's existing standard 5 roles:
`salesman`, `admin_desk`, `production`, `accountant`, `owner`.

| Tool Name | Description & Parameters | Permitted Roles | Restricted Roles & Denial Behavior |
| :--- | :--- | :--- | :--- |
| `get_stock_balance` | Queries physical quantities of finished goods and raw materials | `owner`, `accountant`, `production`, `admin_desk`, `salesman` | Fully permitted for all roles. |
| `get_inventory_valuation` | Calculates monetary stock value based on standard/moving cost | `owner`, `accountant` | **DENIED for `salesman`, `production`, `admin_desk`:** Returns explicit permission error; LLM explains: *"Valuation data is restricted to executive roles."* |
| `get_batch_details` | Inspects batch status, expiry, manufacturing dates | `owner`, `accountant`, `production`, `admin_desk` | **DENIED for `salesman`:** Prevent leaking factory production schedules to field sales. |
| `get_customer_outstanding`| Retrieves party ledger balance and credit limit | `owner`, `accountant`, `admin_desk`, `salesman` (scoped to assigned territory) | Scoped to customer assigned to current salesman; other accounts masked. |
| `stage_stock_movement` | Prepares draft stock inward, issue, or transfer | `production`, `admin_desk`, `owner` | **DENIED for `salesman`, `accountant`:** Returns error if called by unauthorized role. |
| `stage_stock_adjustment` | Prepares draft inventory variance write-off/adjustment | `owner`, `admin_desk` | **DENIED for `production`, `salesman`, `accountant`:** Adjustments require senior authorization. |

---

## 4. TWO-STAGE MUTATION SAFEGUARD PROTOCOL (HUMAN-IN-THE-LOOP)

The AI assistant is strictly prohibited from committing database transactions directly from voice commands. When a user requests a write operation (e.g., *"Inward 500 packets of Butter Murukku from production"*), the system executes a mandatory two-stage confirmation:

```
[Voice Query] "Record receipt of 500 packets Butter Murukku"
      │
      ▼
[Stage 1: Tool Validation & Draft Token Generation]
      ├─ Validates product code, warehouse active status, user permission
      ├─ Generates cryptographically signed Draft Token (HMAC-SHA256, 10-minute expiry)
      ├─ Draft Token Payload: { action: "RECEIPT", product: "FG-001", qty: 500, wh: "WH-MAIN" }
      │
      ▼
[Stage 2: Human-in-the-Loop UI Confirmation Card]
      ├─ Voice Output: "I have prepared an inward draft for 500 packets of Butter Murukku into Main Warehouse. Please review and confirm."
      ├─ UI displays interactive preview card:
      │   ┌────────────────────────────────────────────────────────┐
      │   │ 📦 DRAFT STOCK RECEIPT                                 │
      │   │ Product: Traditional Butter Murukku 200g (FG-001)      │
      │   │ Quantity: 500 Packets | Warehouse: Main Plant (WH-MAIN)│
      │   │ Status: Pending Supervisor Signature                   │
      │   │                                                        │
      │   │  [ Confirm & Post Transaction ]    [ Cancel Draft ]    │
      │   └────────────────────────────────────────────────────────┘
      │
      ▼
[Stage 3: Explicit User Action]
      ├─ Click [Confirm]: Dispatches POST /api/v1/inventory/movements/commit/ with signed token.
      └─ Click [Cancel] or Timeout: Discards token; zero database modifications occur.
```

---

## 5. AUDIT LOGGING SPECIFICATION

All AI interactions and tool invocations generate structured audit records stored in the `AuditLog` table:

```json
{
  "timestamp": "2026-11-22T22:38:15.124Z",
  "event_type": "AI_ASSISTANT_INTERACTION",
  "user_id": 4,
  "username": "production_supervisor",
  "role": "production",
  "client_platform": "Android_App_v2.0",
  "client_ip": "192.168.1.142",
  "session_id": "sess_89f02c91a",
  "interaction": {
    "transcribed_input": "Show active murukku batches",
    "selected_intent": "BATCH_QUERY",
    "tool_invoked": "get_batch_details",
    "tool_arguments": { "product_code": "FG-001", "status": "ACTIVE" },
    "execution_status": "SUCCESS",
    "records_returned": 3,
    "mutation_attempted": false
  },
  "guardrail_checks": {
    "rbac_verified": true,
    "financial_data_masked": true,
    "prompt_injection_detected": false
  }
}
```

### Prompt & Transcript Sanitization Rules:
1. **Password & Credential Masking:** Any phrase resembling passwords, PINs, or API tokens is redacted with `[REDACTED_SECRET]` before logging.
2. **PII Masking:** Customer phone numbers and addresses are hashed or masked in debug logs.
3. **Immutability:** Audit records are written with append-only database permissions; no application user (including administrators) has update or delete permissions on `AuditLog` records.

---

## 6. AUDIO PRIVACY & DATA RETENTION CONTROLS

### Compliance with Indian Digital Personal Data Protection Act (DPDPA 2023):
- **Ephemeral Audio Buffers:** Audio frames received by the Daphne WebSocket consumer are buffered in memory solely for the duration of the utterance (maximum 15 seconds). Once transcription is complete, memory buffers are explicitly cleared.
- **Zero Permanent Audio Archival:** No raw audio recordings (`.wav`, `.pcm`, `.mp3`) are saved to disk, object storage (S3/GCS), or external databases.
- **Client-Side Processing Notice:** The assistant panel displays a visible privacy disclaimer:  
  *"Hey Dragon processes speech in real time to assist with ERP workflows. Audio is not recorded or stored."*
- **Physical Mute Hardware Priority:** The software honors operating system mic mute states and hardware microphone kill-switches instantly.

---

## 7. SECRETS & CREDENTIAL MANAGEMENT

- **Zero Hardcoded Secrets:** No API keys, model endpoints, or tokens are committed to source code or git history.
- **Environment Isolation:** Secrets are injected at container startup via secure environment variables:
  - `DRAGON_AI_PROVIDER`: `ollama` | `gemini` | `anthropic` | `openai`
  - `DRAGON_AI_API_KEY`: Injected via Docker secrets / environment file
  - `DRAGON_TTS_API_KEY`: Injected via Docker secrets / environment file
- **Rate Limiting & Abuse Prevention:**
  - Standard user limit: 60 voice queries per hour.
  - Supervisor limit: 180 voice queries per hour.
  - Protects against denial-of-service or accidental cloud API spend exhaustion.

---

## 8. FAULT TOLERANCE & GRACEFUL DEGRADATION

The entire ERP system is designed to survive complete failure of the voice assistant without downtime:
1. **Circuit Breaker on External APIs:** If cloud STT or LLM API calls fail 3 consecutive times, a 60-second circuit breaker trips. The assistant notifies the user:  
   *"AI assistant is temporarily operating in local offline mode. Voice features may be limited."*
2. **Zero Core System Impact:** The AI assistant runs as an independent Daphne WebSocket consumer and asynchronous worker. A crash or hang in the AI engine cannot impact Django ORM transactions, sales order submissions, or accounting exports.
3. **Manual Fallback Always Visible:** Every screen accessible via voice assistant contains standard web navigation links, search inputs, and manual form controls.
