"""Generate SHIVA's first-party SVG editorial artwork.

These are original abstract vector studies, not stock photographs and not
representations of real hair inventory. The generator is deterministic.
"""
from __future__ import annotations

import html
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "editorial"
OUT.mkdir(parents=True, exist_ok=True)


def gradient(id_: str, colors: list[str], x2: str = "100%", y2: str = "100%") -> str:
    stops = "".join(
        f'<stop offset="{i / max(1, len(colors) - 1):.2f}" stop-color="{html.escape(c)}"/>'
        for i, c in enumerate(colors)
    )
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{stops}</linearGradient>'


def strand_path(rng: random.Random, w: int, h: int, mode: str, x: float, index: int) -> str:
    top = -h * 0.18
    bottom = h * 1.18
    span = bottom - top
    if mode == "straight":
        drift = rng.uniform(-0.08, 0.08) * w
        c1, c2 = drift * .2, drift * .8
    elif mode == "wavy":
        amp = rng.uniform(.035, .095) * w
        c1, c2 = amp, -amp
    elif mode == "curly":
        amp = rng.uniform(.09, .19) * w
        c1, c2 = amp * (1 if index % 2 else -1), -amp * (1 if index % 2 else -1)
    elif mode == "closeup":
        amp = rng.uniform(.01, .04) * w
        c1, c2 = amp, -amp
    else:
        amp = rng.uniform(.12, .28) * w
        c1, c2 = amp, -amp * .55
    x1 = x + c1
    x2 = x + c2
    x3 = x + rng.uniform(-.09, .09) * w
    return (
        f'M {x:.1f} {top:.1f} C {x1:.1f} {top + span * .27:.1f}, '
        f'{x2:.1f} {top + span * .66:.1f}, {x3:.1f} {bottom:.1f}'
    )


