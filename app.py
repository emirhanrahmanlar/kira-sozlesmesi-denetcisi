"""Kira Sözleşmesi Denetçisi web uygulaması.  python app.py  ->  http://127.0.0.1:5000"""
import json
import logging
import sys
import threading
import webbrowser

from flask import Flask, Response, jsonify, render_template, request

from src import ayarlar, mevzuat, senaryo, zincir
from src.llm import Gemini, LLMHatasi
from src.sozlesme import BelgeHatasi, dosyadan_oku

app = Flask(__name__)
app.json.ensure_ascii = False
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
ORNEKLER = ["ogrenci-evi", "kafe-dukkan", "temiz-konut"]


def istemci():
    return Gemini()


def kayitli(kod: str) -> dict | None:
    yol = ayarlar.KOK / f"sonuclar/ham/gelistirme/{zincir.UYGULAMA_SURUMU}/{kod}.json"
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None


@app.get("/")
def anasayfa():
    hepsi = {s["kod"]: s for s in senaryo.yukle("gelistirme")}
    ornekler = [{"ad": hepsi[k]["ad"], "metin": senaryo.metne_cevir(hepsi[k]), "kayit": kayitli(k)} for k in ORNEKLER]
    return render_template("index.html", ornekler=ornekler, anahtar=bool(ayarlar.anahtar()))


@app.post("/api/dosya")
def dosya():
    d = request.files.get("dosya")
    if not d or not d.filename:
        return jsonify(hata="Bir dosya seç."), 400
    try:
        return jsonify(metin=dosyadan_oku(d.filename, d.read()))
    except BelgeHatasi as e:
        return jsonify(hata=str(e)), 400


@app.post("/api/incele")
def incele():
    veri = request.get_json(silent=True)
    metin = veri.get("metin") if isinstance(veri, dict) else None
    if not isinstance(metin, str):
        return jsonify(hata="Sözleşme metni gerekli."), 400

    def akis():
        """Her adım bittiğinde bir JSON satırı gönderir."""
        try:
            llm = istemci()
            for olay in zincir.incele(metin, llm):
                yield json.dumps(olay, ensure_ascii=False) + "\n"
            yield json.dumps({"tur": "bitti", "model": llm.model, "cagrilar": llm.kayit}, ensure_ascii=False) + "\n"
        except (BelgeHatasi, LLMHatasi) as e:
            yield json.dumps({"tur": "hata", "hata": str(e)}, ensure_ascii=False) + "\n"
        except Exception:
            logging.exception("İnceleme hatası")
            yield json.dumps({"tur": "hata", "hata": "Beklenmeyen bir hata oldu. Terminaldeki kayda bak."}, ensure_ascii=False) + "\n"

    return Response(akis(), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no"})


@app.post("/api/mesaj")
def mesaj():
    veri = request.get_json(silent=True)
    ham = veri.get("bulgular") if isinstance(veri, dict) else None
    try:
        izinli = {m["id"] for m in mevzuat.tum_maddeler()}
        bulgular = [{"no": int(b["no"]), "gerekce": str(b["gerekce"])[:600], "oneri": str(b["oneri"])[:400],
                     "dayanak": [d for d in b["dayanak"] if d in izinli]} for b in ham[:ayarlar.EN_COK_MADDE]]
    except (TypeError, KeyError, ValueError):
        return jsonify(hata="Bulgular okunamadı."), 400
    if not bulgular:
        return jsonify(hata="Mesaja eklenecek sorunlu madde yok."), 400
    try:
        return jsonify(mesaj=zincir.mesaj_yaz(bulgular, istemci()))
    except LLMHatasi as e:
        return jsonify(hata=str(e)), 503


@app.get("/promptlar")
def promptlar():
    surumler = [{"kod": k, "ad": s["ad"], "metin": zincir.prompt(s["dosya"])} for k, s in zincir.SURUMLER.items()]
    diger = [{"ad": ad, "metin": zincir.prompt(d)} for ad, d in
             [("Bilgi çıkarma", zincir.SURUMLER[zincir.UYGULAMA_SURUMU]["cikarim"]), ("Araç seçme", "arac.md"), ("Ev sahibine mesaj", "mesaj.md")]]
    sonuclar = []
    for kume, ad in [("gelistirme", "Geliştirme kümesi"), ("final", "Final kümesi")]:
        yol = ayarlar.KOK / f"sonuclar/{kume}.json"
        if yol.exists():
            sonuclar.append({"ad": ad, **json.loads(yol.read_text(encoding="utf-8"))})
    return render_template("promptlar.html", surumler=surumler, diger=diger, sonuclar=sonuclar, uygulama=zincir.UYGULAMA_SURUMU)


@app.errorhandler(413)
def buyuk(_):
    return jsonify(hata="Dosya çok büyük. En fazla 3 MB yüklenebilir."), 413


if __name__ == "__main__":
    if "--tarayici" in sys.argv:   # baslat.bat bunu kullanır
        threading.Timer(1.5, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
