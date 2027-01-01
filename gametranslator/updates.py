"""Read GitHub releases without installing or executing anything."""
import re
from .http_client import fetch_json

VERSION = "0.3.0"
REPOSITORY = "https://github.com/pouya1st/GameTranslator"
RELEASES_API = "https://api.github.com/repos/pouya1st/GameTranslator/releases?per_page=20"


def version_key(tag):
    match = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:-(alpha|beta|rc)(?:\.(\d+))?)?", tag)
    if not match:
        return None
    major, minor, patch, stage, number = match.groups()
    return (int(major), int(minor), int(patch or 0),
            {"alpha": 0, "beta": 1, "rc": 2, None: 3}[stage], int(number or 0))


def newest_release(releases, current=VERSION):
    current_key = version_key(current)
    candidates = [(version_key(item.get("tag_name", "")), item) for item in releases
                  if not item.get("draft") and
                  (current_key[3] != 3 or not item.get("prerelease", False))]
    if current_key[3] == 3:
        candidates = [(key, item) for key, item in candidates if key and key[3] == 3]
    candidates = [(key, item) for key, item in candidates if key and key > current_key]
    return max(candidates, key=lambda pair: pair[0])[1] if candidates else None


def check_updates():
    return newest_release(fetch_json(RELEASES_API))
