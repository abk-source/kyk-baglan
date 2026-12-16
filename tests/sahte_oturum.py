"""Testler için sahte requests.Session: gerçek ağa çıkmaz, verilen cevapları sırayla döner."""
from __future__ import annotations


class Cevap:
    def __init__(self, text: str = "", url: str = "", status_code: int = 200, headers: dict | None = None):
        self.text = text
        self.url = url
        self.status_code = status_code
        self.headers = headers or {}
        self.encoding = "utf-8"

    @property
    def is_redirect(self) -> bool:
        return self.status_code in (301, 302, 303, 307, 308) and "Location" in self.headers


class SahteOturum:
    """Her get/post çağrısında sıradaki cevabı döner; cevap bir istisnaysa fırlatır."""

    def __init__(self, *cevaplar):
        self.cevaplar = list(cevaplar)
        self.cagrilar: list[tuple[str, str, dict]] = []

    def _cevapla(self, yontem: str, url: str, **kw):
        self.cagrilar.append((yontem, url, kw))
        if not self.cevaplar:
            raise AssertionError(f"Beklenmeyen istek: {yontem} {url}")
        cevap = self.cevaplar.pop(0)
        if isinstance(cevap, BaseException):
            raise cevap
        return cevap

    def get(self, url, **kw):
        return self._cevapla("GET", url, **kw)

    def post(self, url, **kw):
        return self._cevapla("POST", url, **kw)

    def postlar(self):
        return [c for c in self.cagrilar if c[0] == "POST"]
