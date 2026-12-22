"""All slide colours from one brand colour. No exam or company is built in: the colour is chosen for each exam (references/video.md, Theme).

Usage:  python3 palette.py "#5B2A86" ["#1B1230"]     prints the palette with its contrasts
Right, wrong and highlight keep their own green, red and yellow, because they carry meaning.
"""
import colorsys, re, sys

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
hexa = lambda c: "#" + "".join(f"{round(max(0, min(1, v)) * 255):02X}" for v in c)
mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
WHITE, BLACK = (1, 1, 1), (0, 0, 0)


def lum(c):
    return sum(w * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for w, v in zip((0.2126, 0.7152, 0.0722), c))


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True); return (x + 0.05) / (y + 0.05)


def until(c, toward, against, need):
    """Move c toward white or black in small steps until it has the needed contrast with every colour in `against`."""
    for i in range(101):
        d = mix(c, toward, i / 100)
        if min(contrast(d, a) for a in against) >= need: return d
    return toward


def palette(brand, second=None):
    for h in (brand, second):
        if h is not None and not HEX.match(h): raise SystemExit(f"Not a colour: {h}. Write it as #RRGGBB")
    b = rgb(brand); h, l, s = colorsys.rgb_to_hls(*b); dark = colorsys.hls_to_rgb(h, 0.13, min(s, 0.38)); ink = until(dark, BLACK, [WHITE], 13)
    header = rgb(second) if second and contrast(rgb(second), WHITE) >= 7 else ink
    bg = mix(WHITE, b, 0.04); accent = ink if near_signal(brand) else until(b, BLACK, [WHITE, bg], 4.9); tint = lambda t: hexa(mix(WHITE, b, t)); grey = lambda t: hexa(mix(WHITE, ink, t))
    return dict(bg=hexa(bg), ink=hexa(ink), muted=hexa(until(mix(ink, WHITE, 0.4), BLACK, [bg], 5)), subtext=hexa(until(mix(ink, WHITE, 0.3), BLACK, [bg], 6)), faint=grey(0.25), card="#FFFFFF",
                accent=hexa(accent), link=hexa(accent), progress=hexa(until(b, BLACK, [WHITE], 3)), header=hexa(header), stripe=hexa(until(b, WHITE, [header], 3)),
                on_dark=hexa(until(b, WHITE, [ink, header], 7)), on_dark_muted=hexa(mix(WHITE, ink, 0.18)), head=tint(0.08), list_head=tint(0.14), dots=tint(0.12), zebra=tint(0.03), line=grey(0.2), edge=grey(0.25),
                code_bg=hexa(mix(ink, BLACK, 0.3)), code_bar=hexa(mix(ink, WHITE, 0.12)), nav_chip=hexa(mix(ink, WHITE, 0.2)), nav_line=hexa(mix(ink, WHITE, 0.48)), nav_dim=hexa(mix(ink, WHITE, 0.55)))


def near_signal(brand):
    """'wrong' or 'right' when the brand colour is close to the red or green that the slides use for answers.
    Frames and buttons are then dark, and only the stripes carry the brand colour, so nothing looks like a wrong or right answer."""
    h, l, s = colorsys.rgb_to_hls(*rgb(brand))
    if s < 0.25: return ""
    return "wrong" if h < 0.03 or h > 0.96 else "right" if 0.36 < h < 0.46 else ""


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    [print(f"{k:14}{v}   contrast with white {contrast(rgb(v), WHITE):4.1f}") for k, v in palette(*sys.argv[1:3]).items()]
