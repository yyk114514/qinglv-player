#!/usr/bin/env python3
"""Generate app assets: Material icons, covers, launcher icon, AAC sample tracks and LRC files."""
import os, sys, math, wave, struct, random, subprocess, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SVG_DIR = os.path.join(ROOT, "assets", "icons_svg")
ASSETS = os.path.join(ROOT, "assets")

ICON_MAP = {
    "play_arrow": "filled_play_arrow", "pause": "filled_pause",
    "skip_next": "filled_skip_next", "skip_previous": "filled_skip_previous",
    "favorite": "filled_favorite", "favorite_border": "svg-400_favorite",
    "chevron_down": "svg-500_keyboard_arrow_down", "refresh": "svg-500_refresh",
    "repeat": "svg-500_repeat", "repeat_one": "svg-500_repeat_one",
    "shuffle": "svg-500_shuffle", "close": "filled_close",
    "music_note": "svg-500_music_note", "error": "filled_error",
    "article": "svg-500_article", "person": "svg-500_person",
    "headphones": "svg-500_headphones", "sync": "svg-500_sync",
    "wifi_off": "svg-500_wifi_off", "lyrics": "svg-500_lyrics",
    "info": "svg-500_info", "cloud_off": "svg-500_cloud_off",
    "cloud_download": "svg-500_cloud_download", "queue_music": "svg-500_queue_music",
    "search": "svg-500_search", "history": "svg-500_history",
    "graphic_eq": "svg-500_graphic_eq", "chevron_right": "svg-500_chevron_right",
    "delete": "svg-500_delete",
}

def gen_icons():
    from svgicons import rasterize_svg
    outdir = os.path.join(ASSETS, "icons")
    os.makedirs(outdir, exist_ok=True)
    for name, src in ICON_MAP.items():
        p = os.path.join(SVG_DIR, src + ".svg")
        svg = open(p, encoding="utf-8").read()
        img = rasterize_svg(svg, 144, (255, 255, 255, 255))
        img.save(os.path.join(outdir, name + ".png"), optimize=True)
    print("icons:", len(ICON_MAP))

def _font(path, size):
    from PIL import ImageFont
    for cand in path:
        if os.path.exists(cand):
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()

SERIF = ["/System/Library/Fonts/Core/NewYork.ttf", "/System/Library/Fonts/AppFonts/Bodoni72-Book-SmallCaps.ttf", "/System/Library/Fonts/Core/Georgia.ttf"]
SANSB = ["/System/Library/Fonts/Core/DINAlternate-bold.ttf", "/System/Library/Fonts/AppFonts/DINAlternate-bold.ttf", "/System/Library/Fonts/Core/Helvetica.ttc"]
SANS = ["/System/Library/Fonts/Core/Helvetica.ttc", "/System/Library/Fonts/Core/SFNS.ttf"]

def _lerp(a, b, t): return int(a + (b - a) * t)
def _lerp_col(c1, c2, t): return tuple(_lerp(c1[i], c2[i], t) for i in range(3))

def _grad_img(w, h, c1, c2, c3=None, angle=35):
    import numpy as np
    from PIL import Image
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    t = (xx / w * math.cos(a) + yy / h * math.sin(a))
    t = (t - t.min()) / (t.max() - t.min())
    c1 = np.array(c1, dtype=np.float32); c2 = np.array(c2, dtype=np.float32); c3 = np.array(c3 if c3 else c2, dtype=np.float32)
    tt = np.clip(t, 0, 1)[..., None]
    lo = c1 * (1 - tt * 2) + c2 * (tt * 2) if False else None
    out = np.zeros((h, w, 3), dtype=np.float32)
    m = tt < 0.5
    t2 = np.clip(tt * 2, 0, 1); t3 = np.clip((tt - 0.5) * 2, 0, 1)
    out = np.where(m, c1 * (1 - t2) + c2 * t2, c2 * (1 - t3) + c3 * t3)
    return Image.fromarray(np.clip(out, 0, 255).astype('uint8'), 'RGB')

