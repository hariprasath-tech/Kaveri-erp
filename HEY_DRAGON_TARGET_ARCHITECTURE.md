# KAVERI FOODS ERP — HEY DRAGON TARGET ARCHITECTURE (F3.3)

**Document Version:** 2.0.0 (Target Architecture Specification)  
**Status:** Architecture Design — Submitted for Engineering Review  
**Date:** November 22, 2026  
**Audience:** Kaveri Foods Technical Leadership, Systems Architects, and Engineering Team

---

## 1. ARCHITECTURAL OBJECTIVE & REMEDIATION MANDATE

The independent voice assistant audit confirmed that while the Kaveri Foods ERP voice assistant UI was responsive, the underlying technical foundation suffered from three fundamental structural flaws:
1. **Disconnected DSP:** Audio filters in JavaScript ran into an isolated `AnalyserNode` for visualization; browser native `SpeechRecognition` bypassed these filters and read raw OS audio directly.
2. **Post-STT RegEx Wake-Word:** "Hey Dragon" was not an acoustic wake-word spotter; it relied on continuous cloud speech transcription and regex string matching.
3. **Deterministic Intent Router:** The backend was a hardcoded keyword dictionary that could not support conversational queries, context, multi-turn reasoning, or business summaries.

This target architecture rectifies all three flaws across three target platforms (**Web PWA**, **Windows Desktop**, and **Android Native**), delivering a genuine, high-utility, secure, and privacy-compliant AI voice experience without false claims or simulated benchmarks.

---

## 2. END-TO-END TARGET ARCHITECTURE DIAGRAM

```mermaid
flowchart TD
    subgraph ClientPlatforms["Client Tier (Three Platforms)"]
        subgraph WebClient["1. Web Application (PWA / Chrome / Edge)"]
            W_Mic["Microphone Input (getUserMedia)"] --> W_AW["AudioWorklet Node (16kHz PCM Downsample)"]
            W_AW --> W_DSP["RNNoise / WebAssembly Noise Cancellation"]
            W_DSP --> W_KWS["openWakeWord WASM (Local 'Hey Dragon' Detector)"]
            W_DSP --> W_WS["Secure WebSocket Stream (/ws/assistant/stream/)"]
            W_Player["Streaming AudioWorklet Player (Low Latency PCM)"]
        end

        subgraph WinClient["2. Windows Desktop (Companion App / WASAPI)"]
            Win_Mic["Microphone Input (WASAPI Exclusive/Event)"] --> Win_DSP["RNNoise / DTLN C++ DLL Audio Filter"]
            Win_DSP --> Win_KWS["openWakeWord ONNX Runtime (Background Service)"]
            Win_DSP --> Win_WS["Secure WebSocket Stream (/ws/assistant/stream/)"]
            Win_Player["WASAPI Audio Output (Low Latency)"]
        end

        subgraph AndClient["3. Android Application (Kotlin / AAudio)"]
            And_Mic["Microphone Input (AAudio / Oboe Low Latency)"] --> And_DSP["Native RNNoise JNI Library"]
            And_DSP --> And_KWS["openWakeWord ONNX Mobile (Foreground Service)"]
            And_DSP --> And_WS["Secure WebSocket Stream (/ws/assistant/stream/)"]
            And_Player["AAudio AudioTrack Player"]
        end
    end

    subgraph EdgeGateway["Real-Time Gateway (Daphne / Django Channels)"]
        WS_Endpoint["WebSocket Consumer (/ws/assistant/stream/)"]
        Auth_Validator["Session & Django Token Validator"]
        WS_Endpoint --- Auth_Validator
    end

    W_WS -->|Binary PCM Frames| WS_Endpoint
    Win_WS -->|Binary PCM Frames| WS_Endpoint
    And_WS -->|Binary PCM Frames| WS_Endpoint

    subgraph SpeechServices["Speech & Audio Processing Pipeline"]
        ASR_Engine["Streaming ASR Engine\n(Faster-Whisper Streaming Worker / Cloud Fallback)"]
        Lexicon_Filter["Kaveri Tamil / Thanglish\nPhonetic Canonicalizer"]
        TTS_Engine["Streaming Neural TTS Engine\n(Sentence-Boundary Chunked Streaming)"]
    end

    WS_Endpoint -->|16kHz Raw PCM Audio| ASR_Engine
    ASR_Engine -->|Raw Transcript Stream| Lexicon_Filter

    subgraph AIRuntime["Provider-Independent AI Service Layer"]
        Orchestrator["Dragon Orchestrator (LangChain / LlamaIndex Core)"]
        Context_Mgr["Context & Memory Manager (Redis Backed)"]
        Tool_Dispatcher["ERP Tool & Action Dispatcher"]
        Guardrails["Permission Guard & Safeguard Verifier"]
        LLM_Adapter["Provider-Agnostic LLM Adapter\n(Local Ollama / Gemini / OpenAI / Anthropic)"]

        Orchestrator <--> Context_Mgr
        Orchestrator <--> LLM_Adapter
        Orchestrator --> Guardrails
        Guardrails --> Tool_Dispatcher
    end

    Lexicon_Filter -->|Normalized Query & Intent Tokens| Orchestrator
    Tool_Dispatcher -->|Audited ERP Service Calls| DjangoServices
    DjangoServices -->|Structured JSON Results| Tool_Dispatcher
    Orchestrator -->|Streaming Response Tokens| TTS_Engine
    TTS_Engine -->|Audio Chunks| WS_Endpoint
    WS_Endpoint -->|Binary Audio Frames| W_Player
    WS_Endpoint -->|Binary Audio Frames| Win_Player
    WS_Endpoint -->|Binary Audio Frames| And_Player

    subgraph ERPDataTier["Kaveri Foods Core ERP (Server-Side)"]
        DjangoServices["Django Domain Services\n(InventoryServices, MasterServices, AccountsServices)"]
        RBAC_Layer["Django RBAC & Permission Scoping"]
        Postgres_DB[(PostgreSQL 16 Database)]
        Audit_Log[(Audit Trail & Action Logs)]
        Redis_Store[(Redis 7 Cache & Session Bus)]

        DjangoServices --- RBAC_Layer
        RBAC_Layer --- Postgres_DB
        DjangoServices --- Audit_Log
        Context_Mgr --- Redis_Store
    end
```

