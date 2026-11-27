# KAVERI FOODS ERP — HEY DRAGON IMPLEMENTATION ROADMAP (F3.3)

**Document Version:** 2.0.0 (Execution Roadmap Specification)  
**Status:** Engineering Roadmap — Submitted for Leadership Review  
**Date:** November 22, 2026  
**Audience:** Kaveri Foods Technical Leadership, Systems Architects, and Engineering Team

---

## 1. IMPLEMENTATION PHILOSOPHY & GO-LIVE GATES

To ensure complete production stability and prevent disruption to Kaveri Foods' active Phase B2 Inventory and Master Data modules, the implementation follows five strict execution rules:
1. **Zero Database Schema Breaking Changes:** The AI assistant uses existing Django models (`Product`, `StockBalance`, `Batch`, `Customer`, etc.) via read-only ORM queries and existing domain services.
2. **Backend Services First, Voice Last:** Voice is merely an input modality. The AI reasoning and tool-calling layer will be thoroughly built and tested via REST and WebSocket text interfaces before connecting microphone audio.
3. **Verified Real Testing Only:** Every phase requires verifiable unit tests, automated integration tests, and Playwright browser tests. No feature will be reported as complete without executable proof.
4. **Independent Reversibility:** Every phase is isolated behind feature flags; if any phase fails performance or stability criteria, it can be disabled instantly with zero effect on the rest of the ERP.
5. **Phase Approval Gates:** Implementation will strictly pause between phases until formal verification is certified.

---

## 2. PHASED ROLLOUT SCHEDULE

```mermaid
gantt
    title Hey Dragon Production Rectification Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 1: AI Reasoning & Tool Layer
    RBAC Tool Registry Architecture       :a1, 2026-11-23, 3d
    Provider-Agnostic LLM Adapter         :a2, after a1, 3d
    Two-Stage Mutation Safeguard Drafts   :a3, after a2, 2d
    Text Chat Streaming via WebSocket    :a4, after a3, 2d
    section Phase 2: Audio Ingest & Streaming ASR
    AudioWorklet & 16kHz PCM Pipeline     :b1, after a4, 3d
    RNNoise WASM Integration              :b2, after b1, 2d
    Faster-Whisper Edge Streaming Worker  :b3, after b2, 4d
    Tamil & Thanglish Lexicon Pipeline    :b4, after b3, 3d
    section Phase 3: Client Wake-Word
    Synthetic Voice Augmentation Dataset  :c1, after b4, 3d
    openWakeWord ONNX Model Training      :c2, after c1, 4d
    onnxruntime-web Integration & Tuning  :c3, after c2, 3d
    section Phase 4: Streaming Neural TTS
    Sentence-Boundary Chunker             :d1, after c3, 2d
    Neural TTS Streaming Integration      :d2, after d1, 3d
    Barge-In Interrupt & VU Meter Sync    :d3, after d2, 2d
    section Phase 5: Windows Companion
    WASAPI Audio Capture Service          :e1, after d3, 4d
    System Tray & Global Hotkey Binding   :e2, after e1, 3d
    section Phase 6: Android Companion
    AAudio / Oboe Native Audio Ingest     :f1, after e2, 4d
    Foreground Audio Service & UI Tile    :f2, after f1, 3d
    End-to-End Plant Floor Pilot Trials   :f3, after f2, 5d
```

---

## 3. PHASE DELIVERABLES & ACCEPTANCE CRITERIA

### Phase 1: Provider-Independent AI Service & RBAC Tool Registry
- **Objective:** Replace the hardcoded regex router with a provider-independent LLM reasoning engine operating on Django domain services.
- **Key Deliverables:**
  - `apps/assistant/services/ai_gateway.py` (Unified interface supporting Ollama, Gemini, Claude, OpenAI).
  - `apps/assistant/services/tool_registry.py` (Catalog of 6 ERP domain tools with JSON schemas).
  - `apps/assistant/services/permission_guard.py` (Server-side RBAC scoping; verifies user role against requested tool).
  - `apps/assistant/services/draft_tokens.py` (HMAC-signed 2-stage mutation confirmation protocol).
  - `apps/assistant/consumers.py` (Daphne WebSocket consumer streaming text responses).
- **Exit Gate & Verification:**
  - Automated test suite validating that Salesmen cannot access valuation tools.
  - Automated test verifying that destructive actions return draft tokens rather than writing to DB.
  - 100% test pass on mock multi-turn conversations.

---

### Phase 2: Audio Ingest Pipeline & Streaming ASR
- **Objective:** Eliminate the disconnected Web Audio DSP bug by capturing mic audio in an `AudioWorklet`, filtering it through RNNoise WASM, and streaming PCM audio directly to a streaming ASR engine.
- **Key Deliverables:**
  - `static/js/assistant/worklets/dragon_audio_processor.js` (Web AudioWorklet capturing 16kHz linear PCM).
  - `static/vendor/rnnoise.wasm` (Compiled WebAssembly RNNoise noise cancellation).
  - `docker-compose.edge-asr.yml` (Faster-Whisper / CTranslate2 streaming server container).
  - `apps/assistant/asr/canonicalizer.py` (Real-time Thanglish and Tamil product name post-processor).
