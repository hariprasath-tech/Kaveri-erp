# KAVERI FOODS ERP — HEY DRAGON TECHNOLOGY COMPARISON & TRADE-OFF ANALYSIS

**Document Version:** 2.0.0 (Technical Evaluation & Feasibility Assessment)  
**Status:** Evaluation Benchmark — Submitted for Review  
**Date:** November 22, 2026  
**Audience:** Kaveri Foods Technical Leadership, Systems Architects, and Engineering Team

---

## 1. EVALUATION METHODOLOGY & CRITERIA

Each candidate technology is evaluated against six operational dimensions essential for factory ERP environments:
1. **Linguistic Suitability:** Real-world performance on Indian English, native Tamil (`ta-IN`), and code-mixed Thanglish vocabulary.
2. **Resource Footprint:** CPU, RAM, and GPU requirements across client devices and backend servers.
3. **Latency Profile:** Time-to-First-Audio (TTFA) and streaming throughput.
4. **Offline Capability:** Ability to function without active internet connectivity on the factory intranet.
5. **Licensing & Commercial Model:** Open-source permissive vs. commercial cloud pricing per unit of work.
6. **Maintenance & Operational Overhead:** Engineering effort required to maintain, update, and monitor the solution.

---

## 2. AUDIO PROCESSING & NOISE SUPPRESSION

| Technology / Library | Architecture & Execution | Processing Latency | Factory Noise Attenuation | Speech Recognition Integration | Licensing | Verdict & Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WebRTC AudioProcessing (Browser Native)** | Runs inside browser audio graph via `getUserMedia({ noiseSuppression: true })` | 10–20 ms | Moderate (5–12 dB, primarily stationary fan/AC hum) | **Direct in WebRTC; Bypassed in Web Speech API** | Free (W3C Standard) | **Candidate:** Baseline client audio capture settings. |
| **RNNoise (WebAssembly / C++)** | Recurrent Neural Network (GRU) trained on noise; compiled to WASM in `AudioWorklet` | 10–15 ms (20ms frame chunks) | High (18–25 dB; excels at machinery hum, conveyor rattle) | **Direct:** Filtered PCM output feeds ASR WebSocket & KWS directly | BSD 3-Clause (Permissive) | **RECOMMENDED PRIMARY:** Extremely low CPU (~2% core), zero cloud cost, works offline in Web, Windows, and Android. |
| **DTLN (Dual-Signal Transformation LSTM)** | Deep neural network running via ONNX Runtime Web/C++ | 25–40 ms | Very High (22–30 dB; handles non-stationary noise) | **Direct:** Filtered PCM feeds ASR | Apache 2.0 | **Alternative:** Higher accuracy than RNNoise, but requires 3x higher CPU. Suitable for Windows desktop companion. |
| **Server-Side Noise Suppression** | Client streams raw audio to server; server runs DeepFilterNet / RNNoise before ASR | 80–140 ms network round-trip overhead | Very High | **Direct:** Server cleans audio before feeding ASR engine | Open Source / Proprietary | **NOT RECOMMENDED:** Doubles network bandwidth, wastes server CPU, adds unacceptable latency before ASR starts. |
| **Windows Native WASAPI + C++ DSP** | Native Windows Audio Session API capturing 16kHz PCM with C++ RNNoise filter | < 5 ms | High (18–25 dB) | **Direct:** Feeds local KWS and outbound ASR stream | BSD 3-Clause | **RECOMMENDED FOR WINDOWS:** Direct hardware mic access with minimum buffer latency. |
| **Android AAudio / Oboe + JNI DSP** | Native Android audio framework with JNI-wrapped RNNoise | < 10 ms | High (18–25 dB) | **Direct:** Feeds Android local KWS and outbound ASR stream | Apache 2.0 / BSD | **RECOMMENDED FOR ANDROID:** Direct low-latency hardware stream bypassing Java GC pauses. |

---

## 3. SPEECH RECOGNITION (STREAMING ASR)

