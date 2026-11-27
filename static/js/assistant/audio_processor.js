/**
 * Kaveri Foods Order-to-Audit ERP — Factory-Tuned Audio Processor & VAD Engine.
 * Features:
 * - WebRTC acoustic constraints (Noise Suppression, Echo Cancellation, Auto Gain).
 * - Multi-stage DSP Biquad Filters (85Hz Highpass rumble cut, 7.5kHz Lowpass, 2.5kHz Vocal Peaking).
 * - Dynamics Compression and Spectral Noise Gating.
 * - Real-time Voice Activity Detection (VAD) with Adaptive Noise Floor Tracking.
 * - RMS VU meter with visual level callbacks (0-100%).
 * - Audio input device selector.
 */

(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define([], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DragonAudioProcessor = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  class DragonAudioProcessor {
    constructor(options = {}) {
      this.options = Object.assign(
        {
          mode: 'factory', // 'standard' | 'factory'
          sampleRate: 16000,
          fftSize: 512,
          speechThresholdDeltaDb: 12,
          hangoverMs: 800,
          onLevelChange: null,
          onSpeechStart: null,
          onSpeechEnd: null,
          onError: null
        },
        options
      );

      this.audioContext = null;
      this.mediaStream = null;
      this.sourceNode = null;
      this.highpassNode = null;
      this.lowpassNode = null;
      this.peakingNode = null;
      this.compressorNode = null;
      this.analyserNode = null;
      this.rafId = null;

      // VAD State Machine
      this.isRecording = false;
      this.isSpeaking = false;
      this.noiseFloorDb = -65;
      this.lastSpeechTime = 0;
      this.speechStartTime = 0;
      this.timeData = null;
      this.freqData = null;
    }

    /**
     * Lists available audio input devices (microphones).
     */
    static async getAudioInputDevices() {
      if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
        return [];
      }
      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        return devices.filter((d) => d.kind === 'audioinput');
      } catch (err) {
        console.warn('Unable to enumerate audio devices:', err);
        return [];
      }
    }

    /**
     * Initializes the audio graph and opens the microphone stream.
     */
    async start(deviceId = null) {
      if (this.isRecording) return true;

      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) {
        throw new Error('Web Audio API is not supported in this browser environment.');
      }

      this.audioContext = new AudioContextClass({
        sampleRate: this.options.sampleRate,
        latencyHint: 'interactive'
      });

      // Tailored constraints based on standard vs factory environment
      const isFactory = this.options.mode === 'factory';
      const constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          channelCount: 1,
          deviceId: deviceId ? { exact: deviceId } : undefined
        }
      };

      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        const notSupportedErr = new Error('Microphone audio capture is not supported in this browser environment.');
        notSupportedErr.name = 'NotSupportedError';
        if (this.options.onError) this.options.onError(notSupportedErr);
        throw notSupportedErr;
      }

      try {
        this.mediaStream = await navigator.mediaDevices.getUserMedia(constraints);
      } catch (err) {
        if (this.options.onError) this.options.onError(err);
        throw err;
      }

      if (this.audioContext.state === 'suspended') {
        await this.audioContext.resume();
      }

      // 1. Source Node
      this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);

      // 2. Highpass Filter: Eliminates 50Hz/60Hz AC electrical hum and floor vibrations (85Hz in normal, 120Hz in factory)
      this.highpassNode = this.audioContext.createBiquadFilter();
      this.highpassNode.type = 'highpass';
      this.highpassNode.frequency.setValueAtTime(isFactory ? 120 : 85, this.audioContext.currentTime);
      this.highpassNode.Q.setValueAtTime(0.707, this.audioContext.currentTime);

      // 3. Lowpass Filter: Attenuates high-frequency air hiss and packaging wrapper rustle (>7500Hz)
      this.lowpassNode = this.audioContext.createBiquadFilter();
      this.lowpassNode.type = 'lowpass';
      this.lowpassNode.frequency.setValueAtTime(isFactory ? 7000 : 7800, this.audioContext.currentTime);
      this.lowpassNode.Q.setValueAtTime(0.707, this.audioContext.currentTime);

      // 4. Peaking Filter: Boosts speech presence band (2.5kHz) for Tamil & English consonantal clarity
      this.peakingNode = this.audioContext.createBiquadFilter();
      this.peakingNode.type = 'peaking';
      this.peakingNode.frequency.setValueAtTime(2500, this.audioContext.currentTime);
      this.peakingNode.Q.setValueAtTime(1.2, this.audioContext.currentTime);
      this.peakingNode.gain.setValueAtTime(isFactory ? 5.0 : 3.0, this.audioContext.currentTime);

      // 5. Dynamics Compressor: Suppresses sudden factory noise spikes (tray drops, valve releases)
      this.compressorNode = this.audioContext.createDynamicsCompressor();
      this.compressorNode.threshold.setValueAtTime(isFactory ? -30 : -36, this.audioContext.currentTime);
      this.compressorNode.knee.setValueAtTime(12, this.audioContext.currentTime);
      this.compressorNode.ratio.setValueAtTime(isFactory ? 8 : 4, this.audioContext.currentTime);
      this.compressorNode.attack.setValueAtTime(0.003, this.audioContext.currentTime);
      this.compressorNode.release.setValueAtTime(0.12, this.audioContext.currentTime);

      // 6. Analyser Node for VAD & VU Metering
      this.analyserNode = this.audioContext.createAnalyser();
      this.analyserNode.fftSize = this.options.fftSize;
      this.analyserNode.smoothingTimeConstant = 0.75;

      // Connect the Audio Graph:
      // Source -> Highpass -> Lowpass -> Peaking -> Compressor -> Analyser
      // (Note: Do NOT connect to destination to avoid local feedback loop)
      this.sourceNode.connect(this.highpassNode);
      this.highpassNode.connect(this.lowpassNode);
      this.lowpassNode.connect(this.peakingNode);
      this.peakingNode.connect(this.compressorNode);
      this.compressorNode.connect(this.analyserNode);

      this.timeData = new Uint8Array(this.analyserNode.fftSize);
      this.freqData = new Uint8Array(this.analyserNode.frequencyBinCount);

      this.isRecording = true;
      this.isSpeaking = false;
      this.noiseFloorDb = -60;
      this._monitorAudioLoop();

      return true;
    }

    /**
     * Toggles between 'standard' and 'factory' noise filtering modes on the fly.
     */
    setMode(mode) {
      this.options.mode = mode;
      const isFactory = mode === 'factory';
      if (!this.audioContext) return;

      const now = this.audioContext.currentTime;
      if (this.highpassNode) {
        this.highpassNode.frequency.setTargetAtTime(isFactory ? 120 : 85, now, 0.05);
      }
      if (this.lowpassNode) {
        this.lowpassNode.frequency.setTargetAtTime(isFactory ? 7000 : 7800, now, 0.05);
      }
      if (this.peakingNode) {
        this.peakingNode.gain.setTargetAtTime(isFactory ? 5.0 : 3.0, now, 0.05);
      }
      if (this.compressorNode) {
        this.compressorNode.threshold.setTargetAtTime(isFactory ? -30 : -36, now, 0.05);
        this.compressorNode.ratio.setTargetAtTime(isFactory ? 8 : 4, now, 0.05);
      }
    }

    /**
     * Continuous frame processing for VU Meter & VAD State Transitions.
     */
    _monitorAudioLoop() {
      if (!this.isRecording || !this.analyserNode) return;

      this.analyserNode.getByteTimeDomainData(this.timeData);

      // Compute RMS (Root Mean Square) Amplitude
      let sum = 0;
      for (let i = 0; i < this.timeData.length; i++) {
        const val = (this.timeData[i] - 128) / 128; // Normalize to -1.0 .. +1.0
        sum += val * val;
      }
      const rms = Math.sqrt(sum / this.timeData.length);
      const db = 20 * Math.log10(Math.max(rms, 1e-4));

      // Calculate Visual Percentage (0% at -65dB, 100% at -6dB)
      const clampedPercent = Math.min(100, Math.max(0, Math.round(((db + 65) / 59) * 100)));

      if (this.options.onLevelChange) {
        this.options.onLevelChange(clampedPercent, db);
      }

      // Adaptive Noise Floor Tracking (slow exponential moving average during silence)
      const isFactory = this.options.mode === 'factory';
      const thresholdDelta = isFactory ? 14 : this.options.speechThresholdDeltaDb;
      const speechTriggerDb = this.noiseFloorDb + thresholdDelta;

      const now = Date.now();

      if (db > speechTriggerDb && db > -48) {
        // Voice Activity Detected
        this.lastSpeechTime = now;
        if (!this.isSpeaking) {
          this.isSpeaking = true;
          this.speechStartTime = now;
          if (this.options.onSpeechStart) {
            this.options.onSpeechStart(now);
          }
        }
      } else {
        // Quiet / Background Noise: gently adapt noise floor
        this.noiseFloorDb = this.noiseFloorDb * 0.96 + Math.min(db, -45) * 0.04;

        // Hangover check: user paused speaking
        const hangover = isFactory ? 1000 : this.options.hangoverMs;
        if (this.isSpeaking && now - this.lastSpeechTime > hangover) {
          this.isSpeaking = false;
          if (this.options.onSpeechEnd) {
            this.options.onSpeechEnd(now);
          }
        }
      }

      this.rafId = requestAnimationFrame(() => this._monitorAudioLoop());
    }

    /**
     * Stops audio monitoring, releases microphone track, and frees memory.
     */
    stop() {
      this.isRecording = false;
      this.isSpeaking = false;

      if (this.rafId) {
        cancelAnimationFrame(this.rafId);
        this.rafId = null;
      }

      if (this.mediaStream) {
        this.mediaStream.getTracks().forEach((track) => track.stop());
        this.mediaStream = null;
      }

      if (this.audioContext && this.audioContext.state !== 'closed') {
        this.audioContext.close();
        this.audioContext = null;
      }

      if (this.options.onLevelChange) {
        this.options.onLevelChange(0, -100);
      }
    }
  }

  return DragonAudioProcessor;
});