def gen_covers():
    from PIL import Image, ImageDraw, ImageFilter
    outdir = os.path.join(ASSETS, "covers")
    os.makedirs(outdir, exist_ok=True)
    S = 768
    # --- Ode to Joy: warm sunrise, indigo -> amber/coral, radiant arcs ---
    img = _grad_img(S, S, (36, 24, 112), (104, 58, 190), (247, 150, 112), angle=52).convert("RGBA")
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # glow sun
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse((360, 250, 700, 590), fill=(255, 205, 150, 130))
    glow = glow.filter(ImageFilter.GaussianBlur(60)); ov.alpha_composite(glow)
    d = ImageDraw.Draw(ov)
    d.ellipse((432, 322, 628, 518), fill=(255, 224, 170, 235))
    # concentric sound arcs
    for r, a in [(250, 70), (310, 48), (372, 30), (438, 18)]:
        d.arc((530 - r, 420 - r, 530 + r, 420 + r), 195, 345, fill=(255, 235, 210, a), width=5)
    # wavy staff lines
    for i in range(5):
        pts = []
        for x in range(0, S + 1, 8):
            y = 590 + i * 13 + 16 * math.sin((x / S) * math.pi * 3.2 + i * 0.55)
            pts.append((x, y))
        d.line(pts, fill=(255, 255, 255, 70 - i * 8), width=3)
    # small sparkles
    for (x, y, r) in [(118, 150, 5), (650, 140, 4), (112, 520, 4), (700, 650, 5), (250, 255, 3)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 244, 224, 170))
    img = Image.alpha_composite(img, ov)
    d = ImageDraw.Draw(img)
    f_small = _font(SANSB, 25); f_big = _font(SERIF, 118); f_sub = _font(SANS, 30)
    d.text((58, 52), "LUDWIG VAN BEETHOVEN", font=f_small, fill=(255, 236, 214, 225))
    d.text((54, 96), "Ode", font=f_big, fill=(255, 250, 244, 255))
    d.text((54, 212), "to Joy", font=f_big, fill=(255, 240, 218, 255))
    d.text((60, 706), "SYMPHONY No. 9  /  DEMO ARRANGEMENT", font=f_small, fill=(255, 236, 214, 205))
    # rounded corners baked? Keep square; app clips corners.
    img.convert("RGB").save(os.path.join(outdir, "ode.jpg"), quality=90, optimize=True)
    # --- Canon in D: deep teal -> sea glass, flowing arcs and pearl ---
    img = _grad_img(S, S, (11, 42, 62), (20, 104, 110), (148, 224, 205), angle=128).convert("RGBA")
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i, (cx, cy, r, a) in enumerate([(520, 400, 300, 40), (560, 430, 230, 55), (600, 450, 160, 70)]):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(225, 255, 246, a), width=3 + i * 2)
    # overlapped translucent waves
    for i in range(4):
        pts_top = []; pts_bot = []
        for x in range(0, S + 1, 8):
            base = 520 + i * 45
            y = base + 34 * math.sin(x / S * math.pi * 2.2 + i * 0.9)
            pts_top.append((x, y)); pts_bot.append((x, y + 42))
        d.polygon(pts_top + pts_bot[::-1], fill=(190, 245, 228, 22 + i * 8))
    # glowing moon / pearl
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse((470, 250, 650, 430), fill=(215, 255, 244, 150)); glow = glow.filter(ImageFilter.GaussianBlur(38)); ov.alpha_composite(glow)
    d = ImageDraw.Draw(ov)
    d.ellipse((510, 290, 610, 390), fill=(238, 255, 250, 225))
    d.ellipse((532, 306, 626, 386), fill=(17, 80, 94, 255))
    img = Image.alpha_composite(img, ov)
    d = ImageDraw.Draw(img)
    f_small = _font(SANSB, 25); f_big = _font(SERIF, 112)
    d.text((58, 52), "JOHANN PACHELBEL", font=f_small, fill=(220, 250, 242, 225))
    d.text((54, 100), "Canon", font=f_big, fill=(244, 255, 251, 255))
    d.text((54, 212), "in D", font=f_big, fill=(214, 250, 240, 255))
    d.text((60, 706), "BAROQUE  /  DEMO ARRANGEMENT", font=f_small, fill=(220, 250, 242, 205))
    img.convert("RGB").save(os.path.join(outdir, "canon.jpg"), quality=90, optimize=True)
    print("covers done")

