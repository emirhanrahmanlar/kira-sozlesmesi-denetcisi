"""Etiketli test sözleşmeleri."""
import json

from .ayarlar import KOK


def yukle(kume: str) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((KOK / "senaryolar" / kume).glob("*.json"))]


def metne_cevir(s: dict) -> str:
    if s["giris"]:
        return s["giris"] + "\n\n" + "\n".join(f"Madde {m['no']}. {m['metin']}" for m in s["maddeler"])
    return "\n\n".join(m["metin"] for m in s["maddeler"])   # numarasız sözleşme
