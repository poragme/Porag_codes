#!/usr/bin/env python3
"""Generate the Porag Codes icon (PNG sizes + SVG) — no external assets needed."""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)

TOP = (26, 36, 50)       # #1A2432
BOTTOM = (9, 13, 18)     # #090D12
ACCENT = (78, 161, 255)  # #4EA1FF
ACCENT_D = (30, 111, 214)
GREEN = (126, 231, 135)  # #7EE787
SIZE = 512

def rounded_gradient(size, radius):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    dg = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        c = tuple(int(TOP[i] + (BOTTOM[i] - TOP[i]) * t) for i in range(3))
        dg.line([(0, y), (size, y)], fill=c + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 6, size - 7, size - 7], radius=radius - 6,
                        outline=(42, 55, 70, 255), width=6)
    return img, d

img, d = rounded_gradient(SIZE, 112)
s = SIZE / 512.0
def P(x, y):
    return (x * s, y * s)

# "</>" glyph
w = int(30 * s)
def chevron(points, color):
    pts = [P(*p) for p in points]
    d.line(pts, fill=color, width=w, joint="curve")
    for p in (pts[0], pts[-1]):          # round caps
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=color)

chevron([(186, 166), (108, 256), (186, 346)], ACCENT)          # <
chevron([(326, 166), (404, 256), (326, 346)], ACCENT)          # >
chevron([(296, 150), (216, 362)], ACCENT_D)                    # /

# accent dot
d.ellipse([P(392, 84), P(440, 132)], fill=GREEN + (255,))

img.save(os.path.join(OUT, "porag-codes-512.png"))
for size in (256, 128, 64, 48, 32):
    img.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, "porag-codes-%d.png" % size))

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1A2432"/>
      <stop offset="1" stop-color="#090D12"/>
    </linearGradient>
  </defs>
  <rect x="3" y="3" width="506" height="506" rx="109" fill="url(#g)" stroke="#2A3746" stroke-width="6"/>
  <g fill="none" stroke="#4EA1FF" stroke-width="30" stroke-linecap="round" stroke-linejoin="round">
    <path d="M186 166 L108 256 L186 346"/>
    <path d="M326 166 L404 256 L326 346"/>
  </g>
  <path d="M296 150 L216 362" fill="none" stroke="#1E6FD6" stroke-width="30" stroke-linecap="round"/>
  <circle cx="416" cy="108" r="24" fill="#7EE787"/>
</svg>
"""
open(os.path.join(OUT, "porag-codes.svg"), "w").write(SVG)
print("icons written to", OUT)
