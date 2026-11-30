export type DoneResult = { text: string; confidence: number | null };

function downsampleTo16k(chunks: Float32Array[], inputRate: number): Float32Array {
  let totalLen = 0;
  for (const c of chunks) totalLen += c.length;
  const merged = new Float32Array(totalLen);
  let off = 0;
  for (const c of chunks) {
    merged.set(c, off);
    off += c.length;
  }
  if (inputRate <= 16000) return merged;
  const ratio = inputRate / 16000;
  const outLen = Math.floor(totalLen / ratio);
  const out = new Float32Array(outLen);
  for (let i = 0; i < outLen; i++) {
    out[i] = merged[Math.floor(i * ratio)];
  }
  return out;
}

function encodeWav16k(chunks: Float32Array[], inputRate: number): Blob {
  const samples = downsampleTo16k(chunks, inputRate);
  const targetRate = inputRate <= 16000 ? inputRate : 16000;
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);

  const writeStr = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, targetRate, true);
  view.setUint32(28, targetRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    offset += 2;
  }
  return new Blob([buffer], { type: "audio/wav" });
}

export function createRecorder(o: {
  lang: string;
  onAudioStart(): void;
  onVolume?(level: number): void;
  onInterim(t: string): void;
  onDone(r: DoneResult): void;
  onError(code: string): void;
}) {
  const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  const isMobile = /Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent || "");

  let rec: any = null;
  let listening = false;
  let finishing = false;
  let usingWavFallback = !SR;
  let committedParts: string[] = [];
  let sessionFinals = new Map<number, string>();
  let currentInterim = "";
  let finalConf = 0.92;
  let hardTimer = 0;
  let silenceTimer = 0;
  let rafId = 0;
  let stream: MediaStream | null = null;
  let audioCtx: AudioContext | null = null;
  let processor: ScriptProcessorNode | null = null;
  let pcmChunks: Float32Array[] = [];
  let sampleRate = 16000;
  let heardSpeechAudio = false;
  let lastSpeechAt = 0;
  let startedAt = 0;
  let restarts = 0;

  const shortLang = (o.lang || "en-IN").split("-")[0] || "en";

  const fullTranscript = () => {
    const segs = [...sessionFinals.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([, v]) => v.trim())
      .filter(Boolean);
    return [...committedParts, ...segs, currentInterim.trim()].filter(Boolean).join(" ").trim();
  };

  const cleanupAudio = () => {
    clearTimeout(silenceTimer);
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    if (processor) {
      try {
        processor.disconnect();
      } catch {}
      processor = null;
    }
    if (stream) {
      stream.getTracks().forEach((t) => {
        try {
          t.stop();
        } catch {}
      });
      stream = null;
    }
    if (audioCtx) {
      audioCtx.close().catch(() => {});
      audioCtx = null;
    }
    o.onVolume?.(0);
  };

  const transcribeViaServer = async (chunks: Float32Array[], srRate: number): Promise<DoneResult | null> => {
    if (!chunks.length) return null;
    try {
      const wav = encodeWav16k(chunks, srRate);
      const res = await fetch(`/api/stt?lang=${encodeURIComponent(shortLang)}`, {
        method: "POST",
        headers: { "Content-Type": "audio/wav" },
        body: wav,
      });
      if (!res.ok) return null;
      const data = await res.json();
      const txt = (data?.transcript || "").trim();
      return txt ? { text: txt, confidence: data?.confidence ?? 0.85 } : null;
    } catch {
      return null;
    }
  };

  const deliver = async () => {
    if (!finishing) return;
    finishing = false;
    listening = false;
    clearTimeout(hardTimer);
    clearTimeout(silenceTimer);
    const text = fullTranscript();
    const chunksCopy = pcmChunks;
    const rateCopy = sampleRate;
    pcmChunks = [];
    cleanupAudio();

    if (text) {
      o.onDone({ text, confidence: finalConf });
      return;
    }

    if (usingWavFallback && chunksCopy.length > 2) {
      o.onInterim("Transcribing voice...");
      const sttRes = await transcribeViaServer(chunksCopy, rateCopy);
      if (sttRes?.text) {
        o.onDone(sttRes);
        return;
      }
    }

    o.onError("no-speech");
  };

  const finish = () => {
    if (finishing || !listening) return;
    finishing = true;
    listening = false;
    clearTimeout(hardTimer);
    clearTimeout(silenceTimer);
    try {
      rec?.stop();
    } catch {}
    if (usingWavFallback || !rec) {
      void deliver();
    } else {
      window.setTimeout(() => {
        if (finishing) void deliver();
      }, 300);
    }
  };

  const cancel = () => {
    finishing = false;
    listening = false;
    clearTimeout(hardTimer);
    clearTimeout(silenceTimer);
    pcmChunks = [];
    cleanupAudio();
    try {
      rec?.abort();
    } catch {}
  };

  const startWavFallback = async () => {
    if (usingWavFallback && stream) return;
    usingWavFallback = true;
    try {
      rec?.abort();
    } catch {}
    rec = null;

    if (!navigator.mediaDevices?.getUserMedia) {
      cancel();
      o.onError("not-supported");
      return;
    }

    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          noiseSuppression: true,
          echoCancellation: true,
          autoGainControl: true,
        },
      });
      if (!listening) {
        cleanupAudio();
        return;
      }
      o.onAudioStart();
      const AC = window.AudioContext || (window as any).webkitAudioContext;
      if (AC) {
        audioCtx = new AC();
        if (audioCtx.state === "suspended") {
          await audioCtx.resume().catch(() => {});
        }
        sampleRate = audioCtx.sampleRate || 16000;
        const srcNode = audioCtx.createMediaStreamSource(stream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 64;
        srcNode.connect(analyser);

        processor = audioCtx.createScriptProcessor(4096, 1, 1);
        processor.onaudioprocess = (ev) => {
          if (!listening) return;
          pcmChunks.push(new Float32Array(ev.inputBuffer.getChannelData(0)));
        };
        srcNode.connect(processor);
        processor.connect(audioCtx.destination);

        const data = new Uint8Array(analyser.frequencyBinCount);
        const tick = () => {
          if (!listening) return;
          analyser.getByteFrequencyData(data);
          let maxVal = 0;
          for (let i = 0; i < data.length; i++) {
            if (data[i] > maxVal) maxVal = data[i];
          }
          const level = Math.min(1, maxVal / 180);
          o.onVolume?.(level);

          const now = Date.now();
          if (level > 0.1) {
            heardSpeechAudio = true;
            lastSpeechAt = now;
          } else if (heardSpeechAudio && now - lastSpeechAt > 1400 && now - startedAt > 1800) {
            finish();
            return;
          }
          rafId = requestAnimationFrame(tick);
        };
        tick();
      }
    } catch (err: any) {
      const name = err?.name || "";
      cancel();
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        o.onError("not-allowed");
      } else {
        o.onError("audio-capture");
      }
    }
  };

  const startSR = () => {
    if (!SR) {
      void startWavFallback();
      return;
    }
    sessionFinals.clear();
    currentInterim = "";

    rec = new SR();
    rec.lang = o.lang;
    rec.interimResults = true;
    // On mobile (Android/iOS), continuous=false is far more reliable and never duplicates/drops audio
    rec.continuous = !isMobile;
    rec.maxAlternatives = 1;

    rec.onaudiostart = () => {
      o.onAudioStart();
    };

    rec.onresult = (event: any) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const res = event.results[i];
        const alt = res[0];
        if (!alt) continue;
        if (res.isFinal) {
          sessionFinals.set(i, alt.transcript);
          if (alt.confidence > 0) finalConf = alt.confidence;
        } else {
          interim += alt.transcript + " ";
        }
      }
      currentInterim = interim.trim();
      const combined = fullTranscript();
      if (combined) {
        o.onInterim(combined);
        // Simulate subtle visual pulse while receiving live speech
        o.onVolume?.(0.45);
        clearTimeout(silenceTimer);
        silenceTimer = window.setTimeout(() => {
          if (listening && !finishing) finish();
        }, 1600);
      }
    };

    rec.onerror = (err: any) => {
      const code = err?.error || "mic-error";
      if (code === "not-allowed" || code === "audio-capture") {
        cancel();
        o.onError(code);
        return;
      }
      if (code === "aborted" && finishing) return;
      // Immediately switch to 16kHz WAV + /api/stt on Brave/Edge/restricted Wi-Fi
      void startWavFallback();
    };

    rec.onend = () => {
      if (finishing || usingWavFallback) {
        if (finishing) void deliver();
        return;
      }
      if (!listening) return;
      const segs = [...sessionFinals.entries()]
        .sort((a, b) => a[0] - b[0])
        .map(([, v]) => v.trim())
        .filter(Boolean);
      if (segs.length) committedParts.push(...segs);
      if (currentInterim.trim()) committedParts.push(currentInterim.trim());
      sessionFinals.clear();
      currentInterim = "";

      const soFar = fullTranscript();
      if (!soFar) {
        // SpeechRecognition captured nothing (common on Edge/Brave/blocked networks) -> switch to WAV fallback
        void startWavFallback();
        return;
      }

      if (isMobile) {
        finishing = true;
        void deliver();
        return;
      }

      if (restarts++ < 3) {
        startSR();
      } else {
        finish();
      }
    };

    try {
      rec.start();
    } catch {
      void startWavFallback();
    }
  };

  return {
    start() {
      committedParts = [];
      sessionFinals.clear();
      currentInterim = "";
      finalConf = 0.92;
      pcmChunks = [];
      heardSpeechAudio = false;
      usingWavFallback = !SR;
      restarts = 0;
      startedAt = Date.now();
      lastSpeechAt = startedAt;
      listening = true;
      finishing = false;
      // Do NOT open getUserMedia simultaneously with SpeechRecognition (prevents Android/iOS mic lock!)
      startSR();
      hardTimer = window.setTimeout(finish, 25000);
    },
    done: finish,
    cancel,
  };
}