---

## 3. COMPONENT-BY-COMPONENT SPECIFICATIONS

### 3.1 Audio Processing Pipeline (Feeding Speech Recognition)

#### A. The Critical Architectural Problem Solved
In standard web browsers, `window.SpeechRecognition` (Web Speech API) communicates directly with the host OS audio input layer and **strictly rejects** external audio streams or `AudioNode` inputs. To ensure that noise cancellation, gain control, and bandpass filtering actually benefit speech recognition, **the application must abandon the browser-internal Web Speech API for recognition and own the entire audio ingest pipeline**.

#### B. Ingest Pipeline Across Platforms
1. **Web Platform (AudioWorklet + WASM):**
   - Microphones are captured via `navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, sampleRate: 16000 } })`.
   - The stream routes into a custom `AudioWorkletNode` (`dragon-processor.js`) running off the main UI thread.
   - The Worklet executes **RNNoise compiled to WebAssembly (WASM)**, removing ambient machinery hum, packaging machine clicks, and factory noise from the audio samples.
   - The Worklet streams 16-bit 16kHz linear PCM audio chunks (64ms buffers / 1024 samples) simultaneously to:
     - Local WebAssembly Keyword Spotter (for "Hey Dragon" wake detection).
     - The WebSocket connection to the ASR server (when actively capturing user speech).
   - A parallel `AnalyserNode` reads the filtered stream to drive the 60fps UI VU-meter equalizer accurately reflecting processed sound levels.
2. **Windows Desktop (WASAPI + C++ DSP DLL):**
   - Captures microphone input using Windows Audio Session API (WASAPI) in event-driven, low-latency mode.
   - Routes raw PCM through a native C++ DLL compiling RNNoise / DTLN (Deep Thinking Noise Suppression).
   - Allows explicit user selection of physical microphone hardware (e.g., directional headset vs. laptop mic).
3. **Android Application (AAudio / Oboe + JNI):**
   - Uses the Android Oboe C++ audio library (wrapping AAudio / OpenSL ES) configured for low latency.
   - Audio callback runs on a dedicated high-priority audio thread.
   - Applies native RNNoise via JNI and routes filtered PCM to wake-word spotter and WebSocket client.

---

### 3.2 Real Local Wake-Word Detection ("Hey Dragon")

#### A. Key Principles
- **Zero Cloud Streaming for Idle Listening:** The system **never** streams continuous microphone audio to cloud servers waiting for a wake phrase.
- **Microphone Status Visibility:** A clear, permanent visual indicator (green pulsating ring on desktop, system tray mic icon on Windows, sticky notification on Android) shows active listening.
- **Physical Mute & Software Toggle:** The user can disable wake-word listening at any time; in disabled mode, mic hardware streams are completely released.

