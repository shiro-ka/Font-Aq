from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"
FONTS = (
    "genjyuugothic-l/GenJyuuGothicL-Regular.ttf",
    "iosevka/Iosevka-Regular.ttf",
    "mplusrounded1c/MPLUSRounded1c-Regular.ttf",
)
OWN = "Copyright 2026 shiro-ka"


def main():
    lines = [TTFont(SRC / p, lazy=True)["name"].getDebugName(0) for p in FONTS] + [OWN]
    body = (SRC / "genjyuugothic-l/SIL_Open_Font_License_1.1.txt").read_text().replace("\r\n", "\n")
    (ROOT / "OFL.txt").write_text("\n\n".join(lines) + "\n\n" + body.rstrip("\n") + "\n")


if __name__ == "__main__":
    main()
