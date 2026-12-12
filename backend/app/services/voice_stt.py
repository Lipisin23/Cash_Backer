from __future__ import annotations

import io
import logging
import threading
import wave
from typing import TYPE_CHECKING, Any

from app.core.config import settings

if TYPE_CHECKING:
    import numpy as np

logger = logging.getLogger("cashbacker.voice_stt")

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_AUDIO_SECONDS = 45.0
TARGET_SAMPLE_RATE = 16000

WHISPER_INITIAL_PROMPT = (
    "Привет, я в Магните, Пятёрочке, Перекрёстке, ВкусВилле, Ашане, Ленте, "
    "Лукойле, Газпромнефти, Роснефти, Додо Пицце, Шоколаднице, Вкусно и точка, "
    "Ozon, Wildberries, ВБ, ДНС, М.Видео, Спортмастере, Ригле, Аптеке 36 и 6, "
    "Яндекс Такси, РЖД, на заправке, у меня чек на 500 рублей, 700 р, подскажите карту."
)

_model_lock = threading.Lock()
_loaded_engine: tuple[str, Any] | None = None


class SttUnavailableError(RuntimeError):
    """Raised when local STT dependencies are missing or disabled."""


class AudioDecodeError(ValueError):
    """Raised when incoming audio cannot be decoded cleanly."""


class EmptyAudioError(ValueError):
    """Raised when audio is empty or contains no recognized Russian speech."""


def _wants_whisper_engine(model_name: str) -> bool:
    low = model_name.strip().lower()
    return low in {"tiny", "base", "small", "medium", "large", "large-v3", "large-v3-turbo"} or (
        "whisper" in low and "ort" not in low and "onnx" not in low
    )


def is_stt_available() -> bool:
    if not settings.voice_stt_enabled:
        return False
    if _wants_whisper_engine(settings.voice_stt_model):
        try:
            import faster_whisper  # noqa: F401
            return True
        except ImportError:
            return False
    try:
        import onnx_asr  # noqa: F401
        return True
    except ImportError:
        try:
            import faster_whisper  # noqa: F401
            return True
        except ImportError:
            return False


def _load_onnx_asr_model() -> Any:
    import onnx_asr
    import onnxruntime as rt

    sess_options = rt.SessionOptions()
    if settings.voice_stt_cpu_threads > 0:
        sess_options.intra_op_num_threads = settings.voice_stt_cpu_threads
    quant = settings.voice_stt_quantization.strip() or None

    logger.info(
        "loading_local_onnx_stt_model",
        extra={"model": settings.voice_stt_model, "quantization": quant},
    )
    return onnx_asr.load_model(
        settings.voice_stt_model,
        quantization=quant,
        sess_options=sess_options,
        providers=["CPUExecutionProvider"],
    )


def _load_whisper_model(model_name: str) -> Any:
    from faster_whisper import WhisperModel

    logger.info(
        "loading_local_whisper_stt_model",
        extra={
            "model": model_name,
            "device": settings.voice_stt_device,
            "compute_type": settings.voice_stt_compute_type,
        },
    )
    try:
        return WhisperModel(
            model_name,
            device=settings.voice_stt_device,
            compute_type=settings.voice_stt_compute_type,
            cpu_threads=settings.voice_stt_cpu_threads,
            local_files_only=True,
        )
    except Exception:
        return WhisperModel(
            model_name,
            device=settings.voice_stt_device,
            compute_type=settings.voice_stt_compute_type,
            cpu_threads=settings.voice_stt_cpu_threads,
        )


def _get_stt_engine() -> tuple[str, Any]:
    global _loaded_engine
    if not settings.voice_stt_enabled:
        raise SttUnavailableError("Локальный голосовой ввод отключён в настройках")

    with _model_lock:
        if _loaded_engine is not None:
            return _loaded_engine

        if _wants_whisper_engine(settings.voice_stt_model):
            try:
                _loaded_engine = ("whisper", _load_whisper_model(settings.voice_stt_model))
                return _loaded_engine
            except ImportError as exc:
                raise SttUnavailableError(
                    "Модуль faster-whisper не установлен в окружении сервера"
                ) from exc

        try:
            _loaded_engine = ("onnx", _load_onnx_asr_model())
            return _loaded_engine
        except ImportError as onnx_exc:
            try:
                _loaded_engine = ("whisper", _load_whisper_model("small"))
                return _loaded_engine
            except ImportError as whisper_exc:
                raise SttUnavailableError(
                    "Локальная STT-библиотека (onnx-asr или faster-whisper) не установлена"
                ) from (whisper_exc or onnx_exc)


