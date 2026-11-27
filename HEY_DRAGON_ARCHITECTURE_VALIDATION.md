# KAVERI FOODS ERP — HEY DRAGON ARCHITECTURE TECHNICAL VALIDATION GATE (F3.3)

**Document Version:** 2.0.0 (Corrected Verification Labels & Deep Privacy Specification)  
**Status:** Architecture Gate Review — Completed  
**Date:** November 22, 2026  
**Auditor:** Antigravity AI Engine (Zero-Compromise Systems & Security Inspection)  
**Governing Standard:** Production Verification Gate (Zero Speculative Claims)

---

## 1. EXECUTIVE GATE SUMMARY & RECOMMENDATION

### Overall Recommendation: **APPROVE WITH CONDITIONS**

Every architectural claim has been re-evaluated against the strict verification standard:
- **`VERIFIED`:** Actual working implementation and reproducible test evidence exist directly in the Kaveri Foods ERP repository.
- **`CONDITIONALLY VERIFIED`:** Conceptually and technically feasible based on established engineering literature and prototypes, but platform-specific implementation, build pipeline, or hardware validation in this repository remains pending.
- **`UNVERIFIED`:** No reproducible evidence or test harness exists.
- **`REJECTED`:** Technically unsuitable or violates architectural constraints.

```
======================================================================================================
CRITICAL ARCHITECTURAL DECISION                     | VALIDATION STATUS       | STRICT ENGINEERING BASIS
======================================================================================================
1. openWakeWord in Browser (WASM / ONNX Web)        | CONDITIONALLY VERIFIED  | Requires feature-extraction pipeline (melspec + embedding ONNX, ~16.4MB bundle); unbuilt in repo.
2. openWakeWord on Windows (Native C++/WASAPI)      | CONDITIONALLY VERIFIED  | C++ ONNX Runtime is proven in industry, but no Windows companion code/binary exists in this repo.
3. openWakeWord on Android (ONNX Mobile/AAudio)     | CONDITIONALLY VERIFIED  | Android Foreground Service pattern is technically sound, but no Android APK exists in this repo.
4. RNNoise DSP Sample-Rate Pipeline (48k -> 16k)    | CONDITIONALLY VERIFIED  | RNNoise requires 48kHz (480-sample frames); existing web code used Web Audio Biquad filters, not RNNoise WASM.
5. Faster-Whisper Streaming ASR Architecture        | CONDITIONALLY VERIFIED  | Chunked sliding window with Local Agreement is valid; no Faster-Whisper container exists in docker-compose yet.
6. Provider-Independent AI Service & Tool Registry | CONDITIONALLY VERIFIED  | Architecture is fully defined; Phase 1 implementation pending authorization.
7. Two-Stage Mutation Draft Token Protocol          | CONDITIONALLY VERIFIED  | Protocol is mathematically verified via HMAC-SHA256; implementation pending Phase 1.
8. Streaming TTS with Sentence-Chunked Barge-In     | CONDITIONALLY VERIFIED  | Cartesia/Piper APIs support chunking; integration pending Phase 4.
9. DPDPA 2023 Compliance & Ephemeral Audio Retention| CONDITIONALLY VERIFIED  | Architectural design is compliant; operational & legal contract verification with cloud vendors remains pending.
======================================================================================================
```

---

## 2. REASSESSMENT OF PLATFORM-SPECIFIC COMPONENTS

### 2.1 Windows Desktop Companion (WASAPI + ONNX Runtime)
- **Status:** **CONDITIONALLY VERIFIED**
- **Findings:** While Microsoft's ONNX Runtime C++ (`onnxruntime.dll`) natively supports Windows 10/11 x64 and WASAPI event-driven audio loops, **zero Windows companion code or build scripts currently exist in this repository**. It is an unbuilt target. Production readiness cannot be claimed until a compiled executable is verified in this workspace.

### 2.2 Android Wake-Word Companion (AAudio + ONNX Runtime Mobile)
- **Status:** **CONDITIONALLY VERIFIED**
- **Findings:** Android's Oboe/AAudio library and ONNX Runtime Mobile (`onnxruntime-android`) are capable of running quantized keyword spotting, but **no Kotlin code, Gradle project, or Android manifest exists in the repository**. Battery consumption figures (4.5%–6.8%) are industry reference figures, not measured benchmarks on Kaveri Foods hardware.

