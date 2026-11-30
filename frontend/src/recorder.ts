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
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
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
  // Accumulate all finalized phrases across segments/restarts so earlier words are never lost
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

  const startSR = (audioCtxRef: AudioContext | null, srcNode: MediaStreamAudioSourceNode | null) => {
    if (!SR) {
      usingWavFallback = true;
      return;
    }
    sessionFinals.clear();
    currentInterim = "";

    rec = new SR();
    rec.lang = o.lang;
    rec.interimResults = true;
    rec.continuous = true;
    rec.maxAlternatives = 1;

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
        // Auto-finish 1.6s after user stops speaking, preserving the full multi-phrase sentence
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
      if (code === "no-speech") return;
      if (audioCtxRef && srcNode) {
        usingWavFallback = true;
        attachWavCapture(audioCtxRef, srcNode);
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
      // Save any finalized text from this segment before restarting
      const segs = [...sessionFinals.entries()]
        .sort((a, b) => a[0] - b[0])
        .map(([, v]) => v.trim())
        .filter(Boolean);
      if (segs.length) committedParts.push(...segs);
      if (currentInterim.trim()) committedParts.push(currentInterim.trim());
      sessionFinals.clear();
      currentInterim = "";

      if (restarts++ < 3) {
        startSR(audioCtxRef, srcNode);
      } else {
        finish();
      }
    };

    try {
      rec.start();
    } catch {
      if (audioCtxRef && srcNode) {
        usingWavFallback = true;
        attachWavCapture(audioCtxRef, srcNode);
      } else {
        cancel();
        o.onError("start-failed");
      }
    }
  };

  const run = async () => {
    let srcNode: MediaStreamAudioSourceNode | null = null;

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
            } else if (usingWavFallback && heardSpeechAudio && now - lastSpeechAt > 1400 && now - startedAt > 1800) {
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
    startSR(audioCtx, srcNode);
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
      void run();
      hardTimer = window.setTimeout(finish, 25000);
    },
    done: finish,
    cancel,
  };
}
