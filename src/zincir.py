"""Prompt chaining: maskele -> böl -> çıkar -> hesapla -> getir -> değerlendir -> doğrula."""
import json
import re
from functools import lru_cache

from . import araclar, ayarlar, mevzuat
from .sema import Bilgiler, Degerlendirme
from .sozlesme import BelgeHatasi, maddelere_bol, maskele

SURUMLER = {
    "v1": {"dosya": "v1_sifir_ornek.md", "ad": "Zero-shot", "rag": False},
    "v2": {"dosya": "v2_rol_ve_kurallar.md", "ad": "Rol + kurallar", "rag": False},
    "v3": {"dosya": "v3_ornekli.md", "ad": "Few-shot", "rag": False},
    "v4": {"dosya": "v4_rag_arac.md", "ad": "RAG + araçlar + zincir", "rag": True, "cikarim": "cikarim.md"},
    "v5": {"dosya": "v5_iyilestirilmis.md", "ad": "Hata analiziyle iyileştirilmiş", "rag": True, "cikarim": "cikarim_v2.md"},
}
UYGULAMA_SURUMU = "v5"


@lru_cache
def prompt(dosya: str) -> str:
    return (ayarlar.KOK / "promptlar" / dosya).read_text(encoding="utf-8").strip()


def _etiketle(ad: str, icerik: str) -> str:
    """Veriyi etiketle sınırlar; metnin içindeki sahte etiketler kapatmayı bozamaz."""
    guvenli = re.sub(r"</?\s*(sozlesme|mevzuat|hesaplar|bilgiler|bulgular)\s*>", "[etiket]", icerik, flags=re.I)
    return f"<{ad}>\n{guvenli}\n</{ad}>"


def _sade(s: str) -> str:
    return re.sub(r"\W+", " ", s.replace("İ", "i").replace("I", "ı").lower()).strip()


def _kimlik(s: str) -> str:
    """'TBK m. 344/1' ve 'TBK madde 344' yazımlarını 'TBK 344' yapar."""
    if m := re.search(r"(?:TBK|Borçlar Kanunu)\D{0,12}(\d{1,3})", s, re.I):
        return f"TBK {m.group(1)}"
    if re.search(r"32\s*(?:SK|say[ıi]l[ıi])", s, re.I):
        return "32 SK 4/g"
    return s.strip()


def dogrula(cevap: Degerlendirme, maddeler: list[dict], izinli: set[str] | None) -> list[dict]:
    """Model cevabını kodla denetler: eksik madde, uydurma alıntı ve izinsiz dayanak ayıklanır."""
    bulunan = {}
    for s in cevap.maddeler:
        bulunan.setdefault(s.no, s)
    sonuc = []
    for m in maddeler:
        s = bulunan.get(m["no"])
        if s is None:
            sonuc.append({**m, "karar": "dikkat", "alinti": "", "dayanak": [], "oneri": "Bu maddeyi kendin kontrol et.",
                          "gerekce": "Model bu maddeyi değerlendirmedi.", "uyarilar": ["degerlendirilmedi"]})
            continue
        uyari = []
        dayanak = list(dict.fromkeys(_kimlik(d) for d in s.dayanak if d.strip()))
        if izinli is not None and (disari := [d for d in dayanak if d not in izinli]):
            dayanak = [d for d in dayanak if d in izinli]
            uyari.append("kaynak_disi_dayanak: " + ", ".join(disari))
        alinti = s.alinti.strip().strip('"“”')
        if s.karar == "uygun":
            alinti = ""
        if alinti and _sade(alinti) not in _sade(m["metin"]):
            alinti = ""
            uyari.append("alinti_bulunamadi")
        sonuc.append({**m, "karar": s.karar, "alinti": alinti, "gerekce": s.gerekce.strip(), "dayanak": dayanak,
                      "oneri": s.oneri.strip(), "uyarilar": uyari})
    return sonuc