#### B. Engine Selection: **openWakeWord (Local ONNX Model)**
- **Wake Phrase Model:** `hey_dragon.onnx` custom trained using synthetic voice augmentation (10,000+ positive synthetic samples across male, female, Indian accents, Tamil accents, and background noise additions).
- **Web Execution:** Runs inside the browser via `onnxruntime-web` (WebAssembly execution with WebGL / WebGPU acceleration where available). Uses ~25MB RAM, ~3–5% CPU on modern browsers.
- **Windows Execution:** Runs via `onnxruntime` C++ / C# desktop runtime as a lightweight background service (consuming <15MB RAM).
- **Android Execution:** Runs via ONNX Runtime Mobile inside an Android Foreground Service with persistent notification.

#### C. False Activation & Verification Protection
1. **Two-Stage Verification:**
   - **Stage 1 (Acoustic Spotter):** `hey_dragon.onnx` generates an activation score between 0.0 and 1.0. Activation threshold set to `0.85` in Office Mode, `0.92` in Factory Mode.
   - **Stage 2 (ASR Confirmation):** Once Stage 1 triggers, the WebSocket audio stream opens. The first 500ms of transcription from the streaming ASR engine must confirm the wake prefix (`"Hey Dragon"`, `"Dragon"`, `"Ei Dragon"`). If unconfirmed, the session immediately aborts without alerting the user or firing sound effects.
2. **Acoustic Cooldown:** After firing, wake-word detection enforces a 1.5-second refractory period to prevent self-triggering from assistant voice output.

---

### 3.3 Speech Recognition (Streaming ASR Engine)

#### A. Hybrid ASR Architecture
1. **Primary Streaming Engine: Faster-Whisper / Whisper-Streaming Worker**
   - Self-hosted container (`faster-whisper-server`) running Whisper-Large-v3-Turbo or Whisper-Medium with CTranslate2 optimization and FP16/INT8 quantization.
   - Deployed on factory edge server or dedicated cloud GPU instance (NVIDIA L4 or T4; or CPU fallback using 8-thread Xeon/EPYC).
   - Implements Local Agreement streaming ASR algorithm with chunk size of 320ms, yielding real-time transcript streaming.
2. **Fallback Engine (Public Cloud API):**
   - Deepgram Nova-2 or Google Cloud Speech-to-Text v2 with Tamil (`ta-IN`) and English (`en-IN`) multi-language recognition enabled for low-latency streaming fallback if edge worker is unavailable.

#### B. Domain-Specific Lexicon & Phonetic Canonicalizer
Factory inventory and Tamil food terminology cannot rely on generic vocabulary. The stream passes through a real-time post-ASR canonicalizer:
- **Product Entity Injection:**
  - *"murukku"* $\rightarrow$ matches `Product.objects.filter(name__icontains='Murukku')`
  - *"thattai"* $\rightarrow$ matches `Product.objects.filter(name__icontains='Thattai')`
  - *"karasev"* $\rightarrow$ matches `Product.objects.filter(name__icontains='Karasev')`
- **Code-Mixed Thanglish Normalization:**
  - *"irukku"* / *"evvalavu irukku"* $\rightarrow$ `STOCK_QUERY`
  - *"vilai enna"* $\rightarrow$ `PRICE_QUERY`
  - *"inward podu"* $\rightarrow$ `CREATE_INWARD`
  - *"party balance"* $\rightarrow$ `CUSTOMER_CREDIT`
- **Phonetic Number & Currency Parser:**
  - *"oru aayiram packets"* $\rightarrow$ `1000 PKT`
  - *"aimbathu kilo"* $\rightarrow$ `50 KG`
  - *"rendu laksham"* $\rightarrow$ `₹2,00,000`

---

### 3.4 Provider-Independent AI Service Layer

#### A. Architecture Overview
The AI reasoning layer is decoupled from any single proprietary AI vendor. It exposes a unified internal interface:
`DragonAIService.query(user, message_history, context, stream_handler)`

```mermaid
classDiagram
    class DragonAIService {
        +process_message(user, query, history, session_id)
        +stream_tokens(generator)
    }

    class LLMProviderInterface {
        <<interface>>
        +generate_response(messages, tools)
        +stream_response(messages, tools)
    }

    class OllamaProvider {
        +model: "llama3-8b-instruct"
        +generate_response()
    }

    class GeminiProvider {
        +model: "gemini-1.5-pro"
        +generate_response()
    }

    class AnthropicProvider {
        +model: "claude-3-5-sonnet"
        +generate_response()
    }

    class OpenAIProvider {
        +model: "gpt-4o"
        +generate_response()
    }

    class ERPToolRegistry {
        +get_tools_for_user(user)
        +execute_tool(user, tool_name, arguments)
    }

    class ERPPermissionGuard {
        +verify_permission(user, tool_name)
        +validate_arguments(user, tool_name, arguments)
    }

    DragonAIService --> LLMProviderInterface
    LLMProviderInterface <|.. OllamaProvider
    LLMProviderInterface <|.. GeminiProvider
    LLMProviderInterface <|.. AnthropicProvider
    LLMProviderInterface <|.. OpenAIProvider
    DragonAIService --> ERPToolRegistry
    ERPToolRegistry --> ERPPermissionGuard
```

