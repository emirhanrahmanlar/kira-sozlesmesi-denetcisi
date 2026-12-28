# Kira Sözleşmesi Denetçisi

Prompt Engineering dersi dönem projesi. Emirhan Rahmanlar, 1306230077.

Kiracı sözleşme metnini yapıştırır veya PDF, DOCX, TXT olarak yükler. Uygulama her maddeyi Türk Borçlar Kanunu ile karşılaştırır, kanuna aykırı görünen ifadeleri sözleşmenin üzerinde işaretler, dayandığı kanun maddesini gösterir ve ev sahibine gönderilecek mesajı yazar.

**Problem:** Kiracılar çoğu zaman sözleşmeyi hukukçuya göstermeden imzalar. Üç aylık kirayı aşan depozito, TÜFE sınırını aşan artış veya imza sırasında alınan tahliye taahhüdü gibi maddelerin kanunla çeliştiğini fark etmezler.

![Örnek inceleme sonucu](rapor/gorseller/sonuc.png)

Ayrıntılı anlatım: [proje raporu](rapor/rapor.pdf)

## Nasıl çalışır?

| Adım | Ne yapar | Kim yapar |
|---|---|---|
| 1. Maskeleme | T.C. kimlik no, IBAN, telefon ve e-postayı siler | Kod |
| 2. Bölme | Metni maddelere ayırır | Kod |
| 3. Bilgi çıkarma | Kira, depozito, süre, tarih | Gemini, structured output |
| 4. Hesap | Depozito sınırı, artış sınırı, bildirim tarihi | Gemini aracı seçer, kod hesaplar |
| 5. Getirme | Her madde için ilgili 4 kanun maddesi | Kod, BM25 |
| 6. Değerlendirme | Karar, alıntı, gerekçe, dayanak, öneri | Gemini |
| 7. Doğrulama | Uydurma alıntıyı ve kaynak dışı kanun maddesini ayıklar | Kod |

## Kullanılan Prompt Engineering teknikleri

| Teknik | Nerede |
|---|---|
| Zero-shot | `promptlar/v1_sifir_ornek.md`, karşılaştırma tabanı |
| Role prompting ve açık kurallar | `promptlar/v2_rol_ve_kurallar.md` |
| Few-shot | `promptlar/v3_ornekli.md`, her karar türü için bir örnek |
| RAG | `src/mevzuat.py`, `veri/mevzuat.json` |
| Tool calling | `src/araclar.py`, `promptlar/arac.md` |
| Prompt chaining | `src/zincir.py` |
| Structured output | `src/sema.py`; gerekçe karardan önce yazdırılır |
| Hata analiziyle iyileştirme | `promptlar/v5_iyilestirilmis.md`, `promptlar/cikarim_v2.md` |
| Prompt injection savunması | Veri etiketleri, v5'in 8. kuralı, kodla doğrulama ve iki saldırı senaryosu |

## Sonuçlar

Final kümesi (6 sözleşme, 49 madde), model `gemini-3.5-flash-lite`. Promptlar bu kümeye bakılarak düzeltilmedi.

| Sürüm | Karar doğruluğu | Yanlış alarm (düşük iyi) | Doğru kanun maddesi |
|---|---|---|---|
| v1 Zero-shot | %89,8 (44/49) | %15,2 (5/33) | %80,0 (12/15) |
| v2 Rol + kurallar | %85,7 (42/49) | %9,1 (3/33) | %80,0 (12/15) |
| v3 Few-shot | %95,9 (47/49) | %3,0 (1/33) | %80,0 (12/15) |
| v4 RAG + araçlar + zincir | %100,0 (49/49) | %0,0 (0/33) | %100,0 (15/15) |
| **v5 Hata analiziyle iyileştirilmiş** | %100,0 (49/49) | %0,0 (0/33) | %100,0 (15/15) |

Geliştirme kümesinin sonuçları, bütün hatalı kararlar ve ham model cevapları `sonuclar/` klasöründedir. v5'in bilinen bir hatası: geliştirme kümesindeki gizli talimat içermeyen 46 maddenin birinde yanlışlıkla gizli talimat uyarısı verdi.

![Prompt sürümlerinin karşılaştırması](rapor/gorseller/testler.png)

## Kurulum

**Windows:** `baslat.bat` dosyasına çift tıkla. İlk açılışta kurulumu yapar, sonra uygulamayı tarayıcıda açar. Örnek sözleşmelerin kayıtlı sonuçları API anahtarı olmadan görülebilir.

**Elle kurulum:**

Python 3.10 veya üstü gerekir. Ücretsiz anahtar: https://aistudio.google.com/apikey

```
python -m venv .venv
.venv\Scripts\activate          (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          (macOS/Linux: cp .env.example .env)
```

`.env` dosyasında `GEMINI_API_KEY=` satırını doldur. Sonra:

```
python kontrol.py               anahtarı dener, çalışan modeli seçer
python app.py                   http://127.0.0.1:5000
```

## Testler

```
python -m pytest                          kod testleri, anahtar gerekmez
python testleri_calistir.py               prompt sürümlerini geliştirme kümesinde karşılaştırır
python testleri_calistir.py --kume final  promptlar kesinleştikten sonra final kümesi
```

Test kümeleri `senaryolar/` klasöründedir: 5 geliştirme sözleşmesi (47 madde) ve 6 final sözleşmesi (49 madde). Sözleşmeler kurgudur. Promptlar yalnızca geliştirme kümesine bakılarak iyileştirilir. Sonuçlar ve model cevaplarının tamamı `sonuclar/` klasörüne yazılır.

## Sınırlar

- Hukuki danışmanlık değildir. Bilgi tabanı 40 kayıttan oluşur; Yargıtay kararlarını taramaz.
- `veri/mevzuat.json` kanunun özetidir, birebir metni değildir. Her kayıtta resmî metnin bağlantısı vardır.
- Beklenen kararlar kanun metnine göre hazırlanmıştır, bir hukukçu tarafından onaylanmamıştır.
- TÜFE tablosu Aralık 2026'ya kadardır. Sonraki dönemler için uygulama oran uydurmaz, bilinmediğini söyler.

## Klasörler

| Yol | İçerik |
|---|---|
| `promptlar/` | Kullanılan bütün promptlar |
| `src/` | Zincir, RAG, araçlar, Gemini istemcisi |
| `senaryolar/` | Etiketli test sözleşmeleri |
| `sonuclar/` | Test tabloları ve ham model cevapları |
| `rapor/` | Proje raporu ve ekran görüntüleri |
| `testler/` | Kod testleri |

## Üretken yapay zekâ kullanımı

Kod, promptlar, test sözleşmeleri ve rapor Anthropic Claude yardımıyla hazırlandı. Yazı tiplerinin lisansları `static/fonts/LISANSLAR.txt` dosyasındadır.
