/**
 * Kaveri Foods ERP — "Hey Dragon" Voice Conversation Engine.
 * Features:
 * - "Hey Dragon" hands-free wake word spotter.
 * - Real-time streaming Speech-to-Text (English, Tamil, Thanglish).
 * - Instant Barge-in: immediately stops assistant speaking when user begins talking.
 * - Sentence-chunked streaming Text-to-Speech (low latency to first audio).
 * - ERP domain canonicalization via KaveriLexicon.
 * - Mandatory user confirmation gate for sensitive ERP operations.
 * - Graceful text chat fallback when mic is unavailable or blocked.
 */

(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define(['./audio_processor', './lexicon'], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory(require('./audio_processor'), require('./lexicon'));
  } else {
    root.DragonVoiceEngine = factory(root.DragonAudioProcessor, root.KaveriLexicon);
  }
})(typeof self !== 'undefined' ? self : this, function (AudioProcessor, Lexicon) {
  'use strict';

  const STATES = {
    IDLE: 'IDLE',
    LISTENING: 'LISTENING',
    PROCESSING: 'PROCESSING',
    SPEAKING: 'SPEAKING',
    INTERRUPTED: 'INTERRUPTED',
    CONFIRMATION_REQUIRED: 'CONFIRMATION_REQUIRED',
    PERMISSION_DENIED: 'PERMISSION_DENIED',
    NOT_SUPPORTED: 'NOT_SUPPORTED',
    ERROR: 'ERROR'
  };

  class DragonVoiceEngine {
    constructor(options = {}) {
      this.options = Object.assign(
        {
          language: 'en-IN', // 'en-IN' | 'ta-IN'
          wakeWordEnabled: true,
          noiseMode: 'factory', // 'standard' | 'factory'
          rate: 1.05, // TTS speech speed
          pitch: 1.0,
          onStateChange: null,
          onInterimTranscript: null,
          onFinalTranscript: null,
          onLevelChange: null,
          onAssistantReply: null,
          onSensitiveActionPrompt: null,
          onError: null
        },
        options
      );

      this.state = STATES.IDLE;
      this.audioProcessor = null;
      this.recognition = null;
      this.speechSynth = typeof window !== 'undefined' ? window.speechSynthesis : null;
      this.currentUtterance = null;
      this.utteranceQueue = [];
      this.isRecognitionActive = false;
      this.shouldRestartRecognition = false;
      this.interimText = '';
      this.finalText = '';
      this.selectedVoice = null;

      this._initVoices();
    }

    /**
     * Initializes synthesis voices and picks best matching Indian English or Tamil voice.
     */
    _initVoices() {
      if (!this.speechSynth) return;

      const updateVoices = () => {
        const voices = this.speechSynth.getVoices();
        if (!voices || voices.length === 0) return;

        const isTamil = this.options.language.startsWith('ta');
        if (isTamil) {
          // Look for Tamil voice (e.g. Valluvar, Pallavi, Google Tamil)
          this.selectedVoice =
            voices.find((v) => v.lang.includes('ta') || v.name.toLowerCase().includes('tamil')) ||
            voices.find((v) => v.lang.includes('en-IN')) ||
            voices[0];
        } else {
          // Look for Indian English voice (e.g. Ravi, Heera, Neerja, Google Indian English)
          this.selectedVoice =
            voices.find((v) => v.lang === 'en-IN' || v.name.toLowerCase().includes('india')) ||
            voices.find((v) => v.lang.startsWith('en')) ||
            voices[0];
        }
      };

      updateVoices();
      if (this.speechSynth.onvoiceschanged !== undefined) {
        this.speechSynth.onvoiceschanged = updateVoices;
      }
    }

    _setState(newState) {
      if (this.state === newState) return;
      this.state = newState;
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('dragon-voice-state-changed', { detail: { state: newState } }));
      }
      if (this.options.onStateChange) {
        this.options.onStateChange(newState);
      }
    }

    /**
     * Checks if speech recognition and microphone hardware APIs are supported in current browser.
     */
    static isVoiceSupported() {
      const hasMedia = typeof navigator !== 'undefined' && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
      const hasAudioContext = typeof window !== 'undefined' && !!(window.AudioContext || window.webkitAudioContext);
      const hasSpeech = typeof window !== 'undefined' && !!(window.SpeechRecognition || window.webkitSpeechRecognition);
      return hasMedia && hasAudioContext && hasSpeech;
    }

    /**
     * Starts voice processing, audio pipeline, and speech recognizer.
     */
    async start(deviceId = null) {
      if (!DragonVoiceEngine.isVoiceSupported()) {
        this._setState(STATES.NOT_SUPPORTED);
        return false;
      }

      // 1. Start Audio DSP Pipeline (Noise filter, VU meter, VAD)
      try {
        if (!this.audioProcessor) {
          this.audioProcessor = new AudioProcessor({
            mode: this.options.noiseMode,
            onLevelChange: (pct, db) => {
              if (this.options.onLevelChange) this.options.onLevelChange(pct, db);
            },
            onSpeechStart: () => {
              // BARGE-IN: If assistant is currently speaking and user starts talking, interrupt immediately!
              if (this.state === STATES.SPEAKING) {
                this.bargeIn();
              }
            },
            onSpeechEnd: () => {
              // End of user utterance detected by VAD
            },
            onError: (err) => {
              if (err && (err.name === 'NotSupportedError' || err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError')) {
                this._setState(STATES.NOT_SUPPORTED);
                return;
              }
              this._setState(STATES.ERROR);
              if (this.options.onError) this.options.onError(err);
            }
          });
        }
        await this.audioProcessor.start(deviceId);
      } catch (err) {
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
          this._setState(STATES.PERMISSION_DENIED);
        } else if (err.name === 'NotSupportedError' || err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
          this._setState(STATES.NOT_SUPPORTED);
          return false;
        } else {
          this._setState(STATES.ERROR);
        }
        throw err;
      }

      // 2. Start Speech Recognizer
      this._startSpeechRecognition();
      this._setState(STATES.LISTENING);
      return true;
    }

    /**
     * Initializes and launches streaming browser speech recognition.
     */
    _startSpeechRecognition() {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        console.warn('SpeechRecognition API not available in this browser. Text interaction remains active.');
        return;
      }

      if (this.recognition) {
        try {
          this.recognition.abort();
        } catch (_) {}
      }

      this.recognition = new SpeechRecognition();
      this.recognition.continuous = true;
      this.recognition.interimResults = true;
      this.recognition.maxAlternatives = 1;
      this.recognition.lang = this.options.language;

      this.recognition.onstart = () => {
        this.isRecognitionActive = true;
      };

      this.recognition.onresult = (event) => {
        let interim = '';
        let final = '';

        for (let i = event.resultIndex; i < event.results.length; ++i) {
          const trans = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            final += trans;
          } else {
            interim += trans;
          }
        }

        if (interim) {
          this.interimText = interim;
          if (this.options.onInterimTranscript) {
            this.options.onInterimTranscript(interim);
          }
        }

        if (final) {
          this._handleFinalTranscript(final);
        }
      };

      this.recognition.onerror = (event) => {
        if (event.error === 'not-allowed') {
          this._setState(STATES.PERMISSION_DENIED);
        } else if (event.error !== 'no-speech' && event.error !== 'aborted') {
          console.warn('SpeechRecognition event error:', event.error);
        }
      };

      this.recognition.onend = () => {
        this.isRecognitionActive = false;
        // Keep listening in continuous assistant mode if not intentionally stopped
        if (this.shouldRestartRecognition && this.state !== STATES.IDLE) {
          try {
            this.recognition.start();
          } catch (_) {}
        }
      };

      this.shouldRestartRecognition = true;
      try {
        this.recognition.start();
      } catch (err) {
        console.warn('Failed to start speech recognition instance:', err);
      }
    }

    /**
     * Processes finalized spoken utterance with wake-word and ERP lexicon checks.
     */
    async _handleFinalTranscript(rawTranscript) {
      if (!rawTranscript || !rawTranscript.trim()) return;

      let textToProcess = rawTranscript.trim();

      // Check Wake Word ("Hey Dragon")
      if (this.options.wakeWordEnabled) {
        const wakeCheck = Lexicon.detectWakeWord(textToProcess);
        if (wakeCheck.detected) {
          this._playChime();
          textToProcess = wakeCheck.cleanedTranscript;
          if (!textToProcess) {
            // Wake word alone spoken - acknowledge readiness
            this.speak("Yes, I'm listening. Ask me about stock, batches, or balances.");
            return;
          }
        } else {
          // If wake word is required and not detected in speech, ignore background chatter
          return;
        }
      }

      // Canonicalize ERP terminology (Murukku, units, Tamil/Thanglish queries)
      const canonical = Lexicon.canonicalizeTranscript(textToProcess);
      this.finalText = canonical;

      if (this.options.onFinalTranscript) {
        this.options.onFinalTranscript(canonical, rawTranscript);
      }

      // Check for sensitive intents (e.g. stock adjustment, inward voucher, issuing)
      const classification = Lexicon.classifyIntent(canonical);
      if (classification.requiresConfirmation) {
        this._setState(STATES.CONFIRMATION_REQUIRED);
        if (this.options.onSensitiveActionPrompt) {
          this.options.onSensitiveActionPrompt({
            raw: rawTranscript,
            canonical: canonical,
            intent: classification.intent,
            description: classification.description
          });
        }
        return;
      }

      // Process query through assistant backend
      await this.executeUserQuery(canonical);
    }

    /**
     * Sends query to ERP assistant backend API and streams audio response.
     */
    async executeUserQuery(query) {
      if (!query || !query.trim()) return;

      this._setState(STATES.PROCESSING);

      try {
        const response = await fetch('/api/v1/assistant/chat/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': this._getCsrfToken()
          },
          body: JSON.stringify({
            message: query,
            language: this.options.language
          })
        });

        if (!response.ok) {
          throw new Error(`Assistant API returned status ${response.status}`);
        }

        const data = await response.json();
        const replyText = data.reply || data.text || 'Understood.';

        if (this.options.onAssistantReply) {
          this.options.onAssistantReply(data);
        }

        // Stream spoken voice response
        await this.speak(replyText);
      } catch (err) {
        console.error('Failed to communicate with Assistant API:', err);
        const fallbackMsg = "I couldn't reach the ERP server. You can also view this on the Inventory dashboard.";
        if (this.options.onAssistantReply) {
          this.options.onAssistantReply({ reply: fallbackMsg });
        }
        await this.speak(fallbackMsg);
      }
    }

    /**
     * Synthesizes speech using sentence-level chunking for near-instant time-to-first-word.
     */
    speak(text) {
      return new Promise((resolve) => {
        if (!this.speechSynth || !text) {
          this._setState(STATES.LISTENING);
          resolve();
          return;
        }

        // Interrupt any ongoing speech first
        this.speechSynth.cancel();
        this._setState(STATES.SPEAKING);

        // Split by sentences for low-latency streaming audio
        const sentences = text.match(/[^.!?\n]+[.!?\n]+/g) || [text];
        let index = 0;

        const speakNext = () => {
          if (this.state === STATES.INTERRUPTED || index >= sentences.length) {
            if (this.state !== STATES.INTERRUPTED) {
              this._setState(STATES.LISTENING);
            }
            resolve();
            return;
          }

          const sentence = sentences[index++].trim();
          if (!sentence) {
            speakNext();
            return;
          }

          const utterance = new SpeechSynthesisUtterance(sentence);
          utterance.voice = this.selectedVoice;
          utterance.rate = this.options.rate;
          utterance.pitch = this.options.pitch;
          utterance.lang = this.options.language;

          utterance.onend = () => speakNext();
          utterance.onerror = (e) => {
            if (e.error !== 'interrupted' && e.error !== 'canceled') {
              console.warn('TTS utterance error:', e);
            }
            speakNext();
          };

          this.currentUtterance = utterance;
          this.speechSynth.speak(utterance);
        };

        speakNext();
      });
    }

    /**
     * Barge-in: immediately stops assistant speech output when user begins talking.
     */
    bargeIn() {
      if (this.speechSynth) {
        this.speechSynth.cancel();
      }
      this.currentUtterance = null;
      this._setState(STATES.INTERRUPTED);

      // Return to listening state after instantaneous pause
      setTimeout(() => {
        if (this.state === STATES.INTERRUPTED) {
          this._setState(STATES.LISTENING);
        }
      }, 150);
    }

    /**
     * Plays a brief Web Audio sine chime when wake word is detected.
     */
    _playChime() {
      try {
        const ctx = this.audioProcessor ? this.audioProcessor.audioContext : null;
        if (!ctx || ctx.state === 'closed') return;

        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(587.33, ctx.currentTime); // D5
        osc.frequency.exponentialRampToValueAtTime(880.0, ctx.currentTime + 0.12); // A5

        gain.gain.setValueAtTime(0.12, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.25);

        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.26);
      } catch (_) {}
    }

    /**
     * Updates language and re-evaluates voice selection.
     */
    setLanguage(lang) {
      this.options.language = lang;
      this._initVoices();
      if (this.recognition) {
        this.recognition.lang = lang;
      }
    }

    /**
     * Toggles between standard and factory plant noise filter settings.
     */
    setNoiseMode(mode) {
      this.options.noiseMode = mode;
      if (this.audioProcessor) {
        this.audioProcessor.setMode(mode);
      }
    }

    /**
     * Sets wake word enabled/disabled.
     */
    setWakeWordEnabled(enabled) {
      this.options.wakeWordEnabled = !!enabled;
    }

    /**
     * Gracefully stops microphone and speech recognition.
     */
    stop() {
      this.shouldRestartRecognition = false;

      if (this.recognition) {
        try {
          this.recognition.stop();
        } catch (_) {}
        this.recognition = null;
      }

      if (this.speechSynth) {
        this.speechSynth.cancel();
      }

      if (this.audioProcessor) {
        this.audioProcessor.stop();
        this.audioProcessor = null;
      }

      this._setState(STATES.IDLE);
    }

    _getCsrfToken() {
      const el = document.querySelector('[name=csrfmiddlewaretoken]');
      if (el && el.value) return el.value;
      const match = document.cookie.match(/csrftoken=([^;]+)/);
      return match ? match[1] : '';
    }
  }

  return DragonVoiceEngine;
});