def artwork(
    filename: str,
    *,
    w: int,
    h: int,
    seed: int,
    bg: list[str],
    strands: list[str],
    highlight: str,
    mode: str = "flow",
    count: int = 78,
    desc: str = "Original abstract editorial artwork.",
) -> None:
    rng = random.Random(seed)
    uid = filename.replace(".svg", "").replace("-", "")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t{uid} d{uid}">',
        f'<title id="t{uid}">SHIVA original editorial artwork</title>',
        f'<desc id="d{uid}">{html.escape(desc)} Not a photograph and not product inventory.</desc>',
        '<defs>',
        gradient(f"bg{uid}", bg, "100%", "100%"),
        gradient(f"sg{uid}", strands, "20%", "100%"),
        f'<radialGradient id="glow{uid}" cx="68%" cy="28%" r="72%"><stop offset="0" stop-color="{html.escape(highlight)}" stop-opacity=".42"/><stop offset="1" stop-color="{html.escape(highlight)}" stop-opacity="0"/></radialGradient>',
        f'<filter id="soft{uid}" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.008 0.035" numOctaves="2" seed="{seed % 90}" result="noise"/><feDisplacementMap in="SourceGraphic" in2="noise" scale="{7 + seed % 11}" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation=".28"/></filter>',
        f'<filter id="grain{uid}"><feTurbulence type="fractalNoise" baseFrequency=".62" numOctaves="2" seed="{seed % 70}"/><feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="table" tableValues="0 .10"/></feComponentTransfer></filter>',
        '</defs>',
        f'<rect width="{w}" height="{h}" fill="url(#bg{uid})"/>',
        f'<rect width="{w}" height="{h}" fill="url(#glow{uid})"/>',
    ]
    # A large, quiet sculptural shape gives the composition editorial depth.
    cx, cy = w * rng.uniform(.55, .78), h * rng.uniform(.35, .62)
    rx, ry = w * rng.uniform(.24, .42), h * rng.uniform(.38, .62)
    parts.append(
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="{html.escape(bg[0])}" opacity=".20"/>'
    )
    parts.append(f'<g filter="url(#soft{uid})" fill="none" stroke="url(#sg{uid})" stroke-linecap="round">')
    for i in range(count):
        x = rng.uniform(-.18 * w, 1.18 * w)
        width = rng.uniform(.45, 3.6) * (w / 1200)
        opacity = rng.uniform(.12, .62)
        parts.append(
            f'<path d="{strand_path(rng, w, h, mode, x, i)}" stroke-width="{width:.2f}" opacity="{opacity:.2f}"/>'
        )
        if i % 7 == 0:
            parts.append(
                f'<path d="{strand_path(rng, w, h, mode, x + rng.uniform(4, 22), i)}" stroke="{html.escape(highlight)}" stroke-width="{width * .5:.2f}" opacity="{opacity * .8:.2f}"/>'
            )
    parts.append('</g>')
    parts.append(
        f'<rect width="{w}" height="{h}" filter="url(#grain{uid})" opacity=".20"/>'
    )
    parts.append(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="none" stroke="{html.escape(highlight)}" stroke-opacity=".18"/>')
    parts.append('</svg>')
    (OUT / filename).write_text("\n".join(parts), encoding="utf-8")


ASSETS = [
    ("hero-editorial.svg", 1600, 1100, 14, ["#111111", "#1b1916", "#3a3025"], ["#c6ae83", "#f5f1e9", "#6d5a3f"], "#c6ae83", "flow", 105, "Flowing hair-like strands in black, ivory, and champagne."),
    ("category-raw.svg", 900, 1200, 21, ["#f5f1e9", "#d8cfbc", "#77736d"], ["#111111", "#3b342c", "#77736d"], "#c6ae83", "straight", 76, "A vertical study of straight dark strands on ivory."),
    ("category-virgin.svg", 900, 1200, 32, ["#171512", "#2d2820", "#111111"], ["#c6ae83", "#e7d7b7", "#77736d"], "#f5f1e9", "flow", 82, "Soft champagne strands against a dark editorial field."),
    ("category-remy.svg", 900, 1200, 43, ["#e7e1d5", "#b7ac97", "#77736d"], ["#4a3829", "#201b16", "#8a765b"], "#c6ae83", "wavy", 86, "Warm brown wavy strand study."),
    ("category-bulk.svg", 900, 1200, 54, ["#111111", "#2a2722", "#4a4338"], ["#f5f1e9", "#c6ae83", "#77736d"], "#c6ae83", "closeup", 128, "Dense fine strands suggesting bulk hair texture."),
    ("category-extensions.svg", 900, 1200, 65, ["#d8cdb7", "#f5f1e9", "#9b8a6d"], ["#b89a68", "#f0e2c6", "#5d4b33"], "#ffffff", "straight", 92, "Light-toned parallel strands inspired by extension presentation."),
    ("tone-natural-black.svg", 1200, 900, 76, ["#0d0d0d", "#1d1b18", "#3b3328"], ["#c6ae83", "#77736d", "#111111"], "#f5f1e9", "flow", 94, "Natural-black tonal study with restrained champagne light."),
    ("tone-brown.svg", 1200, 900, 87, ["#e9dfcd", "#b39a76", "#5a4430"], ["#3a2a1e", "#8a6747", "#c6ae83"], "#f5f1e9", "wavy", 88, "Natural-brown tonal study."),
    ("tone-blonde.svg", 1200, 900, 98, ["#f5f1e9", "#e2d2ae", "#b89a68"], ["#ffffff", "#d8bd8d", "#8a7049"], "#ffffff", "straight", 82, "Pale blonde tonal study."),
    ("texture-curly.svg", 1200, 900, 109, ["#171512", "#3d3024", "#111111"], ["#c6ae83", "#f5f1e9", "#8a7049"], "#c6ae83", "curly", 105, "Curved and coiled strand forms."),
    ("texture-straight.svg", 1200, 900, 120, ["#f5f1e9", "#d9d0bd", "#77736d"], ["#111111", "#3b3329", "#c6ae83"], "#c6ae83", "straight", 110, "Straight parallel lines and soft light."),
    ("texture-wavy.svg", 1200, 900, 131, ["#e5dccb", "#b6a282", "#4b3c2b"], ["#111111", "#73583a", "#f5f1e9"], "#c6ae83", "wavy", 98, "Soft wave pattern in warm neutrals."),
    ("texture-closeup.svg", 1600, 900, 142, ["#111111", "#291f17", "#574432"], ["#c6ae83", "#f5f1e9", "#77736d"], "#c6ae83", "closeup", 170, "Fine hair-texture close-up study."),
    ("editorial-beauty.svg", 1200, 1500, 153, ["#efe8d9", "#c6ae83", "#77736d"], ["#111111", "#3b2a1d", "#ffffff"], "#ffffff", "flow", 92, "Premium beauty editorial study with sculptural warm light."),
    ("study-long-black.svg", 1200, 900, 201, ["#0c0c0c", "#1a1815", "#332b21"], ["#c6ae83", "#f5f1e9", "#77736d"], "#c6ae83", "straight", 112, "Long deep-black strand study."),
    ("study-brown.svg", 1200, 900, 212, ["#e8dfcf", "#b69770", "#6c5036"], ["#3a281c", "#8b6743", "#f5f1e9"], "#c6ae83", "wavy", 96, "Natural-brown strand study."),
    ("study-blonde.svg", 1200, 900, 223, ["#f7f2e8", "#e2c99c", "#b89a68"], ["#ffffff", "#d1ad72", "#84663f"], "#ffffff", "straight", 90, "Pale blonde strand study."),
    ("study-dark-brown.svg", 1200, 900, 234, ["#17120e", "#39271b", "#0d0b09"], ["#9a7650", "#c6ae83", "#f5f1e9"], "#c6ae83", "flow", 100, "Dark brown low-light strand study."),
    ("study-curly.svg", 1200, 900, 245, ["#eadfca", "#aa8a62", "#4b3825"], ["#111111", "#6f5033", "#c6ae83"], "#c6ae83", "curly", 116, "Curly and coiled hair-form study."),
    ("study-straight.svg", 1200, 900, 256, ["#111111", "#26221c", "#4a4034"], ["#f5f1e9", "#c6ae83", "#77736d"], "#f5f1e9", "straight", 120, "Straight parallel strand study."),
    ("study-wavy.svg", 1200, 900, 267, ["#f5f1e9", "#d1c3aa", "#77736d"], ["#111111", "#7c6243", "#c6ae83"], "#c6ae83", "wavy", 104, "Wavy movement study."),
    ("study-texture.svg", 1200, 900, 278, ["#2a211a", "#6b5238", "#111111"], ["#f5f1e9", "#c6ae83", "#ffffff"], "#c6ae83", "closeup", 180, "Fine hair-texture close-up."),
    ("study-extensions.svg", 1200, 900, 289, ["#e6dac2", "#a88b61", "#3c2b1c"], ["#ffffff", "#c6ae83", "#111111"], "#ffffff", "straight", 118, "Presentation-inspired extension strand study."),
    ("study-editorial.svg", 1200, 900, 290, ["#f5f1e9", "#c6ae83", "#111111"], ["#111111", "#ffffff", "#6d5835"], "#ffffff", "flow", 94, "Premium beauty editorial composition in warm neutrals."),
]

for item in ASSETS:
    name, w, h, seed, bg, strands, highlight, mode, count, desc = item
    artwork(name, w=w, h=h, seed=seed, bg=bg, strands=strands, highlight=highlight, mode=mode, count=count, desc=desc)

placeholder = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900" width="1200" height="900" role="img" aria-labelledby="t d">
<title id="t">No seller photograph supplied</title>
<desc id="d">An explicit placeholder graphic. It is not editorial photography and not a product image.</desc>
<rect width="1200" height="900" fill="#f5f1e9"/>
<rect x="42" y="42" width="1116" height="816" fill="none" stroke="#77736d" stroke-width="2" stroke-dasharray="12 14" opacity=".55"/>
<path d="M 220 630 C 420 470, 780 470, 980 630" fill="none" stroke="#c6ae83" stroke-width="3" opacity=".7"/>
<path d="M 260 650 C 450 510, 750 510, 940 650" fill="none" stroke="#c6ae83" stroke-width="1" opacity=".5"/>
<text x="600" y="430" text-anchor="middle" font-family="Georgia, serif" font-size="48" fill="#111111">No seller photograph supplied</text>
<text x="600" y="490" text-anchor="middle" font-family="Arial, sans-serif" font-size="18" letter-spacing="4" fill="#77736d">PLACEHOLDER · NOT A PRODUCT IMAGE</text>
</svg>"""
(OUT / "placeholder-listing.svg").write_text(placeholder, encoding="utf-8")

favicon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
<rect width="64" height="64" fill="#111111"/>
<text x="32" y="44" text-anchor="middle" font-family="Georgia, serif" font-size="40" letter-spacing="1" fill="#f5f1e9">S</text>
</svg>"""
(Path(__file__).resolve().parent.parent / "static" / "favicon.svg").write_text(favicon, encoding="utf-8")
print(f"Generated {len(ASSETS) + 2} SVG assets")
