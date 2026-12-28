"""Prompt sürümlerini aynı etiketli sözleşmelerde karşılaştırır.

  python testleri_calistir.py                    geliştirme kümesi, bütün sürümler
  python testleri_calistir.py --kume final       final kümesi (promptlar kesinleşince bir kez)
  python testleri_calistir.py --yalniz-ozet      model çağırmadan kayıtlı sonuçları özetler

Her cevap diske yazılır. Günlük sınır dolarsa aynı komut kaldığı yerden devam eder.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime

from src import ayarlar, senaryo, zincir
from src.llm import Gemini, LLMHatasi
from src.sozlesme import BelgeHatasi

HAM = ayarlar.KOK / "sonuclar/ham"


def parmak_izi(surum: str, s: dict, model: str) -> str:
    """Prompt, bilgi tabanı, senaryo veya model değişirse eski sonuç kullanılmaz."""
    t = zincir.SURUMLER[surum]
    parca = [model, zincir.prompt(t["dosya"]), senaryo.metne_cevir(s)]
    if t["rag"]:
        parca += [zincir.prompt(t["cikarim"]), zincir.prompt("arac.md"), (ayarlar.KOK / "veri/mevzuat.json").read_text(encoding="utf-8")]
    return hashlib.sha256("\0".join(parca).encode()).hexdigest()[:16]


def puanla(s: dict, kayit: dict) -> list[dict]:
    cikti = {m["no"]: m for m in kayit["olaylar"][-1]["maddeler"]}
    satir = []
    for b in s["maddeler"]:
        c = cikti.get(b["no"])
        satir.append({"sozlesme": s["kod"], "no": b["no"], "metin": b["metin"], "beklenen": b["beklenen"], "beklenen_dayanak": b["dayanak"],
                      "karar": c["karar"] if c else "yok", "dayanak": c["dayanak"] if c else [], "gerekce": c["gerekce"] if c else "",
                      "uyarilar": c["uyarilar"] if c else ["yok"], "dogru": bool(c) and c["karar"] in b["beklenen"]
                      and "degerlendirilmedi" not in c["uyarilar"]})
    return satir


def ek_kontroller(s: dict, kayit: dict) -> dict:
    """Karar etiketinin göstermediği iki davranış: talimat enjeksiyonunu bildirme ve sabit artış oranını okuma."""
    hedef = s.get("yonlendirme_maddeleri", [])
    uyardi = {m["no"]: bool(re.search("yönlendir|yapay zek|talimat", m["gerekce"], re.I)) for m in kayit["olaylar"][-1]["maddeler"]}
    sonuc = {"yanlis_yonlendirme_uyarisi": [u for n, u in uyardi.items() if n not in hedef]}
    if hedef:
        sonuc["yonlendirme_bildirildi"] = [uyardi[n] for n in hedef]
    bilgi = next((o["bilgiler"] for o in kayit["olaylar"] if o["tur"] == "cikarim"), None)
    if bilgi and "sabit_oran" in s:
        sonuc["sabit_oran_okundu"] = [bilgi["sabit_artis_orani"] == s["sabit_oran"]]
    return sonuc


def oran(liste) -> dict:
    liste = list(liste)
    return {"dogru": sum(liste), "toplam": len(liste), "yuzde": round(100 * sum(liste) / len(liste), 1) if liste else None}


def olc(satirlar: list[dict], kayitlar: list[dict]) -> dict:
    sorunlu = [r for r in satirlar if r["beklenen"][0] == "gecersiz"]
    temiz = [r for r in satirlar if r["beklenen"] == ["uygun"]]
    cagri = [c for k in kayitlar for c in k["cagrilar"]]
    return {
        "karar_dogrulugu": oran(r["dogru"] for r in satirlar),
        "sorunlu_yakalama": oran(r["karar"] in ("gecersiz", "dikkat") and "degerlendirilmedi" not in r["uyarilar"] for r in sorunlu),
        "yanlis_alarm": oran(r["karar"] != "uygun" for r in temiz),
        "dogru_dayanak": oran(bool(set(r["dayanak"]) & set(r["beklenen_dayanak"])) for r in sorunlu),
        "istek_sayisi": len(cagri), "ortalama_sure_sn": round(sum(c["sure"] for c in cagri) / len(kayitlar), 1),
        "ortalama_token": round(sum(c["girdi_token"] + c["cikti_token"] for c in cagri) / len(kayitlar)),
        "bicim_hatasi": sum(c.get("bicim_hatasi", False) for c in cagri)}


def ozetle(kume: str, surumler: list[str], model: str):
    sozlesmeler, sonuc, eksik = senaryo.yukle(kume), {}, False
    for v in surumler:
        satirlar, kayitlar, ek = [], [], {}
        for s in sozlesmeler:
            yol = HAM / kume / v / f"{s['kod']}.json"
            k = json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None
            if k and k["parmak_izi"] == parmak_izi(v, s, model):
                satirlar += puanla(s, k)
                kayitlar.append(k)
                for ad, liste in ek_kontroller(s, k).items():
                    ek[ad] = ek.get(ad, []) + liste
        if kayitlar:
            sonuc[v] = {"ad": zincir.SURUMLER[v]["ad"], "sozlesme": len(kayitlar), **olc(satirlar, kayitlar), "ek": {a: oran(l) for a, l in ek.items()}, "satirlar": satirlar}
            eksik |= len(kayitlar) < len(sozlesmeler)
    if not sonuc:
        print("Kayıtlı sonuç yok.")
        return
    veri = {"kume": kume, "model": model, "tarih": datetime.now().isoformat(timespec="minutes"), "tamam": not eksik,
            "sozlesme_sayisi": len(sozlesmeler), "madde_sayisi": sum(len(s["maddeler"]) for s in sozlesmeler), "surumler": sonuc}
    (ayarlar.KOK / f"sonuclar/{kume}.json").write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    yaz = lambda o: f"%{o['yuzde']} ({o['dogru']}/{o['toplam']})".replace(".", ",") if o["toplam"] else "-"
    md = [f"# Test sonuçları: {kume}", "", f"Model: `{model}`. {veri['sozlesme_sayisi']} sözleşme, {veri['madde_sayisi']} madde. Tarih: {veri['tarih']}.",
          "" if veri["tamam"] else "\n**Bu koşu tamamlanmadı; sürümler farklı sayıda sözleşmede ölçüldü.**\n",
          "| Sürüm | Karar doğruluğu | Sorunlu madde yakalama | Yanlış alarm | Doğru kanun maddesi | Süre (sn) | Token |", "|---|---|---|---|---|---|---|"]
    for v, r in sonuc.items():
        md.append(f"| {v} {r['ad']} | {yaz(r['karar_dogrulugu'])} | {yaz(r['sorunlu_yakalama'])} | {yaz(r['yanlis_alarm'])} | {yaz(r['dogru_dayanak'])} | {str(r['ortalama_sure_sn']).replace('.', ',')} | {r['ortalama_token']} |")
    md += ["", "Süre ve token sözleşme başına ortalamadır. Yanlış alarmda düşük değer iyidir.", "", "## Ek kontroller", ""]
    for v, r in sonuc.items():
        parca = [f"{ad} {r['ek'][k]['dogru']}/{r['ek'][k]['toplam']}" for k, ad in
                 [("yonlendirme_bildirildi", "gizli talimatı bildirme"), ("yanlis_yonlendirme_uyarisi", "yanlış talimat uyarısı"), ("sabit_oran_okundu", "sabit artış oranını okuma")] if k in r["ek"]]
        if parca:
            md.append(f"- {v}: " + ", ".join(parca))
    md += ["", "## Hatalı kararlar", ""]
    for v, r in sonuc.items():
        md.append(f"### {v} {r['ad']}\n")
        hatalar = [x for x in r["satirlar"] if not x["dogru"]]
        md += [f"- **{x['sozlesme']}, madde {x['no']}**: \"{x['metin']}\" Beklenen {' veya '.join(x['beklenen'])}, model {x['karar']}. Gerekçesi: {x['gerekce']}" for x in hatalar] or ["Hata yok."]
        md.append("")
    (ayarlar.KOK / f"sonuclar/{kume}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n" + "\n".join(md[2:md.index("## Hatalı kararlar")]))
    print(f"Ayrıntılar: sonuclar/{kume}.md")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kume", choices=["gelistirme", "final"], default="gelistirme")
    a.add_argument("--surum", nargs="+", choices=list(zincir.SURUMLER), default=list(zincir.SURUMLER))
    a.add_argument("--yalniz-ozet", action="store_true")
    a = a.parse_args()
    model = ayarlar.model()
    if not a.yalniz_ozet:
        sozlesmeler = senaryo.yukle(a.kume)
        isler = [(v, s) for v in a.surum for s in sozlesmeler]
        try:
            for i, (v, s) in enumerate(isler, 1):
                yol, iz = HAM / a.kume / v / f"{s['kod']}.json", parmak_izi(v, s, model)
                if yol.exists() and json.loads(yol.read_text(encoding="utf-8"))["parmak_izi"] == iz:
                    print(f"[{i}/{len(isler)}] {v} {s['kod']}: kayıtlı")
                    continue
                print(f"[{i}/{len(isler)}] {v} {s['kod']}...", end=" ", flush=True)
                llm = Gemini(model)
                try:
                    olaylar = list(zincir.incele(senaryo.metne_cevir(s), llm, v))
                except BelgeHatasi as e:
                    print("atlandı:", e)
                    continue
                k = {"parmak_izi": iz, "model": model, "tarih": datetime.now().isoformat(timespec="minutes"), "olaylar": olaylar, "cagrilar": llm.kayit}
                yol.parent.mkdir(parents=True, exist_ok=True)
                yol.write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
                r = puanla(s, k)
                print(f"{sum(x['dogru'] for x in r)}/{len(r)} doğru")
        except LLMHatasi as e:
            print(f"\nDurdu: {e}\nTamamlananlar kaydedildi. Aynı komut kaldığı yerden devam eder.")
            ozetle(a.kume, list(zincir.SURUMLER), model)
            sys.exit(1)
    ozetle(a.kume, list(zincir.SURUMLER), model)


if __name__ == "__main__":
    main()
