#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qt 界面与配置包生成流程之间的服务层。"""
from __future__ import annotations

import json
import os
import tempfile
from typing import Any, Dict, Tuple

from PIL import Image

import compliance
import generator
import scene_templates as st


def load_preset_file(path: str) -> Dict[str, Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig") as f:
        return st.normalize_preset(json.load(f))


def save_preset_file(path: str, preset: Dict[str, Dict[str, str]]) -> None:
    data = {
        "schema": "shuntian-live-template-preset/v1",
        "templates": st.normalize_preset(preset),
    }
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def export_package(preset: Dict[str, Dict[str, str]], out_path: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    normalized = st.normalize_preset(preset)
    info = generator.build_package_from_preset(normalized, out_path, generator.load_layout())
    errors = generator.verify_package(out_path)
    if errors:
        raise RuntimeError("生成后校验失败：" + "；".join(errors))
    report = compliance.audit_report(normalized)
    report_path = os.path.join(os.path.dirname(os.path.abspath(out_path)), "合规扫描报告.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    info["report_path"] = report_path
    return info, report


def validate_generated_assets(preset: Dict[str, Dict[str, str]]) -> Dict[str, Any]:
    """开发/发布用：检查尺寸、透明窗口和文案扫描。"""
    normalized = st.normalize_preset(preset)
    report = compliance.audit_report(normalized)
    issues = []
    with tempfile.TemporaryDirectory(prefix="shuntian_validate_") as tmp:
        st.render_all_assets(normalized, tmp)
        expected = {
            "ready_bg.png": ((1920, 1080), "RGB"),
            "end_bg.png": ((1920, 1080), "RGB"),
            "lower_third.png": ((860, 150), "RGBA"),
            "follow_badge.png": ((380, 84), "RGBA"),
            "live_frame_top.png": ((1920, 135), "RGBA"),
            "live_frame_bottom.png": ((1920, 135), "RGBA"),
            "live_frame_left.png": ((240, 810), "RGBA"),
            "live_frame_right.png": ((240, 810), "RGBA"),
            "template_examiner_frame.png": ((1920, 1080), "RGBA"),
            "template_solo3_frame.png": ((1920, 1080), "RGBA"),
            "template_trial_frame.png": ((1920, 1080), "RGBA"),
            "template_runner_frame.png": ((1920, 1080), "RGBA"),
        }
        for name, (size, mode) in expected.items():
            path = os.path.join(tmp, name)
            if not os.path.isfile(path):
                issues.append(f"缺少素材 {name}")
                continue
            with Image.open(path) as im:
                if im.size != size:
                    issues.append(f"{name} 尺寸 {im.size} != {size}")
                if im.mode != mode:
                    issues.append(f"{name} 模式 {im.mode} != {mode}")
                if name.startswith("template_") and not st.overlay_hole_is_clean(im):
                    issues.append(f"{name} 的 1440×810 游戏区不是全透明")
    return {
        "ok": not issues and report["status"] == "pass",
        "issues": issues,
        "compliance": report,
        "assets": 12,
    }
