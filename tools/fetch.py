import hashlib
import io
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"

IOSEVKA = "https://github.com/be5invis/Iosevka/releases/download/v34.9.2/PkgTTF-Unhinted-Iosevka-34.9.2.zip"
MPLUS = "https://raw.githubusercontent.com/google/fonts/bc0a790ea62a542b47a4ba2478249c0625057ae4/ofl/mplusrounded1c/MPLUSRounded1c-{}.ttf"
GENJYUU = "https://ftp.iij.ad.jp/pub/osdn.jp/users/8/8643/genjyuugothic-l-20150607.zip"
ZEN_CSS = "https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic&display=swap"
UA = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"

FILES = {
    "iosevka/Iosevka-Regular.ttf": "a1c6847bcde8",
    "iosevka/Iosevka-Medium.ttf": "72aee32ffd9b",
    "iosevka/Iosevka-Bold.ttf": "6418d2a1ab15",
    "iosevka/Iosevka-Extended.ttf": "2aa93f62e265",
    "iosevka/Iosevka-ExtendedMedium.ttf": "7510602248ab",
    "iosevka/Iosevka-ExtendedBold.ttf": "d91822cb0c54",
    "mplusrounded1c/MPLUSRounded1c-Regular.ttf": "fd003ca21668",
    "mplusrounded1c/MPLUSRounded1c-Medium.ttf": "8c4bf1b2b3ec",
    "mplusrounded1c/MPLUSRounded1c-Bold.ttf": "c698330e24aa",
    "genjyuugothic-l/GenJyuuGothicL-Regular.ttf": None,
    "genjyuugothic-l/GenJyuuGothicL-Medium.ttf": None,
    "genjyuugothic-l/GenJyuuGothicL-Bold.ttf": None,
    "genjyuugothic-l/SIL_Open_Font_License_1.1.txt": None,
}
GENJYUU_ZIP = "d2fccec29023"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req) as r:
        return r.read()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(rel, data):
    p = SRC / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    want = FILES.get(rel)
    if want and not sha(data).startswith(want):
        sys.exit(f"sha256 mismatch: {rel}")
    p.write_bytes(data)
    print(rel)


def have(rel):
    p = SRC / rel
    if not p.exists():
        return False
    want = FILES.get(rel)
    return want is None or sha(p.read_bytes()).startswith(want)


def main():
    ios = [k for k in FILES if k.startswith("iosevka/")]
    if not all(have(k) for k in ios):
        z = zipfile.ZipFile(io.BytesIO(get(IOSEVKA)))
        for k in ios:
            write(k, z.read(Path(k).name))
    for w in ("Regular", "Medium", "Bold"):
        k = f"mplusrounded1c/MPLUSRounded1c-{w}.ttf"
        if not have(k):
            write(k, get(MPLUS.format(w)))
    gj = [k for k in FILES if k.startswith("genjyuugothic-l/")]
    if not all(have(k) for k in gj):
        data = get(GENJYUU)
        if not sha(data).startswith(GENJYUU_ZIP):
            sys.exit("sha256 mismatch: genjyuugothic-l zip")
        z = zipfile.ZipFile(io.BytesIO(data))
        for k in gj:
            write(k, z.read(Path(k).name))
    k = "zen-maru-gothic.css"
    if not (SRC / k).exists():
        css = get(ZEN_CSS).decode()
        if not re.search(r"unicode-range", css):
            sys.exit("no unicode-range in Zen Maru Gothic CSS")
        write(k, css.encode())


if __name__ == "__main__":
    main()