def gen_launcher_icon():
    """Build the adaptive launcher icon from the provided pink/red artwork.

    - The source artwork's rounded-square content is cropped slightly inside its border,
      its light beamed note is separated from the wave background, and the note area is
      inpainted so the background can be extended full-bleed.
    - Background layer (432x432): full-bleed pink/red waves, with the original icon
      content mapped to the central 72dp visible region and softly blurred outward.
    - Foreground layer (432x432): the glossy light-pink beamed note, extracted with
      its original shading and centered exactly on the canvas center.
    """
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np

    res = os.path.join(ROOT, "res", "mipmap")
    os.makedirs(res, exist_ok=True)
    src_path = os.path.join(ROOT, "assets", "_icon_source.png")
    src = Image.open(src_path).convert("RGB")
    a = np.array(src)
    nz = a.max(axis=2) > 20
    ys, xs = np.where(nz)
    cx = (xs.min() + xs.max() + 1) / 2.0
    cy = (ys.min() + ys.max() + 1) / 2.0
    side = min(xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min())
    x0 = int(round(cx - side / 2.0)); y0 = int(round(cy - side / 2.0))
    full_crop = np.array(src.crop((x0, y0, x0 + side, y0 + side))).astype(np.float32) / 255.0

    # Segment the glossy light note (bright + low saturation) from the pink waves
    mx = full_crop.max(axis=2); mn = full_crop.min(axis=2)
    sat = (mx - mn) / (mx + 1e-6)
    lum = 0.2126 * full_crop[:, :, 0] + 0.7152 * full_crop[:, :, 1] + 0.0722 * full_crop[:, :, 2]
    note_mask = (lum > 0.70) & (sat < 0.45) & (mx > 0.73)

    # Crop slightly inside the mockup's rounded border so no baked border/vignette remains
    inset = int(round(side * 0.055))
    inner = side - 2 * inset
    crop = full_crop[inset:side - inset, inset:side - inset].copy()
    nm = note_mask[inset:side - inset, inset:side - inset]

    # Fill black rounded-corner areas of the source with horizontally reflected waves
    content = crop.max(axis=2) > (20.0 / 255.0)
    for y in range(inner):
        idx = np.where(content[y])[0]
        if len(idx) == 0:
            continue
        xl, xr = idx[0], idx[-1]
        for x in range(0, xl):
            sx = xl + (xl - x)
            if sx < inner: crop[y, x] = crop[y, sx]
        for x in range(xr + 1, inner):
            sx = xr - (x - xr)
            if sx >= 0: crop[y, x] = crop[y, sx]

    # Inpaint the note region row-by-row (keeps the wave bands continuous between stems)
    nmf = Image.fromarray((nm * 255).astype("uint8"))
    dil = np.array(nmf.filter(ImageFilter.MaxFilter(13))) > 0
    bg = crop.copy()
    for y in range(inner):
        row = dil[y]; x = 0
        while x < inner:
            if row[x]:
                a0 = x
                while x < inner and row[x]: x += 1
                a1 = x - 1
                l = a0 - 1; r = a1 + 1
                if l >= 0 and r < inner:
                    cl = crop[y, l]; cr = crop[y, r]
                    for xx in range(a0, a1 + 1):
                        t = (xx - l) / float(r - l)
                        bg[y, xx] = cl * (1.0 - t) + cr * t
                elif l >= 0: bg[y, a0:a1 + 1] = crop[y, l]
                elif r < inner: bg[y, a0:a1 + 1] = crop[y, r]
            else:
                x += 1
    bimg = Image.fromarray(np.clip(bg * 255, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(4.5))
    barr = np.array(bimg).astype(np.float32) / 255.0
    blend = np.array(Image.fromarray((dil * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32) / 255.0
    bg = bg * (1.0 - blend[..., None]) + barr * blend[..., None]
    clean_bg = Image.fromarray(np.clip(bg * 255, 0, 255).astype("uint8"))

    S = 432; C = 288; pad = (S - C) // 2
    sharp = clean_bg.resize((C, C), Image.Resampling.LANCZOS)
    arr = np.array(sharp)
    ys2 = np.clip(np.arange(S) - pad, 0, C - 1); xs2 = np.clip(np.arange(S) - pad, 0, C - 1)
    ext = arr[np.ix_(ys2, xs2)]
    base = Image.fromarray(ext).filter(ImageFilter.GaussianBlur(22))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rectangle((pad, pad, pad + C - 1, pad + C - 1), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(14))
    base.paste(sharp, (pad, pad), mask.crop((pad, pad, pad + C, pad + C)))
    base.save(os.path.join(res, "ic_launcher_bg.png"), optimize=True)

    # Foreground: extracted note with original gloss/shading, centered exactly
    mask_img = Image.fromarray((note_mask * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.1))
    rgba = np.zeros((side, side, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(full_crop * 255, 0, 255).astype("uint8")
    rgba[:, :, 3] = np.array(mask_img)
    note_full = Image.fromarray(rgba, "RGBA")
    al = np.array(note_full)[:, :, 3]
    nys, nxs = np.where(al > 32)
    nb = (nxs.min(), nys.min(), nxs.max() + 1, nys.max() + 1)
    sc = C / float(inner)
    nw = int(round((nb[2] - nb[0]) * sc)); nh = int(round((nb[3] - nb[1]) * sc))
    note_crop = note_full.crop(nb).resize((nw, nh), Image.Resampling.LANCZOS)
    fg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    fg.alpha_composite(note_crop, ((S - nw) // 2, (S - nh) // 2))
    fg.save(os.path.join(res, "ic_launcher_fg.png"), optimize=True)

    # Previews (square composite + circle mask + squircle mask)
    comp = base.convert("RGBA"); comp.alpha_composite(fg)
    comp.convert("RGB").save("/tmp/launcher_preview.png")
    SS = 4
    big = comp.convert("RGB").resize((S * SS, S * SS), Image.Resampling.LANCZOS)
    for kind, fname in (("circle", "/tmp/launcher_circle_preview.png"), ("squircle", "/tmp/launcher_squircle_preview.png")):
        m = Image.new("L", (S * SS, S * SS), 0); md = ImageDraw.Draw(m); r = int(C * SS / 2.0)
        if kind == "circle":
            md.ellipse((S * SS // 2 - r, S * SS // 2 - r, S * SS // 2 + r, S * SS // 2 + r), fill=255)
        else:
            md.rounded_rectangle((S * SS // 2 - r, S * SS // 2 - r, S * SS // 2 + r, S * SS // 2 + r), radius=int(r * 0.46), fill=255)
        m = m.resize((S, S), Image.Resampling.LANCZOS)
        out = Image.new("RGB", (S, S), (240, 240, 240)); out.paste(comp.convert("RGB"), (0, 0), m)
        out.save(fname)
        if kind == "circle":
            docs = os.path.join(ROOT, "docs"); os.makedirs(docs, exist_ok=True)
            out.save(os.path.join(docs, "app_icon_preview.png"), optimize=True)
    print("launcher icon done: bg=%dx%d fg note=%dx%d centered=(%d,%d)" % (S, S, nw, nh, S // 2, S // 2))

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "icons"): gen_icons()
    if which in ("all", "covers"): gen_covers()
    if which in ("all", "icon"): gen_launcher_icon()
    if which in ("all", "audio"):
        import gen_audio
        gen_audio.gen_all()
