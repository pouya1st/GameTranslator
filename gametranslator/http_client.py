"""Small HTTP helpers for desktop downloads and release checks."""
import os
import shutil
import subprocess
from urllib.request import Request, urlopen


class DownloadCancelled(Exception):
    pass


def fetch_file(url, target, cancelled=lambda: False):
    curl = shutil.which("curl.exe") if os.name == "nt" else None
    if curl:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        process = subprocess.Popen(
            [curl, "--location", "--fail", "--silent", "--show-error", "--retry", "2",
             "--connect-timeout", "15", "--max-time", "600", "--output", str(target), url],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=flags)
        while True:
            try:
                _, error = process.communicate(timeout=.2)
                break
            except subprocess.TimeoutExpired:
                if cancelled():
                    process.terminate()
                    process.communicate()
                    raise DownloadCancelled()
        if process.returncode:
            raise OSError(error.decode("utf-8", errors="replace").strip() or "Download failed")
        return
    with urlopen(Request(url, headers={"User-Agent": "GameTranslator"}), timeout=60) as response:
        with target.open("wb") as stream:
            while chunk := response.read(1024 * 1024):
                if cancelled():
                    raise DownloadCancelled()
                stream.write(chunk)


def fetch_json(url):
    import json
    curl = shutil.which("curl.exe") if os.name == "nt" else None
    if curl:
        result = subprocess.run(
            [curl, "--location", "--fail", "--silent", "--show-error", "--max-time", "20",
             "--header", "Accept: application/vnd.github+json", "--user-agent", "GameTranslator", url],
            capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(result.stdout)
    with urlopen(Request(url, headers={"Accept": "application/vnd.github+json",
                                        "User-Agent": "GameTranslator"}), timeout=15) as response:
        return json.load(response)
