"""Google Cloud Translation Basic v2 text adapter."""
import html
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class GoogleTranslate:
    timeout = 15
    def __init__(self, api_key: str):
        self.api_key = api_key.strip()
        if not self.api_key:
            raise ValueError("Google Cloud Translation API key is required.")

    def translate(self, text: str, final: bool = False) -> str:
        if not text.strip():
            return ""
        body = json.dumps({"q": text, "source": "en", "target": "fa", "format": "text"},
                          ensure_ascii=False).encode("utf-8")
        request = Request("https://translation.googleapis.com/language/translate/v2",
                          data=body, headers={"Content-Type": "application/json; charset=utf-8",
                                              "X-Goog-Api-Key": self.api_key}, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
            return html.unescape(result["data"]["translations"][0]["translatedText"]).strip()
        except HTTPError as exc:
            raise RuntimeError(f"Google Translation returned HTTP {exc.code}. Check the API key, billing and quota.") from None
        except (URLError, TimeoutError):
            raise RuntimeError("Cannot reach Google Translation. Check the internet connection.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise RuntimeError("Unexpected Google Translation response.") from None

    def close(self):
        pass
