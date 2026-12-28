"""RAG'in getirme adımı: her sözleşme maddesi için ilgili kanun maddelerini BM25 ile bulur."""
import json
import re
from functools import lru_cache

from rank_bm25 import BM25Okapi

from .ayarlar import KOK

DURAK = set("ve veya ile bir bu şu o da de için gibi olan olarak ise her en ki kiracı kiraya veren kiralayan madde "
            "sözleşme sözleşmesi kira kiralanan kiralananı taraf taraflar tarafından eder edilir olur".split())
KOK_UZUNLUGU = 5   # Türkçe ekleri atmanın basit ve etkili yolu: kelimenin ilk 5 harfi


def kokler(metin: str) -> list[str]:
    metin = metin.replace("İ", "i").replace("I", "ı").lower().replace("â", "a").replace("î", "i").replace("û", "u")
    return [k[:KOK_UZUNLUGU] for k in re.findall(r"[a-zçğıöşü]+|%|\d+", metin) if k not in DURAK and len(k) > 1 or k == "%"]


@lru_cache
def _dizin():
    maddeler = json.loads((KOK / "veri/mevzuat.json").read_text(encoding="utf-8"))
    belgeler = [kokler(f"{m['baslik']} {m['baslik']} {m['ozet']} {m['gunluk']} {m['gunluk']}") for m in maddeler]
    return maddeler, BM25Okapi(belgeler)


def tum_maddeler() -> list[dict]:
    return _dizin()[0]


def getir(metin: str, k: int = 4) -> list[dict]:
    maddeler, bm25 = _dizin()
    puan = bm25.get_scores(kokler(metin))
    sirali = sorted(range(len(maddeler)), key=lambda i: -puan[i])[:k]
    return [{**maddeler[i], "puan": round(float(puan[i]), 2)} for i in sirali if puan[i] > 0]