| Engine / Service | Architecture | Language & Tamil/Thanglish Quality | Latency (TTFT) | Hardware / Hosting Profile | Cost Structure | Operational Trade-Off |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Browser Web Speech API (`webkitSpeechRecognition`)** | In-browser cloud service (Google Cloud / MS Azure) | Good English; Fair Tamil; Poor Thanglish (drops food entity codes) | 300–600 ms | 0 server resources (runs in browser) | Free (bundled with Chrome/Edge) | **REJECTED AS PRIMARY:** Cannot take processed audio stream; requires online connection; completely absent in Firefox; unpredictable cloud latency. |
| **Faster-Whisper (Self-Hosted on Factory Server)** | CTranslate2-optimized Whisper (Medium or Large-v3-Turbo) | Excellent English; Very Good Tamil; Good Thanglish (enhanced with domain prompt) | 180–320 ms (streaming chunks) | 1x NVIDIA T4 / L4 GPU (4–6 GB VRAM) or 8-core modern CPU (INT8 quantized) | Free Software (MIT); Infrastructure: ~$70–$140/mo or on-prem server ($0 recurring) | **RECOMMENDED PRIMARY (EDGE/ON-PREM):** Complete privacy, processed audio input, zero cloud per-minute costs, works on factory intranet. |
| **Deepgram Nova-2 (Cloud Streaming API)** | Managed cloud streaming WebSocket ASR | Outstanding English & Tamil; Very Good Thanglish with custom vocabulary list | 150–250 ms | Zero server hosting | $0.0043 to $0.0059 per audio minute (~$0.26 to $0.35 per hour) | **RECOMMENDED SECONDARY / CLOUD FALLBACK:** Ultra-fast streaming TTFT, reliable fallback when on-prem edge GPU is under heavy load. |
| **Sherpa-ONNX / Vosk (Local In-Browser WASM)** | Lightweight Kaldi/Zipformer acoustic models in WebAssembly | Fair English; Poor Tamil; Unusable Thanglish without massive training | 200–400 ms | 150–300 MB client RAM download | Free (Apache 2.0) | **REJECTED FOR WEB:** Huge initial bundle download (>150MB), poor Tamil accuracy without extensive acoustic model training. |

---

## 4. REAL LOCAL WAKE-WORD DETECTION ("HEY DRAGON")

| Engine | Detection Mechanism | Model Customization for "Hey Dragon" | Client Resource Usage | Offline Capability | Licensing & Pricing | Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **openWakeWord** | Deep audio embedding model (PyTorch $\rightarrow$ ONNX) trained on synthetic speech | High (Trained using automated synthetic audio generator with 10k samples) | ~25 MB RAM, 3–5% CPU core on WASM / Desktop | **100% Offline** | Apache 2.0 (Completely Free & Open Source) | **RECOMMENDED PRIMARY:** Fully open source, zero license fees, runs on Web (ONNX Web), Windows (ONNX C++), and Android (ONNX Mobile). |
| **Picovoice Porcupine** | Proprietary tiny acoustic keyword model | High (Generated via web console) | < 5 MB RAM, < 1% CPU | **100% Offline** | Commercial: Free tier limited to 3 users; Enterprise: $5,000+/yr | **REJECTED:** Costly commercial licensing violates self-hosted, independent ERP cost requirements. |
| **Snowboy / PocketSphinx** | Legacy GMM-HMM / MFCC keyword spotters | Medium (Manual acoustic tuning) | < 10 MB RAM, low CPU | **100% Offline** | Abandoned / Outdated (High false rejection in ambient noise) | **REJECTED:** Deprecated libraries with high false activation rates in noisy environments. |
| **Post-STT RegEx (Current Implementation)** | Text regex matching after full STT | Trivial regex string search | 0 CPU (Relies on continuous STT) | Requires 100% cloud connection | Free, but high STT streaming cost | **REJECTED:** Unacceptable privacy leak, drains mobile battery, causes false triggers from casual speech. |

---

## 5. GENERAL-PURPOSE AI REASONING & ORCHESTRATION

| Framework / Pattern | Role & Mechanism | Vendor Independence | Multi-Turn & Memory | Permission & RBAC Tool Enforcement | Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Custom Lightweight Django Gateway** | Python service (`DragonAIService`) wrapping LLM API calls with native Django ORM tools | **100% Independent:** Pluggable adapter for Ollama, Gemini, Claude, or OpenAI | Managed via Redis session store with sliding context window | **Highest:** Directly calls existing Django domain services with active `request.user` permissions | **RECOMMENDED PRIMARY:** Zero external dependency bloat, ultra-low latency, complete control over prompt injection defenses and RBAC checks. |
| **LangChain Core** | Heavy abstraction layer with chains and agent executors | Multi-provider support | Standard memory buffers | Indirect (Wrapped in LangChain Tools) | **REJECTED:** Heavy dependency tree, rapid breaking API churn, excessive abstractions for focused ERP workflows. |
| **LlamaIndex** | Document and knowledge graph retrieval engine | Multi-provider support | Vector store retrieval | Geared toward unstructured documents rather than relational ERP | **REJECTED:** Kaveri Foods ERP data resides in PostgreSQL relational tables, not unstructured vector embeddings. |

### LLM Model Comparison for ERP Domain Reasoning

