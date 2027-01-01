"""Optional Google web translation adapter. These endpoints are unofficial."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class WebTranslationError(RuntimeError):
    pass


class GoogleWeb:
    timeout = 12
    def translate(self, text: str, final: bool = False) -> str:
        if not text.strip():
            return ""
        if len(text) > 4999:
            raise WebTranslationError("Google Web text limit exceeded.")
        params = urlencode({"client": "dict-chrome-ex", "sl": "en", "tl": "fa"})
        request = Request("https://translate.googleapis.com/translate_a/t?" + params,
                          data=urlencode({"q": text}).encode("utf-8"), method="POST")
        try:
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    payload = json.load(response)
                item = payload[0]
                result = item[0] if isinstance(item, list) else item
            except HTTPError as exc:
                if exc.code not in (429, 503):
                    raise
                params = urlencode({"client": "gtx", "dt": "t", "dj": "1", "sl": "en", "tl": "fa"})
                fallback = Request("https://translate.googleapis.com/translate_a/single?" + params,
                                   data=urlencode({"q": text}).encode("utf-8"), method="POST")
                with urlopen(fallback, timeout=self.timeout) as response:
                    payload = json.load(response)
                result = "".join(item["trans"] for item in payload["sentences"])
            if not isinstance(result, str) or not result.strip():
                raise ValueError("Empty translation")
            return result.strip()
        except HTTPError as exc:
            raise WebTranslationError(f"Google Web returned HTTP {exc.code}.") from None
        except (URLError, TimeoutError):
            raise WebTranslationError("Cannot reach Google Web translation.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise WebTranslationError("Google Web returned an unexpected response.") from None

    def close(self):
        pass
