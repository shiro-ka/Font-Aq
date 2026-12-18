import math
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

MINANG = 35


def unit(dx, dy):
    l = math.hypot(dx, dy)
    return (dx / l, dy / l, l) if l else (0, 0, 0)


def round_corners(f, R):
    glyf = f["glyf"]
    n_round = 0
    for name in f.getGlyphOrder():
        g = glyf[name]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        coords = list(g.coordinates)
        flags = list(g.flags)
        ends = g.endPtsOfContours
        nc, nf, ne, start = [], [], [], 0
        for e in ends:
            pts = coords[start:e + 1]
            fl = [x & 1 for x in flags[start:e + 1]]
            n = len(pts)
            for i in range(n):
                p = pts[i]
                if not fl[i] or n < 3:
                    nc.append(p)
                    nf.append(fl[i])
                    continue
                a = pts[i - 1]
                b = pts[(i + 1) % n]
                ux, uy, la = unit(p[0] - a[0], p[1] - a[1])
                vx, vy, lb = unit(b[0] - p[0], b[1] - p[1])
                if not la or not lb:
                    nc.append(p)
                    nf.append(1)
                    continue
                ang = math.degrees(math.acos(max(-1, min(1, ux * vx + uy * vy))))
                if ang < MINANG:
                    nc.append(p)
                    nf.append(1)
                    continue
                ca = la * (0.5 if fl[i - 1] else 0.33)
                cb = lb * (0.5 if fl[(i + 1) % n] else 0.33)
                r = min(R, ca, cb)
                if r < 2:
                    nc.append(p)
                    nf.append(1)
                    continue
                nc += [(p[0] - ux * r, p[1] - uy * r), p, (p[0] + vx * r, p[1] + vy * r)]
                nf += [1, 0, 1]
                n_round += 1
            ne.append(len(nc) - 1)
            start = e + 1
        g.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y in nc])
        g.flags = bytearray(nf)
        g.endPtsOfContours = ne
        if hasattr(g, "program"):
            g.program = type(g.program)()
            g.program.fromBytecode(b"")
        g.recalcBounds(glyf)
    for t in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
        if t in f:
            del f[t]
    return n_round


if __name__ == "__main__":
    f = TTFont(sys.argv[1])
    print("rounded corners:", round_corners(f, float(sys.argv[3])))
    f.save(sys.argv[2])
