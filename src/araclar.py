"""Tool calling: modelin çağırabildiği hesap araçları. Hesabı model değil bu fonksiyonlar yapar."""
import calendar
import json
from datetime import date, timedelta

from .ayarlar import KOK

ORANLAR = json.loads((KOK / "veri/tufe.json").read_text(encoding="utf-8"))["oranlar"]


def _ay_ekle(t: date, ay: int) -> date:
    y, a = divmod(t.month - 1 + ay, 12)
    y += t.year
    return date(y, a + 1, min(t.day, calendar.monthrange(y, a + 1)[1]))


def depozito_kontrol(aylik_kira: float, depozito: float) -> dict:
    if aylik_kira <= 0 or depozito < 0:
        raise ValueError("Tutarlar pozitif olmalı.")
    sinir = 3 * aylik_kira
    return {"kac_aylik": round(depozito / aylik_kira, 2), "yasal_sinir": sinir,
            "sinir_asildi": depozito > sinir, "asan_tutar": max(0, depozito - sinir), "dayanak": "TBK 342"}


def artis_siniri(aylik_kira: float, yenileme_yil: int, yenileme_ay: int, istenen_oran: float | None = None) -> dict:
    if aylik_kira <= 0 or not 1 <= yenileme_ay <= 12:
        raise ValueError("Kira pozitif, ay 1-12 arasında olmalı.")
    anahtar = f"{int(yenileme_yil)}-{int(yenileme_ay):02d}"
    if anahtar not in ORANLAR:
        son = max(ORANLAR)
        return {"donem": anahtar, "oran_aciklandi": False, "dayanak": "TBK 344",
                "not": f"Bu dönemin oranı henüz bilinmiyor. Bilinen son oran {son} için %{ORANLAR[son]}; yalnızca karşılaştırma içindir."}
    oran = ORANLAR[anahtar]
    s = {"donem": anahtar, "oran_aciklandi": True, "en_yuksek_oran": oran,
         "en_yuksek_kira": round(aylik_kira * (1 + oran / 100), 2), "dayanak": "TBK 344"}
    if istenen_oran is not None:
        s |= {"istenen_oran": istenen_oran, "sinir_asildi": istenen_oran > oran,
              "istenen_kira": round(aylik_kira * (1 + istenen_oran / 100), 2)}
    return s


def sure_hesapla(baslangic_tarihi: str, sure_ay: int) -> dict:
    bas = date.fromisoformat(baslangic_tarihi)
    if not 1 <= int(sure_ay) <= 600:
        raise ValueError("Süre 1-600 ay arasında olmalı.")
    yenileme = _ay_ekle(bas, int(sure_ay))
    bitis = yenileme - timedelta(days=1)
    return {"bitis": bitis.isoformat(), "ilk_yenileme": yenileme.isoformat(),
            "kiracinin_son_bildirim_gunu": (bitis - timedelta(days=15)).isoformat(),
            "not": "Kiracı bu tarihe kadar yazılı bildirmezse sözleşme aynı koşullarla bir yıl uzar.", "dayanak": "TBK 347"}


ARACLAR = {"depozito_kontrol": depozito_kontrol, "artis_siniri": artis_siniri, "sure_hesapla": sure_hesapla}


def _p(tur, aciklama):
    return {"type": tur, "description": aciklama}


TANIMLAR = [
    {"name": "depozito_kontrol", "description": "Depozitonun kaç aylık kiraya denk geldiğini ve üç aylık yasal sınırı aşıp aşmadığını hesaplar.",
     "parameters_json_schema": {"type": "object", "required": ["aylik_kira", "depozito"], "properties": {
         "aylik_kira": _p("number", "Aylık kira tutarı"), "depozito": _p("number", "Toplam depozito, kirayla aynı para biriminde")}}},
    {"name": "artis_siniri", "description": "Verilen yenileme ayı için yasal en yüksek kira artış oranını ve yeni kirayı hesaplar.",
     "parameters_json_schema": {"type": "object", "required": ["aylik_kira", "yenileme_yil", "yenileme_ay"], "properties": {
         "aylik_kira": _p("number", "Mevcut aylık kira"), "yenileme_yil": _p("integer", "Yeni kira döneminin başladığı yıl"),
         "yenileme_ay": _p("integer", "Yeni kira döneminin başladığı ay, 1-12"),
         "istenen_oran": _p("number", "Sözleşmede sabit bir oran varsa yüzde olarak, örneğin 40")}}},
    {"name": "sure_hesapla", "description": "Sözleşmenin bitişini, ilk yenileme tarihini ve kiracının son bildirim gününü hesaplar.",
     "parameters_json_schema": {"type": "object", "required": ["baslangic_tarihi", "sure_ay"], "properties": {
         "baslangic_tarihi": _p("string", "YYYY-AA-GG biçiminde"), "sure_ay": _p("integer", "Ay cinsinden süre")}}},
]


def calistir(ad: str, girdi: dict) -> dict:
    """Model hatalı ad veya argüman verirse uygulama çökmez, hata sonuç olarak döner."""
    if ad not in ARACLAR:
        return {"hata": f"'{ad}' adlı araç yok."}
    try:
        return ARACLAR[ad](**girdi)
    except (TypeError, ValueError, OverflowError) as e:
        return {"hata": str(e)}
