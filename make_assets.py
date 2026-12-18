# -*- coding: utf-8 -*-
"""
三角洲行动 · 抖音直播伴侣场景素材生成器
生成 1920x1080 的场景底图与透明叠加层 PNG。

用法: python make_assets.py
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

W, H = 1920, 1080

FONT_CN_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_CN = r"C:\Windows\Fonts\msyh.ttc"
FONT_IMPACT = r"C:\Windows\Fonts\impact.ttf"

ACCENT = (176, 255, 64)        # Delta green
ACCENT_SOFT = (120, 190, 56)
INK = (8, 13, 17)
INK2 = (17, 27, 34)
TEXT = (244, 249, 250)
TEXT_DIM = (176, 194, 203)


def F(path, size):
    return ImageFont.truetype(path, size)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vertical_gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h), top)
    px = img.load()
    for y in range(h):
        c = lerp(top, bottom, y / max(1, h - 1))
        for x in range(w):
            px[x, y] = c
    return img.convert("RGBA")


def radial_glow(size, center, radius, color, peak=90):
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = layer.load()
    cx, cy = center
    r2 = radius * radius
    for y in range(max(0, cy - radius), min(h, cy + radius)):
        for x in range(max(0, cx - radius), min(w, cx + radius)):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 < r2:
                a = int(peak * (1 - d2 / r2) ** 2)
                if a > 0:
                    px[x, y] = (color[0], color[1], color[2], a)
    return layer


def hex_grid_layer(w, h, color=(140, 210, 150), alpha=14, radius=46):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dx = radius * 3 / 2
    dy = radius * math.sqrt(3)
    for col in range(-1, int(w / dx) + 2):
        for row in range(-1, int(h / dy) + 2):
            cx = col * dx
            cy = row * dy + (dy / 2 if col % 2 else 0)
            pts = [
                (cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a)))
                for a in range(0, 360, 60)
            ]
            d.polygon(pts, outline=color + (alpha,))
    return layer


def spaced_text(draw, xy, text, fnt, fill, spacing=0, anchor_mid=False):
    x, y = xy
    widths = []
    for ch in text:
        b = draw.textbbox((0, 0), ch, font=fnt)
        widths.append(b[2] - b[0])
    total = sum(widths) + spacing * (len(text) - 1)
    if anchor_mid:
        x -= total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing
    return total


def rounded(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_chips(draw, x, y, items, fnt_size=30, h=56, gap=16, pad=26, radius=28,
               fill=(12, 24, 28, 220), outline=ACCENT + (150,), text_fill=TEXT + (255,),
               highlight_idx=(), highlight_fill=ACCENT + (235,), highlight_text=(8, 14, 10, 255)):
    """画一排圆角标签，返回结束时的 x 坐标。"""
    f = F(FONT_CN_BOLD, fnt_size)
    cx = x
    for i, label in enumerate(items):
        w = int(draw.textlength(label, font=f) + pad * 2)
        if i in highlight_idx:
            rounded(draw, (cx, y, cx + w, y + h), radius, fill=highlight_fill)
            draw.text((cx + w / 2, y + h / 2), label, font=f, fill=highlight_text, anchor="mm")
        else:
            rounded(draw, (cx, y, cx + w, y + h), radius, fill=fill, outline=outline, width=2)
            draw.text((cx + w / 2, y + h / 2), label, font=f, fill=text_fill, anchor="mm")
        cx += w + gap
    return cx


def rich_line(draw, x, cy, parts):
    """按中线 cy 横向排布多段不同字体/颜色的文本，返回结束 x。parts: [(text, font, fill), ...]"""
    cx = x
    for text, font, fill in parts:
        draw.text((cx, cy), text, font=font, fill=fill, anchor="lm")
        cx += draw.textlength(text, font=font)
    return cx


def draw_text_shadow(base, xy, text, fnt, fill, shadow_fill, offset=(0, 0), blur=0, anchor=None):
    """把带柔和阴影的文字画到 base 上（base 为 RGBA，就地修改）。"""
    if blur:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.text((xy[0] + offset[0], xy[1] + offset[1]), text, font=fnt, fill=shadow_fill, anchor=anchor)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        base.alpha_composite(sh)
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    if offset != (0, 0):
        od.text((xy[0] + offset[0], xy[1] + offset[1]), text, font=fnt, fill=shadow_fill, anchor=anchor)
    od.text(xy, text, font=fnt, fill=fill, anchor=anchor)
    base.alpha_composite(overlay)


def draw_emblem(base, cx, cy, r):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = (cx, cy - r)
    left = (cx - r * 0.86, cy + r * 0.62)
    right = (cx + r * 0.86, cy + r * 0.62)
    d.line([top, left, right, top], fill=ACCENT + (230,), width=10, joint="curve")
    k = 0.56
    top2 = (cx, cy - r * k)
    left2 = (cx - r * 0.86 * k, cy + r * 0.62 * k)
    right2 = (cx + r * 0.86 * k, cy + r * 0.62 * k)
    d.line([top2, left2, right2, top2], fill=ACCENT + (120,), width=5, joint="curve")
    # 一道斜切亮条
    d.polygon(
        [(cx - r * 0.55, cy + r * 0.30), (cx - r * 0.20, cy + r * 0.30), (cx + r * 0.12, cy + r * 0.02), (cx - r * 0.23, cy + r * 0.02)],
        fill=ACCENT + (70,),
    )
    glow = layer.filter(ImageFilter.GaussianBlur(18))
    base.alpha_composite(glow)
    base.alpha_composite(layer)


def draw_brand_lockup(base, cx, baseline_y, size_st=118, size_cn=88, sub="SHUNTIAN ESPORTS"):
    """三角洲三角徽标下方的 '顺天电竞' 品牌字标（微软雅黑粗体，共享基线）。"""
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f_st = F(FONT_CN_BOLD, size_st)
    f_cn = F(FONT_CN_BOLD, size_cn)
    w1 = d.textlength("顺天", font=f_st)
    w2 = d.textlength("电竞", font=f_cn)
    gap = 14
    x = cx - (w1 + gap + w2) / 2
    d.text((x, baseline_y), "顺天", font=f_st, fill=ACCENT + (242,), anchor="ls")
    d.text((x + w1 + gap, baseline_y), "电竞", font=f_cn, fill=TEXT + (250,), anchor="ls")
    if sub:
        d.text((cx, baseline_y + 22), sub, font=F(FONT_IMPACT, 22), fill=(255, 255, 255, 130), anchor="ma")
    base.alpha_composite(overlay)


def side_ruler(base):
    d = ImageDraw.Draw(base)
    for y in range(120, H - 120, 36):
        ln = 26 if (y // 36) % 4 == 0 else 14
        d.line([(0, y), (ln, y)], fill=ACCENT + (110,), width=2)
    d.line([(52, 84), (52, H - 84)], fill=(255, 255, 255, 22), width=1)


def make_bg(top, bottom, glow_center=(1520, 430)):
    base = vertical_gradient(W, H, top, bottom)
    base.alpha_composite(radial_glow((W, H), glow_center, 760, ACCENT, peak=42))
    base.alpha_composite(radial_glow((W, H), (260, 980), 700, (20, 90, 120), peak=46))
    base.alpha_composite(hex_grid_layer(W, H))
    side_ruler(base)
    return base



def draw_price_menu(base, x, y, w):
    """两行价目卡（换说法版）：机密 99 冲 1000W / 绝密 128 冲 888W [上不封顶]。返回底部 y。"""
    h = 196
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    rounded(d, (x, y, x + w, y + h), 20, fill=(9, 18, 22, 232), outline=ACCENT + (190,), width=3)
    for dx in range(x + 26, x + w - 26, 18):
        d.line([(dx, y + 98), (min(dx + 9, x + w - 26), y + 98)], fill=(255, 255, 255, 46), width=2)

    f_lab = F(FONT_CN_BOLD, 42)
    f_num = F(FONT_IMPACT, 92)
    f_bd = F(FONT_CN_BOLD, 40)

    # 第 1 行：机密 99 冲 1000W
    cy = y + 54
    cx = x + 30
    d.text((cx, cy), "机密", font=f_lab, fill=TEXT + (255,), anchor="lm")
    cx += d.textlength("机密", font=f_lab) + 16
    d.text((cx, cy + 2), "99", font=f_num, fill=ACCENT + (255,), anchor="lm")
    cx += d.textlength("99", font=f_num) + 16
    d.text((cx, cy), "冲", font=f_bd, fill=TEXT + (255,), anchor="lm")
    cx += d.textlength("冲", font=f_bd) + 16
    d.text((cx, cy + 2), "1000W", font=f_num, fill=ACCENT + (255,), anchor="lm")

    # 第 2 行：绝密 128 冲 888W [上不封顶]
    cy = y + 142
    cx = x + 30
    d.text((cx, cy), "绝密", font=f_lab, fill=TEXT + (255,), anchor="lm")
    cx += d.textlength("绝密", font=f_lab) + 16
    d.text((cx, cy + 2), "128", font=f_num, fill=ACCENT + (255,), anchor="lm")
    cx += d.textlength("128", font=f_num) + 16
    d.text((cx, cy), "冲", font=f_bd, fill=TEXT + (255,), anchor="lm")
    cx += d.textlength("冲", font=f_bd) + 16
    d.text((cx, cy + 2), "888W", font=f_num, fill=ACCENT + (255,), anchor="lm")
    cx += d.textlength("888W", font=f_num) + 14
    f_note = F(FONT_CN_BOLD, 26)
    nw = int(d.textlength("上不封顶", font=f_note) + 28)
    rounded(d, (cx, cy - 22, cx + nw, cy + 22), 22, fill=(176, 255, 64, 36), outline=ACCENT + (200,), width=2)
    d.text((cx + nw / 2, cy), "上不封顶", font=f_note, fill=ACCENT + (250,), anchor="mm")
    base.alpha_composite(overlay)
    return y + h


def make_ready_bg():
    base = make_bg((7, 11, 15), (16, 27, 35))

    # 右上/左下角装饰斜纹
    stripe = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripe)
    for i in range(-H, W, 28):
        sd.polygon(
            [(i, 0), (i + 10, 0), (i + 10 - 150, 150), (i - 150, 150)],
            fill=(255, 255, 255, 8),
        )
    base.alpha_composite(stripe)

    draw_emblem(base, 1515, 462, 240)
    draw_brand_lockup(base, 1515, 792)
    d = ImageDraw.Draw(base)

    # 顶部标识
    f_brand = F(FONT_CN_BOLD, 30)
    d.text((128, 82), "顺天电竞", font=f_brand, fill=ACCENT + (245,))
    tw = d.textlength("顺天电竞", font=f_brand)
    spaced_text(d, (128 + tw + 16, 90), "// DELTA FORCE // LIVE", F(FONT_IMPACT, 24), (205, 235, 212, 225), spacing=2)
    d.text((W - 128, 86), "顺天电竞 · 三角洲行动", font=F(FONT_CN_BOLD, 24), fill=TEXT_DIM + (230,), anchor="ra")

    # 开播准备 · 在线中 badge
    f_badge = F(FONT_CN_BOLD, 28)
    bw = int(d.textlength("开播准备 · 在线中", font=f_badge) + 46)
    rounded(d, (128, 146, 128 + bw, 146 + 54), 12, fill=ACCENT + (235,))
    d.text((128 + bw / 2, 146 + 27), "开播准备 · 在线中", font=f_badge, fill=INK + (255,), anchor="mm")

    # 主标题
    draw_text_shadow(base, (120, 226), "三角洲行动", F(FONT_CN_BOLD, 200), TEXT + (255,), ACCENT + (255,), offset=(7, 7))
    d = ImageDraw.Draw(base)

    # 英文副标题
    spaced_text(d, (128, 488), "DELTA FORCE", F(FONT_IMPACT, 64), ACCENT + (240,), spacing=10)

    # 两行价目卡（换说法）：机密 99 冲 1000W / 绝密 128 冲 888W [上不封顶]
    draw_price_menu(base, 128, 562, 820)
    d = ImageDraw.Draw(base)

    # 服务标签：绝密 / 体验局 / 绿玩 / 试训 / 单三
    end_x = draw_chips(d, 128, 770, ["绝密", "体验局", "绿玩", "试训", "单三"], fnt_size=27, h=50, gap=12, pad=24)
    d.text((end_x + 2, 795), "等", font=F(FONT_CN, 24), fill=TEXT_DIM + (230,), anchor="lm")

    # 招募 / 物资：试训队员 / 跑刀搭子 / 哈弗币补给（最后一个高亮）
    draw_chips(d, 128, 832, ["试训队员", "跑刀搭子", "哈弗币补给"], fnt_size=27, h=50, gap=12, pad=24, highlight_idx=(2,))

    return base.convert("RGB")


def make_end_bg():
    base = make_bg((6, 10, 13), (14, 24, 30), glow_center=(1500, 480))
    d = ImageDraw.Draw(base)
    draw_emblem(base, 1520, 452, 224)
    draw_brand_lockup(base, 1520, 764, size_st=106, size_cn=80)
    d = ImageDraw.Draw(base)

    f_brand = F(FONT_CN_BOLD, 30)
    d.text((128, 88), "顺天电竞", font=f_brand, fill=ACCENT + (240,))
    tw = d.textlength("顺天电竞", font=f_brand)
    spaced_text(d, (128 + tw + 16, 96), "// DELTA FORCE // OFFLINE", F(FONT_IMPACT, 24), (200, 220, 230, 200), spacing=2)
    rounded(d, (128, 148, 128 + 180, 148 + 54), 12, fill=(16, 26, 32, 228), outline=(255, 255, 255, 80), width=2)
    d.text((128 + 90, 148 + 27), "下播谢幕", font=F(FONT_CN_BOLD, 28), fill=TEXT + (240,), anchor="mm")

    draw_text_shadow(base, (118, 236), "下播了", F(FONT_CN_BOLD, 216), TEXT + (255,), ACCENT + (255,), offset=(7, 7))
    d = ImageDraw.Draw(base)

    spaced_text(d, (128, 540), "THANKS FOR WATCHING", F(FONT_IMPACT, 62), ACCENT + (235,), spacing=8)
    d.text((130, 630), "感谢陪伴 · 明天见", font=F(FONT_CN_BOLD, 46), fill=TEXT + (245,))

    # 下播也保留两行价目卡（换说法）
    draw_price_menu(base, 128, 700, 820)
    d = ImageDraw.Draw(base)

    # 服务 + 招募一行
    f_line = F(FONT_CN_BOLD, 26)
    s1 = "绝密 · 体验局 · 绿玩 · 试训 · 单三 ｜ "
    s2 = "试训队员 · 跑刀搭子 · 哈弗币补给"
    d.text((130, 908), s1, font=f_line, fill=TEXT_DIM + (245,))
    xo = 130 + d.textlength(s1, font=f_line)
    d.text((xo, 908), s2, font=f_line, fill=ACCENT + (245,))

    return base.convert("RGB")




def make_lower_third():
    w, h = 860, 150
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rounded(d, (0, 0, w - 1, h - 1), 20, fill=(8, 14, 18, 216), outline=ACCENT + (90,), width=2)
    rounded(d, (0, 0, 12, h - 1), 6, fill=ACCENT + (245,))
    d.text((40, 20), "顺天电竞 · 三角洲行动 · 绿玩带队", font=F(FONT_CN_BOLD, 42), fill=TEXT + (255,))
    d.text((42, 88), "机密 99 冲 1000W ｜ 绝密 128 冲 888W 上不封顶 ｜ 体验局 · 绿玩 · 单三", font=F(FONT_CN, 21), fill=TEXT_DIM + (240,))

    # 右上角 LIVE chip
    rounded(d, (w - 132, 22, w - 28, 62), 20, fill=(176, 255, 64, 34), outline=ACCENT + (190,), width=2)
    d.ellipse((w - 116, 34, w - 100, 50), fill=ACCENT + (255,))
    d.text((w - 90, 42), "在线中", font=F(FONT_CN_BOLD, 20), fill=ACCENT + (245,), anchor="lm")
    return img


def make_follow_badge():
    w, h = 380, 84
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 关注（实心）
    rounded(d, (0, 6, 180, 78), 36, fill=ACCENT + (240,))
    d.text((90, 42), "＋ 关注", font=F(FONT_CN_BOLD, 32), fill=(8, 14, 10, 255), anchor="mm")
    # 点赞（描边）——手绘爱心
    rounded(d, (200, 6, 380, 78), 36, fill=(8, 14, 18, 212), outline=ACCENT + (185,), width=2)
    heart = []
    for ang in range(0, 360, 8):
        t = math.radians(ang)
        hx = 16 * (math.sin(t) ** 3)
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((246 + hx * 0.95, 42 + hy * 0.95))
    d.polygon(heart, fill=(255, 92, 92, 255))
    d.text((274, 42), "点赞", font=F(FONT_CN_BOLD, 32), fill=TEXT + (245,), anchor="lm")
    return img




def make_live_frame_top():
    """直播中顶部品牌栏 1920×135（居中布局的上边框）。"""
    w, h = 1920, 135
    img = vertical_gradient(w, h, (7, 12, 16), (13, 23, 30))
    img.alpha_composite(hex_grid_layer(w, h, alpha=12))
    d = ImageDraw.Draw(img)
    d.rectangle([0, h - 3, w, h], fill=ACCENT + (235,))
    d.rectangle([0, h - 4, w, h - 3], fill=(255, 255, 255, 24))

    d.text((40, 67), "顺天电竞", font=F(FONT_CN_BOLD, 44), fill=ACCENT + (245,), anchor="lm")
    tw = d.textlength("顺天电竞", font=F(FONT_CN_BOLD, 44))
    spaced_text(d, (40 + tw + 16, 72), "SHUNTIAN ESPORTS", F(FONT_IMPACT, 24), (200, 230, 215, 200), spacing=3)

    d.text((w / 2, 67), "三角洲行动 · DELTA FORCE", font=F(FONT_CN_BOLD, 34), fill=TEXT + (255,), anchor="mm")

    f_b = F(FONT_CN_BOLD, 24)
    label = "在线中 · 欢迎观看"
    pw = int(d.textlength(label, font=f_b) + 40)
    rounded(d, (w - 40 - pw, 67 - 24, w - 40, 67 + 24), 24, fill=(176, 255, 64, 34), outline=ACCENT + (190,), width=2)
    d.text((w - 40 - pw / 2, 67), label, font=f_b, fill=ACCENT + (245,), anchor="mm")
    return img


def make_live_frame_bottom():
    """直播中底部信息栏 1920×135（居中布局的下边框）。"""
    w, h = 1920, 135
    img = vertical_gradient(w, h, (7, 12, 16), (13, 23, 30))
    img.alpha_composite(hex_grid_layer(w, h, alpha=12))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 3], fill=ACCENT + (235,))
    d.rectangle([0, 3, w, 4], fill=(255, 255, 255, 24))

    # 第 1 行：两档价目 + 上不封顶 + 保障文案
    f_lab = F(FONT_CN_BOLD, 30)
    f_num = F(FONT_IMPACT, 44)
    f_div = F(FONT_CN, 22)
    ex = rich_line(d, 40, 40, [
        ("机密 ", f_lab, TEXT + (255,)),
        ("99", f_num, ACCENT + (255,)),
        (" 冲 ", f_lab, TEXT + (255,)),
        ("1000W", f_num, ACCENT + (255,)),
        ("   ｜   ", f_div, TEXT_DIM + (200,)),
        ("绝密 ", f_lab, TEXT + (255,)),
        ("128", f_num, ACCENT + (255,)),
        (" 冲 ", f_lab, TEXT + (255,)),
        ("888W", f_num, ACCENT + (255,)),
    ])
    f_note = F(FONT_CN_BOLD, 22)
    nw = int(d.textlength("上不封顶", font=f_note) + 24)
    rounded(d, (ex + 10, 40 - 17, ex + 10 + nw, 40 + 17), 17, fill=(176, 255, 64, 36), outline=ACCENT + (200,), width=2)
    d.text((ex + 10 + nw / 2, 40), "上不封顶", font=f_note, fill=ACCENT + (250,), anchor="mm")
    d.text((w - 40, 40), "线下实体 · 安心保障", font=F(FONT_CN_BOLD, 26), fill=ACCENT + (245,), anchor="rm")

    # 第 2 行：服务 / 招募标签 + 互动福利
    draw_chips(d, 40, 74, ["绝密", "体验局", "绿玩", "试训", "单三", "试训队员", "跑刀搭子", "哈弗币补给"],
               fnt_size=21, h=38, gap=8, pad=16, radius=19, highlight_idx=(7,))
    d.text((w - 40, 93), "互动有礼 · 体验局", font=F(FONT_CN_BOLD, 24), fill=ACCENT + (245,), anchor="rm")
    return img


def make_live_frame_left():
    """直播中左侧品牌栏 240×810（居中布局的左边框）。"""
    w, h = 240, 810
    img = vertical_gradient(w, h, (7, 12, 16), (13, 23, 30))
    img.alpha_composite(hex_grid_layer(w, h, alpha=12))
    d = ImageDraw.Draw(img)
    d.rectangle([w - 3, 0, w, h], fill=ACCENT + (235,))
    d.rectangle([w - 4, 0, w - 3, h], fill=(255, 255, 255, 24))

    d.text((w / 2, 112), "顺天", font=F(FONT_CN_BOLD, 96), fill=ACCENT + (245,), anchor="mm")
    d.text((w / 2, 226), "电竞", font=F(FONT_CN_BOLD, 84), fill=TEXT + (252,), anchor="mm")
    d.text((w / 2, 296), "SHUNTIAN ESPORTS", font=F(FONT_IMPACT, 20), fill=(255, 255, 255, 140), anchor="mm")
    d.line([(40, 330), (w - 40, 330)], fill=ACCENT + (95,), width=2)

    draw_emblem(img, w // 2, 476, 74)
    d = ImageDraw.Draw(img)

    d.text((w / 2, 640), "抖音直播", font=F(FONT_CN_BOLD, 24), fill=TEXT_DIM + (230,), anchor="mm")
    d.text((w / 2, 678), "三角洲行动", font=F(FONT_CN_BOLD, 24), fill=TEXT_DIM + (230,), anchor="mm")
    return img


def make_live_frame_right():
    """直播中右侧互动栏 240×810（居中布局的右边框）。"""
    w, h = 240, 810
    img = vertical_gradient(w, h, (7, 12, 16), (13, 23, 30))
    img.alpha_composite(hex_grid_layer(w, h, alpha=12))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 3, h], fill=ACCENT + (235,))
    d.rectangle([3, 0, 4, h], fill=(255, 255, 255, 24))

    f_b = F(FONT_CN_BOLD, 24)
    label = "直播中"
    pw = int(d.textlength(label, font=f_b) + 44)
    rounded(d, ((w - pw) // 2, 92, (w + pw) // 2, 140), 24, fill=ACCENT + (235,))
    d.text((w / 2, 116), label, font=f_b, fill=(8, 14, 10, 255), anchor="mm")
    d.text((w / 2, 190), "欢迎观看", font=F(FONT_CN_BOLD, 30), fill=TEXT + (245,), anchor="mm")

    f_f = F(FONT_CN_BOLD, 32)
    rounded(d, (30, 258, 210, 314), 28, fill=ACCENT + (240,))
    d.text((120, 286), "＋ 关注", font=f_f, fill=(8, 14, 10, 255), anchor="mm")
    rounded(d, (30, 330, 210, 386), 28, fill=(8, 14, 18, 215), outline=ACCENT + (185,), width=2)
    heart = []
    for ang in range(0, 360, 8):
        t = math.radians(ang)
        hx = 16 * (math.sin(t) ** 3)
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((86 + hx * 0.85, 358 + hy * 0.85))
    d.polygon(heart, fill=(255, 92, 92, 255))
    d.text((116, 358), "点赞", font=f_f, fill=TEXT + (245,), anchor="lm")

    d.line([(40, 440), (w - 40, 440)], fill=ACCENT + (95,), width=2)
    d.text((w / 2, 500), "SHUNTIAN ESPORTS", font=F(FONT_IMPACT, 20), fill=(255, 255, 255, 130), anchor="mm")
    d.text((w / 2, 560), "祝你游戏愉快", font=F(FONT_CN_BOLD, 24), fill=TEXT_DIM + (230,), anchor="mm")

    draw_emblem(img, w // 2, 650, 62)
    d = ImageDraw.Draw(img)
    return img


def preview():
    import scene_templates as st

    preset = st.default_preset()
    mapping = [
        ("ready", "preview_ready.jpg"),
        ("live", "preview_game.jpg"),
        ("end", "preview_end.jpg"),
        ("examiner", "preview_examiner.jpg"),
        ("solo3", "preview_solo3.jpg"),
        ("trial", "preview_trial.jpg"),
        ("runner", "preview_runner.jpg"),
    ]
    for template_id, filename in mapping:
        st.render_preview(template_id, preset[template_id], (1280, 720)).save(
            os.path.join(ROOT, filename), quality=86
        )

    # 四套新增模板总览
    sheet = Image.new("RGB", (1920, 1080), (4, 9, 13))
    for index, template_id in enumerate(("examiner", "solo3", "trial", "runner")):
        tile = st.render_preview(template_id, preset[template_id], (960, 540))
        sheet.paste(tile, ((index % 2) * 960, (index // 2) * 540))
    sheet.save(os.path.join(ROOT, "preview_templates_contact.jpg"), quality=88)


def main():
    import scene_templates as st

    st.render_all_assets(st.default_preset(), ASSETS)
    preview()
    for f in sorted(os.listdir(ASSETS)):
        p = os.path.join(ASSETS, f)
        print(f"{f:24s} {os.path.getsize(p)/1024:8.1f} KB")


if __name__ == "__main__":
    main()
