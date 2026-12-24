"""Take pictures of a real web page, with extra CSS on top. The page itself does not change."""
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

NAMES = ("chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge", "microsoft-edge")
PLACES = [
    *(Path(os.environ.get(v, "")) / p for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
      for p in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")),
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
]

NO_SCRIPTS = """<meta http-equiv="Content-Security-Policy" content="script-src 'none'; object-src 'none'; frame-src 'none'">"""


class NoPicture(Exception):
    pass


def browser() -> str:
    found = next(filter(None, map(shutil.which, NAMES)), None) or next((str(p) for p in PLACES if p.is_file()), None)
    if not found:
        raise NoPicture("Chrome or Edge is not installed.")
    return found


def run(folder: Path, name: str, *args: str) -> bytes:
    try:
        return subprocess.run(
            [browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--window-size=1280,800",
             # A separate empty profile: no sign-ins, no history, and it can run next to the user's browser.
             f"--user-data-dir={folder / name}", "--virtual-time-budget=6000", *args],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=40).stdout
    except subprocess.TimeoutExpired:
        raise NoPicture("The page took too long to load.") from None


def add_to_head(document: str, tags: str) -> str:
    found = re.search(r"<head[^>]*>", document, re.I)
    if not found:
        return f"<!DOCTYPE html>{tags}{document}"
    return document[:found.end()] + tags + document[found.end():]


def draw(documents: list[str]) -> list[bytes]:
    """Return one PNG for each HTML document. No script in a document can run."""
    with tempfile.TemporaryDirectory(prefix="youmeant-", ignore_cleanup_errors=True) as temp:
        folder = Path(temp)

        def shoot(item: tuple[int, str]) -> bytes:
            n, document = item
            copy, picture = folder / f"{n}.html", folder / f"{n}.png"
            copy.write_text(add_to_head(document, NO_SCRIPTS), encoding="utf-8")
            # The copy is a local file, so the browser would block the page's own fonts without this switch.
            run(folder, str(n), "--disable-web-security", f"--screenshot={picture}", copy.as_uri())
            if not picture.is_file():
                raise NoPicture("The browser could not take the picture.")
            return picture.read_bytes()

        with ThreadPoolExecutor(4) as pool:
            return list(pool.map(shoot, enumerate(documents)))


# shortcut: shows the first screen only, and canvas charts come out empty; use a browser driver when that matters.
def take(page: str, styles: list[str]) -> list[bytes]:
    """Return one PNG of the page for each style."""
    if urlsplit(page).scheme not in ("http", "https"):
        raise NoPicture("The page address must start with http:// or https://.")
    with tempfile.TemporaryDirectory(prefix="youmeant-", ignore_cleanup_errors=True) as temp:
        dom = run(Path(temp), "read", "--dump-dom", page).decode("utf-8", "replace")
    if "</body>" not in dom or 'id="main-frame-error"' in dom:
        raise NoPicture("The page did not open. Is it running?")
    if "<base" not in dom:
        dom = add_to_head(dom, f'<base href="{escape(page)}">')
    start, end = dom.rsplit("</body>", 1)
    return draw([f"{start}<style>{css}</style></body>{end}" for css in styles])