| Model & Provider | Deployment Model | ERP Analytical Reasoning | Context Window | Inference Cost | Latency (TTFT) | Role in Architecture |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Llama 3.1 8B Instruct (via Ollama / vLLM)** | On-Premises GPU Server (1x RTX 4090 or L4, 16GB VRAM) | Very Good on structured tool-calling & tabular ERP summaries | 8k–16k tokens | **$0 recurring** (Hardware electricity only) | 180–300 ms | **RECOMMENDED FOR ON-PREM INTRANET:** 100% data sovereignty; zero customer or financial data leaves factory premises. |
| **Google Gemini 1.5 Flash** | Cloud API | Outstanding speed and multilingual Tamil/English synthesis | 1,000k tokens | $0.075 / 1M input tokens<br>$0.30 / 1M output tokens | 120–220 ms | **RECOMMENDED FOR CLOUD / HYBRID:** Exceptional price-to-performance ratio; native multi-lingual reasoning; ultra-low token cost. |
| **Claude 3.5 Sonnet (Anthropic)** | Cloud API | State-of-the-art coding and complex financial audit reasoning | 200k tokens | $3.00 / 1M input tokens<br>$15.00 / 1M output tokens | 350–550 ms | **ESCALATION TIER:** Used for deep monthly auditor reconciliations and executive analysis on Owner request. |

---

## 6. STREAMING TEXT-TO-SPEECH (TTS)

| Engine / Service | Naturalness & Expressiveness | Tamil & Indian English Accent Quality | Time-to-First-Audio (TTFA) | Cost Profile | Offline Capability | Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Cartesia Sonic** | Outstanding (Human conversational pacing) | Excellent Indian English; Good Tamil | **120–180 ms** | $0.075 per 1,000 characters | Cloud Only | **RECOMMENDED PRIMARY (CLOUD):** Fastest streaming neural TTS in industry; perfect for conversational flow. |
| **ElevenLabs Turbo v2.5** | Exceptional (Industry standard for emotion & realism) | High quality Indian English & Tamil | 200–300 ms | $0.15 to $0.20 per 1,000 characters | Cloud Only | **ALTERNATIVE CLOUD:** High naturalness; slightly higher cost and latency than Cartesia. |
| **Piper TTS (Neural)** | Very Good (Clean, clear robotic-free neural voice) | Good English; Fair Tamil (Requires checkpoint training) | **30–60 ms** (Runs on local CPU) | **Free & Open Source** (MIT) | **100% Offline** (Runs on edge server / Android device) | **RECOMMENDED PRIMARY (OFFLINE/ON-PREM):** Fast, zero cost, completely private; operates during factory internet outages. |
| **Web Speech API (`SpeechSynthesis`)** | Robotic / Mechanical | Inconsistent across devices (Varies widely between Chrome, Android, Windows) | 50–150 ms | Free (Browser native) | Offline supported on some platforms | **FALLBACK ONLY:** Used only when all edge and cloud TTS services are unreachable. |

---

## 7. TOTAL COST OF OWNERSHIP (TCO) PROJECTION

### Scenario: 50 Daily Active Users (Supervisors, Salesmen, Admin Desk, Owner)
*Estimated volume:* 1,500 voice interactions/day $\approx$ 45,000 queries/month.  
*Average query:* 5 seconds of audio in, 250 input tokens, 100 output tokens, 15 seconds of audio out (180 characters).

| Component | Architecture Option A: 100% On-Premises Edge | Architecture Option B: Hybrid Cloud (Recommended) | Architecture Option C: Pure Commercial Cloud |
| :--- | :--- | :--- | :--- |
| **Audio DSP** | RNNoise ($0) | RNNoise ($0) | RNNoise ($0) |
| **Wake-Word** | openWakeWord ($0) | openWakeWord ($0) | Porcupine ($5,000/yr $\approx$ $416/mo) |
| **Speech-to-Text** | Faster-Whisper on Edge Server ($0) | Faster-Whisper on Edge ($0) + Deepgram backup ($12/mo) | Deepgram Nova-2 ($78/mo) |
| **AI Reasoning** | Llama 3.1 8B on Edge GPU ($0) | Gemini 1.5 Flash ($4.20/mo) | GPT-4o ($85/mo) |
| **Text-to-Speech** | Piper Neural TTS on Edge ($0) | Cartesia Sonic Streaming ($60.75/mo) | ElevenLabs ($162/mo) |
| **Server Hardware** | On-prem workstation amortized: ~$60/mo | Existing Daphne server + Cloud API: ~$77/mo | Cloud VMs + APIs: ~$741/mo |
| **Estimated Monthly Total** | **~$60.00 / month** | **~$77.00 / month** | **~$741.00 / month** |

### Summary Recommendation:
**Option B (Hybrid Architecture)** provides the optimal balance of enterprise quality, sub-second latency, natural conversational speech, and low operating cost (~$77/month total for the entire plant). In the event of an external network loss, it gracefully drops down to **Option A (On-Premises Edge)** to maintain factory floor continuity.
