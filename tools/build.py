import argparse
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from roundcorner import round_corners

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources"

FAMILY = "Font Aq UI"
PS = "FontAqUI"
VERSION = 0.1
WEIGHTS = ("Regular", "Medium", "Bold")
RADIUS = {"Regular": 30, "Medium": 35, "Bold": 43}
IOSEVKA = {
    "Regular": ("Iosevka-Regular", "Iosevka-Extended"),
    "Medium": ("Iosevka-Medium", "Iosevka-ExtendedMedium"),
    "Bold": ("Iosevka-Bold", "Iosevka-ExtendedBold"),
}
STYLISTIC_SET = "ss04"
LATIN_NARROW = 0.5
LATIN_WIDE = 0.6
SPACE = 0.25
WIDE = set("ABCDEFGHKLMNOPQRSTUVWXYZmw0123456789")
KANA_ADVANCE = 0.9
KANA_SCALE = 0.95
KANA = [chr(c) for c in range(0x3041, 0x3097)] + [chr(c) for c in range(0x30A1, 0x30FB)] + ["ー"]
CREDITS = (("iosevka/Iosevka-Regular.ttf", "Iosevka"), ("mplusrounded1c/MPLUSRounded1c-Regular.ttf", "M PLUS Rounded 1c"))


def ssmap(f, tag):
    m = {}
    g = f["GSUB"].table
    for fr in g.FeatureList.FeatureRecord:
        if fr.FeatureTag != tag:
            continue
        for i in fr.Feature.LookupListIndex:
            L = g.LookupList.Lookup[i]
            for st in L.SubTable:
                if L.LookupType == 7:
                    st = st.ExtSubTable
                if st.LookupType == 2:
                    for k, v in st.mapping.items():
                        if len(v) == 1:
                            m[k] = v[0]
                elif st.LookupType == 1:
                    m.update(st.mapping)
    return m


def build(weight, out, kana_advance=KANA_ADVANCE, kana_scale=KANA_SCALE):
    base = TTFont(SRC / f"genjyuugothic-l/GenJyuuGothicL-{weight}.ttf")
    U = base["head"].unitsPerEm
    cmb = base.getBestCmap()

    def put(name, srcfont, srcname, adv_ratio, s=1.0):
        gs = srcfont.getGlyphSet()
        k = U / srcfont["head"].unitsPerEm
        adv = round(adv_ratio * U)
        old = srcfont["hmtx"][srcname][0] * k
        o2 = srcfont["OS/2"]
        cy = (o2.sTypoAscender + o2.sTypoDescender) / 2 * k
        tx = adv / 2 - s * old / 2
        ty = cy * (1 - s)
        r = DecomposingRecordingPen(gs)
        gs[srcname].draw(r)
        p = TTGlyphPen(None)
        r.replay(TransformPen(p, (k * s, 0, 0, k * s, tx, ty)))
        g = p.glyph()
        base["glyf"][name] = g
        g.recalcBounds(base["glyf"])
        base["hmtx"][name] = (adv, g.xMin if g.numberOfContours else 0)
        return g.numberOfContours and (g.xMin < 0 or g.xMax > adv)

    over = []
    narrow, wide = (TTFont(SRC / f"iosevka/{n}.ttf") for n in IOSEVKA[weight])
    for f in (narrow, wide):
        round_corners(f, RADIUS[weight])
    mn, mw = ssmap(narrow, STYLISTIC_SET), ssmap(wide, STYLISTIC_SET)
    cn, cw = narrow.getBestCmap(), wide.getBestCmap()
    for c in range(0x20, 0x7F):
        ch = chr(c)
        if ch in WIDE:
            f, n, w = wide, mw.get(cw[c], cw[c]), LATIN_WIDE
        else:
            f, n, w = narrow, mn.get(cn[c], cn[c]), LATIN_NARROW
        if ch == " ":
            w = SPACE
        if put(cmb[c], f, n, w):
            over.append(ch)

    fm = TTFont(SRC / f"mplusrounded1c/MPLUSRounded1c-{weight}.ttf")
    cmm = fm.getBestCmap()
    for ch in KANA:
        if ord(ch) in cmb and ord(ch) in cmm:
            if put(cmb[ord(ch)], fm, cmm[ord(ch)], kana_advance, kana_scale):
                over.append(ch)

    del base["GPOS"]
    if "GDEF" in base:
        del base["GDEF"]

    nm = base["name"]
    credits = [nm.getDebugName(0) or ""]
    for path, label in CREDITS:
        credits.append(f"{TTFont(SRC / path, lazy=True)['name'].getDebugName(0)} ({label})")
    ribbi = weight in ("Regular", "Bold")
    vals = {
        0: "\n".join(credits),
        1: FAMILY if ribbi else f"{FAMILY} {weight}",
        2: weight if ribbi else "Regular",
        3: f"{VERSION};{PS}-{weight}",
        4: f"{FAMILY} {weight}",
        5: f"Version {VERSION} (draft)",
        6: f"{PS}-{weight}",
        13: nm.getDebugName(13),
        14: nm.getDebugName(14),
        16: FAMILY,
        17: weight,
    }
    nm.names = []
    for i, v in vals.items():
        if v:
            nm.setName(v, i, 3, 1, 0x409)
            nm.setName(v, i, 1, 0, 0)
    base["post"].isFixedPitch = 0
    base["OS/2"].recalcAvgCharWidth(base)
    base["head"].fontRevision = VERSION
    out.parent.mkdir(parents=True, exist_ok=True)
    base.save(out)
    print(out.name, "over:", "".join(over) or "none")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("weights", nargs="*", choices=(*WEIGHTS, []))
    ap.add_argument("--out", type=Path, default=ROOT / "out")
    ap.add_argument("--kana-advance", type=float, default=KANA_ADVANCE)
    ap.add_argument("--kana-scale", type=float, default=KANA_SCALE)
    a = ap.parse_args()
    for w in a.weights or WEIGHTS:
        build(w, a.out / f"{PS}-{w}.ttf", a.kana_advance, a.kana_scale)


if __name__ == "__main__":
    main()