def _resample_to_16k(pcm: "np.ndarray", src_rate: int) -> "np.ndarray":
    import numpy as np

    if src_rate == TARGET_SAMPLE_RATE or len(pcm) == 0:
        return pcm.astype(np.float32, copy=False)
    target_len = max(1, int(round(len(pcm) * TARGET_SAMPLE_RATE / src_rate)))
    x_old = np.linspace(0.0, 1.0, len(pcm), endpoint=False)
    x_new = np.linspace(0.0, 1.0, target_len, endpoint=False)
    return np.interp(x_new, x_old, pcm).astype(np.float32)


def _decode_wav_bytes(raw_bytes: bytes) -> "np.ndarray":
    import numpy as np

    try:
        with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
    except wave.Error as exc:
        raise AudioDecodeError("Некорректный WAV-файл аудиозаписи") from exc

    if not frames or sample_rate <= 0 or channels <= 0:
        raise EmptyAudioError("Пустая аудиозапись — скажите фразу в микрофон")

    if sample_width == 1:
        pcm = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sample_width == 2:
        pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    elif sample_width == 4:
        pcm = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise AudioDecodeError(f"Неподдерживаемая разрядность WAV ({sample_width * 8} бит)")

    if channels > 1:
        pcm = pcm.reshape(-1, channels).mean(axis=1)

    return _resample_to_16k(pcm, sample_rate)


def _decode_with_pyav(raw_bytes: bytes) -> "np.ndarray":
    import numpy as np

    try:
        import av
    except ImportError as exc:
        raise AudioDecodeError("Для этого формата аудио требуется WAV или PyAV") from exc

    try:
        container = av.open(io.BytesIO(raw_bytes), mode="r")
    except Exception as exc:
        raise AudioDecodeError("Не удалось прочитать аудиопоток") from exc

    resampler = av.audio.resampler.AudioResampler(
        format="flt",
        layout="mono",
        rate=TARGET_SAMPLE_RATE,
    )
    chunks: list[np.ndarray] = []
    with container:
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise AudioDecodeError("Аудиодорожка в файле не найдена")
        stream = audio_streams[0]
        for frame in container.decode(stream):
            for resampled in resampler.resample(frame):
                arr = resampled.to_ndarray().reshape(-1).astype(np.float32)
                if arr.size:
                    chunks.append(arr)
        for resampled in resampler.resample(None):
            arr = resampled.to_ndarray().reshape(-1).astype(np.float32)
            if arr.size:
                chunks.append(arr)

    if not chunks:
        raise EmptyAudioError("Аудиозапись пуста — попробуйте сказать ещё раз")
    return np.concatenate(chunks)


def decode_audio_to_16k_mono(raw_bytes: bytes) -> "np.ndarray":
    try:
        import numpy  # noqa: F401
    except ImportError as exc:
        raise SttUnavailableError(
            "Локальные STT-библиотеки (onnx-asr / numpy) не установлены на сервере"
        ) from exc
    if not raw_bytes:
        raise EmptyAudioError("Получен пустой аудиофайл")
    if len(raw_bytes) > MAX_AUDIO_BYTES:
        raise AudioDecodeError("Аудиофайл слишком большой (максимум 10 МБ)")

    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        audio = _decode_wav_bytes(raw_bytes)
    else:
        audio = _decode_with_pyav(raw_bytes)

    duration = len(audio) / TARGET_SAMPLE_RATE
    if duration < 0.15:
        raise EmptyAudioError("Запись слишком короткая — удерживайте или говорите чуть дольше")
    if duration > MAX_AUDIO_SECONDS:
        audio = audio[: int(MAX_AUDIO_SECONDS * TARGET_SAMPLE_RATE)]
    return audio


def transcribe_audio_bytes(raw_bytes: bytes) -> str:
    audio = decode_audio_to_16k_mono(raw_bytes)
    engine_kind, model = _get_stt_engine()

    if engine_kind == "onnx":
        raw_result = model.recognize(audio, sample_rate=TARGET_SAMPLE_RATE)
        if isinstance(raw_result, str):
            transcript = raw_result.strip()
        elif isinstance(raw_result, (list, tuple)):
            transcript = " ".join(str(x).strip() for x in raw_result if x).strip()
        else:
            transcript = str(getattr(raw_result, "text", raw_result)).strip()
    else:
        segments, _info = model.transcribe(
            audio,
            language="ru",
            beam_size=1,
            best_of=1,
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt=WHISPER_INITIAL_PROMPT,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 300},
        )
        transcript = " ".join(
            seg.text.strip() for seg in segments if seg.text and seg.text.strip()
        ).strip()

    if not transcript:
        raise EmptyAudioError("Речь не распознана — попробуйте говорить чуть ближе к микрофону")
    return transcript
