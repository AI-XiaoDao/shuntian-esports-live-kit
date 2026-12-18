# -*- coding: utf-8 -*-
"""由顺天电竞圆标生成 brand_icon.png (256) 与多尺寸 brand_icon.ico。"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
S = 256


def main():
    source = Image.open(os.path.join(ROOT, "brand_logo.png")).convert("RGBA")
    bbox = source.getchannel("A").getbbox()
    if bbox:
        source = source.crop(bbox)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    inner = S - 16
    logo = source.resize((inner, inner), Image.Resampling.LANCZOS)
    canvas.alpha_composite(logo, ((S - inner) // 2, (S - inner) // 2))
    canvas.save(os.path.join(ROOT, "brand_icon.png"))
    canvas.save(
        os.path.join(ROOT, "brand_icon.ico"),
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print("brand_icon.ico / brand_icon.png 已由 brand_logo.png 生成")


if __name__ == "__main__":
    main()
