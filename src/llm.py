"""Gemini istemcisi: hız sınırı, yeniden deneme ve çağrı kaydı tek yerde."""
import re
import threading
import time

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from . import ayarlar


class LLMHatasi(RuntimeError):
    """Kullanıcıya gösterilebilecek model hatası."""


_kilit = threading.Lock()
_cagrilar: list[float] = []


def _sira_bekle():
    """Son 60 saniyedeki istek sayısını GEMINI_RPM altında tutar."""
    with _kilit:
        while True:
            simdi = time.monotonic()
            _cagrilar[:] = [t for t in _cagrilar if simdi - t < 60]
            if len(_cagrilar) < ayarlar.dakikalik_sinir():
                _cagrilar.append(simdi)
                return
            time.sleep(60 - (simdi - _cagrilar[0]) + 0.1)


class Gemini:
    def __init__(self, model: str | None = None):
        if not ayarlar.anahtar():
            raise LLMHatasi("Gemini API anahtarı bulunamadı. .env dosyasına GEMINI_API_KEY satırını ekle.")
        self.model = model or ayarlar.model()
        self.istemci = genai.Client(api_key=ayarlar.anahtar(), http_options=types.HttpOptions(api_version="v1beta", timeout=120_000))
        self.kayit: list[dict] = []

    def _gonder(self, adim: str, sistem: str, icerik: str, **ayar):
        config = types.GenerateContentConfig(system_instruction=sistem, temperature=0.0, max_output_tokens=16_000, **ayar)
        for deneme in range(5):
            _sira_bekle()
            bas = time.monotonic()
            try:
                c = self.istemci.models.generate_content(model=self.model, contents=icerik, config=config)
            except errors.APIError as e:
                mesaj = str(e)
                if e.code == 429 and re.search(r"PerDay|per day", mesaj, re.I):
                    raise LLMHatasi("Günlük ücretsiz istek sınırı doldu. Sınır Türkiye saatiyle yaklaşık 10.00-11.00'de sıfırlanır.") from e
                if e.code in (429, 500, 502, 503, 504) and deneme < 4:
                    m = re.search(r"retry(?:Delay\W+| in )(\d+)", mesaj)
                    time.sleep(min(60, int(m.group(1)) + 1 if m else 5 * 2 ** deneme))
                    continue
                if e.code in (400, 401, 403) and re.search(r"api.?key|permission", mesaj, re.I):
                    raise LLMHatasi("API anahtarı geçersiz veya yetkisiz. .env dosyasındaki anahtarı kontrol et.") from e
                if e.code == 404:
                    raise LLMHatasi(f"'{self.model}' modeli bu anahtarla kullanılamıyor. python kontrol.py komutunu çalıştır.") from e
                raise LLMHatasi(f"Gemini hata verdi ({e.code}). Biraz sonra yeniden dene.") from e
            except Exception as e:   # ağ hatası, zaman aşımı
                if deneme < 2:
                    time.sleep(3)
                    continue
                raise LLMHatasi("Gemini'ye bağlanılamadı. İnternet bağlantını kontrol et.") from e
            k = c.usage_metadata
            self.kayit.append({"adim": adim, "sure": round(time.monotonic() - bas, 2),
                               "girdi_token": (k and k.prompt_token_count) or 0,
                               "cikti_token": ((k and k.candidates_token_count) or 0) + ((k and k.thoughts_token_count) or 0)})
            return c

    def yapili(self, adim: str, sistem: str, icerik: str, sema: type[BaseModel]):
        """Şemaya uygun JSON ister. Cevap şemaya uymazsa bir kez daha dener."""
        for deneme in range(2):
            c = self._gonder(adim, sistem, icerik, response_mime_type="application/json",
                             response_json_schema=sema.model_json_schema())
            try:
                return sema.model_validate_json(c.text or "")
            except ValidationError as e:
                self.kayit[-1]["bicim_hatasi"] = True
                hata = e
        raise LLMHatasi("Model beklenen biçimde cevap vermedi. Yeniden dene.") from hata

    def arac_sec(self, adim: str, sistem: str, icerik: str, tanimlar: list[dict]) -> list[tuple[str, dict]]:
        c = self._gonder(adim, sistem, icerik, tools=[types.Tool(function_declarations=tanimlar)],
                         automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        return [(f.name, dict(f.args or {})) for f in (c.function_calls or [])]

    def metin(self, adim: str, sistem: str, icerik: str) -> str:
        c = self._gonder(adim, sistem, icerik)
        if not (c.text or "").strip():
            raise LLMHatasi("Model boş cevap döndürdü. Yeniden dene.")
        return c.text.strip()