#### B. Tool / Function Calling with Django Domain Services
The LLM is **never given direct SQL access** or unrestricted ORM handles. Instead, it is provided with strict JSON schemas representing registered tools.

**Registered Tool Catalog:**
1. `get_stock_balance(product_code_or_name, warehouse_code=None)`:
   - Scoped to warehouse and product. Calls `StockBalance.objects.filter(...)`.
2. `get_batch_details(batch_number)`:
   - Returns batch manufacturing date, expiry date, status, quality clearance.
3. `get_customer_outstanding(customer_code_or_name)`:
   - Returns total outstanding balance and credit limit.
4. `get_daily_production_summary(date=None)`:
   - Returns output batches, packaging counts, and raw material variances.
5. `prepare_stock_movement_draft(movement_type, product_code, quantity, destination_warehouse)`:
   - Validates stock availability, generates a **staged draft token**, and returns an actionable review URL. Does **not** execute database writes.
6. `get_financial_valuation_report()`:
   - Enforces `user.groups.filter(name__in=['owner', 'accountant'])`. Rejects salesmen with an explicit permission exception.

#### C. Separation of Verified Data vs. Estimates
Every response generated by the AI Service must explicitly categorize data points:
- **Verified Data:** Live database query results (e.g., *"Butter Murukku current stock is 150 packets in WH-MAIN as of 10:45 AM"*).
- **Projections / Estimates:** Calculations based on trends (e.g., *"Based on the 7-day average dispatch of 35 packets/day, current stock will deplete in approximately 4.2 days"*). Marked with a visual badge and voice disclaimer: *"This is an estimated runout projection."*

---

### 3.5 Natural Voice Response (Streaming Neural TTS)

#### A. Technical Requirements
- **Time-to-First-Audio (TTFA):** $< 350\text{ ms}$ from the moment the first sentence is produced by the LLM.
- **Sentence-Boundary Streaming:** The LLM streams text tokens into a sentence tokenizer (`regex` / `blingfire` split on `.`, `?`, `!`, `\n`). The moment the first complete sentence is formed (typically 6–10 tokens), it is immediately dispatched to the TTS engine while subsequent sentences are being generated in parallel.
- **Barge-in (Immediate Interruption):** When user speech is detected by VAD or client clicks interrupt, the client halts the audio player, drops queued buffers, and sends an `ABORT_AUDIO` signal over WebSocket to terminate pending TTS synthesis immediately.
- **Speech Synthesis Options:**
  1. **Primary Streaming Voice Engine:** ElevenLabs Turbo v2.5 / Cartesia Sonic / Deepgram Aura (Multi-lingual Tamil + Indian English models, sub-250ms streaming latency).
  2. **Self-Hosted Fallback Engine:** Piper TTS (compact C++ neural TTS running on CPU/GPU, custom fine-tuned on bilingual Indian English/Tamil voice checkpoint).

---

## 4. SYSTEM ARCHITECTURE SUMMARY

| Architectural Pillar | Rectified Target Design | Primary Benefit |
| :--- | :--- | :--- |
| **Audio Processing** | AudioWorklet + RNNoise WASM / Native WASAPI & AAudio | Processed audio directly feeds ASR; factory machinery noise is removed before speech recognition. |
| **Wake-Word Detection** | openWakeWord ONNX running locally on device | Zero cloud streaming while idling; 100% private; instant response. |
| **Speech Recognition** | Faster-Whisper Streaming Worker + Tamil/Thanglish Lexicon | High-accuracy streaming transcription for mixed Tamil/English ERP terms. |
| **AI Reasoning** | Provider-Agnostic LLM Layer with Strict RBAC Tool Registry | General multi-turn assistance with zero direct database vulnerability. |
| **Voice Output** | Sentence-Chunked Streaming Neural TTS with Barge-In | Ultra-fast natural speech response with instant interruption handling. |

*Approved for Engineering Transition to Technology Comparison and Platform Matrix.*