- **Exit Gate & Verification:**
  - Real browser test verifying that binary PCM audio stream is transmitted to server over WebSocket.
  - Verified speech recognition with ambient factory noise track injected into microphone.

---

### Phase 3: Real Client-Side Wake-Word Engine ("Hey Dragon")
- **Objective:** Replace post-STT text regex with a local, private WebAssembly keyword spotting engine running `hey_dragon.onnx`.
- **Key Deliverables:**
  - `models/hey_dragon.onnx` (Custom acoustic model trained on 10,000 synthetic vocal variations of "Hey Dragon").
  - `static/js/assistant/kws_engine.js` (Wrapper for `onnxruntime-web`).
  - Dual-stage false trigger protection (Acoustic spotter score $>0.85$ + initial 500ms ASR confirmation).
- **Exit Gate & Verification:**
  - Zero network packets transmitted while waiting for wake-word.
  - Background conversational speech (without "Hey Dragon") does not trigger assistant.
  - Saying "Hey Dragon" reliably activates drawer within 350ms.

---

### Phase 4: Streaming Neural TTS & Barge-In Audio Player
- **Objective:** Replace mechanical browser `SpeechSynthesis` with low-latency streaming neural voices with sentence-boundary chunking and instant barge-in interruption.
- **Key Deliverables:**
  - `apps/assistant/tts/streaming_synthesizer.py` (Sentence-boundary tokenizer feeding Cartesia / Piper TTS).
  - `static/js/assistant/streaming_audio_player.js` (Low-latency AudioWorklet PCM player).
  - Barge-in interrupt handler: user speech detection cancels active audio playback within 100ms.
- **Exit Gate & Verification:**
  - Time-to-First-Audio (TTFA) measured under 350ms from LLM token output.
  - Interrupting an active spoken response immediately halts playback with zero overlapping audio.

---

### Phase 5: Windows Desktop Companion Application
- **Objective:** Build an installable Windows companion providing hardware microphone selection and true background wake-word detection when ERP is minimized.
- **Key Deliverables:**
  - `clients/windows/` (Tauri v2 / C# companion application).
  - WASAPI low-latency audio capture loop.
  - System tray icon with visual listening status indicator.
  - Global hotkey and wake-word event dispatcher that brings ERP window to foreground.
- **Exit Gate & Verification:**
  - "Hey Dragon" wakes minimized desktop ERP app and focuses active window.
  - Operator can select specific USB headset mic in desktop settings.

---

### Phase 6: Android Native Companion Application
- **Objective:** Build an Android native audio companion providing reliable foreground service listening on factory supervisor tablets and salesman handhelds.
- **Key Deliverables:**
  - `clients/android/` (Kotlin Android application).
  - `DragonAudioForegroundService` with persistent notification.
  - AAudio / Oboe low-latency audio capture via JNI.
  - Quick Settings mic toggle tile.
- **Exit Gate & Verification:**
  - Tablet continues listening while screen is dimmed or other apps are visible.
  - Battery drain measured at $<7\%$ over standard 8-hour factory shift.

---

## 4. RISK REGISTER & MITIGATION STRATEGY

| Risk Description | Probability | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **High GPU hardware cost for on-prem ASR** | Medium | Medium | Use INT8 quantized Faster-Whisper on CPU fallback; or enable managed cloud ASR (Deepgram) at ~$12/month. |
| **False wake activations in factory environment** | High | High | Implement two-stage verification: wake-word acoustic trigger must be confirmed by the first 500ms of ASR transcript before opening UI. |
| **LLM hallucinating non-existent inventory quantities** | Medium | Critical | Zero LLM math allowed: quantities must be returned directly from Django ORM domain service tool calls without model re-interpretation. |
| **Network latency spike over factory Wi-Fi** | High | Medium | Implement local on-premise Daphne gateway and local Faster-Whisper worker on the plant LAN. |
| **User confusion between voice drafts and final transactions** | Medium | High | Distinct visual UI card styling for drafts; explicit physical button click required to execute database writes. |

---

## 5. ROLLBACK & DISASTER RECOVERY PROTOCOL

If any rectified component exhibits instability in production:
1. **Instant Feature Flag Deactivation:**  
   Set `DRAGON_VOICE_ENABLED = False` in Django settings or environment.
2. **Graceful Fallback:**  
   The UI automatically collapses into text-only keyboard chat mode.
3. **Core ERP Isolation:**  
   The core Order-to-Audit ERP modules (Sales, Inventory, Invoicing, Ledger) have zero dependency on the assistant. A total assistant failure leaves 100% of ERP capabilities intact.
