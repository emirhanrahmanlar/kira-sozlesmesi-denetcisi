"""Ortak yollar ve .env dosyasından okunan ayarlar."""
import os
from pathlib import Path

from dotenv import load_dotenv

KOK = Path(__file__).resolve().parent.parent
load_dotenv(KOK / ".env")

MODEL_ADAYLARI = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash"]
EN_UZUN_METIN = 40_000   # karakter
EN_COK_MADDE = 60


def anahtar() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def model() -> str:
    return os.getenv("GEMINI_MODEL", "").strip() or MODEL_ADAYLARI[0]


def dakikalik_sinir() -> int:
    try:
        return max(1, int(os.getenv("GEMINI_RPM", "10")))
    except ValueError:
        return 10
