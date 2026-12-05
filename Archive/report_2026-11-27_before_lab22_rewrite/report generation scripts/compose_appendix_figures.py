"""Stacked appendix figures for the Lab 2.1 report.

App_sallen_key_split.png (Fig. ก.3): (a) the drawing of the Simscape Sallen-Key model
(App_sallen_key_model.png) above (b), (c) the comparison drawn by Scripts/sallen_key_check.m
(App_sallen_key_check.png). The panel label of (a) is set in the same bold sans as the MATLAB
panel titles of (b) and (c).

    python3 compose_appendix_figures.py        # rebuilds the figure when a source is newer
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(os.path.dirname(HERE), "Figures", "lab21_report")
BOLD = ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc")


def _font(px):
    for path in BOLD:
        if os.path.exists(path):
            return ImageFont.truetype(path, px, index=1 if path.endswith(".ttc") else 0)
    return ImageFont.load_default()


def sallen_key_split(fig_dir=FIG_DIR, force=False):
    model = os.path.join(fig_dir, "App_sallen_key_model.png")
    check = os.path.join(fig_dir, "App_sallen_key_check.png")
    out = os.path.join(fig_dir, "App_sallen_key_split.png")
    if not force and os.path.exists(out) and os.path.getmtime(out) >= max(os.path.getmtime(model), os.path.getmtime(check)):
        return out
    b = Image.open(check).convert("RGB")
    w = b.width
    a = Image.open(model).convert("RGB")
    a = a.resize((w, round(a.height * w / a.width)), Image.LANCZOS)
    title_px = round(w * 0.0185)                    # about the size of the MATLAB panel titles at this width
    head = round(title_px * 1.7)
    gap = round(title_px * 1.4)
    canvas = Image.new("RGB", (w, head + a.height + gap + b.height), "white")
    ImageDraw.Draw(canvas).text((0, round(title_px * 0.2)), "(a) Sallen-Key low-pass filter in Simscape",
                                font=_font(title_px), fill="black")
    canvas.paste(a, (0, head))
    canvas.paste(b, (0, head + a.height + gap))
    canvas.save(out, dpi=(300, 300))
    return out


if __name__ == "__main__":
    print(sallen_key_split(force=True))
