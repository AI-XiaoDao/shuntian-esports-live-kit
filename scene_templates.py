#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""顺天电竞直播场景模板：固定版式 + 可编辑文案。

本模块是 Qt 配置器、预览和配置包生成器共用的唯一渲染入口。
所有上屏文案均来自模板字段，修改文案后会重新绘制 PNG，而不是只替换图片文件名。
"""
from __future__ import annotations

import copy
import math
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_assets as A


W, H = 1920, 1080
GAME_BOX = (240, 135, 1680, 945)  # left, top, right, bottom（right/bottom 不含）
BRAND_CN = "顺天电竞"
BRAND_EN = "DELTA ESCORT"
BRAND_SUB = "三角洲护航 · DELTA ESCORT"

FONT_CN_BOLD = A.FONT_CN_BOLD
FONT_CN = A.FONT_CN
FONT_IMPACT = (
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "bahnschrift.ttf")
    if os.path.isfile(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "bahnschrift.ttf"))
    else A.FONT_IMPACT
)
FONT_MONO = (
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "consolab.ttf")
    if os.path.isfile(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "consolab.ttf"))
    else FONT_IMPACT
)

# 与 stjlb.com 官网同一套视觉变量
ACCENT = (16, 196, 124, 255)         # --t-green #10c47c
ACCENT_BRIGHT = (15, 247, 150, 255)  # --t-green-2 #0ff796
ACCENT_DARK = (10, 169, 104, 255)    # --t-green-dark #0aa968
GOLD = (244, 207, 103, 255)          # --t-gold #f4cf67
GOLD_SOFT = (235, 204, 75, 255)      # --t-gold-2 #ebcc4b
RED = (255, 107, 107, 255)           # --red #ff6b6b
INK = (5, 7, 8)                      # --t-black #050708
INK2 = (14, 20, 21)                  # --t-panel #0e1415
INK3 = (20, 28, 30)                  # --t-panel-2 #141c1e
TEXT = (238, 244, 239)               # --t-ink #eef4ef
TEXT_DIM = (150, 160, 152)           # --t-muted #96a098
LINE = (233, 245, 238, 33)           # rgba(233,245,238,.13)
LINE_STRONG = (233, 245, 238, 66)    # rgba(233,245,238,.26)
# 兼容旧模板标识名
CYAN = ACCENT
ORANGE = GOLD
TEAL = ACCENT


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    default: str
    max_len: int = 32
    hint: str = ""


@dataclass(frozen=True)
class GroupSpec:
    title: str
    fields: Tuple[FieldSpec, ...]


@dataclass(frozen=True)
class TemplateSpec:
    id: str
    menu_title: str
    badge: str
    description: str
    accent: Tuple[int, int, int, int]
    groups: Tuple[GroupSpec, ...]


def G(title: str, *fields: FieldSpec) -> GroupSpec:
    return GroupSpec(title, tuple(fields))


def F(key: str, label: str, default: str, max_len: int = 32, hint: str = "") -> FieldSpec:
    return FieldSpec(key, label, default, max_len, hint)


PRICE_FIELDS_READY = (
    F("price1_name", "价目一 · 档位", "机密", 8),
    F("price1_price", "价目一 · 数字", "99", 8),
    F("price1_verb", "价目一 · 动词", "冲", 4),
    F("price1_value", "价目一 · 数值", "1000W", 10),
    F("price2_name", "价目二 · 档位", "绝密", 8),
    F("price2_price", "价目二 · 数字", "128", 8),
    F("price2_verb", "价目二 · 动词", "冲", 4),
    F("price2_value", "价目二 · 数值", "888W", 10),
    F("price2_note", "提示标签", "上不封顶", 10),
)


TEMPLATE_SPECS: Tuple[TemplateSpec, ...] = (
    TemplateSpec(
        id="ready",
        menu_title="开播准备",
        badge="基础 01",
        description="开播前等待页，保留双档价目、服务标签与招募信息。",
        accent=ACCENT,
        groups=(
            G(
                "标题",
                F("badge", "状态标签", "开播准备 · 在线中", 16),
                F("title", "主标题", "三角洲行动", 10),
                F("subtitle", "英文副标题", "DELTA FORCE", 20),
            ),
            G("双档价目", *PRICE_FIELDS_READY),
            G(
                "服务与招募",
                F("tags", "服务标签（用 / 分隔）", "绝密 / 体验局 / 绿玩 / 试训 / 单三", 48, "最多 5 项展示效果最佳"),
                F("recruit", "招募标签（用 / 分隔）", "试训队员 / 跑刀搭子 / 哈弗币补给", 48, "最后一项会高亮显示"),
            ),
        ),
    ),
    TemplateSpec(
        id="live",
        menu_title="游戏主屏 · 基础边框",
        badge="基础 02",
        description="居中边框式游戏主屏：游戏区 1440×810，四边不压游戏画面。",
        accent=ACCENT,
        groups=(
            G(
                "顶栏",
                F("center_title", "顶栏标题", "三角洲行动 · DELTA FORCE", 28),
                F("status", "状态标签", "在线中 · 欢迎观看", 18),
            ),
            G("双档价目与保障", *PRICE_FIELDS_READY, F("guarantee", "保障文案", "线下实体 · 安心保障", 18), F("promo", "互动文案", "互动有礼 · 体验局", 20)),
            G("底栏标签", F("tags", "服务 / 招募标签（用 | 分隔）", "绝密 | 体验局 | 绿玩 | 试训 | 单三 | 试训队员 | 跑刀搭子 | 哈弗币补给", 64)),
            G(
                "侧栏",
                F("left_sub1", "左栏文字 1", "抖音直播", 10),
                F("left_sub2", "左栏文字 2", "三角洲行动", 10),
                F("right_title", "右栏欢迎语", "欢迎观看", 14),
                F("follow_text", "关注按钮", "＋ 关注", 8),
                F("like_text", "点赞按钮", "点赞", 6),
                F("right_wish", "右栏祝福语", "祝你游戏愉快", 14),
            ),
        ),
    ),
    TemplateSpec(
        id="end",
        menu_title="下播谢幕",
        badge="基础 03",
        description="下播后的收尾页，完整保留价目、服务与招募文案。",
        accent=ACCENT,
        groups=(
            G(
                "谢幕标题",
                F("badge", "状态标签", "下播谢幕", 12),
                F("title", "主标题", "下播了", 8),
                F("subtitle", "英文副标题", "THANKS FOR WATCHING", 24),
                F("thanks", "感谢语", "感谢陪伴 · 明天见", 22),
            ),
            G("双档价目", *PRICE_FIELDS_READY),
            G("底栏", F("footer", "服务与招募文案", "绝密 · 体验局 · 绿玩 · 试训 · 单三 ｜ 试训队员 · 跑刀搭子 · 哈弗币补给", 64)),
        ),
    ),
    TemplateSpec(
        id="examiner",
        menu_title="考官模板 · 试训标准",
        badge="新增 04",
        description="按提取标准制作：单考 / 双考六档数据与装备说明，全部处于游戏区外侧。",
        accent=GOLD,
        groups=(
            G(
                "顶栏",
                F("top_title", "顶栏标题", "考官模板 · 试训标准", 24),
                F("top_status", "状态标签", "在线中 · 欢迎观看", 18),
            ),
            G(
                "左栏 · 单考",
                F("left_title", "左栏标题", "单考 · SOLO", 14),
                F("l1_name", "单考 1 · 名称", "顶尖", 8),
                F("l1_value", "单考 1 · 主数值", "3局18头", 12),
                F("l1_note", "单考 1 · 说明", "单局600W撤离", 18),
                F("l2_name", "单考 2 · 名称", "PRO", 8),
                F("l2_value", "单考 2 · 主数值", "3局24头", 12),
                F("l2_note", "单考 2 · 说明", "单局700W撤离", 18),
                F("l3_name", "单考 3 · 名称", "魔王", 8),
                F("l3_value", "单考 3 · 主数值", "3局28头", 12),
                F("l3_note", "单考 3 · 说明", "总带出1000W撤离", 18),
                F("left_footer", "左栏底注", "顺天电竞 · 试训标准", 18),
            ),
            G(
                "右栏 · 双考",
                F("right_title", "右栏标题", "双考 · DUO", 14),
                F("r1_name", "双考 1 · 名称", "顶尖", 8),
                F("r1_value", "双考 1 · 主数值", "3局26头", 12),
                F("r1_note", "双考 1 · 说明", "总价值1300W撤离", 18),
                F("r2_name", "双考 2 · 名称", "PRO", 8),
                F("r2_value", "双考 2 · 主数值", "击杀30头", 12),
                F("r2_note", "双考 2 · 说明", "总价值1800W撤离", 18),
                F("r3_name", "双考 3 · 名称", "魔王", 8),
                F("r3_value", "双考 3 · 主数值", "3局36头", 12),
                F("r3_note", "双考 3 · 说明", "总带出2000W", 18),
                F("right_footer", "右栏底注", "关注 · 点赞 · 欢迎观看", 18),
            ),
            G(
                "底栏 · 装备与保障",
                F("equip_title", "装备区标题", "装备说明", 10),
                F("equip_left", "装备说明 · 左", "顶尖 / PRO：红弹狙可用 · 不穿AW六套", 34),
                F("equip_right", "装备说明 · 右", "魔王：无限制", 18),
                F("bottom_guarantee", "保障文案", "线下实体 · 安心保障", 18),
                F("bottom_promo", "互动文案", "互动有礼 · 体验局", 20),
            ),
        ),
    ),
    TemplateSpec(
        id="solo3",
        menu_title="单三模板 · 单人三排",
        badge="新增 05",
        description="单三主题边框：1v3 标识、三组要点与双档价目，游戏区零遮挡。",
        accent=CYAN,
        groups=(
            G(
                "顶栏",
                F("top_title", "顶栏标题", "单三模板 · 单人三排", 24),
                F("top_status", "状态标签", "在线中 · 欢迎观看", 18),
            ),
            G(
                "左栏 · 主题",
                F("left_kicker", "英文眉题", "SOLO TRIO", 18),
                F("left_hero", "主题大字", "单三", 8),
                F("left_subtitle", "主题说明", "一个人 · 三排挑战", 18),
                F("left_point1", "要点 1", "独立入场", 14),
                F("left_point2", "要点 2", "独自应对", 14),
                F("left_point3", "要点 3", "挑战自我", 14),
            ),
            G(
                "右栏 · 信息",
                F("right_title", "右栏标题", "单三专场", 14),
                F("right_note1", "信息卡 1", "单人三排", 18),
                F("right_note2", "信息卡 2", "绿玩带队", 18),
                F("right_note3", "信息卡 3", "线下实体 · 安心保障", 18),
            ),
            G(
                "底栏",
                F("price_line", "价目通栏", "机密 99 冲 1000W ｜ 绝密 128 冲 888W ｜ 上不封顶", 46),
                F("bottom_tags", "标签（用 | 分隔）", "单三 | 绿玩 | 试训 | 试训队员 | 跑刀搭子", 46),
                F("bottom_promo", "互动文案", "互动有礼 · 体验局", 20),
            ),
        ),
    ),
    TemplateSpec(
        id="trial",
        menu_title="体验局模板 · 互动有礼",
        badge="新增 06",
        description="体验主题边框：突出互动体验局与关注点赞引导，不含平台敏感原词。",
        accent=ORANGE,
        groups=(
            G(
                "顶栏",
                F("top_title", "顶栏标题", "体验局模板 · 互动有礼", 24),
                F("top_status", "状态标签", "在线中 · 欢迎观看", 18),
            ),
            G(
                "左栏 · 主题",
                F("left_kicker", "英文眉题", "WELCOME", 18),
                F("left_hero", "主题大字", "体验局", 8),
                F("left_subtitle", "主题说明", "新朋友 · 轻松体验", 18),
                F("left_point1", "要点 1", "关注主播", 14),
                F("left_point2", "要点 2", "点亮爱心", 14),
                F("left_point3", "要点 3", "参与直播互动", 14),
            ),
            G(
                "右栏 · 信息",
                F("right_title", "右栏标题", "互动有礼", 14),
                F("right_note1", "信息卡 1", "体验局专场", 18),
                F("right_note2", "信息卡 2", "详情见直播间", 18),
                F("right_note3", "信息卡 3", "线下实体 · 安心保障", 18),
            ),
            G(
                "底栏",
                F("price_line", "价目通栏", "机密 99 冲 1000W ｜ 绝密 128 冲 888W ｜ 上不封顶", 46),
                F("bottom_tags", "标签（用 | 分隔）", "体验局 | 绿玩 | 试训 | 单三 | 哈弗币补给", 46),
                F("bottom_promo", "互动文案", "互动有礼 · 体验局", 20),
            ),
        ),
    ),
    TemplateSpec(
        id="runner",
        menu_title="跑刀模板 · 跑刀搭子",
        badge="新增 07",
        description="跑刀主题边框：跑刀搭子、哈弗币补给与路线探索信息，固定版式可改字。",
        accent=TEAL,
        groups=(
            G(
                "顶栏",
                F("top_title", "顶栏标题", "跑刀模板 · 跑刀搭子", 24),
                F("top_status", "状态标签", "在线中 · 欢迎观看", 18),
            ),
            G(
                "左栏 · 主题",
                F("left_kicker", "英文眉题", "RUN & LOOT", 18),
                F("left_hero", "主题大字", "跑刀", 8),
                F("left_subtitle", "主题说明", "轻装出发 · 一路向前", 18),
                F("left_point1", "要点 1", "跑刀搭子", 14),
                F("left_point2", "要点 2", "物资探索", 14),
                F("left_point3", "要点 3", "哈弗币补给", 14),
            ),
            G(
                "右栏 · 信息",
                F("right_title", "右栏标题", "跑刀搭子", 14),
                F("right_note1", "信息卡 1", "在线中", 18),
                F("right_note2", "信息卡 2", "欢迎观看", 18),
                F("right_note3", "信息卡 3", "线下实体 · 安心保障", 18),
            ),
            G(
                "底栏",
                F("price_line", "价目通栏", "机密 99 冲 1000W ｜ 绝密 128 冲 888W ｜ 上不封顶", 46),
                F("bottom_tags", "标签（用 | 分隔）", "跑刀搭子 | 哈弗币补给 | 绿玩 | 试训 | 单三", 46),
                F("bottom_promo", "互动文案", "互动有礼 · 体验局", 20),
            ),
        ),
    ),
)

TEMPLATE_BY_ID: Dict[str, TemplateSpec] = {t.id: t for t in TEMPLATE_SPECS}


def default_preset() -> Dict[str, Dict[str, str]]:
    return {
        spec.id: {f.key: f.default for group in spec.groups for f in group.fields}
        for spec in TEMPLATE_SPECS
    }


def normalize_preset(raw: Any) -> Dict[str, Dict[str, str]]:
    """合并导入配置，只接受已定义模板/字段，限制长度并清除换行。"""
    out = default_preset()
    if not isinstance(raw, dict):
        return out
    source = raw.get("templates", raw)
    if not isinstance(source, dict):
        return out
    for spec in TEMPLATE_SPECS:
        bucket = source.get(spec.id)
        if not isinstance(bucket, dict):
            continue
        for group in spec.groups:
            for f in group.fields:
                if f.key in bucket and isinstance(bucket[f.key], str):
                    value = re.sub(r"[\r\n\t]+", " ", bucket[f.key]).strip()
                    out[spec.id][f.key] = value[: f.max_len] or f.default
    return out


def field_map(spec: TemplateSpec) -> Dict[str, FieldSpec]:
    return {f.key: f for group in spec.groups for f in group.fields}


# --------------------------------------------------------------------------- #
# 绘图基础
# --------------------------------------------------------------------------- #
def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(6, int(size)))


def _linear_gradient(w: int, h: int, top: Tuple[int, int, int], bottom: Tuple[int, int, int]) -> Image.Image:
    """快速竖向渐变（不逐像素循环整张图）。"""
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(round(top[i] + (bottom[i] - top[i]) * t)) for i in range(3))
    return strip.resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")


def _radial_glow(size: Tuple[int, int], center: Tuple[int, int], radius: int, color: Tuple[int, int, int], peak: int = 72) -> Image.Image:
    w, h = size
    d = min(w, h)
    base = Image.radial_gradient("L").resize((radius * 2, radius * 2), Image.Resampling.BILINEAR)
    # PIL radial_gradient 中心为 0、边缘为 255；这里反过来并做平方衰减
    alpha = base.point(lambda v: int(peak * ((255 - v) / 255.0) ** 2))
    layer = Image.new("RGBA", (radius * 2, radius * 2), color + (0,))
    layer.putalpha(alpha)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(layer, (int(center[0] - radius), int(center[1] - radius)))
    return out


def _hex_layer(w: int, h: int, color: Tuple[int, int, int] = ACCENT[:3], alpha: int = 12) -> Image.Image:
    """官网同款技术网格：细方格 + 斜向透视主线 + 稀疏刻度。"""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    base_a = max(4, int(alpha * 0.55))
    step = 72
    for x in range(0, w + step, step):
        major = (x // step) % 4 == 0
        d.line((x, 0, x, h), fill=color + (min(70, alpha + (14 if major else 0)),), width=2 if major else 1)
    for y in range(0, h + step, step):
        major = (y // step) % 4 == 0
        d.line((0, y, w, y), fill=color + (min(70, alpha + (14 if major else 0)),), width=2 if major else 1)
    # 官网 Hero 的斜切透视装饰
    d.line((int(w * 0.55), 0, int(w * 0.26), h), fill=ACCENT[:3] + (max(10, base_a),), width=2)
    d.line((int(w * 0.64), 0, int(w * 0.35), h), fill=GOLD[:3] + (max(7, base_a - 3),), width=1)
    # 四角小刻度
    tick = min(28, max(12, w // 60))
    for x, y, sx, sy in ((18, 18, 1, 1), (w - 19, 18, -1, 1), (18, h - 19, 1, -1), (w - 19, h - 19, -1, -1)):
        d.line((x, y, x + sx * tick, y), fill=color + (min(80, alpha + 20),), width=2)
        d.line((x, y, x, y + sy * tick), fill=color + (min(80, alpha + 20),), width=2)
    return layer


def _rounded(d: ImageDraw.ImageDraw, box: Sequence[float], radius: int, fill=None, outline=None, width: int = 1) -> None:
    d.rounded_rectangle(tuple(int(v) for v in box), radius=radius, fill=fill, outline=outline, width=width)


def _fit_font(draw: ImageDraw.ImageDraw, text: str, font_path: str, max_size: int, min_size: int, max_width: float) -> ImageFont.FreeTypeFont:
    size = max_size
    f = _font(font_path, size)
    while size > min_size and draw.textlength(text, font=f) > max_width:
        size -= 2
        f = _font(font_path, size)
    return f


def _draw_fit(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[float, float],
    text: str,
    font_path: str,
    max_size: int,
    min_size: int,
    max_width: float,
    fill,
    anchor: str = "la",
) -> None:
    text = str(text)
    f = _fit_font(draw, text, font_path, max_size, min_size, max_width)
    if draw.textlength(text, font=f) > max_width:
        suffix = "…"
        while len(text) > 1 and draw.textlength(text + suffix, font=f) > max_width:
            text = text[:-1]
        text += suffix
    draw.text(xy, text, font=f, fill=fill, anchor=anchor)


def _spaced(draw: ImageDraw.ImageDraw, xy: Tuple[float, float], text: str, font: ImageFont.FreeTypeFont, fill, spacing: int = 2, anchor_mid: bool = False) -> float:
    x, y = xy
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * max(0, len(text) - 1)
    if anchor_mid:
        x -= total / 2
    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += cw + spacing
    return total


def _multi_gradient(w: int, h: int, stops: Sequence[Tuple[float, Tuple[int, int, int]]]) -> Image.Image:
    strip = Image.new("RGB", (1, max(1, h)))
    px = strip.load()
    for y in range(max(1, h)):
        t = y / max(1, h - 1)
        a, b, local = stops[0], stops[-1], 0.0
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                a, b = stops[i], stops[i + 1]
                span = max(1e-6, b[0] - a[0])
                local = (t - a[0]) / span
                break
        px[0, y] = tuple(int(round(a[1][c] + (b[1][c] - a[1][c]) * local)) for c in range(3))
    return strip.resize((max(1, w), max(1, h)), Image.Resampling.BILINEAR).convert("RGBA")


def _draw_gradient_fit(
    base: Image.Image,
    xy: Tuple[float, float],
    text: str,
    font_path: str,
    max_size: int,
    min_size: int,
    max_width: float,
    stops: Sequence[Tuple[float, Tuple[int, int, int]]] = (
        (0.0, (255, 255, 255)),
        (0.42, (255, 245, 206)),
        (1.0, (244, 207, 103)),
    ),
    anchor: str = "la",
) -> None:
    """官网 H1 同款白→暖白→金渐变字。"""
    measure = ImageDraw.Draw(base)
    text = str(text)
    font = _fit_font(measure, text, font_path, max_size, min_size, max_width)
    bbox = measure.textbbox(xy, text, font=font, anchor=anchor)
    x0, y0 = max(0, int(bbox[0])), max(0, int(bbox[1]))
    x1, y1 = min(base.width, int(bbox[2]) + 1), min(base.height, int(bbox[3]) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).text((xy[0] - x0, xy[1] - y0), text, font=font, fill=255, anchor=anchor)
    grad = _multi_gradient(x1 - x0, y1 - y0, stops)
    grad.putalpha(mask)
    base.alpha_composite(grad, (x0, y0))


def _corner_brackets(draw: ImageDraw.ImageDraw, box: Sequence[float], color, size: int = 18, width: int = 2) -> None:
    x0, y0, x1, y1 = [int(v) for v in box]
    s = min(size, max(6, (x1 - x0) // 5), max(6, (y1 - y0) // 5))
    draw.line((x0, y0, x0 + s, y0), fill=color, width=width)
    draw.line((x0, y0, x0, y0 + s), fill=color, width=width)
    draw.line((x1, y0, x1 - s, y0), fill=color, width=width)
    draw.line((x1, y0, x1, y0 + s), fill=color, width=width)
    draw.line((x0, y1, x0 + s, y1), fill=color, width=width)
    draw.line((x0, y1, x0, y1 - s), fill=color, width=width)
    draw.line((x1, y1, x1 - s, y1), fill=color, width=width)
    draw.line((x1, y1, x1, y1 - s), fill=color, width=width)


def _brand_header_base(
    base: Image.Image,
    x: float = 36,
    cy: float = 67,
    logo_d: int = 68,
    accent: Tuple[int, int, int, int] = ACCENT,
    subtext: str = BRAND_SUB,
) -> float:
    """官网桌面端 Header 品牌区：圆标 + 顺天电竞 + 三角洲护航 · DELTA ESCORT。"""
    logo = _load_brand_logo()
    lx, ly = int(x), int(cy - logo_d / 2)
    if logo is not None:
        ring = Image.new("RGBA", base.size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse((lx - 3, ly - 3, lx + logo_d + 2, ly + logo_d + 2), fill=INK + (255,), outline=accent[:3] + (145,), width=2)
        base.alpha_composite(ring)
        base.alpha_composite(logo.resize((logo_d, logo_d), Image.Resampling.LANCZOS), (lx, ly))
    d = ImageDraw.Draw(base)
    tx = lx + logo_d + 14
    d.text((tx, cy - 15), BRAND_CN, font=_font(FONT_CN_BOLD, 29), fill=TEXT + (255,), anchor="lm")
    _draw_fit(d, (tx + 1, cy + 17), subtext, FONT_IMPACT, 17, 11, max(150, 360 - logo_d), accent[:3] + (235,), anchor="lm")
    return tx + d.textlength(BRAND_CN, font=_font(FONT_CN_BOLD, 29)) + 18


def _split_tags(text: str, limit: int = 12) -> List[str]:
    items = [x.strip() for x in re.split(r"[|｜/]+", str(text or "")) if x.strip()]
    return items[:limit] or [""]


def _draw_chips(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    items: Iterable[str],
    max_width: float,
    accent: Tuple[int, int, int, int],
    size: int = 26,
    height: int = 50,
    gap: int = 12,
    pad: int = 22,
    highlight_last: bool = False,
) -> float:
    labels = [s for s in items if s][:12]
    if not labels:
        return x
    min_size = 14
    while min_size <= size:
        f = _font(FONT_CN_BOLD, size)
        widths = [int(draw.textlength(label, font=f) + pad * 2) for label in labels]
        total = sum(widths) + gap * max(0, len(widths) - 1)
        if total <= max_width:
            break
        size -= 1
        pad = max(10, pad - 1)
    else:
        f = _font(FONT_CN_BOLD, min_size)
        widths = [int(draw.textlength(label, font=f) + 20) for label in labels]
        total = sum(widths) + gap * max(0, len(widths) - 1)

    cx = x
    for i, (label, chip_w) in enumerate(zip(labels, widths)):
        if cx + chip_w > x + max_width + 2:
            break
        highlighted = highlight_last and i == len(labels) - 1
        if highlighted:
            _rounded(draw, (cx, y, cx + chip_w, y + height), height // 2, fill=accent)
            draw.text((cx + chip_w / 2, y + height / 2), label, font=f, fill=(7, 14, 10, 255), anchor="mm")
        else:
            _rounded(
                draw,
                (cx, y, cx + chip_w, y + height),
                height // 2,
                fill=accent[:3] + (18,),
                outline=accent[:3] + (100,),
                width=1,
            )
            draw.text((cx + chip_w / 2, y + height / 2), label, font=f, fill=TEXT + (255,), anchor="mm")
        cx += chip_w + gap
    return cx


def _price_pill(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    accent: Tuple[int, int, int, int],
    size: int = 22,
    height: int = 44,
    gap: int = 12,
    max_width: float = 0,
) -> float:
    """官网 hero-exp-item 胶囊：深色底、细彩色描边、白标签 + 金色数字。"""
    raw = str(text or "").strip()
    if not raw:
        return x
    pad = 16
    scale = 1.0
    while True:
        tokens = re.findall(r"[0-9A-Za-z¥.]+|[^0-9A-Za-z¥.]+", raw)
        fonts = [
            _font(FONT_IMPACT if re.search(r"[0-9A-Za-z¥.]", token) else FONT_CN_BOLD, max(14, int(size * scale)))
            for token in tokens
        ]
        widths = [draw.textlength(token, font=font) for token, font in zip(tokens, fonts)]
        pill_w = int(sum(widths) + pad * 2)
        if not max_width or pill_w <= max_width or scale <= 0.68:
            break
        scale -= 0.04
    if max_width and pill_w > max_width:
        pill_w = int(max_width)
    _rounded(draw, (x, y, x + pill_w, y + height), height // 2, fill=accent[:3] + (18,), outline=accent[:3] + (100,), width=1)
    cx = x + pad
    cy = y + height / 2
    for token, font in zip(tokens, fonts):
        is_num = bool(re.search(r"[0-9A-Za-z¥.]", token))
        draw.text((cx, cy), token, font=font, fill=GOLD[:3] + (255,) if is_num else TEXT + (255,), anchor="lm")
        cx += draw.textlength(token, font=font)
    return x + pill_w + gap


_BRAND_LOGO: Image.Image | None = None


def _load_brand_logo() -> Image.Image | None:
    global _BRAND_LOGO
    if _BRAND_LOGO is not None:
        return _BRAND_LOGO
    bases = [
        os.path.join(getattr(sys, "_MEIPASS", ""), "brand_logo.png"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_logo.png"),
    ]
    for path in bases:
        if path and os.path.isfile(path):
            logo = Image.open(path).convert("RGBA")
            bbox = logo.getchannel("A").getbbox()
            if bbox:
                logo = logo.crop(bbox)
            _BRAND_LOGO = logo
            return logo
    return None


def _emblem(base: Image.Image, cx: float, cy: float, r: float, accent: Tuple[int, int, int, int]) -> None:
    """在固定品牌位放置顺天电竞圆标；找不到资源时回退到旧三角徽标。"""
    logo = _load_brand_logo()
    if logo is not None:
        diameter = max(40, int(r * 1.95))
        x = int(round(cx - diameter / 2))
        y = int(round(cy - diameter / 2))
        ring = max(4, int(r * 0.07))
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        box = (x - ring, y - ring, x + diameter + ring - 1, y + diameter + ring - 1)
        d.ellipse(box, fill=(4, 9, 12, 255), outline=accent[:3] + (185,), width=max(2, int(r * 0.035)))
        glow = layer.filter(ImageFilter.GaussianBlur(max(4, int(r * 0.08))))
        base.alpha_composite(glow)
        base.alpha_composite(layer)
        resized = logo.resize((diameter, diameter), Image.Resampling.LANCZOS)
        base.alpha_composite(resized, (x, y))
        return

    # 兜底图形：仅当 brand_logo.png 意外缺失时显示
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = (cx, cy - r)
    left = (cx - r * 0.86, cy + r * 0.62)
    right = (cx + r * 0.86, cy + r * 0.62)
    d.line([top, left, right, top], fill=accent[:3] + (235,), width=max(4, int(r * 0.04)), joint="curve")
    base.alpha_composite(layer)


def _brand_lockup(base: Image.Image, cx: float, baseline_y: float, accent: Tuple[int, int, int, int], size_cn: int = 96, size_alt: int = 82) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f1 = _font(FONT_CN_BOLD, size_cn)
    f2 = _font(FONT_CN_BOLD, size_alt)
    w1 = d.textlength("顺天", font=f1)
    w2 = d.textlength("电竞", font=f2)
    gap = 12
    x = cx - (w1 + gap + w2) / 2
    d.text((x, baseline_y), "顺天", font=f1, fill=accent[:3] + (245,), anchor="ls")
    d.text((x + w1 + gap, baseline_y), "电竞", font=f2, fill=TEXT + (255,), anchor="ls")
    d.text((cx, baseline_y + 18), BRAND_EN, font=_font(FONT_IMPACT, 20), fill=(255, 255, 255, 135), anchor="ma")
    base.alpha_composite(overlay)


def _bg(top=(5, 7, 8), bottom=(10, 15, 15), accent=ACCENT, glow_center=(1420, 80)) -> Image.Image:
    """官网 Hero 同款：近黑底 + 右上金色柔光 + 左下绿色柔光 + 技术网格。"""
    base = _linear_gradient(W, H, (5, 7, 8), (10, 15, 15))
    base.alpha_composite(_radial_glow((W, H), glow_center, 900, GOLD[:3], peak=38))
    base.alpha_composite(_radial_glow((W, H), (230, 980), 800, ACCENT[:3], peak=34))
    base.alpha_composite(_hex_layer(W, H, ACCENT[:3], alpha=13))
    d = ImageDraw.Draw(base)
    # 官网顶部绿色进度线
    d.rectangle((0, 0, W, 2), fill=ACCENT[:3] + (185,))
    d.rectangle((0, H - 1, W, H), fill=(255, 255, 255, 10))
    return base


def _price_menu(base: Image.Image, x: int, y: int, w: int, v: Dict[str, str], accent=ACCENT) -> int:
    h = 196
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rows = (
        ("price1_name", "price1_price", "price1_verb", "price1_value"),
        ("price2_name", "price2_price", "price2_verb", "price2_value"),
    )
    for idx, keys in enumerate(rows):
        row_acc = ACCENT if idx == 0 else GOLD
        ry = y + idx * 100
        box = (x, ry, x + w, ry + 88)
        _rounded(d, box, 4, fill=(8, 12, 13, 224), outline=row_acc[:3] + (82,), width=2)
        d.rectangle((x, ry + 9, x + 4, ry + 78), fill=row_acc[:3] + (235,))
        _corner_brackets(d, (x + 10, ry + 8, x + w - 10, ry + 80), row_acc[:3] + (95,), size=13, width=2)
        cy = ry + 44
        cx = x + 28
        avail_end = x + w - 28
        if idx == 1:
            note = v.get("price2_note", "")
            note_f = _font(FONT_CN_BOLD, 22)
            note_w = min(200, int(d.textlength(note, font=note_f) + 26)) if note else 0
            if note_w:
                avail_end -= note_w + 12
        parts = [v.get(k, "") for k in keys]
        scale = 1.0
        gap = 12

        def row_fonts(k: float):
            return [
                _font(FONT_CN_BOLD, max(16, int(31 * k))),
                _font(FONT_IMPACT, max(26, int(58 * k))),
                _font(FONT_CN_BOLD, max(15, int(28 * k))),
                _font(FONT_IMPACT, max(26, int(58 * k))),
            ]

        fonts = row_fonts(scale)
        while sum(d.textlength(p, font=f) for p, f in zip(parts, fonts)) + gap * 3 > avail_end - cx and scale > 0.55:
            scale -= 0.05
            fonts = row_fonts(scale)
        for j, (text, font) in enumerate(zip(parts, fonts)):
            fill = row_acc[:3] + (255,) if j in (1, 3) else TEXT + (255,)
            d.text((cx, cy + (2 if j in (1, 3) else 0)), text, font=font, fill=fill, anchor="lm")
            cx += d.textlength(text, font=font) + gap
        if idx == 1 and note_w:
            note_x = x + w - 26 - note_w
            _rounded(d, (note_x, cy - 21, note_x + note_w, cy + 21), 21, fill=row_acc[:3] + (24,), outline=row_acc[:3] + (130,), width=1)
            _draw_fit(d, (note_x + note_w / 2, cy), note, FONT_CN_BOLD, 22, 14, note_w - 14, GOLD[:3] + (250,), anchor="mm")
    base.alpha_composite(layer)
    return y + h


def _brand_header(d: ImageDraw.ImageDraw, accent=ACCENT, right_text: str = "") -> None:
    # 兼容旧调用：新模板主流程使用 _brand_header_base(base, ...)
    d.text((42, 68), BRAND_CN, font=_font(FONT_CN_BOLD, 38), fill=TEXT + (245,), anchor="lm")
    tw = d.textlength(BRAND_CN, font=_font(FONT_CN_BOLD, 38))
    _spaced(d, (42 + tw + 18, 73), BRAND_EN, _font(FONT_MONO, 20), accent[:3] + (210,), spacing=2)
    if right_text:
        _draw_fit(d, (W - 42, 68), right_text, FONT_CN_BOLD, 24, 16, 460, TEXT_DIM + (235,), anchor="rm")


# --------------------------------------------------------------------------- #
# 基础三套：开播准备 / 游戏主屏 / 下播谢幕
# --------------------------------------------------------------------------- #
def _brand_showcase(
    base: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    tag: str,
    headline: str,
    subline: str,
    items: Sequence[str],
    accent: Tuple[int, int, int, int],
) -> None:
    """官网套餐卡同款：细边框、角标、圆标、白→金渐变标题与底部胶囊标签。"""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    _rounded(d, (x, y, x + w, y + h), 4, fill=(8, 12, 13, 214), outline=LINE_STRONG, width=1)
    _corner_brackets(d, (x + 10, y + 10, x + w - 10, y + h - 10), accent[:3] + (135,), size=22, width=2)
    d.line((x + 24, y + 112, x + w - 24, y + 112), fill=LINE, width=1)
    # 顶部：圆标 + 品牌副标题 + 状态标签
    logo = _load_brand_logo()
    if logo is not None:
        d.ellipse((x + 26, y + 28, x + 92, y + 94), fill=INK + (255,), outline=accent[:3] + (120,), width=2)
        base.alpha_composite(layer)
        base.alpha_composite(logo.resize((60, 60), Image.Resampling.LANCZOS), (x + 29, y + 31))
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
    else:
        base.alpha_composite(layer)
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
    d.text((x + 106, y + 44), BRAND_CN, font=_font(FONT_CN_BOLD, 29), fill=TEXT + (255,), anchor="lm")
    _draw_fit(d, (x + 107, y + 77), BRAND_SUB, FONT_IMPACT, 16, 11, 270, accent[:3] + (235,), anchor="lm")
    tf = _font(FONT_MONO, 14)
    tw = int(d.textlength(tag, font=tf) + 22)
    _rounded(d, (x + w - 24 - tw, y + 34, x + w - 24, y + 64), 2, fill=accent[:3] + (22,), outline=accent[:3] + (105,), width=1)
    d.text((x + w - 24 - tw / 2, y + 49), tag, font=tf, fill=accent[:3] + (245,), anchor="mm")
    base.alpha_composite(layer)
    # 中部大圆标
    cx, cy = x + w / 2, y + int(h * 0.46)
    dia = min(270, h - 340)
    if dia >= 70:
        ring = Image.new("RGBA", base.size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse((cx - dia / 2 - 16, cy - dia / 2 - 16, cx + dia / 2 + 16, cy + dia / 2 + 16), fill=(4, 8, 8, 210), outline=accent[:3] + (55,), width=2)
        rd.ellipse((cx - dia / 2 - 7, cy - dia / 2 - 7, cx + dia / 2 + 7, cy + dia / 2 + 7), outline=accent[:3] + (120,), width=2)
        base.alpha_composite(ring)
        if logo is not None:
            base.alpha_composite(logo.resize((dia, dia), Image.Resampling.LANCZOS), (int(cx - dia / 2), int(cy - dia / 2)))
    # 底部渐变标题 + 英文副标题
    hy = y + h - 212
    _draw_gradient_fit(base, (cx, hy), headline, FONT_CN_BOLD, 58, 34, w - 74, anchor="ma")
    d = ImageDraw.Draw(base)
    _draw_fit(d, (cx, hy + 88), subline, FONT_MONO, 17, 11, w - 76, accent[:3] + (225,), anchor="ma")
    _draw_chips(d, x + 34, y + h - 76, items, w - 68, accent, size=20, height=42, gap=9, pad=16)


def render_ready_bg(v: Dict[str, str]) -> Image.Image:
    base = _bg()
    _brand_header_base(base, x=120, cy=72, logo_d=72, accent=ACCENT)
    d = ImageDraw.Draw(base)
    _draw_fit(d, (W - 120, 72), "LIVE PREP  //  001", FONT_MONO, 18, 12, 360, ACCENT[:3] + (210,), anchor="rm")
    d.text((128, 160), "DELTA ESCORT // LIVE PREP", font=_font(FONT_MONO, 18), fill=ACCENT[:3] + (235,), anchor="la")
    badge = v.get("badge", "")
    f_badge = _fit_font(d, badge, FONT_CN_BOLD, 27, 18, 520)
    bw = int(d.textlength(badge, font=f_badge) + 44)
    _rounded(d, (128, 192, 128 + bw, 246), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.text((128 + bw / 2, 219), badge, font=f_badge, fill=(3, 16, 9, 255), anchor="mm")
    _draw_gradient_fit(base, (118, 282), v.get("title", ""), FONT_CN_BOLD, 180, 96, 1020, anchor="la")
    d = ImageDraw.Draw(base)
    _draw_fit(d, (128, 494), v.get("subtitle", ""), FONT_MONO, 50, 30, 920, ACCENT_BRIGHT[:3] + (240,), anchor="la")
    _price_menu(base, 128, 564, 820, v, ACCENT)
    d = ImageDraw.Draw(base)
    _draw_chips(d, 128, 778, _split_tags(v.get("tags", "")), 820, ACCENT, size=24, height=46, gap=10, pad=20)
    _draw_chips(d, 128, 838, _split_tags(v.get("recruit", "")), 820, GOLD, size=24, height=46, gap=10, pad=20, highlight_last=True)
    _brand_showcase(
        base,
        1232,
        138,
        568,
        790,
        "LIVE / ONLINE",
        BRAND_CN,
        "DELTA ESCORT · STJLB.COM",
        _split_tags(v.get("tags", ""))[:4],
        ACCENT,
    )
    return base.convert("RGB")


def render_end_bg(v: Dict[str, str]) -> Image.Image:
    base = _bg((5, 7, 8), (10, 15, 15), ACCENT, glow_center=(1420, 80))
    _brand_header_base(base, x=120, cy=72, logo_d=72, accent=GOLD)
    d = ImageDraw.Draw(base)
    _draw_fit(d, (W - 120, 72), "OFFLINE  //  THANK YOU", FONT_MONO, 18, 12, 400, GOLD[:3] + (215,), anchor="rm")
    d.text((128, 158), "DELTA ESCORT // OFFLINE", font=_font(FONT_MONO, 18), fill=ACCENT[:3] + (235,), anchor="la")
    badge = v.get("badge", "")
    f_b = _fit_font(d, badge, FONT_CN_BOLD, 26, 18, 260)
    bw = max(150, int(d.textlength(badge, font=f_b) + 42))
    _rounded(d, (128, 190, 128 + bw, 242), 2, fill=(5, 7, 8, 150), outline=LINE_STRONG, width=1)
    d.text((128 + bw / 2, 216), badge, font=f_b, fill=TEXT + (245,), anchor="mm")
    _draw_gradient_fit(base, (118, 278), v.get("title", ""), FONT_CN_BOLD, 188, 104, 1000, anchor="la")
    d = ImageDraw.Draw(base)
    _draw_fit(d, (128, 494), v.get("subtitle", ""), FONT_MONO, 48, 28, 920, ACCENT_BRIGHT[:3] + (235,), anchor="la")
    _draw_fit(d, (130, 574), v.get("thanks", ""), FONT_CN_BOLD, 44, 25, 980, TEXT + (245,), anchor="la")
    _price_menu(base, 128, 648, 820, v, ACCENT)
    d = ImageDraw.Draw(base)
    footer = v.get("footer", "")
    footer_items = [p.strip() for p in re.split(r"[｜|]", footer) if p.strip()]
    _draw_fit(d, (130, 882), footer, FONT_CN_BOLD, 24, 15, 1030, GOLD[:3] + (238,), anchor="la")
    _brand_showcase(
        base,
        1232,
        156,
        568,
        756,
        "OFFLINE / THANKS",
        "感谢陪伴",
        "DELTA ESCORT · STJLB.COM",
        _split_tags(footer_items[-1] if footer_items else "")[:4],
        GOLD,
    )
    return base.convert("RGB")


def make_lower_third() -> Image.Image:
    w, h = 860, 150
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _rounded(d, (0, 0, w - 1, h - 1), 4, fill=(8, 12, 13, 232), outline=LINE_STRONG, width=1)
    d.rectangle((0, 0, 5, h - 1), fill=ACCENT[:3] + (255,))
    _corner_brackets(d, (12, 10, w - 10, h - 10), ACCENT[:3] + (110,), size=18, width=2)
    d.text((38, 32), "DELTA ESCORT // LIVE", font=_font(FONT_MONO, 17), fill=ACCENT[:3] + (235,), anchor="la")
    _draw_fit(d, (38, 56), f"{BRAND_CN} · 三角洲护航 · 绿玩带队", FONT_CN_BOLD, 38, 23, 610, TEXT + (255,), anchor="la")
    _draw_fit(d, (40, 104), "机密 99 冲 1000W ｜ 绝密 128 冲 888W 上不封顶 ｜ 体验局 · 绿玩 · 单三", FONT_CN_BOLD, 20, 13, 760, GOLD[:3] + (235,), anchor="la")
    _rounded(d, (w - 132, 28, w - 28, 68), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.ellipse((w - 116, 41, w - 102, 55), fill=(3, 16, 9, 255))
    d.text((w - 92, 48), "在线中", font=_font(FONT_CN_BOLD, 20), fill=(3, 16, 9, 255), anchor="lm")
    return img


def make_follow_badge() -> Image.Image:
    w, h = 380, 84
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _rounded(d, (0, 8, 180, 76), 3, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.text((90, 42), "＋ 关注", font=_font(FONT_CN_BOLD, 30), fill=(3, 16, 9, 255), anchor="mm")
    _rounded(d, (200, 8, 380, 76), 3, fill=(5, 7, 8, 170), outline=(255, 255, 255, 100), width=1)
    heart = []
    for ang in range(0, 360, 8):
        t = math.radians(ang)
        hx = 16 * (math.sin(t) ** 3)
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((244 + hx * 0.9, 42 + hy * 0.9))
    d.polygon(heart, fill=RED[:3] + (255,))
    d.text((274, 42), "点赞", font=_font(FONT_CN_BOLD, 30), fill=TEXT + (250,), anchor="lm")
    return img


def render_live_frame_top(v: Dict[str, str]) -> Image.Image:
    w, h = 1920, 135
    img = _linear_gradient(w, h, (5, 7, 8), (10, 15, 15))
    img.alpha_composite(_radial_glow((w, h), (w * 0.78, 0), 520, GOLD[:3], peak=32))
    img.alpha_composite(_hex_layer(w, h, ACCENT[:3], alpha=11))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, 2), fill=ACCENT[:3] + (210,))
    d.rectangle((0, h - 2, w, h), fill=ACCENT[:3] + (105,))
    _brand_header_base(img, x=34, cy=68, logo_d=70, accent=ACCENT)
    d = ImageDraw.Draw(img)
    d.text((w / 2, 45), "DELTA ESCORT // LIVE STAGE", font=_font(FONT_MONO, 15), fill=ACCENT[:3] + (220,), anchor="mm")
    _draw_fit(d, (w / 2, 84), v.get("center_title", ""), FONT_CN_BOLD, 33, 20, 720, TEXT + (255,), anchor="mm")
    status = v.get("status", "")
    f_b = _fit_font(d, status, FONT_CN_BOLD, 22, 15, 340)
    pw = int(d.textlength(status, font=f_b) + 40)
    _rounded(d, (w - 38 - pw, 43, w - 38, 88), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.ellipse((w - 38 - pw + 14, 60, w - 38 - pw + 26, 72), fill=(3, 16, 9, 255))
    d.text((w - 38 - pw / 2 + 8, 65.5), status, font=f_b, fill=(3, 16, 9, 255), anchor="mm")
    return img


def render_live_frame_bottom(v: Dict[str, str]) -> Image.Image:
    w, h = 1920, 135
    img = _linear_gradient(w, h, (5, 7, 8), (10, 15, 15))
    img.alpha_composite(_radial_glow((w, h), (230, 140), 540, ACCENT[:3], peak=30))
    img.alpha_composite(_hex_layer(w, h, ACCENT[:3], alpha=11))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 2], fill=ACCENT[:3] + (185,))
    d.line((0, 2, w, 2), fill=(255, 255, 255, 18), width=1)

    guarantee = v.get("guarantee", "")
    f_g = _fit_font(d, guarantee, FONT_CN_BOLD, 23, 15, 310)
    gx = w - 40 - d.textlength(guarantee, font=f_g)
    d.text((w - 40, 43), guarantee, font=f_g, fill=GOLD[:3] + (245,), anchor="rm")

    c1 = " ".join(str(v.get(k, "")) for k in ("price1_name", "price1_price", "price1_verb", "price1_value")).strip()
    c2 = " ".join(str(v.get(k, "")) for k in ("price2_name", "price2_price", "price2_verb", "price2_value")).strip()
    price_limit = max(500, gx - 40 - 460)
    start = 40
    cx = _price_pill(d, start, 17, c1, ACCENT, size=21, height=44, gap=10, max_width=price_limit * 0.50)
    if cx + 120 < gx - 70:
        cx = _price_pill(d, cx, 17, c2, GOLD, size=21, height=44, gap=10, max_width=max(180, min(price_limit * 0.50, gx - cx - 82)))
    note = v.get("price2_note", "")
    if note and cx + 80 < gx - 30:
        nf = _font(FONT_CN_BOLD, 19)
        nw = int(d.textlength(note, font=nf) + 24)
        if cx + nw < gx - 20:
            _rounded(d, (cx, 20, cx + nw, 58), 19, fill=GOLD[:3] + (18,), outline=GOLD[:3] + (105,), width=1)
            d.text((cx + nw / 2, 39), note, font=nf, fill=GOLD[:3] + (245,), anchor="mm")

    promo = v.get("promo", "")
    f_promo = _fit_font(d, promo, FONT_CN_BOLD, 22, 14, 330)
    d.text((w - 40, 96), promo, font=f_promo, fill=ACCENT_BRIGHT[:3] + (245,), anchor="rm")
    p_left = w - 40 - d.textlength(promo, font=f_promo) - 24 if promo else w - 40
    _draw_chips(d, 40, 77, _split_tags(v.get("tags", "")), max(400, p_left - 60), ACCENT, size=19, height=36, gap=8, pad=15)
    return img


def render_live_frame_left(v: Dict[str, str]) -> Image.Image:
    w, h = 240, 810
    img = _linear_gradient(w, h, (5, 7, 8), (10, 15, 15))
    img.alpha_composite(_radial_glow((w, h), (120, 100), 260, GOLD[:3], peak=25))
    img.alpha_composite(_hex_layer(w, h, ACCENT[:3], alpha=11))
    d = ImageDraw.Draw(img)
    d.rectangle([w - 2, 0, w - 1, h], fill=ACCENT[:3] + (105,))
    d.text((w / 2, 38), "LIVE  //  DELTA", font=_font(FONT_MONO, 15), fill=ACCENT[:3] + (220,), anchor="mm")
    _emblem(img, w // 2, 126, 58, ACCENT)
    d = ImageDraw.Draw(img)
    d.text((w / 2, 220), BRAND_CN, font=_font(FONT_CN_BOLD, 34), fill=TEXT + (255,), anchor="mm")
    _draw_fit(d, (w / 2, 260), "三角洲护航 · DELTA ESCORT", FONT_IMPACT, 14, 10, 212, ACCENT[:3] + (235,), anchor="mm")
    d.line((28, 302, w - 28, 302), fill=LINE, width=1)
    _draw_fit(d, (w / 2, 350), "// DELTA FORCE", FONT_MONO, 15, 11, 200, GOLD[:3] + (225,), anchor="mm")
    d.text((w / 2, 408), "三角洲", font=_font(FONT_CN_BOLD, 48), fill=TEXT + (255,), anchor="mm")
    d.text((w / 2, 466), "行动", font=_font(FONT_CN_BOLD, 48), fill=GOLD[:3] + (255,), anchor="mm")
    _rounded(d, (20, 538, 220, 604), 3, fill=(8, 12, 13, 205), outline=LINE_STRONG, width=1)
    _draw_fit(d, (w / 2, 571), v.get("left_sub1", ""), FONT_CN_BOLD, 24, 15, 184, TEXT + (245,), anchor="mm")
    _rounded(d, (20, 618, 220, 684), 3, fill=(8, 12, 13, 205), outline=GOLD[:3] + (65,), width=1)
    _draw_fit(d, (w / 2, 651), v.get("left_sub2", ""), FONT_CN_BOLD, 24, 15, 184, GOLD[:3] + (245,), anchor="mm")
    _draw_fit(d, (w / 2, 746), "OFFICIAL LIVE STYLE", FONT_MONO, 13, 10, 200, TEXT_DIM + (200,), anchor="mm")
    return img


def render_live_frame_right(v: Dict[str, str]) -> Image.Image:
    w, h = 240, 810
    img = _linear_gradient(w, h, (5, 7, 8), (10, 15, 15))
    img.alpha_composite(_radial_glow((w, h), (120, 760), 260, ACCENT[:3], peak=24))
    img.alpha_composite(_hex_layer(w, h, ACCENT[:3], alpha=11))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1, h], fill=ACCENT[:3] + (105,))
    d.text((w / 2, 38), "LIVE  //  CONTACT", font=_font(FONT_MONO, 14), fill=ACCENT[:3] + (220,), anchor="mm")
    label = "直播中"
    f_b = _font(FONT_CN_BOLD, 22)
    pw = int(d.textlength(label, font=f_b) + 42)
    _rounded(d, ((w - pw) // 2, 82, (w + pw) // 2, 126), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.text((w / 2, 104), label, font=f_b, fill=(3, 16, 9, 255), anchor="mm")
    _draw_fit(d, (w / 2, 174), v.get("right_title", ""), FONT_CN_BOLD, 31, 18, 204, TEXT + (255,), anchor="mm")
    d.text((w / 2, 213), "WELCOME // DELTA", font=_font(FONT_MONO, 13), fill=TEXT_DIM + (215,), anchor="mm")
    _rounded(d, (24, 254, 216, 306), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    _draw_fit(d, (120, 280), v.get("follow_text", ""), FONT_CN_BOLD, 30, 19, 174, (3, 16, 9, 255), anchor="mm")
    _rounded(d, (24, 322, 216, 374), 2, fill=(5, 7, 8, 125), outline=(255, 255, 255, 90), width=1)
    heart = []
    for ang in range(0, 360, 8):
        t = math.radians(ang)
        hx = 16 * (math.sin(t) ** 3)
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((86 + hx * 0.8, 348 + hy * 0.8))
    d.polygon(heart, fill=RED[:3] + (255,))
    _draw_fit(d, (114, 348), v.get("like_text", ""), FONT_CN_BOLD, 29, 17, 106, TEXT + (250,), anchor="lm")
    d.line((34, 420, w - 34, 420), fill=LINE, width=1)
    d.text((w / 2, 470), "DELTA ESCORT", font=_font(FONT_MONO, 15), fill=ACCENT[:3] + (220,), anchor="mm")
    _draw_fit(d, (w / 2, 524), v.get("right_wish", ""), FONT_CN_BOLD, 24, 15, 202, GOLD[:3] + (235,), anchor="mm")
    _emblem(img, w // 2, 637, 56, ACCENT)
    d = ImageDraw.Draw(img)
    d.text((w / 2, 728), BRAND_CN, font=_font(FONT_CN_BOLD, 27), fill=TEXT + (245,), anchor="mm")
    _draw_fit(d, (w / 2, 764), "STJLB.COM", FONT_MONO, 13, 10, 180, ACCENT[:3] + (210,), anchor="mm")
    return img


# --------------------------------------------------------------------------- #
# 四套新模板：单张透明边框覆盖层（中间精确镂空，零遮挡）
# --------------------------------------------------------------------------- #
def _clear_game_hole(img: Image.Image, accent: Tuple[int, int, int, int]) -> None:
    """挖出精确的 1440×810 透明窗口，并仅在窗口外侧绘制边线。"""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = GAME_BOX
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(0, 0, 0, 0))
    # 官网同款细线边框与四角定位标，全部位于游戏窗口外侧
    d.rectangle((x0 - 2, y0 - 2, x0 - 1, y1 + 1), fill=accent[:3] + (195,))
    d.rectangle((x1, y0 - 2, x1 + 1, y1 + 1), fill=accent[:3] + (195,))
    d.rectangle((x0, y0 - 2, x1 - 1, y0 - 1), fill=accent[:3] + (195,))
    d.rectangle((x0, y1, x1 - 1, y1 + 1), fill=accent[:3] + (195,))
    _corner_brackets(d, (x0 - 14, y0 - 14, x1 + 13, y1 + 13), GOLD[:3] + (180,), size=34, width=3)


def _frame_base(accent: Tuple[int, int, int, int]) -> Image.Image:
    img = _linear_gradient(W, H, (5, 7, 8), (10, 15, 15))
    img.alpha_composite(_radial_glow((W, H), (1420, 70), 850, GOLD[:3], peak=36))
    img.alpha_composite(_radial_glow((W, H), (230, 990), 760, accent[:3], peak=34))
    img.alpha_composite(_hex_layer(W, H, accent[:3], alpha=13))
    return img


def _frame_top(img: Image.Image, v: Dict[str, str], accent: Tuple[int, int, int, int]) -> None:
    _brand_header_base(img, x=34, cy=67, logo_d=68, accent=accent)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 2), fill=ACCENT[:3] + (210,))
    d.text((W / 2, 45), "DELTA ESCORT // LIVE TEMPLATE", font=_font(FONT_MONO, 14), fill=accent[:3] + (225,), anchor="mm")
    _draw_fit(d, (W / 2, 84), v.get("top_title", ""), FONT_CN_BOLD, 34, 21, 700, TEXT + (255,), anchor="mm")
    status = v.get("top_status", "")
    f = _fit_font(d, status, FONT_CN_BOLD, 22, 15, 340)
    pw = int(d.textlength(status, font=f) + 40)
    _rounded(d, (W - 38 - pw, 43, W - 38, 88), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    d.ellipse((W - 38 - pw + 14, 60, W - 38 - pw + 26, 72), fill=(3, 16, 9, 255))
    d.text((W - 38 - pw / 2 + 8, 65.5), status, font=f, fill=(3, 16, 9, 255), anchor="mm")
    # 顶栏下沿细线（位于游戏窗口之外）
    d.line((0, 131, W, 131), fill=accent[:3] + (70,), width=1)


def _frame_bottom_generic(img: Image.Image, v: Dict[str, str], accent: Tuple[int, int, int, int]) -> None:
    d = ImageDraw.Draw(img)
    promo = v.get("bottom_promo", "")
    f_promo = _fit_font(d, promo, FONT_CN_BOLD, 22, 14, 330)
    promo_w = int(d.textlength(promo, font=f_promo) + 40) if promo else 0
    if promo:
        px0 = W - 36 - promo_w
        _rounded(d, (px0, 974, W - 36, 1022), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
        d.text((px0 + promo_w / 2, 998), promo, font=f_promo, fill=(3, 16, 9, 255), anchor="mm")
    max_price_w = W - 78 - (promo_w + 28 if promo else 0)
    price_items = [p.strip() for p in re.split(r"[｜|]", v.get("price_line", "")) if p.strip()][:3]
    px = 40
    for i, item in enumerate(price_items):
        remaining = max_price_w - (px - 40)
        if remaining < 120:
            break
        px = _price_pill(d, px, 968, item, ACCENT if i == 0 else GOLD if i == 1 else ACCENT, size=20, height=42, gap=9, max_width=remaining - (16 if i < len(price_items) - 1 else 0))
    _draw_chips(d, 40, 1024, _split_tags(v.get("bottom_tags", "")), W - 84, accent, size=19, height=37, gap=8, pad=15)
    d.line((0, 948, W, 948), fill=accent[:3] + (120,), width=1)


def _frame_left_points(img: Image.Image, v: Dict[str, str], accent: Tuple[int, int, int, int]) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((0, 135, 1, 944), fill=accent[:3] + (105,))
    _draw_fit(d, (24, 170), "// " + v.get("left_kicker", ""), FONT_MONO, 17, 11, 190, accent[:3] + (235,), anchor="la")
    _draw_gradient_fit(img, (20, 202), v.get("left_hero", ""), FONT_CN_BOLD, 92, 48, 194, anchor="la")
    d = ImageDraw.Draw(img)
    _draw_fit(d, (24, 316), v.get("left_subtitle", ""), FONT_CN_BOLD, 20, 13, 192, TEXT_DIM + (245,), anchor="la")
    d.line((24, 360, 216, 360), fill=LINE_STRONG, width=1)
    for idx, key in enumerate(("left_point1", "left_point2", "left_point3")):
        y = 386 + idx * 102
        _rounded(d, (16, y, 224, y + 84), 4, fill=(8, 12, 13, 216), outline=LINE_STRONG, width=1)
        _corner_brackets(d, (22, y + 6, 218, y + 78), accent[:3] + (90,), size=12, width=2)
        d.rectangle((16, y + 10, 19, y + 74), fill=accent[:3] + (220,))
        d.text((32, y + 21), f"0{idx + 1}", font=_font(FONT_MONO, 16), fill=accent[:3] + (235,), anchor="lm")
        _draw_fit(d, (32, y + 54), v.get(key, ""), FONT_CN_BOLD, 23, 14, 176, TEXT + (250,), anchor="lm")
    _emblem(img, 120, 802, 41, accent)
    d = ImageDraw.Draw(img)
    d.text((120, 856), BRAND_CN, font=_font(FONT_CN_BOLD, 26), fill=TEXT + (245,), anchor="mm")
    _draw_fit(d, (120, 884), "DELTA ESCORT", FONT_MONO, 13, 10, 190, accent[:3] + (220,), anchor="mm")
    _draw_fit(d, (120, 912), "STJLB.COM", FONT_MONO, 12, 9, 180, TEXT_DIM + (200,), anchor="mm")


def _frame_right_cards(img: Image.Image, v: Dict[str, str], accent: Tuple[int, int, int, int]) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((W - 2, 135, W - 1, 944), fill=accent[:3] + (105,))
    d.rectangle((W - 11, 174, W - 7, 210), fill=accent[:3] + (235,))
    _draw_fit(d, (1894, 175), v.get("right_title", ""), FONT_CN_BOLD, 32, 19, 188, TEXT + (255,), anchor="ra")
    _draw_fit(d, (1894, 207), "// LIVE INFO", FONT_MONO, 13, 10, 184, accent[:3] + (220,), anchor="ra")
    d.line((1704, 229, 1896, 229), fill=LINE_STRONG, width=1)
    for idx, key in enumerate(("right_note1", "right_note2", "right_note3")):
        y = 250 + idx * 136
        _rounded(d, (1698, y, 1904, y + 112), 4, fill=(8, 12, 13, 216), outline=LINE_STRONG, width=1)
        _corner_brackets(d, (1704, y + 6, 1898, y + 106), accent[:3] + (90,), size=12, width=2)
        d.rectangle((1698, y + 12, 1701, y + 100), fill=accent[:3] + (220,))
        d.text((1718, y + 31), f"0{idx + 1}", font=_font(FONT_MONO, 17), fill=accent[:3] + (235,), anchor="la")
        _draw_fit(d, (1718, y + 76), v.get(key, ""), FONT_CN_BOLD, 22, 13, 168, TEXT + (250,), anchor="lm")
    # 固定互动按钮，与基础模板视觉统一
    _rounded(d, (1698, 698, 1904, 752), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    _draw_fit(d, (1801, 725), "＋ 关注", FONT_CN_BOLD, 27, 17, 162, (3, 16, 9, 255), anchor="mm")
    _rounded(d, (1698, 766, 1904, 820), 2, fill=(5, 7, 8, 130), outline=(255, 255, 255, 92), width=1)
    heart = []
    for ang in range(0, 360, 8):
        t = math.radians(ang)
        hx = 16 * (math.sin(t) ** 3)
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((1750 + hx * 0.68, 793 + hy * 0.68))
    d.polygon(heart, fill=RED[:3] + (255,))
    _draw_fit(d, (1782, 793), "点赞", FONT_CN_BOLD, 27, 16, 96, TEXT + (250,), anchor="lm")
    _draw_fit(d, (1801, 872), "DELTA ESCORT · STJLB.COM", FONT_MONO, 12, 9, 196, TEXT_DIM + (205,), anchor="mm")


def _examiner_panel(img: Image.Image, title: str, prefix: str, footer: str, v: Dict[str, str], accent, left: bool) -> None:
    d = ImageDraw.Draw(img)
    x0, x1 = (18, 222) if left else (1698, 1902)
    tx = 24 if left else 1896
    anchor = "la" if left else "ra"
    if left:
        d.rectangle((0, 135, 1, 944), fill=accent[:3] + (105,))
        d.rectangle((10, 172, 14, 208), fill=accent[:3] + (235,))
    else:
        d.rectangle((W - 2, 135, W - 1, 944), fill=accent[:3] + (105,))
        d.rectangle((W - 14, 172, W - 10, 208), fill=accent[:3] + (235,))
    _draw_fit(d, (tx, 174), title, FONT_CN_BOLD, 27, 17, 176, TEXT + (255,), anchor=anchor)
    _draw_fit(d, (tx, 204), "// STANDARD", FONT_MONO, 12, 9, 176, accent[:3] + (220,), anchor=anchor)
    d.line((x0, 226, x1, 226), fill=LINE_STRONG, width=1)
    for idx in range(1, 4):
        y = 240 + (idx - 1) * 158
        row_acc = ACCENT if idx < 3 else GOLD
        _rounded(d, (x0, y, x1, y + 142), 4, fill=(8, 12, 13, 218), outline=LINE_STRONG, width=1)
        _corner_brackets(d, (x0 + 6, y + 6, x1 - 6, y + 136), row_acc[:3] + (95,), size=13, width=2)
        d.rectangle((x0, y + 12, x0 + 3, y + 130), fill=row_acc[:3] + (225,))
        name = v.get(f"{prefix}{idx}_name", "")
        value = v.get(f"{prefix}{idx}_value", "")
        note = v.get(f"{prefix}{idx}_note", "")
        f_name = _font(FONT_CN_BOLD, 20)
        nw = min(118, int(d.textlength(name, font=f_name) + 28))
        _rounded(d, (x0 + 14, y + 12, x0 + 14 + nw, y + 44), 2, fill=row_acc[:3] + (255,), outline=(255, 255, 255, 70), width=1)
        _draw_fit(d, (x0 + 14 + nw / 2, y + 28), name, FONT_CN_BOLD, 19, 12, nw - 14, (3, 16, 9, 255), anchor="mm")
        _draw_fit(d, (x0 + 16, y + 54), value, FONT_CN_BOLD, 28, 18, x1 - x0 - 32, TEXT + (255,), anchor="la")
        _draw_fit(d, (x0 + 16, y + 104), note, FONT_CN_BOLD, 19, 12, x1 - x0 - 32, row_acc[:3] + (248,), anchor="lm")
    _draw_fit(d, (tx, 758), footer, FONT_CN_BOLD, 18, 12, 190, TEXT_DIM + (235,), anchor=anchor)
    _emblem(img, 120 if left else 1800, 824, 36, accent)
    d = ImageDraw.Draw(img)
    d.text((120 if left else 1800, 880), BRAND_CN, font=_font(FONT_CN_BOLD, 23), fill=TEXT + (235,), anchor="mm")
    _draw_fit(d, (120 if left else 1800, 908), "DELTA ESCORT", FONT_MONO, 12, 9, 180, accent[:3] + (215,), anchor="mm")
    _draw_fit(d, (120 if left else 1800, 928), "STJLB.COM", FONT_MONO, 11, 8, 170, TEXT_DIM + (195,), anchor="mm")


def render_frame_examiner(v: Dict[str, str]) -> Image.Image:
    accent = GOLD
    img = _frame_base(accent)
    _frame_top(img, v, accent)
    _examiner_panel(img, v.get("left_title", ""), "l", v.get("left_footer", ""), v, accent, left=True)
    _examiner_panel(img, v.get("right_title", ""), "r", v.get("right_footer", ""), v, accent, left=False)

    d = ImageDraw.Draw(img)
    equip_title = v.get("equip_title", "")
    tw = int(d.textlength(equip_title, font=_font(FONT_CN_BOLD, 21)) + 30)
    _rounded(d, (40, 962, 40 + tw, 1000), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
    _draw_fit(d, (55, 981), equip_title, FONT_CN_BOLD, 21, 14, 170, (3, 16, 9, 255), anchor="lm")
    equip_left_x = 40 + tw + 16
    _draw_fit(d, (equip_left_x, 982), v.get("equip_left", ""), FONT_CN_BOLD, 24, 15, 1040, TEXT + (255,), anchor="lm")
    _draw_fit(d, (W - 40, 982), v.get("equip_right", ""), FONT_CN_BOLD, 25, 16, 490, GOLD[:3] + (250,), anchor="rm")
    _draw_fit(d, (40, 1033), v.get("bottom_guarantee", ""), FONT_CN_BOLD, 24, 16, 900, TEXT_DIM + (245,), anchor="lm")
    promo = v.get("bottom_promo", "")
    f_p = _fit_font(d, promo, FONT_CN_BOLD, 22, 14, 330)
    pw = int(d.textlength(promo, font=f_p) + 40) if promo else 0
    if promo:
        _rounded(d, (W - 40 - pw, 1012, W - 40, 1060), 2, fill=ACCENT[:3] + (255,), outline=ACCENT_BRIGHT[:3] + (255,), width=2)
        d.text((W - 40 - pw / 2, 1036), promo, font=f_p, fill=(3, 16, 9, 255), anchor="mm")
    d.line((0, 948, W, 948), fill=accent[:3] + (120,), width=1)
    _clear_game_hole(img, accent)
    return img


def _render_generic_frame(v: Dict[str, str], accent: Tuple[int, int, int, int]) -> Image.Image:
    img = _frame_base(accent)
    _frame_top(img, v, accent)
    _frame_left_points(img, v, accent)
    _frame_right_cards(img, v, accent)
    _frame_bottom_generic(img, v, accent)
    _clear_game_hole(img, accent)
    return img


def render_frame_solo3(v: Dict[str, str]) -> Image.Image:
    return _render_generic_frame(v, CYAN)


def render_frame_trial(v: Dict[str, str]) -> Image.Image:
    return _render_generic_frame(v, ORANGE)


def render_frame_runner(v: Dict[str, str]) -> Image.Image:
    return _render_generic_frame(v, TEAL)


# --------------------------------------------------------------------------- #
# 预览与落地文件
# --------------------------------------------------------------------------- #
def _game_placeholder() -> Image.Image:
    img = _linear_gradient(1440, 810, (8, 12, 13), (5, 7, 8))
    img.alpha_composite(_radial_glow((1440, 810), (1130, 90), 640, GOLD[:3], peak=28))
    img.alpha_composite(_radial_glow((1440, 810), (260, 760), 560, ACCENT[:3], peak=24))
    img.alpha_composite(_hex_layer(1440, 810, ACCENT[:3], alpha=15))
    d = ImageDraw.Draw(img)
    d.rectangle((1, 1, 1438, 808), outline=(255, 255, 255, 24), width=1)
    _corner_brackets(d, (22, 22, 1417, 787), ACCENT[:3] + (100,), size=30, width=2)
    d.text((720, 324), "DELTA FORCE // LIVE CAPTURE", font=_font(FONT_MONO, 20), fill=ACCENT[:3] + (145,), anchor="mm")
    d.text((720, 398), "游戏画面区 1440×810", font=_font(FONT_CN_BOLD, 48), fill=(255, 255, 255, 72), anchor="mm")
    d.text((720, 458), "居中 · 全屏捕获 · 零遮挡", font=_font(FONT_CN_BOLD, 29), fill=GOLD[:3] + (92,), anchor="mm")
    return img


def render_preview(template_id: str, values: Dict[str, str], size: Tuple[int, int] = (1280, 720)) -> Image.Image:
    v = dict(values)
    if template_id == "ready":
        img = render_ready_bg(v).convert("RGBA")
        img.alpha_composite(make_lower_third(), (56, 890))
        img.alpha_composite(make_follow_badge(), (1496, 956))
    elif template_id == "live":
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        img.alpha_composite(_game_placeholder(), (240, 135))
        for layer, pos in (
            (render_live_frame_top(v), (0, 0)),
            (render_live_frame_bottom(v), (0, 945)),
            (render_live_frame_left(v), (0, 135)),
            (render_live_frame_right(v), (1680, 135)),
        ):
            img.alpha_composite(layer.convert("RGBA"), pos)
    elif template_id == "end":
        img = render_end_bg(v).convert("RGBA")
        img.alpha_composite(make_follow_badge(), ((W - 380) // 2, 950))
    else:
        renderer = {
            "examiner": render_frame_examiner,
            "solo3": render_frame_solo3,
            "trial": render_frame_trial,
            "runner": render_frame_runner,
        }[template_id]
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        img.alpha_composite(_game_placeholder(), (240, 135))
        img.alpha_composite(renderer(v), (0, 0))
    return img.convert("RGB").resize(size, Image.Resampling.LANCZOS)


def render_template_assets(template_id: str, values: Dict[str, str], out_dir: str) -> List[str]:
    os.makedirs(out_dir, exist_ok=True)
    written: List[str] = []

    def save(name: str, image: Image.Image) -> None:
        path = os.path.join(out_dir, name)
        image.save(path, optimize=False, compress_level=6)
        written.append(name)

    if template_id == "ready":
        save("ready_bg.png", render_ready_bg(values))
        save("lower_third.png", make_lower_third())
        save("follow_badge.png", make_follow_badge())
    elif template_id == "live":
        save("live_frame_top.png", render_live_frame_top(values))
        save("live_frame_bottom.png", render_live_frame_bottom(values))
        save("live_frame_left.png", render_live_frame_left(values))
        save("live_frame_right.png", render_live_frame_right(values))
        save("follow_badge.png", make_follow_badge())
    elif template_id == "end":
        save("end_bg.png", render_end_bg(values))
        save("follow_badge.png", make_follow_badge())
    elif template_id == "examiner":
        save("template_examiner_frame.png", render_frame_examiner(values))
    elif template_id == "solo3":
        save("template_solo3_frame.png", render_frame_solo3(values))
    elif template_id == "trial":
        save("template_trial_frame.png", render_frame_trial(values))
    elif template_id == "runner":
        save("template_runner_frame.png", render_frame_runner(values))
    else:
        raise KeyError(f"未知模板: {template_id}")
    return written


def render_all_assets(preset: Dict[str, Dict[str, str]], out_dir: str) -> List[str]:
    os.makedirs(out_dir, exist_ok=True)
    written: List[str] = []
    for spec in TEMPLATE_SPECS:
        names = render_template_assets(spec.id, preset.get(spec.id, {}), out_dir)
        for name in names:
            if name not in written:
                written.append(name)
    return written


def overlay_hole_is_clean(image: Image.Image) -> bool:
    """新模板的 1440×810 游戏区必须全部透明。"""
    return image.mode == "RGBA" and image.crop(GAME_BOX).getextrema()[3] == (0, 0)


if __name__ == "__main__":
    # 便捷入口：把默认文案渲染到 assets/
    root = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(root, "assets")
    files = render_all_assets(default_preset(), out)
    print(f"已渲染 {len(files)} 个素材到 {out}")
