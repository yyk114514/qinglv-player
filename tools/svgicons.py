"""Tiny SVG path rasterizer (M,L,H,V,Q,T,Z; absolute/relative) for Material Symbols icons."""
import re, math
from PIL import Image, ImageDraw

def _parse_path(d):
    tokens = re.findall(r'[MmLlHhVvQqTtZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?', d)
    i = 0; n = len(tokens)
    contours = []; cur = []
    x = y = 0.0; sx = sy = 0.0; last_ctrl = None; last_cmd = None
    def num():
        nonlocal i
        v = float(tokens[i]); i += 1; return v
    def is_cmd():
        return i < n and tokens[i].isalpha()
    cmd = None
    while i < n:
        if is_cmd():
            cmd = tokens[i]; i += 1
        elif cmd is None:
            raise ValueError('bad path')
        # implicit repeat rules
        if cmd in ('M', 'm'):
            rel = (cmd == 'm')
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            if cur: contours.append(cur)
            x, y = nx, ny; sx, sy = x, y
            cur = [(x, y)]
            last_ctrl = None
            # implicit lineto pairs following moveto
            while i < n and not is_cmd():
                nx, ny = num(), num()
                if rel: nx += x; ny += y
                x, y = nx, ny
                cur.append((x, y))
            cmd = 'l' if rel else 'L'
            last_cmd = 'm' if rel else 'M'
        elif cmd in ('L', 'l'):
            while True:
                nx, ny = num(), num()
                if cmd == 'l': nx += x; ny += y
                x, y = nx, ny; cur.append((x, y)); last_ctrl = None
                if i >= n or is_cmd(): break
        elif cmd in ('H', 'h'):
            while True:
                nx = num()
                if cmd == 'h': nx += x
                x = nx; cur.append((x, y)); last_ctrl = None
                if i >= n or is_cmd(): break
        elif cmd in ('V', 'v'):
            while True:
                ny = num()
                if cmd == 'v': ny += y
                y = ny; cur.append((x, y)); last_ctrl = None
                if i >= n or is_cmd(): break
        elif cmd in ('Q', 'q'):
            while True:
                cx, cy, nx, ny = num(), num(), num(), num()
                if cmd == 'q': cx += x; cy += y; nx += x; ny += y
                _flatten_quad(cur, (x, y), (cx, cy), (nx, ny))
                last_ctrl = (cx, cy); x, y = nx, ny
                if i >= n or is_cmd(): break
        elif cmd in ('T', 't'):
            while True:
                nx, ny = num(), num()
                if cmd == 't': nx += x; ny += y
                if last_cmd in ('Q', 'q', 'T', 't') and last_ctrl is not None:
                    cx = 2 * x - last_ctrl[0]; cy = 2 * y - last_ctrl[1]
                else:
                    cx, cy = x, y
                _flatten_quad(cur, (x, y), (cx, cy), (nx, ny))
                last_ctrl = (cx, cy); x, y = nx, ny
                if i >= n or is_cmd(): break
        elif cmd in ('Z', 'z'):
            if cur:
                cur.append((sx, sy)); contours.append(cur); cur = []
            x, y = sx, sy; last_ctrl = None
        else:
            raise ValueError('unsupported command ' + cmd)
        last_cmd = cmd
        if cmd in ('M', 'm'): last_cmd = 'M' if cmd == 'M' else 'm'
    if cur: contours.append(cur)
    return contours

def _flatten_quad(out, p0, p1, p2, steps=16):
    for k in range(1, steps + 1):
        t = k / steps; mt = 1 - t
        x = mt*mt*p0[0] + 2*mt*t*p1[0] + t*t*p2[0]
        y = mt*mt*p0[1] + 2*mt*t*p1[1] + t*t*p2[1]
        out.append((x, y))

def _rasterize_contours_nonzero(contours, vx, vy, vw, vh, W):
    """Fill contours with the SVG default nonzero winding rule (holes + overlapping shapes)."""
    import numpy as np
    edges = []
    for c in contours:
        if len(c) < 3:
            continue
        pts = [((px - vx) / vw * W, (py - vy) / vh * W) for (px, py) in c]
        # close contour if needed
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        for k in range(len(pts) - 1):
            x1, y1 = pts[k]; x2, y2 = pts[k + 1]
            if y1 == y2:
                continue
            if y1 < y2:
                edges.append((x1, y1, x2, y2, 1))
            else:
                edges.append((x2, y2, x1, y1, -1))
    mask = np.zeros((W, W), dtype=np.uint8)
    if not edges:
        return Image.fromarray(mask, 'L')
    xs1 = np.array([e[0] for e in edges], dtype=np.float64)
    ys1 = np.array([e[1] for e in edges], dtype=np.float64)
    xs2 = np.array([e[2] for e in edges], dtype=np.float64)
    ys2 = np.array([e[3] for e in edges], dtype=np.float64)
    dirs = np.array([e[4] for e in edges], dtype=np.int32)
    ymin = min(e[1] for e in edges); ymax = max(e[3] for e in edges)
    r0 = max(0, int(math.floor(ymin))); r1 = min(W, int(math.ceil(ymax)) + 1)
    for row in range(r0, r1):
        y = row + 0.5
        active = (ys1 <= y) & (ys2 > y)
        if not active.any():
            continue
        xa = xs1[active]; xb = xs2[active]; ya = ys1[active]; yb = ys2[active]; dd = dirs[active]
        # x intersection at scanline y
        xi = xa + (y - ya) * (xb - xa) / (yb - ya)
        order = np.argsort(xi, kind='mergesort')
        xi = xi[order]; dd = dd[order]
        wind = 0; start = None
        for xval, dval in zip(xi, dd):
            prev = wind
            wind += int(dval)
            if prev == 0 and wind != 0:
                start = xval
            elif prev != 0 and wind == 0:
                x0 = max(0, int(math.ceil(start - 0.5)))
                x1 = min(W, int(math.ceil(xval - 0.5)))
                if x1 > x0:
                    mask[row, x0:x1] = 255
    return Image.fromarray(mask, 'L')


def rasterize_svg(svg_text, size_px=144, color=(255, 255, 255, 255), ss=4):
    m = re.search(r'viewBox="([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', svg_text)
    vx, vy, vw, vh = map(float, m.groups()) if m else (0, 0, 24, 24)
    paths = re.findall(r'<path[^>]*\bd="([^"]+)"', svg_text)
    if not paths:
        paths = re.findall(r"<path[^>]*\bd='([^']+)'", svg_text)
    W = size_px * ss
    contours = []
    for d in paths:
        contours.extend(_parse_path(d))
    mask = _rasterize_contours_nonzero(contours, vx, vy, vw, vh, W)
    mask = mask.resize((size_px, size_px), Image.Resampling.LANCZOS)
    img = Image.new('RGBA', (size_px, size_px), (color[0], color[1], color[2], 0))
    img.putalpha(mask)
    return img
