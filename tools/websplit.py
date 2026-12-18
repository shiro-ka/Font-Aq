import argparse
import re
from multiprocessing import Pool
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FAMILY = "Font Aq UI"
PS = "FontAqUI"
WEIGHTS = {"Regular": 400, "Medium": 500, "Bold": 700}


def parse(r):
    s = set()
    for p in r.split(","):
        p = p.strip()[2:]
        if "-" in p:
            a, b = p.split("-")
            s.update(range(int(a, 16), int(b, 16) + 1))
        else:
            s.add(int(p, 16))
    return s


def job(a):
    src, out, w, i, cps = a
    f = TTFont(src / f"{PS}-{w}.ttf")
    cps = sorted(set(cps) & set(f.getBestCmap()))
    if not cps:
        return (w, i, None)
    o = subset.Options()
    o.flavor = "woff2"
    o.layout_features = ["*"]
    o.name_IDs = ["*"]
    o.notdef_outline = True
    o.hinting = False
    s = subset.Subsetter(o)
    s.populate(unicodes=cps)
    s.subset(f)
    f.flavor = "woff2"
    f.save(out / f"{PS}-{w}.{i}.woff2")
    return (w, i, cps)


def rng(cps):
    out = []
    a = b = None
    for c in cps:
        if a is None:
            a = b = c
        elif c == b + 1:
            b = c
        else:
            out.append((a, b))
            a = b = c
    out.append((a, b))
    return ",".join(f"U+{x:x}" if x == y else f"U+{x:x}-{y:x}" for x, y in out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--css", type=Path, default=ROOT / "sources/zen-maru-gothic.css")
    ap.add_argument("--src", type=Path, default=ROOT / "out")
    ap.add_argument("--out", type=Path, default=ROOT / "out/web")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sets = [parse(r) for r in re.findall(r"unicode-range:\s*([^;]+);", a.css.read_text())]
    allc = set(TTFont(a.src / f"{PS}-Regular.ttf").getBestCmap())
    rest = allc - set().union(*sets)
    sets.append(rest)
    jobs = [(a.src, a.out, w, i, s) for w in WEIGHTS for i, s in enumerate(sets)]
    with Pool(4) as p:
        res = p.map(job, jobs)
    css = []
    for w, i, cps in res:
        if cps is None:
            continue
        css.append(
            f"@font-face{{font-family:'{FAMILY}';font-style:normal;font-weight:{WEIGHTS[w]};font-display:swap;"
            f"src:url(./{PS}-{w}.{i}.woff2) format('woff2');unicode-range:{rng(cps)};}}"
        )
    (a.out / "font-aq-ui.css").write_text("\n".join(css) + "\n")
    print("files", sum(1 for r in res if r[2]), "rest", len(rest))


if __name__ == "__main__":
    main()
