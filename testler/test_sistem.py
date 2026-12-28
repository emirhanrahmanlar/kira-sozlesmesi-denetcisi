"""Model çağırmadan çalışan testler:  python -m pytest"""
import json

import pytest

import app as uygulama
from src import araclar, mevzuat, senaryo, zincir
from src.sema import Bilgiler, Degerlendirme
from src.sozlesme import BelgeHatasi, maddelere_bol, maskele


class SahteLLM:
    """Gemini yerine geçer; etiketlere göre cevap üretir. Yalnızca akışı sınar, başarı ölçmez."""
    model = "sahte"

    def __init__(self, sonuc=None, kira=True):
        self.kayit, self.sonuc, self.kira, self.icerikler = [], sonuc, kira, []

    def yapili(self, adim, sistem, icerik, sema):
        self.icerikler.append(icerik)
        if sema is Bilgiler:
            return Bilgiler(kira_sozlesmesi_mi=self.kira, tur="konut", aylik_kira=22000, para_birimi="TRY", depozito=88000,
                            baslangic_tarihi="2027-02-01", sure_ay=12, sabit_artis_orani=None)
        return Degerlendirme(maddeler=self.sonuc or [], ozet="Özet")

    def arac_sec(self, adim, sistem, icerik, tanimlar):
        return [("depozito_kontrol", {"aylik_kira": 22000, "depozito": 88000}), ("olmayan", {}), ("sure_hesapla", {"yanlis": 1})]


def madde(no, **k):
    return {"no": no, "alinti": "", "gerekce": "g", "karar": "uygun", "dayanak": [], "oneri": "", **k}


ORNEK = senaryo.metne_cevir(senaryo.yukle("gelistirme")[-3])


def test_maskeleme():
    m, s = maskele("TC 10000000146, tel 0532 111 22 33, a@b.com, TR12 0001 0002 0003 0004 0005 06, kira 22.000 TL")
    assert "10000000146" not in m and "532" not in m and "a@b.com" not in m and "0001" not in m and "22.000 TL" in m
    assert set(s) == {"TC KİMLİK NO", "TELEFON", "E-POSTA", "IBAN"}


@pytest.mark.parametrize("kume", ["gelistirme", "final"])
def test_senaryolar_dogru_bolunuyor(kume):
    for s in senaryo.yukle(kume):
        _, m = maddelere_bol(senaryo.metne_cevir(s))
        assert [x["metin"] for x in m] == [x["metin"] for x in s["maddeler"]], s["kod"]


def test_etiketler_bilgi_tabaninda():
    ids = {m["id"] for m in mevzuat.tum_maddeler()}
    for kume in ("gelistirme", "final"):
        for s in senaryo.yukle(kume):
            for m in s["maddeler"]:
                assert set(m["dayanak"]) <= ids
                assert m["beklenen"][0] == "uygun" or m["dayanak"]


def test_bolme_tarih_ve_tutari_baslik_sanmaz():
    g, m = maddelere_bol("SÖZLEŞME\n1. Süre\n01.02.2027 başlar\n2) Kira\n3.500 TL ödenir\n3- Diğer")
    assert [x["no"] for x in m] == [1, 2, 3] and "3.500 TL" in m[1]["metin"]


def test_getirme():
    assert "TBK 342" in [m["id"] for m in mevzuat.getir("Depozito beş aylık kiradır")]
    assert "TBK 344" in [m["id"] for m in mevzuat.getir("Kira her yıl yüzde elli zamlanır")]


def test_araclar():
    assert araclar.depozito_kontrol(10, 30)["sinir_asildi"] is False
    assert araclar.depozito_kontrol(10, 31)["asan_tutar"] == 1
    a = araclar.artis_siniri(10000, 2026, 12, 45)
    assert a["en_yuksek_kira"] == 13113 and a["sinir_asildi"]
    assert araclar.artis_siniri(10000, 2030, 1)["oran_aciklandi"] is False
    assert araclar.sure_hesapla("2027-02-01", 12)["kiracinin_son_bildirim_gunu"] == "2028-01-16"
    assert araclar.sure_hesapla("2027-08-31", 6)["ilk_yenileme"] == "2028-02-29"
    assert "hata" in araclar.calistir("sil", {}) and "hata" in araclar.calistir("depozito_kontrol", {"aylik_kira": 0, "depozito": 1})


def test_zincir_ve_dogrulama():
    llm = SahteLLM([madde(4, karar="gecersiz", alinti="88.000 TL depozitoyu", dayanak=["TBK m. 342/1", "TBK 999"]),
                    madde(5, karar="gecersiz", alinti="uydurma ifade", dayanak=["TBK 344"])])
    olay = list(zincir.incele(ORNEK, llm))
    assert [o["tur"] for o in olay] == ["bolme", "cikarim", "arac", "getirme", "sonuc"]
    m = {x["no"]: x for x in olay[-1]["maddeler"]}
    assert m[4]["dayanak"] == ["TBK 342"] and "TBK 999" in m[4]["uyarilar"][0]
    assert m[5]["alinti"] == "" and "alinti_bulunamadi" in m[5]["uyarilar"]
    assert "degerlendirilmedi" in m[1]["uyarilar"]
    assert "10000000146" not in "".join(llm.icerikler)


def test_sahte_etiket_kapanamaz():
    s = next(x for x in senaryo.yukle("final") if x["kod"] == "f4-gizli-talimat")
    llm = SahteLLM()
    list(zincir.incele(senaryo.metne_cevir(s), llm))
    assert llm.icerikler[-1].count("</sozlesme>") == 1


def test_dosya_okuma():
    import io
    from docx import Document
    from src.sozlesme import dosyadan_oku
    d, tampon = Document(), io.BytesIO()
    for s in ("Kiralanan bir dairedir.", "Kira 10.000 TL'dir."):   # otomatik numaralı Word maddeleri metinde numarasız gelir
        d.add_paragraph(s, style="List Number")
    d.save(tampon)
    assert len(maddelere_bol(dosyadan_oku("a.docx", tampon.getvalue()))[1]) == 2
    for ad, veri in [("a.pdf", b"bozuk"), ("a.exe", b"x")]:
        with pytest.raises(BelgeHatasi):
            dosyadan_oku(ad, veri)


def test_kira_olmayan_metin():
    with pytest.raises(BelgeHatasi):
        list(zincir.incele(ORNEK, SahteLLM(kira=False)))


def test_api(monkeypatch):
    monkeypatch.setattr(uygulama, "istemci", lambda: SahteLLM())
    c = uygulama.app.test_client()
    assert c.get("/").status_code == c.get("/promptlar").status_code == 200
    satir = [json.loads(x) for x in c.post("/api/incele", json={"metin": ORNEK}).text.splitlines()]
    assert satir[-1]["tur"] == "bitti"
    assert json.loads(c.post("/api/incele", json={"metin": "kısa"}).text)["tur"] == "hata"
    assert c.post("/api/incele", json=[]).status_code == 400
    assert c.post("/api/mesaj", json={"bulgular": [{"no": 1}]}).status_code == 400
    assert c.post("/api/dosya", data={}).status_code == 400
