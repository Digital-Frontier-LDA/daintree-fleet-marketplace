#!/usr/bin/env python3
"""Generate art/social-preview.png, the image GitHub shows when the catalog repo is shared.

Inputs:
  - catalog.json, agents/src/         the plugin count, and each plugin's icon in catalog order
  - art/src/df-mark.png               the Digital Frontier mark, on the image's background colour
  - art/src/Inter-*-ascii.ttf         Inter, cut to ASCII (SIL OFL 1.1, see Inter-OFL.txt)
Output:
  - art/social-preview.png            1280x640, everything inside the central 1200x560

    python3 tools/gen_social_preview.py

GitHub has no API to set the image: after a merge that changes it, the owner uploads it under
Settings → Social preview.

The same inputs give the same bytes on every machine. So this uses only the standard library
(Python 3.11+): no SVG renderer, no system font, and its own PNG compression, because zlib's output
differs between builds. Shapes are sampled on a 16x16 grid per pixel in integers. An icon that uses
SVG this does not know stops it: a wrong picture is worse than none.
"""
import math
import pathlib
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # python -I leaves it out
import gen_readme as readme  # noqa: E402

SRC_DIR = readme.REPO_ROOT / "art" / "src"
OUT = readme.REPO_ROOT / "art" / "social-preview.png"

W, H = 1280, 640
MARGIN = 40                      # GitHub may crop outside this
BG = "#0d0d0d"
LEFT, RIGHT = 80, 1200           # the content's edges
TITLE = "Daintree Harness Catalog"
TILE, GAP, TILE_Y = 62, 8.53, 493    # 16 tiles fill the row; more tiles shrink to fit it


def subtitle(n):
    return f"{n} coding-agent plugin{'s' * (n != 1)} for Daintree, one click to install"


# ---------------------------------------------------------------- shapes
# A shape is {row: bits}: SS rows per pixel, SS bits per pixel in a row, bit 0 at the left edge.
SS = 16
FIX = 256   # fixed-point steps per sample
FULL = (1 << (W * SS)) - 1


