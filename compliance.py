#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""上屏文案自检与规范改写。

扫描对象是配置文件中的全部可编辑文案与场景/素材名称，不扫描程序界面术语。
规则是工程层的词表检查，不代表平台官方审核结论。
"""
from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Tuple

from scene_templates import TEMPLATE_BY_ID, TEMPLATE_SPECS, default_preset, normalize_preset


# 顺序很重要：长词先于短词，避免“考核打手”被先替换成“试训队员”以外的碎片。
REPLACEMENTS: Tuple[Tuple[str, str], ...] = (
    ("考核打手", "试训队员"),
    ("纯绿护航", "绿玩带队"),
    ("纯绿接单", "绿玩带队"),
    ("线下实体门店", "线下实体"),
    ("点赞破10w", "互动有礼"),
    ("点赞破10W", "互动有礼"),
    ("不卡保底", "上不封顶"),
    ("追缴包赔", "安心保障"),
    ("入住跑刀", "跑刀搭子"),
    ("出租哈弗币", "哈弗币补给"),
    ("考核标准", "试训标准"),
    ("考核", "试训"),
    ("纯绿", "绿玩"),
    ("体验单", "体验局"),
    ("保底", "冲"),
    ("接单中", "在线中"),
    ("接单", "在线"),
    ("打手", "队员"),
    ("陪练", "队员"),
    ("包赔", "安心保障"),
    ("抽奖", "互动"),
    ("roll", "互动"),
)


@dataclass(frozen=True)
class Finding:
    template_id: str
    template_name: str
    field_key: str
    field_label: str
    term: str
    replacement: str
    value: str


def sanitize_text(text: str) -> str:
    result = str(text or "")
    for term, replacement in REPLACEMENTS:
        if term.isascii():
            result = result.replace(term, replacement).replace(term.lower(), replacement).replace(term.upper(), replacement)
        else:
            result = result.replace(term, replacement)
    return result


def find_in_text(text: str, field_key: str, field_label: str, template_id: str, template_name: str) -> List[Finding]:
    raw = str(text or "")
    lowered = raw.lower()
    found: List[Finding] = []
    occupied: List[Tuple[int, int]] = []
    for term, replacement in REPLACEMENTS:
        needle = term.lower() if term.isascii() else term
        hay = lowered if term.isascii() else raw
        start = 0
        while True:
            idx = hay.find(needle, start)
            if idx < 0:
                break
            end = idx + len(needle)
            if not any(not (end <= a or idx >= b) for a, b in occupied):
                occupied.append((idx, end))
                found.append(Finding(template_id, template_name, field_key, field_label, term, replacement, raw))
            start = end
    found.sort(key=lambda x: (x.value.lower().find(x.term.lower()), x.field_key))
    return found


def scan_preset(preset: Dict[str, Dict[str, str]]) -> List[Finding]:
    normalized = normalize_preset(preset)
    findings: List[Finding] = []
    for spec in TEMPLATE_SPECS:
        for group in spec.groups:
            for field in group.fields:
                text = normalized.get(spec.id, {}).get(field.key, "")
                findings.extend(find_in_text(text, field.key, f"{group.title} · {field.label}", spec.id, spec.menu_title))
    return findings


def sanitize_preset(preset: Dict[str, Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    normalized = normalize_preset(preset)
    out = default_preset()
    for spec in TEMPLATE_SPECS:
        for group in spec.groups:
            for field in group.fields:
                value = normalized.get(spec.id, {}).get(field.key, field.default)
                cleaned = sanitize_text(value)
                # 改写后也绝不能超长
                out[spec.id][field.key] = cleaned[: field.max_len] or field.default
    return out


def scan_named_texts(items: Iterable[Tuple[str, str, str]]) -> List[Finding]:
    """扫描附加名称：items 为 (template_id, label, value)。"""
    findings: List[Finding] = []
    for template_id, label, value in items:
        spec = TEMPLATE_BY_ID.get(template_id)
        findings.extend(find_in_text(value, "__name__", label, template_id, spec.menu_title if spec else template_id))
    return findings


def audit_report(preset: Dict[str, Dict[str, str]], extra_items: Iterable[Tuple[str, str, str]] = ()) -> Dict[str, Any]:
    normalized = normalize_preset(preset)
    findings = scan_preset(normalized) + scan_named_texts(extra_items)
    field_count = sum(len(group.fields) for spec in TEMPLATE_SPECS for group in spec.groups)
    return {
        "status": "pass" if not findings else "blocked",
        "scanned_templates": len(TEMPLATE_SPECS),
        "scanned_fields": field_count,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
        "replacements": [{"term": a, "suggestion": b} for a, b in REPLACEMENTS],
        "note": "工程词表自检，不代表平台官方审核结论。",
    }


if __name__ == "__main__":
    report = audit_report(default_preset())
    print(report["status"], report["finding_count"])
