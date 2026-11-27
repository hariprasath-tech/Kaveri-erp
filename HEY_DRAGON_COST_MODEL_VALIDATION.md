# KAVERI FOODS ERP — HEY DRAGON COST MODEL VALIDATION & TCO (F3.3)

**Document Version:** 2.0.0 (Corrected Formulaic TCO & Hard-Capped Budget Specification)  
**Status:** Cost Validation Signed-Off  
**Date:** November 22, 2026  
**Auditor:** Antigravity AI Engine (Independent Financial Audit)  
**Governing Principle:** Formulaic Transparency — Zero Concealed Infrastructure or Operational Expenses

---

## 1. SCOPE, BASELINE & COST-MODEL POLICIES

### 1.1 Operating Environment Baseline
- **Daily Active Users (DAU):** 50 plant and field users (15 factory supervisors, 20 salesmen, 10 admin/dispatch, 5 owner/accountant).
- **Working Days:** 26 business days per calendar month.
- **Strict Budget Ceiling Policy:** Commercial neural TTS (Cartesia) is capped at a **hard ceiling of $150.00 / month**. When spend reaches this threshold, the system automatically falls back 100% to local edge Piper Neural TTS ($0 API cost). It will **never** silently exceed the budget.

---

## 2. EXPLICIT COST FORMULAS & UNIT PRICING

```
Total Monthly Queries = DAU × Queries/User/Day × 26 Days
Total Audio Minutes  = (Total Monthly Queries × Audio Duration In Seconds) / 60
ASR Cost             = Total Audio Minutes × $0.0059 / minute (Deepgram Nova-2 Cloud) [or $0 on Edge]
LLM Cost             = (Input Tokens × $0.075 / 1,000,000) + (Output Tokens × $0.30 / 1,000,000) (Gemini 1.5 Flash)
Commercial TTS Cost  = MIN($150.00, Total Characters × Commercial Routing Ratio × $0.075 / 1,000 chars)
Edge TTS (Piper)     = $0.00 API cost (Runs on existing edge server CPU)
Total Monthly Cost   = ASR + LLM + Commercial TTS + Server Compute + Bandwidth + Logging + Amortization + Maintenance
```

### Unit Pricing Reference Table:
| Resource Component | Unit Metric | Unit Price | Provider / Basis |
| :--- | :--- | :--- | :--- |
| **Speech-to-Text (Cloud)** | Audio Minute | **$0.0059** | Deepgram Nova-2 Streaming WebSocket API |
| **Speech-to-Text (Edge)** | Audio Minute | **$0.0000** | Faster-Whisper on plant server CPU/GPU |
| **LLM Prompt Tokens** | 1,000,000 Tokens | **$0.0750** | Google Gemini 1.5 Flash (via enterprise API) |
| **LLM Completion Tokens** | 1,000,000 Tokens | **$0.3000** | Google Gemini 1.5 Flash (via enterprise API) |
| **Commercial Streaming TTS** | 1,000 Characters | **$0.0750** | Cartesia Sonic Streaming Neural TTS |
| **Local Neural TTS** | 1,000 Characters | **$0.0000** | Piper Neural TTS (C++ CPU local worker) |
| **Server Compute Allocation** | Monthly Allocation | **$25.00 – $75.00** | Server core & memory reservation for local workers |
| **Engineering Maintenance** | Hourly Rate | **$35.00** | Model updates, prompt tuning, audit log reviews |

---

## 3. SCENARIO CALCULATIONS & RECONCILIATION

### 3.1 Scenario Comparison Matrix (50 DAU / 26 Working Days)