def fill(polygons, evenodd=False):
    """The shape inside closed polygons of (x, y) pixels."""
    crossings = {}
    for poly in polygons:
        pts = [(round(x * SS * FIX), round(y * SS * FIX)) for x, y in poly]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if y0 == y1:
                continue
            step = 1 if y1 > y0 else -1
            lo, hi = min(y0, y1), max(y0, y1)
            half = FIX // 2   # samples are at the centre of their row and column
            for row in range(max(0, -((half - lo) // FIX)), min(H * SS, -((half - hi) // FIX))):
                x = x0 + (x1 - x0) * (row * FIX + half - y0) // (y1 - y0)
                crossings.setdefault(row, []).append((min(W * SS, max(0, -((half - x) // FIX))), step))
    shape = {}
    for row, xs in crossings.items():
        xs.sort()
        bits = wind = 0
        for (x, step), (end, _) in zip(xs, xs[1:]):
            wind += step
            if end > x and (wind & 1 if evenodd else wind):
                bits |= (1 << end) - (1 << x)
        if bits:
            shape[row] = bits
    return shape


def union(a, b):
    return {row: a.get(row, 0) | b.get(row, 0) for row in a.keys() | b.keys()}


def common(a, b):
    return {row: a[row] & b[row] for row in a.keys() & b.keys()}


def minus(a, b):
    return {row: bits & ~b.get(row, 0) for row, bits in a.items()}


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


class Image:
    def __init__(self):
        self.rows = [bytearray(bytes(rgb(BG)) * W) for _ in range(H)]

    def paint(self, shape, color):
        ink, width = rgb(color), W * SS // 8
        for y in {row // SS for row in shape}:
            lines = [shape[r].to_bytes(width, "little") for r in range(y * SS, y * SS + SS) if shape.get(r)]
            if not lines:
                continue
            every = 0
            for r in range(y * SS, y * SS + SS):
                every |= shape.get(r, 0)
            row = self.rows[y]
            for x in range((every & -every).bit_length() // SS - 1, every.bit_length() // SS + 1):
                if not 0 <= x < W:
                    continue
                n = sum(b[2 * x].bit_count() + b[2 * x + 1].bit_count() for b in lines)
                if n:
                    for c in range(3):
                        i = 3 * x + c
                        row[i] = (row[i] * (SS * SS - n) + ink[c] * n + SS * SS // 2) // (SS * SS)

    def paste(self, pixels, x, y):
        for dy, line in enumerate(pixels):
            self.rows[y + dy][3 * x:3 * x + len(line)] = line


def box(x, y, w, h, r=0.0):
    """A rectangle with corner radius r, as a polygon."""
    if not r:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    pts = []
    for cx, cy, start in ((x + w - r, y + r, 3), (x + w - r, y + h - r, 0), (x + r, y + h - r, 1), (x + r, y + r, 2)):
        for i in range(17):
            a = (start + i / 16) * math.pi / 2
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- icons: the SVG the plugins use
SVG = "{http://www.w3.org/2000/svg}"
# attributes that do not change a mark's outline, and those read below
IGNORED = {"id", "color", "version", "stroke-miterlimit", "clip-rule", "maskUnits", "overflow", "role",
           "aria-label", "aria-hidden", "focusable", "class"}
KNOWN = {"fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule", "transform", "clip-path",
         "mask", "x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "d", "points", "viewBox", "x1", "y1",
         "x2", "y2", "preserveAspectRatio", "opacity", "fill-opacity", "stroke-opacity", "style"}
INHERITED = ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule")


def times(m, n):
    """The matrix that applies n, then m; a matrix is SVG's (a, b, c, d, e, f)."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def apply(m, pts):
    a, b, c, d, e, f = m
    return [(a * x + c * y + e, b * x + d * y + f) for x, y in pts]


NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


class Icon:
    """Draws the outline of one agent's mark: what is opaque in it, whatever its colours."""

    def __init__(self, agent):
        self.name = agent["domain"]
        self.root = ET.fromstring(agent["icon"].encode("utf-8"))
        self.ids = {el.get("id"): el for el in self.root.iter() if el.get("id")}
        for el in self.root.iter(SVG + "stop"):
            if re.search(r"stop-opacity\s*[:=]\s*(?!1(?:\.0*)?\s*(?:;|$))", el.get("style", "")) \
                    or float(el.get("stop-opacity", 1)) != 1:
                self.stop("a see-through gradient")

    def stop(self, what):
        raise SystemExit(f"{self.name}: the icon has {what}, which tools/gen_social_preview.py cannot draw")

    def draw(self, x, y, size):
        return self.viewport(self.root, (1, 0, 0, 1, 0, 0), (x, y, size, size), {})

    def viewport(self, el, m, frame, style):
        """An <svg>: its viewBox fitted to the middle of the frame and clipped to it."""
        x, y, w, h = frame
        clip = fill([apply(m, box(x, y, w, h))])
        if (el.get("preserveAspectRatio") or "xMidYMid meet") not in ("xMidYMid meet", "xMidYMid"):
            self.stop("a preserveAspectRatio")
        if el.get("viewBox"):
            vx, vy, vw, vh = map(float, NUMBER.findall(el.get("viewBox")))
            k = min(w / vw, h / vh)
            x, y = x + (w - vw * k) / 2 - vx * k, y + (h - vh * k) / 2 - vy * k
            m = times(m, (k, 0, 0, k, x, y))
        else:
            m = times(m, (1, 0, 0, 1, x, y))
        return common(self.children(el, m, style), clip)

    def children(self, el, m, style):
        shape = {}
        style = self.style(el, style)
        for child in el:
            shape = union(shape, self.element(child, m, style))
        return shape

    def style(self, el, inherited):
        own = dict(el.attrib)
        for part in own.pop("style", "").split(";"):
            if part.strip():
                key, _, value = part.partition(":")
                own[key.strip()] = value.strip()
        for key, value in own.items():
            if key not in KNOWN | IGNORED and not key.startswith("{"):
                self.stop(f"the attribute {key}")
            if key.endswith("opacity") and float(value) != 1:
                self.stop("a see-through part")
        return {**inherited, **{k: own[k] for k in INHERITED if k in own}}

    def element(self, el, m, style, clipping=False):
        if not isinstance(el.tag, str):   # a comment
            return {}
        tag = el.tag.removeprefix(SVG)
        if tag in ("title", "desc", "defs", "metadata", "linearGradient", "radialGradient", "clipPath", "mask"):
            return {}
        m = times(m, self.transform(el.get("transform", "")))
        num = lambda key, default=0.0: float(el.get(key, default))
        if tag == "svg":
            size = [float(el.get(k, "0").removesuffix("px")) for k in ("width", "height")]
            shape = self.viewport(el, m, (num("x"), num("y"), *size), style)
        elif tag == "g":
            shape = self.children(el, m, style)
        else:
            style = self.style(el, style)
            if tag == "path":
                lines = self.path(el.get("d", ""))
            elif tag == "rect":
                r = num("rx", el.get("ry", 0))
                if num("ry", r) != r:
                    self.stop("an elliptic corner")
                w, h = num("width"), num("height")
                lines = [(box(num("x"), num("y"), w, h, min(r, w / 2, h / 2)), True)]
            elif tag in ("circle", "ellipse"):
                rx, ry = (num("r"), num("r")) if tag == "circle" else (num("rx"), num("ry"))
                lines = [([(num("cx") + rx * math.cos(i * math.pi / 48), num("cy") + ry * math.sin(i * math.pi / 48))
                           for i in range(96)], True)]
            elif tag in ("polygon", "polyline"):
                v = list(map(float, NUMBER.findall(el.get("points", ""))))
                lines = [(list(zip(v[::2], v[1::2])), tag == "polygon")]
            elif tag == "line":
                lines = [([(num("x1"), num("y1")), (num("x2"), num("y2"))], False)]
            else:
                self.stop(f"a <{tag}>")
            shape = {}
            if clipping or style.get("fill", "black") not in ("none", "transparent"):
                rule = el.get("clip-rule", "nonzero") if clipping else style.get("fill-rule", "nonzero")
                shape = fill([apply(m, pts) for pts, _ in lines], rule == "evenodd")
            if not clipping and style.get("stroke", "none") not in ("none", "transparent"):
                shape = union(shape, self.stroke(lines, m, style))
        return self.cut(el, m, shape)

    def cut(self, el, m, shape):
        """Apply the element's clip-path and mask."""
        for key, tag in (("clip-path", "clipPath"), ("mask", "mask")):
            if el.get(key, "none") == "none":
                continue
            ref = re.fullmatch(r"url\(#([^)]+)\)", el.get(key))
            by = self.ids.get(ref[1]) if ref else None
            if by is None or by.tag != SVG + tag:
                self.stop(f"a broken {key}")
            if {by.get(k, "userSpaceOnUse") for k in ("clipPathUnits", "maskContentUnits")} != {"userSpaceOnUse"} \
                    or by.get("transform") or by.get("clip-path"):
                self.stop(f"a complex {key}")
            keep = {}
            for child in by:
                if tag == "clipPath":
                    keep = union(keep, self.element(child, m, {}, clipping=True))
                    continue
                color = child.get("fill", "").lower()
                if color in ("#fff", "#ffffff", "white"):
                    keep = union(keep, self.element(child, m, {}))
                elif color in ("#000", "#000000", "black"):
                    keep = minus(keep, self.element(child, m, {}))
                else:
                    self.stop("a mask that is not black and white")
            shape = common(shape, keep)
        return shape

    def transform(self, text):
        m = (1, 0, 0, 1, 0, 0)
        for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
            v = list(map(float, NUMBER.findall(args)))
            if name == "matrix":
                n = tuple(v)
            elif name == "translate":
                n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
            elif name == "scale":
                n = (v[0], 0, 0, v[-1], 0, 0)
            elif name == "rotate":
                c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
                cx, cy = v[1:] or (0, 0)
                n = (c, s, -s, c, cx - c * cx + s * cy, cy - s * cx - c * cy)
            else:
                self.stop(f"the transform {name}")
            m = times(m, n)
        return m

    def stroke(self, lines, m, style):
        """Each segment's rectangle, plus the joins and caps."""
        half = float(style.get("stroke-width", 1)) / 2
        cap, join = style.get("stroke-linecap", "butt"), style.get("stroke-linejoin", "miter")
        shape = {}

        def add(pts):
            nonlocal shape
            shape = union(shape, fill([apply(m, pts)]))

        def dot(p):
            add([(p[0] + half * math.cos(i * math.pi / 16), p[1] + half * math.sin(i * math.pi / 16))
                 for i in range(32)])

        for pts, closed in lines:
            pts = [p for i, p in enumerate(pts) if not i or p != pts[i - 1]]
            if closed and len(pts) > 1 and pts[0] == pts[-1]:
                pts.pop()
            if len(pts) < 2:
                if pts and cap == "round":
                    dot(pts[0])
                continue
            segments = list(zip(pts, pts[1:] + pts[:1] if closed else pts[1:]))
            units = []
            for i, ((x0, y0), (x1, y1)) in enumerate(segments):
                n = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
                ux, uy = (x1 - x0) / n * half, (y1 - y0) / n * half
                units.append((ux, uy))
                if cap == "square" and not closed:
                    if i == 0:
                        x0, y0 = x0 - ux, y0 - uy
                    if i == len(segments) - 1:
                        x1, y1 = x1 + ux, y1 + uy
                add([(x0 - uy, y0 + ux), (x1 - uy, y1 + ux), (x1 + uy, y1 - ux), (x0 + uy, y0 - ux)])
            for i in range(0 if closed else 1, len(segments)):
                (x, y), (ax, ay), (bx, by) = segments[i][0], units[i - 1], units[i]
                turn = ax * by - ay * bx
                if join == "round":
                    dot((x, y))
                elif turn:
                    side = -1 if turn > 0 else 1   # the outside of the bend
                    a, b = (x - side * ay, y + side * ax), (x - side * by, y + side * bx)
                    k = 1 + (ax * bx + ay * by) / half ** 2   # 2 / k is the miter ratio squared
                    tip = []
                    if join == "miter" and k > 2 / 16:
                        mx, my = (a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y
                        tip = [(x + mx * 2 / k, y + my * 2 / k)]
                    add([(x, y), a, *tip, b])
            if cap == "round" and not closed:
                dot(pts[0])
                dot(pts[-1])
        return shape

    def path(self, d):
        """[(points, closed)] of path data, curves as short lines."""
        tokens = re.findall(rf"[A-Za-z]|{NUMBER.pattern}", d)
        out, pts, i = [], [], 0
        x = y = sx = sy = 0.0
        cmd = last = ""
        ctrl = (0.0, 0.0)

        def take(kinds):
            """The command's arguments; an arc's flags may be written without a space after them."""
            nonlocal i
            args = []
            for kind in kinds:
                if i >= len(tokens) or tokens[i].isalpha():
                    self.stop("broken path data")
                t = tokens[i]
                if kind == "f" and len(t) > 1:
                    tokens[i], t = t[1:], t[0]
                else:
                    i += 1
                args.append(float(t))
            return args

        while i < len(tokens):
            if tokens[i].isalpha():
                cmd = tokens[i]
                i += 1
            elif cmd in "Zz":
                self.stop("broken path data")
            up, rel = cmd.upper(), cmd.islower()
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if up == "Z":
                if pts:
                    out.append((pts, True))
                pts, x, y = [], sx, sy
            elif up == "M":
                if pts:
                    out.append((pts, False))
                a, b = take("nn")
                x, y = sx, sy = a + ox, b + oy
                pts, cmd = [(x, y)], "l" if rel else "L"
            else:
                pts = pts or [(x, y)]
                if up == "L":
                    a, b = take("nn")
                    x, y = a + ox, b + oy
                    pts.append((x, y))
                elif up == "H":
                    x = take("n")[0] + ox
                    pts.append((x, y))
                elif up == "V":
                    y = take("n")[0] + oy
                    pts.append((x, y))
                elif up in ("C", "S"):
                    if up == "C":
                        a, b = take("nn")
                        c1 = a + ox, b + oy
                    else:
                        c1 = (2 * x - ctrl[0], 2 * y - ctrl[1]) if last in ("C", "S") else (x, y)
                    a, b, c, e = take("nnnn")
                    ctrl, end = (a + ox, b + oy), (c + ox, e + oy)
                    pts += bezier((x, y), c1, ctrl, end)
                    x, y = end
                elif up in ("Q", "T"):
                    if up == "Q":
                        a, b = take("nn")
                        ctrl = a + ox, b + oy
                    else:
                        ctrl = (2 * x - ctrl[0], 2 * y - ctrl[1]) if last in ("Q", "T") else (x, y)
                    a, b = take("nn")
                    end = a + ox, b + oy
                    pts += bezier((x, y), ctrl, end)
                    x, y = end
                elif up == "A":
                    rx, ry, turn, large, sweep, a, b = take("nnnffnn")
                    end = a + ox, b + oy
                    pts += arc((x, y), rx, ry, turn, large, sweep, end)
                    x, y = end
                else:
                    self.stop(f"the path command {cmd}")
            last = up
        if pts:
            out.append((pts, False))
        return out


def bezier(*p, steps=12):
    """The points after p[0] on a quadratic or cubic curve."""
    out = []
    for i in range(1, steps + 1):
        q, t = p, i / steps
        while len(q) > 1:
            q = [(a + (c - a) * t, b + (d - b) * t) for (a, b), (c, d) in zip(q, q[1:])]
        out.append(q[0])
    return out


def arc(start, rx, ry, turn, large, sweep, end):
    """The points after start on an SVG elliptic arc (SVG 1.1, F.6.5)."""
    (x0, y0), (x1, y1), rx, ry = start, end, abs(rx), abs(ry)
    if start == end:
        return []
    if not rx or not ry:
        return [end]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    dx, dy = (x0 - x1) / 2, (y0 - y1) / 2
    px, py = c * dx + s * dy, c * dy - s * dx
    grow = (px / rx) ** 2 + (py / ry) ** 2
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    q = (rx * py) ** 2 + (ry * px) ** 2
    k = math.sqrt(max(0, (rx * ry) ** 2 - q) / q) * (-1 if large == sweep else 1)
    cx, cy = k * rx * py / ry, -k * ry * px / rx
    a0 = math.atan2((py - cy) / ry, (px - cx) / rx)
    da = math.atan2((-py - cy) / ry, (-px - cx) / rx) - a0
    if sweep and da < 0:
        da += 2 * math.pi
    elif not sweep and da > 0:
        da -= 2 * math.pi
    n = max(4, math.ceil(abs(da) / (math.pi / 24)))
    mx, my = (x0 + x1) / 2 + c * cx - s * cy, (y0 + y1) / 2 + s * cx + c * cy
    pts = []
    for i in range(1, n):
        u, v = rx * math.cos(a0 + da * i / n), ry * math.sin(a0 + da * i / n)
        pts.append((mx + c * u - s * v, my + s * u + c * v))
    return pts + [end]


# ---------------------------------------------------------------- text
class Font:
    """The parts of a TrueType file that set a line of ASCII: outlines, widths and pair kerning."""

    def __init__(self, path):
        self.data = data = path.read_bytes()
        self.at = {}
        for i in range(struct.unpack_from(">H", data, 4)[0]):
            tag, _, offset, _ = struct.unpack_from(">4sLLL", data, 12 + 16 * i)
            self.at[tag.decode()] = offset
        self.em = self.u16("head", 18)
        long = self.u16("head", 50)
        n = self.u16("maxp", 4)
        loca = struct.unpack_from(f">{n + 1}{'L' if long else 'H'}", data, self.at["loca"])
        self.loca = [v * (1 if long else 2) for v in loca]
        wide = self.u16("hhea", 34)
        self.width = [self.u16("hmtx", 4 * min(g, wide - 1)) for g in range(n)]
        self.glyph = self.cmap()
        t = self.at["kern"]   # one format 0 subtable
        pairs = struct.unpack_from(">H", data, t + 10)[0]
        self.kern = {(a, b): v for a, b, v in struct.iter_unpack(">HHh", data[t + 18:t + 18 + 6 * pairs])}

    def u16(self, table, offset):
        return struct.unpack_from(">H", self.data, self.at[table] + offset)[0]

    def cmap(self):
        data, t = self.data, self.at["cmap"]
        for i in range(self.u16("cmap", 2)):
            s = t + struct.unpack_from(">L", data, t + 8 + 8 * i)[0]
            if struct.unpack_from(">H", data, s)[0] == 4:
                break
        else:
            raise SystemExit("the font has no format 4 cmap")
        k = struct.unpack_from(">H", data, s + 6)[0] // 2
        out = {}
        for j in range(k):
            end, start, delta, skip = (struct.unpack_from(">H", data, s + o + 2 * j)[0]
                                       for o in (14, 16 + 2 * k, 16 + 4 * k, 16 + 6 * k))
            for c in range(start, min(end, 126) + 1):
                g = c if not skip else struct.unpack_from(
                    ">H", data, s + 16 + 6 * k + 2 * j + skip + 2 * (c - start))[0]
                out[chr(c)] = (g + delta) & 0xffff
        return out

    def contours(self, g):
        """[[(x, y, on the curve)]] of a glyph, in font units."""
        data, p = self.data, self.at["glyf"] + self.loca[g]
        if self.loca[g] == self.loca[g + 1]:
            return []
        n = struct.unpack_from(">h", data, p)[0]
        p += 10
        if n < 0:   # composite
            out, more = [], True
            while more:
                flags, part = struct.unpack_from(">HH", data, p)
                if flags & 0xc8 or not flags & 2:   # scaled, or placed by points
                    raise SystemExit("the font has a scaled composite glyph")
                dx, dy = struct.unpack_from(">hh" if flags & 1 else ">bb", data, p + 4)
                p += 8 if flags & 1 else 6
                out += [[(x + dx, y + dy, on) for x, y, on in c] for c in self.contours(part)]
                more = flags & 0x20
            return out
        ends = struct.unpack_from(f">{n}H", data, p)
        p += 2 * n
        p += 2 + struct.unpack_from(">H", data, p)[0]   # hinting
        flags = []
        while len(flags) <= ends[-1]:
            f = data[p]
            p += 1
            again = 0
            if f & 8:
                again = data[p]
                p += 1
            flags += [f] * (again + 1)
        axes = []
        for short, same in ((2, 16), (4, 32)):
            v, vs = 0, []
            for f in flags:
                if f & short:
                    v += data[p] if f & same else -data[p]
                    p += 1
                elif not f & same:
                    v += struct.unpack_from(">h", data, p)[0]
                    p += 2
                vs.append(v)
            axes.append(vs)
        pts = [(x, y, f & 1) for x, y, f in zip(*axes, flags)]
        return [pts[a:b + 1] for a, b in zip([0, *(e + 1 for e in ends)], ends)]

    def text(self, s, x, baseline, size, tracking=0.0):
        """(the shape of the line, its end); tracking is in pixels per letter."""
        k, polygons, prev = size / self.em, [], None
        for ch in s:
            g = self.glyph[ch]
            x += self.kern.get((prev, g), 0) * k
            for contour in self.contours(g):
                poly = []
                pts = [(x + a * k, baseline - b * k, on) for a, b, on in contour]
                full = []   # with the implied points between two control points
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    full.append(a)
                    if not a[2] and not b[2]:
                        full.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 1))
                first = next(i for i, p in enumerate(full) if p[2])
                full = full[first:] + full[:first + 1]
                for i, p in enumerate(full):
                    if p[2]:
                        poly.append(p[:2])
                    else:
                        poly += bezier(full[i - 1][:2], p[:2], full[i + 1][:2])[:-1]
                polygons.append(poly)
            x += self.width[g] * k + tracking
            prev = g
        return fill(polygons), x - tracking


# ---------------------------------------------------------------- PNG
def png_pixels(blob):
    """(width, height, rows of RGB bytes) of an 8-bit RGB PNG that is not interlaced."""
    at, data = 8, b""
    while at < len(blob):
        size, kind = struct.unpack_from(">L4s", blob, at)
        if kind == b"IHDR":
            w, h, *form = struct.unpack_from(">LLBBBBB", blob, at + 8)
        elif kind == b"IDAT":
            data += blob[at + 8:at + 8 + size]
        at += 12 + size
    if blob[:8] != b"\x89PNG\r\n\x1a\n" or form != [8, 2, 0, 0, 0]:
        raise SystemExit("not an 8-bit RGB PNG")
    raw, rows, prev = zlib.decompress(data), [], bytes(3 * w)
    for y in range(h):
        kind, *line = raw[y * (3 * w + 1):(y + 1) * (3 * w + 1)]
        for i in range(3 * w):
            a, b, c = (line[i - 3], prev[i], prev[i - 3]) if i > 2 else (0, prev[i], 0)
            if kind == 4:
                p = a + b - c
                near = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            else:
                near = (0, a, b, (a + b) // 2)[kind]
            line[i] = (line[i] + near) & 255
        prev = bytes(line)
        rows.append(prev)
    return w, h, rows


def png_bytes(rows):
    """An RGB PNG: each row as its difference from the one above, packed by deflate()."""
    raw, prev = bytearray(), bytes(len(rows[0]))
    for row in rows:
        raw.append(2)
        raw += bytes((a - b) & 255 for a, b in zip(row, prev))
        prev = row

    def chunk(kind, data):
        return struct.pack(">L", len(data)) + kind + data + struct.pack(">L", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">LLBBBBB", len(rows[0]) // 3, len(rows), 8, 2, 0, 0, 0))
            + chunk(b"IDAT", b"\x78\x01" + deflate(bytes(raw)) + struct.pack(">L", zlib.adler32(raw)))
            + chunk(b"IEND", b""))


def deflate(data):
    """One block with the fixed codes (RFC 1951); only a run of one repeated byte is a match."""
    bits = count = 0
    out = bytearray()

    def put(value, n):
        nonlocal bits, count
        bits |= value << count
        count += n
        while count > 7:
            out.append(bits & 255)
            bits >>= 8
            count -= 8

    codes = []
    for v in range(288):
        code, n = ((0x30 + v, 8) if v < 144 else (0x190 + v - 144, 9) if v < 256
                   else (v - 256, 7) if v < 280 else (0xc0 + v - 280, 8))
        codes.append((int(f"{code:0{n}b}"[::-1], 2), n))   # Huffman codes go in from the top bit
    lengths = []   # (first length, code, extra bits)
    first = 3
    for code in range(257, 285):
        extra = max(0, (code - 261) // 4)
        lengths.append((first, code, extra))
        first += 1 << extra
    lengths[-1:] = [lengths[-1], (258, 285, 0)]
    put(1, 1)
    put(1, 2)
    i = 0
    while i < len(data):
        put(*codes[data[i]])
        j = i + 1
        while j < len(data) and data[j] == data[i]:
            j += 1
        run, i = j - i - 1, i + 1
        while run > 2:
            n = min(run, 258)
            base, code, extra = next(v for v in reversed(lengths) if v[0] <= n)
            put(*codes[code])
            put(n - base, extra)
            put(0, 5)   # distance 1
            run -= n
            i += n
    put(*codes[256])
    put(0, 7)
    return bytes(out)


# ---------------------------------------------------------------- the picture
def shrink(rows, num, den):
    """Rows of RGB bytes scaled by num/den (below 1), each pixel the exact mean of the area it covers."""
    def spans(size):
        for i in range(size * num // den):   # in steps of 1/num of a source pixel
            lo, hi = i * den, (i + 1) * den
            yield [(j, min(hi, (j + 1) * num) - max(lo, j * num)) for j in range(lo // num, (hi - 1) // num + 1)]
    cols, area = list(spans(len(rows[0]) // 3)), den * den
    return [bytes((sum(rows[y][3 * x + c] * wy * wx for y, wy in ys for x, wx in xs) + area // 2) // area
                  for xs in cols for c in range(3)) for ys in spans(len(rows))]


def tiles(n):
    """(left edge of each of n tiles, tile size): one row, whole pixels."""
    size = min(TILE, int((RIGHT - LEFT - GAP * (n - 1)) / n))
    if size < 16:
        raise SystemExit(f"{n} icons do not fit in one row")
    step = size + GAP
    return [round(LEFT + i * step) for i in range(n)], size


def draw_tile(img, agent, x, size):
    k = size / TILE
    y = TILE_Y + (TILE - size) // 2
    line, r = 1.5 * k, 15 * k
    img.paint(fill([box(x, y, size, size, r)]), readme.BORDER)
    img.paint(fill([box(x + line, y + line, size - 2 * line, size - 2 * line, r - line)]), readme.CANVAS)
    img.paint(Icon(agent).draw(x + 12 * k, y + 12 * k, 38 * k), readme.brand_ink(agent["color"]))


def catalog_agents():
    """The plugins in catalog.json's order."""
    agents = readme.load_agents()
    return [agents[d] for d in readme.ENTRIES]


def render(agents):
    img = Image()
    _, _, mark = png_pixels((SRC_DIR / "df-mark.png").read_bytes())
    img.paste(shrink(mark, 2, 3), LEFT, 85)
    regular, medium, bold = (Font(SRC_DIR / f"Inter-{w}-ascii.ttf") for w in ("Regular", "Medium", "Bold"))
    for font, s, x, baseline, size, tracking, color in (
            (medium, "Digital Frontier", 360, 165, 28, 0, readme.TEXT2),
            (bold, TITLE, 80, 347, 88, -3.5, readme.TEXT),
            (regular, subtitle(len(agents)), 80, 418, 37, -1, readme.ACCENT)):
        shape, end = font.text(s, x, baseline, size, tracking)
        if end > W - MARGIN:
            raise SystemExit(f"{s!r} does not fit")
        img.paint(shape, color)
    lefts, size = tiles(len(agents))
    for agent, x in zip(agents, lefts):
        draw_tile(img, agent, x, size)
    return img


def main():
    blob = png_bytes(render(catalog_agents()).rows)
    OUT.write_bytes(blob)
    print(f"wrote art/social-preview.png ({len(blob)} bytes, {len(readme.ENTRIES)} plugins)")


if __name__ == "__main__":
    main()
