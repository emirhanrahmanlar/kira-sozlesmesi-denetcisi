"""Sözleşme metnini okur, kişisel verileri maskeler ve maddelere böler. Burada LLM kullanılmaz."""
import io
import re

MASKELER = [
    ("IBAN", re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.I)),
    ("E-POSTA", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("TELEFON", re.compile(r"(?<!\d)(?:\+?90[\s-]?|0)?\(?5\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")),
    ("TC KİMLİK NO", re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")),
]
BASLIK = re.compile(r"^[ \t]*(?:madde[ \t]*)?(\d{1,2})[ \t]*(?:[.)\-–—:])[ \t]*(?=\S)(?!\d)", re.I | re.M)


class BelgeHatasi(ValueError):
    """Kullanıcıya gösterilebilecek belge hatası."""


def maskele(metin: str) -> tuple[str, dict]:
    """Kimlik ve iletişim numaraları modele gönderilmeden önce burada silinir."""
    sayilar = {}
    for ad, kalip in MASKELER:
        metin, n = kalip.subn(f"[{ad}]", metin)
        if n:
            sayilar[ad] = n
    return metin, sayilar


def dosyadan_oku(ad: str, veri: bytes) -> str:
    uzanti = ad.lower().rsplit(".", 1)[-1]
    try:
        if uzanti == "txt":
            try:
                return veri.decode("utf-8-sig")
            except UnicodeDecodeError:
                return veri.decode("cp1254")
        if uzanti == "pdf":
            from pypdf import PdfReader
            metin = "\n".join(s.extract_text() or "" for s in PdfReader(io.BytesIO(veri)).pages)
            if len(metin.strip()) < 80:
                raise BelgeHatasi("Bu PDF taranmış görünüyor, içinden metin okunamadı. Metni kopyalayıp yapıştır.")
            return metin
        if uzanti == "docx":
            from docx import Document
            satirlar = []
            for b in Document(io.BytesIO(veri)).iter_inner_content():   # paragraflar ve tablolar, belge sırasıyla
                satirlar += [b.text] if hasattr(b, "text") else [" ".join(dict.fromkeys(h.text for h in r.cells)) for r in b.rows]
            return "\n\n".join(satirlar)
    except BelgeHatasi:
        raise
    except Exception as e:
        raise BelgeHatasi("Dosya okunamadı. Bozuk veya şifreli olabilir; metni yapıştırmayı dene.") from e
    raise BelgeHatasi("Yalnızca PDF, DOCX ve TXT dosyaları okunabilir.")


def maddelere_bol(metin: str) -> tuple[str, list[dict]]:
    """(giriş bölümü, [{no, metin}]) döndürür. Numaralar artan sırada değilse o satır başlık sayılmaz."""
    metin = metin.replace("\r\n", "\n").strip()
    basliklar, onceki = [], 0
    for m in BASLIK.finditer(metin):
        no = int(m.group(1))
        if no == onceki + 1:
            basliklar.append((no, m.start(), m.end()))
            onceki = no
    if len(basliklar) >= 2:
        sonlar = [b[1] for b in basliklar[1:]] + [len(metin)]
        maddeler = [{"no": no, "metin": re.sub(r"\s+", " ", metin[bas:son]).strip()}
                    for (no, _, bas), son in zip(basliklar, sonlar)]
        return metin[:basliklar[0][1]].strip(), maddeler
    # Numarasız sözleşme: her paragraf bir madde
    paragraflar = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", metin)]
    if len([p for p in paragraflar if p]) < 2:   # PDF'lerde boş satır kaybolabilir: nokta + satır sonu
        paragraflar = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"(?<=\.)[ \t]*\n", metin)]
    return "", [{"no": i, "metin": p} for i, p in enumerate((p for p in paragraflar if p), 1)]