| Parameter / Cost Element | Low Usage Scenario | Expected Usage Scenario | High Usage Scenario (Festival Peak) |
| :--- | :--- | :--- | :--- |
| **Queries / User / Day** | 10 queries | 25 queries | 50 queries |
| **Total Monthly Voice Queries** | **13,000 queries** | **32,500 queries** | **65,000 queries** |
| **Average Audio Ingestion Duration** | 4.0 seconds | 5.0 seconds | 6.0 seconds |
| **Total Audio Ingestion Minutes** | 866.7 minutes (14.4 hrs) | 2,708.3 minutes (45.1 hrs) | 6,500.0 minutes (108.3 hrs) |
| **Average Prompt Tokens / Query** | 250 tokens | 300 tokens | 350 tokens |
| **Average Completion Tokens / Query**| 30 tokens | 45 tokens | 65 tokens |
| **Total Input Tokens** | 3,250,000 tokens | 9,750,000 tokens | 22,750,000 tokens |
| **Total Output Tokens** | 390,000 tokens | 1,462,500 tokens | 4,225,000 tokens |
| **Average Response Characters** | 120 characters | 180 characters | 250 characters |
| **Total Characters Generated** | 1,560,000 characters | 5,850,000 characters | 16,250,000 characters |
| **Commercial TTS Routing Ratio** | 30% complex analytical | 30% complex analytical | Capped at $150 limit (12.3%) |
| **Piper Local TTS Routing Ratio** | 70% short operational | 70% short operational | 87.7% remainder after cap |
| **Commercial Characters Synthesized**| 468,000 characters | 1,755,000 characters | 2,000,000 characters (Hard Cap) |
| **Piper Characters Synthesized** | 1,092,000 characters | 4,095,000 characters | 14,250,000 characters |
| **1. Cloud ASR Cost (Deepgram)** | $5.11 | $15.98 | $38.35 |
| **2. LLM Reasoning Cost (Gemini)** | $0.36 | $1.17 | $2.98 |
| **3. Commercial TTS Cost (Cartesia)**| $35.10 | $131.63 | **$150.00 (Hard Cap Reached)** |
| **4. Edge TTS Compute (Piper)** | $0.00 | $0.00 | $0.00 |
| **5. Server Host Allocation (CPU/RAM)**| $25.00 | $45.00 | $75.00 |
| **6. Bandwidth & Redis Cache** | $1.50 | $4.00 | $12.00 |
| **7. Logging, Telemetry & Sentry** | $15.00 | $25.00 | $45.00 |
| **8. Hardware Amortization Share** | $30.00 | $40.00 | $50.00 |
| **9. Ongoing Engineering Maintenance**| $140.00 (4 hrs/mo) | $210.00 (6 hrs/mo) | $350.00 (10 hrs/mo) |
| **TOTAL MONTHLY OPERATING TCO** | **$252.07 / month** | **$472.78 / month** | **$723.33 / month** |

---

## 4. RESOLUTION OF PREVIOUS REPORT INCONSISTENCIES

In the previous draft, three disparate numbers caused confusion:
- *Discrepancy 1:* "Expected hybrid: $485.58/mo" assumed 100% Cartesia routing without Piper.
- *Discrepancy 2:* "High hybrid with Piper: $331.25/mo" omitted engineering maintenance and hardware amortization.
- *Discrepancy 3:* Inconsistent ceiling mechanisms.

### Rectified Cost Structure Explanation:
Under the unified, formula-driven model above:
1. **Monotonic Progression Guaranteed:**  
   $$\text{Low } (\$252.07) < \text{Expected } (\$472.78) < \text{High } (\$723.33)$$
2. **Hard Commercial Ceiling Mechanics:**  
   In the High scenario, unrestricted 30% Cartesia routing would have generated $365.63 in TTS fees. The hard ceiling software circuit breaker activates at exactly $150.00, diverting all subsequent speech output to local Piper Neural TTS.
3. **Inclusive TCO:**  
   All three scenarios now explicitly include hardware amortization ($30–$50/mo), telemetry/logging ($15–$45/mo), server compute allocation ($25–$75/mo), and engineering maintenance ($140–$350/mo). Zero operational costs are hidden.
