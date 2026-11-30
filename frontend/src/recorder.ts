export type DoneResult = { text: string; confidence: number | null };

function encodeWav(chunks: Float32Array[], sampleRate: number): Blob {
  let totalLen = 0;
  for (const c of chunks) totalLen += c.length;
  const buffer = new ArrayBuffer(44 + totalLen * 2);
  const view = new DataView(buffer);

  const writeStr = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + totalLen * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, totalLen * 2, true);

  let offset = 44;
  for (const c of chunks) {
    for (let i = 0; i < c.length; i++) {
      const s = Math.max(-1, Math.min(1, c[i]));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
      offset += 2;
    }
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

  let rec: any = null;
  let listening = false;
  let finishing = false;
  let usingWavFallback = !SR;
  let finalText = "";
  let finalConf = 0.92;
  let hardTimer = 0;
  let rafId = 0;
  let stream: MediaStream | null = null;
  let audioCtx: AudioContext | null = null;
  let processor: ScriptProcessorNode | null = null;
  let pcmChunks: Float32Array[] = [];
  let sampleRate = 16000;
  let heardSpeechAudio = false;
  let lastSpeechAt = 0;
  let startedAt = 0;

  const shortLang = (o.lang || "en-IN").split("-")[0] || "en";

  const cleanupAudio = () => {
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
      const wav = encodeWav(chunks, srRate);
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
    const chunksCopy = pcmChunks;
    const rateCopy = sampleRate;
    pcmChunks = [];
    cleanupAudio();

    if (finalText) {
      o.onDone({ text: finalText, confidence: finalConf });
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
    try {
      rec?.stop();
    } catch {}
    // If SpeechRecognition isn't driving onend, deliver immediately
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
    pcmChunks = [];
    cleanupAudio();
    try {
      rec?.abort();
    } catch {}
  };

  const attachWavCapture = (ctx: AudioContext, src: MediaStreamAudioSourceNode) => {
    if (processor) return;
    sampleRate = ctx.sampleRate || 16000;
    processor = ctx.createScriptProcessor(4096, 1, 1);
    processor.onaudioprocess = (ev) => {
      if (!listening) return;
      pcmChunks.push(new Float32Array(ev.inputBuffer.getChannelData(0)));
    };
    src.connect(processor);
    processor.connect(ctx.destination);
  };

  const run = async () => {
    let srcNode: MediaStreamAudioSourceNode | null = null;

    // 1. Sequential getUserMedia first (matches JanSeva pattern: avoids Windows mic contention)
    if (navigator.mediaDevices?.getUserMedia) {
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
        const AC = window.AudioContext || (window as any).webkitAudioContext;
        if (AC) {
          audioCtx = new AC();
          if (audioCtx.state === "suspended") {
            await audioCtx.resume().catch(() => {});
          }
          srcNode = audioCtx.createMediaStreamSource(stream);
          const analyser = audioCtx.createAnalyser();
          analyser.fftSize = 64;
          srcNode.connect(analyser);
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
            if (level > 0.12) {
              heardSpeechAudio = true;
              lastSpeechAt = now;
            } else if (usingWavFallback && heardSpeechAudio && now - lastSpeechAt > 1200 && now - startedAt > 1500) {
              finish();
              return;
            }
            rafId = requestAnimationFrame(tick);
          };
          tick();

          if (usingWavFallback) {
            attachWavCapture(audioCtx, srcNode);
          }
        }
      } catch (err: any) {
        const name = err?.name || "";
        cancel();
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          o.onError("not-allowed");
        } else {
          o.onError("audio-capture");
        }
        return;
      }
    }

    if (!listening) return;
    o.onAudioStart();

    // 2. Start SpeechRecognition AFTER getUserMedia succeeds
    if (!SR) {
      usingWavFallback = true;
      return;
    }

    rec = new SR();
    rec.lang = o.lang;
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;

    rec.onresult = (event: any) => {
      let combined = "";
      for (let i = 0; i < event.results.length; i++) {
        const alt = event.results[i][0];
        if (alt) {
          combined += alt.transcript + " ";
          if (alt.confidence > 0) finalConf = alt.confidence;
        }
      }
      finalText = combined.trim();
      if (finalText) o.onInterim(finalText);
    };

    rec.onerror = (err: any) => {
      const code = err?.error || "mic-error";
      if (code === "not-allowed" || code === "audio-capture") {
        cancel();
        o.onError(code);
        return;
      }
      if (code === "aborted" && finishing) return;
      // Switch smoothly to WAV + /api/stt fallback if browser SpeechRecognition fails
      if (audioCtx && srcNode) {
        usingWavFallback = true;
        attachWavCapture(audioCtx, srcNode);
      } else {
        cancel();
        o.onError(code);
      }
    };

    rec.onend = () => {
      if (finishing) {
        void deliver();
        return;
      }
      if (!listening) return;
      if (finalText) {
        finishing = true;
        void deliver();
      } else if (!usingWavFallback) {
        finishing = true;
        void deliver();
      }
    };

    try {
      rec.start();
    } catch {
      if (audioCtx && srcNode) {
        usingWavFallback = true;
        attachWavCapture(audioCtx, srcNode);
      } else {
        cancel();
        o.onError("start-failed");
      }
    }
  };

  return {
    start() {
      finalText = "";
      finalConf = 0.92;
      pcmChunks = [];
      heardSpeechAudio = false;
      usingWavFallback = !SR;
      startedAt = Date.now();
      lastSpeechAt = startedAt;
      listening = true;
      finishing = false;
      void run();
      hardTimer = window.setTimeout(finish, 15000);
    },
    done: finish,
    cancel,
  };
}