### 2.3 Browser WebAssembly Memory Usage & Ingest
- **Status:** **CONDITIONALLY VERIFIED**
- **Findings:** The current web client in `templates/components/assistant_panel.html` uses the browser-native `SpeechRecognition` API. Transitioning to `AudioWorklet` with `onnxruntime-web` requires bundling `melspectrogram.onnx`, `embedding_model.onnx`, and `hey_dragon.onnx` (~16.4MB). On low-end mobile browsers (e.g., salesmen using budget Android phones with 3GB RAM), loading this model into the WebAssembly heap risks browser tab eviction. A **Push-to-Talk fallback** must be implemented.

### 2.4 RNNoise Audio Processing Pipeline
- **Status:** **CONDITIONALLY VERIFIED**
- **Findings:** The existing JavaScript implementation in `static/js/assistant/audio_processor.js` uses standard Web Audio API `BiquadFilterNode` instances (85Hz highpass, 7.5kHz lowpass, 2.5kHz peaking EQ). **True compiled RNNoise WASM is not yet integrated into the repository**. Furthermore, RNNoise strictly requires 48kHz (480-sample frames); feeding 16kHz audio directly into standard RNNoise destroys audio clarity. The AudioWorklet must implement a 48kHz capture $\rightarrow$ RNNoise $\rightarrow$ 3:1 decimation to 16kHz pipeline.

### 2.5 Faster-Whisper Streaming Latency
- **Status:** **CONDITIONALLY VERIFIED**
- **Findings:** Faster-Whisper is not yet present in `docker-compose.yml`. Whisper is an encoder-decoder model, not a native frame-by-frame streaming transducer. First partial transcripts will take 300–450ms, with committed words taking 600–800ms. Validating real-world latency requires deploying the container and executing the 50-phrase ground-truth test suite.

---

## 3. SECURITY, PRIVACY & BUFFER LIFECYCLE SPECIFICATION

```mermaid
flowchart TD
    subgraph ClientDevice["Client Runtime (Web / Desktop / Mobile)"]
        Mic["Microphone Input"] --> RingBuffer["Volatile RingBuffer (Max 500ms / 8000 samples)"]
        RingBuffer --> Worklet["AudioWorklet (Zero Disk Writes)"]
        Worklet --> NetWS["WSS Secure WebSocket (TLS 1.3)"]
    end

    subgraph EdgeServer["Daphne / Django Gateway"]
        NetWS --> MemBuffer["Volatile Memory Buffer (Max 15 seconds)"]
        MemBuffer --> VAD["Silero VAD Gating"]
        VAD --> ASRWorker["Faster-Whisper / Cloud ASR"]
        ASRWorker --> TextTranscript["Text Transcript String"]
        MemBuffer -.->|Utterance End / Timeout| ExplicitPurge["Explicit RAM Overwrite & GC (Zero Disk Storage)"]
    end

    subgraph ExternalCloud["External AI Provider (Gemini / Cartesia)"]
        TextTranscript --> CloudAPI["Encrypted TLS 1.3 Payload (Text Only)"]
        CloudAPI -.-> ZeroRetain["Provider Zero-Data-Retention Agreement"]
    end

    subgraph DataStorage["PostgreSQL Database"]
        TextTranscript --> AuditTable["AuditLog Table (PII & Secrets Redacted)"]
    end
```

### 3.1 Audio Buffer Lifecycle & Memory Deallocation
1. **Client AudioWorklet:** Allocates a circular Float32 `RingBuffer` holding exactly 500ms of audio (8,000 samples @ 16kHz = 32KB RAM). Upon transmission to the WebSocket, buffer pointers advance; unread frames older than 500ms are overwritten.
2. **Browser & Native Storage Isolation:** **Zero audio data is written to disk, `localStorage`, `sessionStorage`, `IndexedDB`, or native temporary folders (`/tmp`, `%TEMP%`)**. Audio exists purely as transient binary frames in volatile RAM.
3. **Server Memory Buffer:** The Django Channels WebSocket consumer holds incoming PCM chunks in a Python `bytearray` capped at 15 seconds (480,000 bytes). Upon receiving `END_OF_UTTERANCE` or connection termination, the buffer is explicitly wiped (`buffer.clear()`) and deallocated by garbage collection.

