"""Kurulum kontrolü: anahtarı dener, çalışan ilk modeli bulup .env dosyasına yazar."""
import re
import sys

from src import araclar, ayarlar
from src.llm import Gemini, LLMHatasi
from src.sema import Bilgiler


def main():
    if not ayarlar.anahtar():
        sys.exit("Anahtar yok. .env.example dosyasını .env adıyla kopyala ve GEMINI_API_KEY satırını doldur.")
    adaylar = list(dict.fromkeys([ayarlar.model(), *ayarlar.MODEL_ADAYLARI]))
    for model in adaylar:
        try:
            print(f"{model} deneniyor...", end=" ", flush=True)
            llm = Gemini(model)
            b = llm.yapili("kontrol", "Sözleşmedeki bilgileri çıkar.", "Ev kira sözleşmesi. Aylık kira 10.000 TL, depozito 20.000 TL.", Bilgiler)
            c = llm.arac_sec("kontrol", "Uygun aracı çağır.", "Aylık kira 10000, depozito 20000. Depozitoyu kontrol et.", araclar.TANIMLAR)
            if b.aylik_kira != 10000 or not c:
                print("cevap verdi ama şemayı veya araçları doğru kullanmadı.")
                continue
        except LLMHatasi as e:
            print("olmadı:", e)
            if "anahtarı geçersiz" in str(e):
                sys.exit(1)
            continue
        env = ayarlar.KOK / ".env"
        metin = env.read_text(encoding="utf-8") if env.exists() else ""
        satir = f"GEMINI_MODEL={model}"
        metin = re.sub(r"^GEMINI_MODEL=.*$", satir, metin, flags=re.M) if re.search(r"^GEMINI_MODEL=", metin, re.M) else metin.rstrip() + "\n" + satir + "\n"
        env.write_text(metin, encoding="utf-8")
        print("çalışıyor.")
        print(f"\nHazır. Kullanılacak model: {model}")
        return
    sys.exit("\nHiçbir model çalışmadı. Yukarıdaki mesajları kontrol et.")


if __name__ == "__main__":
    main()
