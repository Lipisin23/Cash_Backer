import io
import wave

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.voice_nlu import parse_voice_command
from app.services.voice_stt import EmptyAudioError, decode_audio_to_16k_mono


@pytest.mark.parametrize(
    ("phrase", "expected_cat", "expected_merchant", "expected_amount"),
    [
        ("Привет я в Магните у меня чек на 500 рублей", "SUPERMARKETS", "Магнит", "500"),
        ("Здаров я на заправке у меня бензину на 700 р подскажи карту", "FUEL", None, "700"),
        ("В Пятёрочке сумма тысяча двести пятьдесят", "SUPERMARKETS", "Пятёрочка", "1250"),
        ("На Лукойле залил 95-го бензина на полторы тысячи", "FUEL", "Лукойл", "1500"),
        ("Заказ на ВБ кроссовки за 4 500 рублей", "MARKETPLACES", "Wildberries", "4500"),
        ("Покупка на Озоне две с половиной тысячи", "MARKETPLACES", "Ozon", "2500"),
        ("Сижу в Додо пицце на 890 р", "CAFE", "Додо Пицца", "890"),
        ("В аптеке 36 и 6 лекарства на 640 рублей", "PHARMACY", "Аптека 36,6", "640"),
        ("Покупаю ноутбук в ДНС за 35к", "ELECTRONICS", "DNS", "35000"),
        ("Еду в Яндекс Такси за 420 рублей", "TAXI", "Яндекс Go (Такси)", "420"),
        ("Билеты РЖД на три тысячи четыреста", "TRAVEL", "РЖД", "3400"),
        ("Купил куртку в Спортмастере на 7990", "CLOTHING", "Спортмастер", "7990"),
        ("Купил конфеты на 350 рублей", "SUPERMARKETS", None, "350"),
        ("Взял 2 кг конфет и молоко на 620 рублей", "SUPERMARKETS", None, "620"),
        ("Купил шоколадку и мороженое на 240", "SUPERMARKETS", None, "240"),
        ("Покупаю мясо, сыр и хлеб на 1300 р", "SUPERMARKETS", None, "1300"),
        ("Шаурма и кофе на 450 рублей", "CAFE", None, "450"),
        ("Букет цветов на 2500 рублей", "ALL_PURCHASES", None, "2500"),
        ("Купил айфон за 85000 рублей", "ELECTRONICS", None, "85000"),
        ("iphone за 800 рублей", "ELECTRONICS", None, "800"),
        ("ай фон 15 про за восемьсот рублей", "ELECTRONICS", None, "800"),
        ("аифон и аирподсы за 25000", "ELECTRONICS", None, "25000"),
        ("купил ноут за 50000", "ELECTRONICS", None, "50000"),
        ("купил мак эйр за 100000", "ELECTRONICS", None, "100000"),
        ("шавуха за 300 рублей", "CAFE", None, "300"),
        ("еду за шавухой на 350 рублей", "CAFE", None, "350"),
        ("еду покупать iphone за 800 рублей", "ELECTRONICS", None, "800"),
        ("чебурек и капучино на 420", "CAFE", None, "420"),
        ("села в такси за 300 рублей", "TAXI", None, "300"),
        ("поездка на самокате 180 рублей", "TAXI", None, "180"),
        ("купил лайм и апельсины на 300 рублей", "SUPERMARKETS", None, "300"),
        ("надо вернуть телевизор за 40000", "ELECTRONICS", None, "40000"),
        ("купил кроссы найк за 8900", "CLOTHING", None, "8900"),
        ("Билет на автобус 70 рублей", "TAXI", None, "70"),
    ],
)
def test_voice_nlu_phrases(
    phrase: str,
    expected_cat: str,
    expected_merchant: str | None,
    expected_amount: str,
):
    res = parse_voice_command(phrase)
    assert res["category_code"] == expected_cat
    assert res["merchant_name"] == expected_merchant
    assert res["amount_rub"] == expected_amount
    assert res["confidence"] == "high"


def test_voice_wav_decoding():
    np = pytest.importorskip("numpy")
    buf = io.BytesIO()
    samples = (np.sin(np.linspace(0, 20, 8000)) * 10000).astype(np.int16)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(samples.tobytes())

    decoded = decode_audio_to_16k_mono(buf.getvalue())
    assert decoded.dtype == np.float32
    assert len(decoded) == 8000

    with pytest.raises(EmptyAudioError):
        decode_audio_to_16k_mono(b"")


def test_voice_api_endpoints(monkeypatch: pytest.MonkeyPatch):
    client = TestClient(app)

    status_resp = client.get("/api/v1/voice/status")
    assert status_resp.status_code == 200
    assert "stt_available" in status_resp.json()

    text_resp = client.post(
        "/api/v1/voice/parse-text",
        json={"text": "Привет я в Магните у меня чек на 500 рублей"},
    )
    assert text_resp.status_code == 200
    body = text_resp.json()
    assert body["category_code"] == "SUPERMARKETS"
    assert body["merchant_id"] == "magnit"
    assert body["amount_rub"] == "500"

    monkeypatch.setattr(
        "app.api.routes.voice.transcribe_audio_bytes",
        lambda _raw: "Здаров, я на заправке, у меня бензину на 700 р, подскажи карту.",
    )
    audio_resp = client.post(
        "/api/v1/voice/parse",
        files={"audio": ("voice.wav", b"RIFFfakewave", "audio/wav")},
    )
    assert audio_resp.status_code == 200
    audio_body = audio_resp.json()
    assert audio_body["category_code"] == "FUEL"
    assert audio_body["amount_rub"] == "700"
    assert audio_body["merchant_id"] is None

    plain_resp = client.post(
        "/api/v1/voice/parse-text",
        json={"text": "чек на 800 рублей"},
    )
    assert plain_resp.status_code == 200
    plain_body = plain_resp.json()
    assert plain_body["category_code"] is None
    assert plain_body["amount_rub"] == "800"
    assert plain_body["confidence"] == "medium"