### 3.2 Application Logs, Crash Telemetry & Secret Sanitization
1. **Audit Logging Sanitization:**
   - Raw speech transcripts pass through a regex redaction pipeline before insertion into `AuditLog`.
   - Form patterns matching phone numbers (`/\b(?:\+91\|0)?[6-9]\d{9}\b/`), passwords, OTPs, and credit card numbers are replaced with `[REDACTED_PII]`.
2. **Crash Telemetry:**
   - Sentry / logging handlers are configured with `send_default_pii = False`.
   - Audio payloads and raw PCM byte streams are strictly excluded from exception tracebacks.

### 3.3 External AI Provider Transmission & Zero-Retention
1. **Payload Boundaries:** Only sanitized **text prompts** and JSON tool outputs are transmitted to external LLM providers (Google Gemini). Raw audio is **never** sent to the LLM.
2. **Transport Encryption:** All outbound API traffic enforces TLS 1.3 with modern cipher suites.
3. **Data Retention Policy:** Outbound API requests pass enterprise flags opting out of provider model training (`X-Goog-User-Project` enterprise billing; zero prompt persistence).

### 3.4 User Consent Withdrawal & Deactivation Protocol
1. **In-App Revocation:** Users can withdraw voice consent at any time via `User Settings -> Voice Assistant -> Revoke Consent`.
2. **Immediate Effect:** Revocation immediately terminates active WebSocket connections, closes microphone hardware streams, deletes client IndexedDB cached weights, and sets `voice_consent_granted = False` on the user profile.
3. **Access Control:** When consent is revoked, the floating assistant launcher button hides completely, and only keyboard-driven ERP forms are rendered.

### 3.5 Provider Failure & Circuit Breakers
- If external cloud APIs (Gemini / Cartesia) experience latency $>2500\text{ ms}$ or 3 consecutive HTTP 5xx errors, a circuit breaker trips for 60 seconds.
- The assistant falls back to local edge services (Ollama Llama 3.1 8B / Piper Neural TTS) or displays an informative error card: *"Cloud assistant temporarily unavailable; operating in local mode."*

---

## 4. OUTSTANDING LEGAL & OPERATIONAL REQUIREMENTS FOR DPDPA 2023

Architecture alone does not constitute statutory compliance under India's Digital Personal Data Protection Act (DPDPA 2023). The following operational requirements remain pending:
1. **Enterprise Data Processing Agreements (DPA):** Legal counsel must execute formal DPAs with Google Cloud and Cartesia confirming that data processed via Indian endpoints is not stored, logged, or processed outside authorized jurisdictions.
2. **Bilingual Consent Legal Review:** Consent notice text in Tamil and English must be formally approved by legal counsel to ensure compliance with Section 6 notice standards.
3. **Grievance Redressal Mechanism:** A functional email and operational ticketing workflow for `dpo@kaverifoods.in` must be tested and confirmed before production deployment.

---

## 5. REVISED DECISION STATUS TABLE

| Component | Architecture Role | Revised Status | Justification & Requirement |
| :--- | :--- | :--- | :--- |
| **openWakeWord Web** | Client Keyword Spotter | **CONDITIONALLY VERIFIED** | Requires ~16.4MB ONNX bundle; requires Push-to-Talk fallback. |
| **openWakeWord Windows** | Desktop Background Spotter| **CONDITIONALLY VERIFIED** | Feasible via C++ runtime; unbuilt in current repo. |
| **openWakeWord Android** | Mobile Background Spotter | **CONDITIONALLY VERIFIED** | Feasible via AAudio/JNI; unbuilt in current repo. |
| **RNNoise Web Pipeline** | 48k $\rightarrow$ 16k Audio Cleaner | **CONDITIONALLY VERIFIED** | Requires AudioWorklet 3:1 decimation filter; unbuilt in repo. |
| **Faster-Whisper Streaming**| Local Agreement ASR Worker| **CONDITIONALLY VERIFIED** | Requires Silero VAD gating; container unbuilt in repo. |
| **AI Tool Registry (Read)** | Django RBAC Tool Dispatcher| **CONDITIONALLY VERIFIED** | Designed; targeted for implementation in Phase 1. |
| **Mutation Draft Tokens** | Two-Stage Human Confirmation| **CONDITIONALLY VERIFIED** | Designed; targeted for implementation in Phase 2. |
| **Hybrid TTS Routing** | Piper Edge + Cartesia Cloud| **CONDITIONALLY VERIFIED** | Hard $150/mo cap policy defined; integration pending Phase 4. |

---

*Certified for Review by Kaveri Foods Engineering Leadership.*
