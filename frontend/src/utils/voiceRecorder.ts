const TARGET_SAMPLE_RATE = 16000;

export interface VoiceRecordingHandle {
  stop: () => Promise<Blob>;
  cancel: () => void;
}

export function canRecordAudio(): boolean {
  if (typeof window === 'undefined') return false;
  const hasMedia = Boolean(navigator.mediaDevices?.getUserMedia);
  const hasAudioCtx = Boolean(
    window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext })
        .webkitAudioContext
  );
  return hasMedia && hasAudioCtx;
}

function downsampleLinear(
  input: Float32Array,
  sourceRate: number,
  targetRate: number
): Float32Array {
  if (sourceRate === targetRate || input.length === 0) {
    return input;
  }
  const targetLen = Math.max(1, Math.round((input.length * targetRate) / sourceRate));
  const output = new Float32Array(targetLen);
  const ratio = (input.length - 1) / Math.max(1, targetLen - 1);
  for (let i = 0; i < targetLen; i++) {
    const pos = i * ratio;
    const idx = Math.floor(pos);
    const frac = pos - idx;
    const a = input[idx] ?? 0;
    const b = input[Math.min(idx + 1, input.length - 1)] ?? a;
    output[i] = a + (b - a) * frac;
  }
  return output;
}

function encodeWav16kMono(samples: Float32Array): Blob {
  const numSamples = samples.length;
  const buffer = new ArrayBuffer(44 + numSamples * 2);
  const view = new DataView(buffer);

  const writeStr = (offset: number, str: string) => {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeStr(0, 'RIFF');
  view.setUint32(4, 36 + numSamples * 2, true);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, TARGET_SAMPLE_RATE, true);
  view.setUint32(28, TARGET_SAMPLE_RATE * 2, true); // byte rate
  view.setUint16(32, 2, true); // block align
  view.setUint16(34, 16, true); // bits per sample
  writeStr(36, 'data');
  view.setUint32(40, numSamples * 2, true);

  let offset = 44;
  for (let i = 0; i < numSamples; i++) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(
      offset,
      clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff,
      true
    );
    offset += 2;
  }

  return new Blob([buffer], { type: 'audio/wav' });
}

export async function startVoiceRecording(
  onLevel?: (level: number) => void
): Promise<VoiceRecordingHandle> {
  if (!canRecordAudio()) {
    throw new Error(
      'Доступ к микрофону недоступен (нужен localhost или HTTPS-соединение)'
    );
  }

  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    },
  });

  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext: typeof AudioContext })
      .webkitAudioContext;

  let audioCtx: AudioContext;
  try {
    audioCtx = new AudioCtx({ sampleRate: TARGET_SAMPLE_RATE });
  } catch {
    audioCtx = new AudioCtx();
  }

  if (audioCtx.state === 'suspended') {
    await audioCtx.resume();
  }

  const source = audioCtx.createMediaStreamSource(stream);
  const processor = audioCtx.createScriptProcessor(4096, 1, 1);
  const silentGain = audioCtx.createGain();
  silentGain.gain.value = 0;

  const chunks: Float32Array[] = [];
  let finished = false;

  processor.onaudioprocess = (event: AudioProcessingEvent) => {
    if (finished) return;
    const channelData = event.inputBuffer.getChannelData(0);
    const copy = new Float32Array(channelData.length);
    copy.set(channelData);
    chunks.push(copy);

    if (onLevel) {
      let sumSq = 0;
      for (let i = 0; i < copy.length; i += 4) {
        sumSq += copy[i] * copy[i];
      }
      const rms = Math.sqrt(sumSq / Math.max(1, Math.ceil(copy.length / 4)));
      onLevel(Math.min(1, rms * 5.5));
    }
  };

  source.connect(processor);
  processor.connect(silentGain);
  silentGain.connect(audioCtx.destination);

  const cleanup = async () => {
    finished = true;
    processor.onaudioprocess = null;
    try {
      source.disconnect();
      processor.disconnect();
      silentGain.disconnect();
    } catch {
      // ignore disconnect errors
    }
    stream.getTracks().forEach((track) => track.stop());
    if (audioCtx.state !== 'closed') {
      await audioCtx.close().catch(() => undefined);
    }
  };

  return {
    stop: async () => {
      const sampleRate = audioCtx.sampleRate;
      await cleanup();
      const totalLen = chunks.reduce((acc, c) => acc + c.length, 0);
      const merged = new Float32Array(totalLen);
      let pos = 0;
      for (const chunk of chunks) {
        merged.set(chunk, pos);
        pos += chunk.length;
      }
      const resampled = downsampleLinear(merged, sampleRate, TARGET_SAMPLE_RATE);
      return encodeWav16kMono(resampled);
    },
    cancel: () => {
      void cleanup();
    },
  };
}