def hazirla(metin: str) -> tuple[str, list[dict], dict]:
    if len(metin.strip()) < 80:
        raise BelgeHatasi("Metin çok kısa. Sözleşmenin tamamını yapıştır.")
    if len(metin) > ayarlar.EN_UZUN_METIN:
        raise BelgeHatasi(f"Metin çok uzun. En fazla {ayarlar.EN_UZUN_METIN:,} karakter incelenebilir.".replace(",", "."))
    metin, maske = maskele(metin)
    giris, maddeler = maddelere_bol(metin)
    if len(maddeler) > ayarlar.EN_COK_MADDE:
        raise BelgeHatasi(f"Sözleşmede {len(maddeler)} madde bulundu. En fazla {ayarlar.EN_COK_MADDE} madde incelenebilir.")
    return giris, maddeler, maske


def incele(metin: str, llm, surum: str = UYGULAMA_SURUMU):
    """Adım adım ilerler; her adımda bir olay (dict) üretir. Son olay 'sonuc' türündedir."""
    s = SURUMLER[surum]
    giris, maddeler, maske = hazirla(metin)
    yield {"tur": "bolme", "madde_sayisi": len(maddeler), "maske": maske}
    sozlesme = _etiketle("sozlesme", (giris + "\n\n" if giris else "") + "\n".join(f"{m['no']}. {m['metin']}" for m in maddeler))

    if not s["rag"]:
        cevap = llm.yapili("degerlendirme", prompt(s["dosya"]), sozlesme, Degerlendirme)
        yield {"tur": "sonuc", "surum": surum, "ozet": cevap.ozet, "maddeler": dogrula(cevap, maddeler, None)}
        return

    bilgi = llm.yapili("cikarim", prompt(s["cikarim"]), sozlesme, Bilgiler)
    if not bilgi.kira_sozlesmesi_mi:
        raise BelgeHatasi("Bu metin bir kira sözleşmesine benzemiyor. Sözleşme metnini kontrol edip yeniden dene.")
    bilgiler = bilgi.model_dump()
    yield {"tur": "cikarim", "bilgiler": bilgiler}

    cagrilar = llm.arac_sec("arac", prompt("arac.md"), _etiketle("bilgiler", json.dumps(bilgiler, ensure_ascii=False)), araclar.TANIMLAR)
    hesaplar = [{"arac": ad, "girdi": g, "sonuc": araclar.calistir(ad, g)} for ad, g in cagrilar[:6]]
    yield {"tur": "arac", "hesaplar": hesaplar}

    kaynaklar, getirilen = {}, {}
    for m in maddeler:
        bulunan = mevzuat.getir(m["metin"])
        getirilen[m["no"]] = [k["id"] for k in bulunan]
        kaynaklar |= {k["id"]: k for k in bulunan}
    yield {"tur": "getirme", "getirilen": getirilen, "kaynaklar": list(kaynaklar.values())}

    icerik = "\n\n".join([
        _etiketle("mevzuat", "\n".join(f"[{k['id']}] {k['baslik']}: {k['ozet']}" for k in kaynaklar.values())),
        _etiketle("bilgiler", json.dumps(bilgiler, ensure_ascii=False)),
        _etiketle("hesaplar", json.dumps(hesaplar, ensure_ascii=False)), sozlesme])
    cevap = llm.yapili("degerlendirme", prompt(s["dosya"]), icerik, Degerlendirme)
    yield {"tur": "sonuc", "surum": surum, "ozet": cevap.ozet, "maddeler": dogrula(cevap, maddeler, set(kaynaklar))}


def mesaj_yaz(bulgular: list[dict], llm) -> str:
    satirlar = "\n".join(f"Madde {b['no']}: {b['gerekce']} İstek: {b['oneri']} Dayanak: {', '.join(b['dayanak']) or 'yok'}" for b in bulgular)
    return llm.metin("mesaj", prompt("mesaj.md"), _etiketle("bulgular", satirlar))
