#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
顺天电竞 · 抖音直播伴侣 三角洲直播场景「一键配置」生成器
================================================

读取同目录的 layout.json + assets/*.png，输出一个可直接被
「抖音直播伴侣 → 直播设置 → 导出/导入配置 → 导入直播伴侣配置」吃下的 zip 配置包。

包结构（与官方 导出配置 完全一致，zip 根目录直接是这三样）:
    config.json     版本、时间、三项 SHA-1 签名、files 清单
    function.json   { "sceneWithSource": { scenes, sceneSource, sceneTransition } }
    files/*.png     素材文件（function.json 里 payload.file 指向 ./files/xxx）

签名规则（逆向自 13.5.4 webcast_mate，导入端 importConfig4Path 会逐项校验）:
    fileConfigSign     = sha1( JSON.stringify(files) )
    functionConfigSign = sha1( JSON.stringify(functionConfig) )
    versionSign        = sha1( `${configVersion}_${exportTime}_${functionConfigSign}_${fileConfigSign}` )
    每个文件 fileSign  = sha1( 文件字节 )

注意：每次运行都会重新生成随机 UUID（场景 id / 素材 id），因此重复导入不会撞 id；
但如果把同一个 zip 导入两次，会在伴侣里出现两组同名场景 —— 先删掉旧的再导入即可。
"""

import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile

_FROZEN = bool(getattr(sys, "frozen", False))
_HERE = os.path.dirname(os.path.abspath(sys.executable if _FROZEN else __file__))
_RES = getattr(sys, "_MEIPASS", _HERE)  # PyInstaller onefile 解包目录

# 允许在 exe 旁边放 layout.json / assets/ 覆盖内置默认值（自定义场景）
if os.path.isfile(os.path.join(_HERE, "layout.json")):
    LAYOUT_PATH = os.path.join(_HERE, "layout.json")
else:
    LAYOUT_PATH = os.path.join(_RES, "layout.json")
if os.path.isdir(os.path.join(_HERE, "assets")):
    ASSETS_DIR = os.path.join(_HERE, "assets")
else:
    ASSETS_DIR = os.path.join(_RES, "assets")
OUT_DIR = os.path.join(_HERE, "output")


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def sha1_hex(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def compact(obj) -> str:
    """与 JS JSON.stringify 对齐: 紧凑、不转义中文、保留键顺序。"""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def png_size(path: str):
    with open(path, "rb") as f:
        sig = f.read(8)
        if sig != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"只支持 PNG 素材: {path}")
        f.read(8)  # chunk length + 'IHDR'
        w, h = struct.unpack(">II", f.read(8))
    return w, h


def load_layout():
    with open(LAYOUT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


_SCREEN_SIZE = None


def primary_screen_size():
    """主显示器物理分辨率（Windows, DPI-aware；非 Windows/失败时回退 1920×1080）。"""
    global _SCREEN_SIZE
    if _SCREEN_SIZE is not None:
        return _SCREEN_SIZE
    w = h = 0
    if os.name == "nt":
        try:
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except Exception:
                try:
                    ctypes.windll.user32.SetProcessDPIAware()
                except Exception:
                    pass
            w = int(ctypes.windll.user32.GetSystemMetrics(0))
            h = int(ctypes.windll.user32.GetSystemMetrics(1))
        except Exception:
            w = h = 0
    if not (w and h):
        w, h = 1920, 1080
    _SCREEN_SIZE = (w, h)
    return _SCREEN_SIZE


# --------------------------------------------------------------------------- #
# 生成 function.json
# --------------------------------------------------------------------------- #
def build_function_config(layout, assets_dir=None):
    W = int(layout["canvas"]["width"])
    H = int(layout["canvas"]["height"])
    assets_dir = assets_dir or ASSETS_DIR

    scenes = []
    scene_source = {}
    used_files = set()
    payloads = []  # (scene_key, source_key) 统计

    for sc in layout["scenes"]:
        scene_id = str(uuid.uuid4())
        order = []
        data = {}

        for s in sc["sources"]:
            src_id = str(uuid.uuid4())
            typ = s["type"]
            name = s.get("name", "")
            payloads.append((sc.get("key", scene_id), s.get("key", src_id), typ, name))

            # ---- payload / 自然尺寸 ----
            size = None
            if typ == "image":
                fname = s["file"]
                fpath = os.path.join(assets_dir, fname)
                if not os.path.isfile(fpath):
                    raise FileNotFoundError(f"缺少素材: {fpath}")
                w, h = png_size(fpath)
                used_files.add(fname)
                payload = {"file": "./files/" + fname}
                size = {"x": w, "y": h}
            elif typ == "monitor":
                # 全屏捕获: payload.index = 显示器序号(0 为主显示器)
                p = s.get("payload") or {}
                payload = {"index": int(p.get("index", 0)), "cursor": bool(p.get("cursor", False))}
            elif typ == "media":
                # 预留：视频素材 { file, audioRender, loop, enableHW }
                fname = s["file"]
                fpath = os.path.join(assets_dir, fname)
                if not os.path.isfile(fpath):
                    raise FileNotFoundError(f"缺少素材: {fpath}")
                used_files.add(fname)
                payload = {
                    "file": "./files/" + fname,
                    "audioRender": bool(s.get("audioRender", True)),
                    "loop": bool(s.get("loop", False)),
                    "enableHW": bool(s.get("enableHW", True)),
                }
            else:
                raise ValueError(f"不支持的素材类型: {typ}")

            # ---- transform（与官方「已存储形态」同构） ----
            fit = s.get("fit")
            scale = s.get("scale", 1)
            if fit == "canvas":
                layout_mode = 1  # VISUAL_LAYOUT.LAYOUT_RATIO_FILL: 自适应铺满画布
                tx, ty = 0, 0
            elif fit == "region" and typ == "monitor":
                # 居中边框布局：按主屏宽度把「全屏捕获」等比缩到 region（如 1440×810）并居中，
                # 四周由不透明边框栏填满 —— 游戏画面居中且零遮挡，自动适配 1080p/2K/4K 主屏。
                layout_mode = 0  # VISUAL_LAYOUT.LAYOUT_NONE: 使用显式坐标
                reg = s.get("region") or {}
                rw = float(reg.get("w", 1440))
                sw, _sh = primary_screen_size()
                scale = round(rw / float(sw), 6)
                tx, ty = int(s.get("x", 0)), int(s.get("y", 0))
            else:
                layout_mode = 0  # VISUAL_LAYOUT.LAYOUT_NONE: 使用显式坐标
                if typ == "monitor":
                    raise ValueError("monitor 素材请用 fit=canvas 或 fit=region")
                w0, h0 = size["x"], size["y"]
                tx = int(s.get("x", round((W - w0 * scale) / 2)))
                ty = int(s.get("y", round((H - h0 * scale) / 2)))

            if isinstance(scale, float) and scale.is_integer():
                scale = int(scale)  # 避免序列化出 1.0（JS JSON.stringify(1) === "1"）
            transform = {
                "translateX": tx,
                "translateY": ty,
                "rotateAngle": 0,
                "scaleX": scale,
                "scaleY": scale,
                "flipH": False,
                "flipV": False,
                "ratio": False,
                "ratioValue": 1,
                "layout": layout_mode,
            }
            if size is not None:
                transform["size"] = size
            transform["output"] = {"LEFT": 0, "TOP": 0, "RIGHT": W, "BOTTOM": H}

            source = {
                "type": typ,
                "name": name,
                "viewIndex": 0,
                "secondSource": False,
                "visible": True,
                "payload": payload,
                "transform": transform,
                "clip": {"x": 0, "y": 0, "z": 0, "w": 0},
            }

            order.append(src_id)
            data[src_id] = source

        scene_source[scene_id] = {
            "order": order,
            "data": data,
            "groupOrder": list(order),
            "order2": [],
            "data2": {},
            "groupOrder2": [],
        }
        scenes.append(
            {
                "id": scene_id,
                "name": sc["name"],
                "orientation": sc.get("orientation", "horizontal"),
            }
        )

    function_config = {
        "sceneWithSource": {
            "scenes": scenes,
            "sceneSource": scene_source,
            "sceneTransition": {},
        }
    }
    return function_config, sorted(used_files), payloads


# --------------------------------------------------------------------------- #
# 生成 config.json 并打 zip
# --------------------------------------------------------------------------- #
def build_package(layout, out_path, assets_dir=None):
    assets_dir = assets_dir or ASSETS_DIR
    function_config, used_files, payloads = build_function_config(layout, assets_dir)
    config_version = layout.get("config_version", "0.0.1")
    app_id = layout.get("app_id", 2079)
    export_time = int(time.time() * 1000)

    files = []
    for fname in used_files:
        with open(os.path.join(assets_dir, fname), "rb") as f:
            files.append(
                {
                    "basename": fname,
                    "path": "./files/" + fname,
                    "fileSign": sha1_hex(f.read()),
                }
            )

    file_config_sign = sha1_hex(compact(files).encode("utf-8"))
    function_config_sign = sha1_hex(compact(function_config).encode("utf-8"))
    version_sign = sha1_hex(
        f"{config_version}_{export_time}_{function_config_sign}_{file_config_sign}".encode("utf-8")
    )

    config = {
        "appID": app_id,
        "configVersion": config_version,
        "exportTime": export_time,
        "versionSign": version_sign,
        "fileConfigSign": file_config_sign,
        "functionConfigSign": function_config_sign,
        "files": files,
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp_path = out_path + ".tmp"
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("config.json", json.dumps(config, ensure_ascii=False, indent=2))
        z.writestr("function.json", json.dumps(function_config, ensure_ascii=False, indent=2))
        for fname in used_files:
            z.write(os.path.join(assets_dir, fname), "files/" + fname)
    os.replace(tmp_path, out_path)

    return {
        "path": out_path,
        "size": os.path.getsize(out_path),
        "config": config,
        "function": function_config,
        "payloads": payloads,
        "used_files": used_files,
    }


def build_package_from_preset(preset, out_path, layout=None):
    """按可编辑文案重新绘制全部素材并生成配置包。"""
    import compliance
    import scene_templates as st

    normalized = st.normalize_preset(preset)
    report = compliance.audit_report(normalized)
    if report["finding_count"]:
        sample = "、".join(f["term"] for f in report["findings"][:5])
        raise ValueError(f"文案包含需要改写的词：{sample}。请先执行规范改写。")
    if layout is None:
        layout = load_layout()
    with tempfile.TemporaryDirectory(prefix="shuntian_assets_") as tmp:
        st.render_all_assets(normalized, tmp)
        info = build_package(layout, out_path, assets_dir=tmp)
    info["compliance"] = report
    return info


# --------------------------------------------------------------------------- #
# 校验（逐条复刻官方 importConfig4Path 的校验逻辑）
# --------------------------------------------------------------------------- #
def verify_package(zip_path):
    errors = []
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        for req in ("config.json", "function.json"):
            if req not in names:
                errors.append(f"zip 根目录缺少 {req}")
        if errors:
            return errors

        config = json.loads(z.read("config.json").decode("utf-8-sig"))
        func = json.loads(z.read("function.json").decode("utf-8-sig"))

        # 1) functionConfigSign / fileConfigSign / versionSign
        if sha1_hex(compact(config["files"]).encode("utf-8")) != config.get("fileConfigSign"):
            errors.append("fileConfigSign 不匹配（files 列表被改动过）")
        if sha1_hex(compact(func).encode("utf-8")) != config.get("functionConfigSign"):
            errors.append("functionConfigSign 不匹配（function.json 被改动过）")

        vs_src = f"{config.get('configVersion')}_{config.get('exportTime')}_{config.get('functionConfigSign')}_{config.get('fileConfigSign')}"
        if sha1_hex(vs_src.encode("utf-8")) != config.get("versionSign"):
            errors.append("versionSign 不匹配")

        # 2) 每个文件的 sha1
        for fe in config.get("files", []):
            rel = fe["path"]
            name = rel[2:] if rel.startswith("./") else rel
            if name not in names:
                errors.append(f"files 清单里的 {name} 不在 zip 内")
                continue
            if sha1_hex(z.read(name)) != fe.get("fileSign"):
                errors.append(f"{name} 的 sha1 与 fileSign 不一致")

        # 3) 场景 / 素材引用完整性
        sws = func.get("sceneWithSource") or {}
        scenes = sws.get("scenes") or []
        scene_source = sws.get("sceneSource") or {}
        seen_scene_ids = set()
        for sc in scenes:
            sid = sc.get("id")
            if not sid or sid in seen_scene_ids:
                errors.append(f"场景 id 缺失或重复: {sid!r}")
            seen_scene_ids.add(sid)
            bucket = scene_source.get(sid)
            if not isinstance(bucket, dict):
                errors.append(f"sceneSource 缺少场景 {sid} 的数据")
                continue
            data = bucket.get("data") or {}
            order = bucket.get("order") or []
            for oid in order:
                src = data.get(oid)
                if not src:
                    errors.append(f"场景 {sc.get('name')} 的 order 引用了不存在的素材 {oid}")
                    continue
                if src.get("type") in ("image", "media"):
                    rel = (src.get("payload") or {}).get("file", "")
                    name = rel[2:] if rel.startswith("./") else rel
                    if not rel.startswith("./files/"):
                        errors.append(f"素材 {src.get('name')} 的 payload.file 不是 ./files/ 相对路径: {rel}")
                    elif name not in names:
                        errors.append(f"素材 {src.get('name')} 引用的 {name} 不在 zip 内")
            for oid in data:
                if oid not in order:
                    errors.append(f"场景 {sc.get('name')} 的 order 与 data 不一致: {oid}")
        for sid in scene_source:
            if sid not in seen_scene_ids:
                errors.append(f"sceneSource 里有多余的场景 {sid}")

    return errors


# --------------------------------------------------------------------------- #
# 尝试定位本机「抖音直播伴侣」安装位置（只用于打印提示，不影响生成）
# --------------------------------------------------------------------------- #
def detect_app():
    found = []
    try:
        import winreg
    except Exception:
        return found
    roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, path in roots:
        try:
            k = winreg.OpenKey(hive, path)
        except OSError:
            continue
        i = 0
        while True:
            try:
                sub = winreg.EnumKey(k, i)
                i += 1
            except OSError:
                break
            try:
                sk = winreg.OpenKey(k, sub)
                name = winreg.QueryValueEx(sk, "DisplayName")[0]
                if "直播伴侣" in str(name):
                    loc = ""
                    try:
                        loc = winreg.QueryValueEx(sk, "InstallLocation")[0]
                    except OSError:
                        pass
                    found.append((str(name), loc))
            except OSError:
                pass
    return found


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="生成 / 校验 抖音直播伴侣场景配置包（三角洲行动）")
    ap.add_argument("--verify", metavar="ZIP", help="只校验指定 zip 包")
    ap.add_argument("--out", metavar="ZIP", help="输出 zip 路径（默认 output/<package_name>.zip）")
    ap.add_argument("--preset", metavar="JSON", help="从文案配置 JSON 重新渲染素材并生成 zip")
    ap.add_argument("--static-assets", action="store_true", help="高级用法：直接用现有 assets/ 静态素材打包，不重新渲染")
    ap.add_argument("--open", action="store_true", help="生成后打开输出目录")
    ap.add_argument("--detect", action="store_true", help="只检测本机直播伴侣安装位置")
    ap.add_argument("--no-open", action="store_true", help="生成后不要打开输出目录")
    ap.add_argument("--no-wait", action="store_true", help="生成后不要等待按键（脚本调用时用）")
    ap.add_argument("--screen-width", type=int, default=None, help="手动指定主显示器宽度（像素；默认自动检测）")
    args = ap.parse_args(argv)

    if args.detect:
        found = detect_app()
        if found:
            for n, l in found:
                print(f"[已安装] {n} -> {l or '(未记录安装目录)'}")
        else:
            print("[未检测到] 本机未发现「抖音直播伴侣」的卸载注册表项（不影响直接生成配置包）。")
        return 0

    if args.verify:
        errs = verify_package(args.verify)
        if errs:
            print("[校验失败]")
            for e in errs:
                print("  -", e)
            return 1
        print(f"[校验通过] 签名 / 文件哈希 / 场景引用全部一致: {args.verify}")
        return 0

    layout = load_layout()
    if args.screen_width:
        global _SCREEN_SIZE
        _SCREEN_SIZE = (int(args.screen_width), int(round(args.screen_width * 9 / 16)))
    out_path = args.out or os.path.join(OUT_DIR, layout.get("package_name", "顺天电竞_三角洲直播场景_一键导入配置") + ".zip")
    if args.static_assets:
        info = build_package(layout, out_path)
    else:
        if args.preset:
            with open(args.preset, "r", encoding="utf-8-sig") as f:
                preset = json.load(f)
        else:
            import scene_templates as st

            preset = st.default_preset()
        info = build_package_from_preset(preset, out_path, layout)

    # 工程词表自检报告随包写出，方便复核
    try:
        import compliance
        import scene_templates as st

        report = compliance.audit_report(st.normalize_preset(preset if not args.static_assets else st.default_preset()))
        report_path = os.path.join(os.path.dirname(out_path), "合规扫描报告.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    except Exception:
        report_path = ""

    errs = verify_package(out_path)
    if errs:
        print("[生成后自检失败]")
        for e in errs:
            print("  -", e)
        return 1

    cfg = info["config"]
    func = info["function"]
    sws = func["sceneWithSource"]
    print("=" * 62)
    print(" 顺天电竞 · 三角洲直播场景一键配置（直播伴侣配置包）已生成")
    print("=" * 62)
    print(f" 输出文件 : {out_path}")
    print(f" 文件大小 : {info['size'] / 1024:.1f} KB")
    print(f" configVersion : {cfg['configVersion']}   appID : {cfg['appID']}")
    print(f" 场景数 : {len(sws['scenes'])}   素材文件 : {len(info['used_files'])}   素材引用 : {len(info['payloads'])}")
    for sc in sws["scenes"]:
        bucket = sws["sceneSource"][sc["id"]]
        print(f"   - {sc['name']}  ({sc['orientation']}, {len(bucket['order'])} 个素材)")
    for fname in info["used_files"]:
        print(f"   · files/{fname}")
    if any(s.get("fit") == "region" for sc in layout["scenes"] for s in sc["sources"]):
        sw, sh = primary_screen_size()
        reg = next(s.get("region") or {} for sc in layout["scenes"] for s in sc["sources"] if s.get("fit") == "region")
        rw, rh = reg.get("w", 1440), reg.get("h", 810)
        print(f" 游戏区 : 主屏 {sw}×{sh} → 全屏捕获自动缩到 {rw}×{rh} 并居中；四周为品牌/信息边框，游戏画面零遮挡")
        print("          若主屏不是 1920×1080，在本机重新运行本工具即可按主屏自动适配（或 --screen-width 指定）")
    print("-" * 62)
    print(" 自检 : 签名 / 文件 sha1 / 场景引用  —— 通过")
    if report_path:
        print(f" 文案 : 工程词表扫描通过（0 项命中）→ {os.path.basename(report_path)}")
    print(" 导入 : 直播伴侣 → 直播设置 → 导出/导入配置 → 导入直播伴侣配置")
    print("        选择上面的 zip → 导入 → 在场景列表选择需要的模板")
    print(" 提示 : 直播分辨率请设为 1920×1080 横屏；游戏用「无边框窗口」或全屏")
    print("=" * 62)

    if args.open or (_FROZEN and not args.no_open):
        try:
            if os.name == "nt":
                subprocess.Popen(["explorer", "/select,", out_path])
        except Exception as exc:  # noqa: BLE001
            print("打开目录失败:", exc)

    if _FROZEN and not args.no_wait:
        try:
            input("\n按回车键关闭窗口...")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
