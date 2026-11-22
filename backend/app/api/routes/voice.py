import logging

import anyio
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.schemas import ErrorOut, VoiceParseOut, VoiceStatusOut, VoiceTextParseRequest
from app.services.voice_nlu import parse_voice_command
from app.services.voice_stt import (
    AudioDecodeError,
    EmptyAudioError,
    SttUnavailableError,
    is_stt_available,
    transcribe_audio_bytes,
)

router = APIRouter(prefix="/voice")
logger = logging.getLogger("cashbacker.voice")


@router.get(
    "/status",
    response_model=VoiceStatusOut,
    summary="Статус локального голосового модуля",
    description="Сообщает, доступна ли локальная STT-модель (faster-whisper) и настроена ли локальная LLM (Qwen).",
)
def voice_status():
    return VoiceStatusOut(
        stt_available=is_stt_available(),
        stt_model=settings.voice_stt_model,
        llm_enabled=bool(settings.voice_llm_url.strip()),
        llm_model=settings.voice_llm_model,
    )


@router.post(
    "/parse-text",
    response_model=VoiceParseOut,
    summary="Разбор текстовой команды покупки",
    description=(
        "Извлекает магазин/бренд, категорию кэшбэка и сумму покупки в рублях "
        "из свободной фразы на русском языке."
    ),
)
async def voice_parse_text(payload: VoiceTextParseRequest):
    result = await anyio.to_thread.run_sync(parse_voice_command, payload.text)
    logger.info(
        "voice_text_parsed",
        extra={
            "category": result["category_code"],
            "merchant": result["merchant_id"],
            "has_amount": result["amount_rub"] is not None,
        },
    )
    return VoiceParseOut(**result)


@router.post(
    "/parse",
    response_model=VoiceParseOut,
    summary="Распознать голос и извлечь параметры покупки",
    description=(
        "Принимает аудиофайл (WAV/WebM/MP4/OGG/MP3), распознаёт речь локальной моделью "
        "Whisper (`faster-whisper`) и автоматически определяет магазин, категорию и сумму чека."
    ),
    responses={
        400: {"model": ErrorOut, "description": "Некорректный или неподдерживаемый аудиофайл"},
        422: {"model": ErrorOut, "description": "Речь не распознана или запись пустая"},
        503: {"model": ErrorOut, "description": "Локальная STT-модель недоступна на сервере"},
    },
)
async def voice_parse_audio(audio: UploadFile = File(..., description="Аудиозапись голосовой команды")):
    raw_bytes = await audio.read()
    try:
        transcript = await anyio.to_thread.run_sync(transcribe_audio_bytes, raw_bytes)
    except SttUnavailableError as exc:
        raise HTTPException(503, str(exc)) from exc
    except EmptyAudioError as exc:
        raise HTTPException(422, str(exc)) from exc
    except AudioDecodeError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        logger.exception("voice_stt_failed")
        raise HTTPException(500, "Не удалось обработать голосовую запись") from exc

    result = await anyio.to_thread.run_sync(parse_voice_command, transcript)
    logger.info(
        "voice_audio_parsed",
        extra={
            "category": result["category_code"],
            "merchant": result["merchant_id"],
            "has_amount": result["amount_rub"] is not None,
        },
    )
    return VoiceParseOut(**result)
