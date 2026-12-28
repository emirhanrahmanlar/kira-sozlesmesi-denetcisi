"""Structured output: model cevaplarının uyması gereken şemalar."""
from typing import Literal

from pydantic import BaseModel, Field

Karar = Literal["gecersiz", "dikkat", "uygun"]


class Bilgiler(BaseModel):
    kira_sozlesmesi_mi: bool
    tur: Literal["konut", "catili_isyeri", "diger"]
    aylik_kira: float | None = Field(description="Sayı; yazmıyorsa null")
    para_birimi: str | None = Field(description="TRY, USD, EUR...")
    depozito: float | None
    baslangic_tarihi: str | None = Field(description="YYYY-AA-GG")
    sure_ay: int | None
    sabit_artis_orani: float | None = Field(description="Sözleşmede sabit yüzde varsa")


class MaddeSonucu(BaseModel):
    """Gerekçe karardan önce gelir: model önce açıklar, sonra karar verir."""
    no: int
    alinti: str
    gerekce: str
    karar: Karar
    dayanak: list[str]
    oneri: str


class Degerlendirme(BaseModel):
    maddeler: list[MaddeSonucu]
    ozet: str
