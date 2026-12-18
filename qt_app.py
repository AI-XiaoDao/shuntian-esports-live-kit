#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""顺天电竞 · 三角洲直播场景 Qt 配置器。"""
from __future__ import annotations

import copy
import os
import subprocess
import sys
from typing import Dict, List, Optional

from PIL import Image
from PySide6.QtCore import QSettings, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QFont,
    QFontDatabase,
    QIcon,
    QImage,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

import compliance
import generator
import kit_service
import scene_templates as st


APP_TITLE = "顺天电竞 · 三角洲直播场景配置器"
APP_VERSION = "2.1.0"
PACKAGE_FILENAME = "顺天电竞_三角洲直播场景_一键导入配置.zip"


def app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def preferred_preset_path() -> str:
    portable = os.path.join(app_dir(), "user_preset.json")
    parent = os.path.dirname(portable)
    try:
        if os.access(parent, os.W_OK):
            return portable
    except Exception:
        pass
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(appdata, "ShuntianEsports", "user_preset.json")


def pil_to_pixmap(image: Image.Image) -> QPixmap:
    rgb = image.convert("RGB")
    data = rgb.tobytes("raw", "RGB")
    qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


def open_in_explorer(path: str, select_file: bool = False) -> None:
    if os.name == "nt":
        try:
            if select_file and os.path.isfile(path):
                subprocess.Popen(["explorer", "/select,", os.path.abspath(path)])
            else:
                target = path if os.path.isdir(path) else os.path.dirname(path)
                os.startfile(target)  # type: ignore[attr-defined]
            return
        except Exception:
            pass
    QDesktopServices.openUrl(QUrl.fromLocalFile(path if os.path.isdir(path) else os.path.dirname(path)))


class PreviewCanvas(QWidget):
    """16:9 实时预览画布。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap: Optional[QPixmap] = None
        self.setMinimumSize(540, 304)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_image(self, image: Image.Image) -> None:
        self._pixmap = pil_to_pixmap(image)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        outer = self.rect()
        p.fillRect(outer, QColor("#050708"))
        if self._pixmap is None:
            p.setPen(QColor("#667a83"))
            p.drawText(outer, Qt.AlignmentFlag.AlignCenter, "正在生成预览…")
            return
        target = outer.adjusted(10, 10, -10, -10)
        scaled = self._pixmap.size()
        scaled.scale(target.size(), Qt.AspectRatioMode.KeepAspectRatio)
        x = target.x() + (target.width() - scaled.width()) // 2
        y = target.y() + (target.height() - scaled.height()) // 2
        rect = target.adjusted(
            (target.width() - scaled.width()) // 2,
            (target.height() - scaled.height()) // 2,
            -(target.width() - scaled.width()) // 2,
            -(target.height() - scaled.height()) // 2,
        )
        path = QPainterPath()
        path.addRoundedRect(rect, 4, 4)
        p.save()
        p.setClipPath(path)
        p.drawPixmap(rect, self._pixmap)
        p.restore()
        p.setPen(QPen(QColor(16, 196, 124, 105), 1.2))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 4, 4)


class TemplateItem(QWidget):
    def __init__(self, spec: st.TemplateSpec, parent=None):
        super().__init__(parent)
        self.spec = spec
        self.setObjectName("TemplateItem")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 9, 10, 9)
        layout.setSpacing(2)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.badge = QLabel(spec.badge)
        self.badge.setObjectName("TemplateBadge")
        self.badge_base_style = (
            f"color: rgb({spec.accent[0]},{spec.accent[1]},{spec.accent[2]});"
            "font-size: 10px; font-weight: 700; letter-spacing: 1px; background:transparent;"
        )
        self.badge.setStyleSheet(self.badge_base_style)
        top.addWidget(self.badge)
        top.addStretch(1)
        layout.addLayout(top)
        self.title = QLabel(spec.menu_title)
        self.title.setObjectName("TemplateTitle")
        layout.addWidget(self.title)
        self.set_selected(False)

    def set_selected(self, selected: bool) -> None:
        if selected:
            self.setStyleSheet(
                "#TemplateItem{background:#141c1e;border-left:3px solid #10c47c;"
                "border-radius:2px;} QLabel{background:transparent;}"
            )
            self.title.setStyleSheet("color:#eef4ef;font-size:14px;font-weight:700;background:transparent;")
            self.badge.setStyleSheet(self.badge_base_style)
        else:
            self.setStyleSheet(
                "#TemplateItem{background:transparent;border-left:3px solid transparent;"
                "border-radius:2px;} #TemplateItem:hover{background:#0e1415;} QLabel{background:transparent;}"
            )
            self.title.setStyleSheet("color:#b8c6be;font-size:14px;font-weight:600;background:transparent;")
            self.badge.setStyleSheet(self.badge_base_style)


class FieldEditor(QWidget):
    def __init__(self, spec: st.FieldSpec, value: str, on_change, parent=None):
        super().__init__(parent)
        self.spec = spec
        self.on_change = on_change
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        label = QLabel(spec.label)
        label.setObjectName("FieldLabel")
        label.setToolTip(spec.hint)
        self.counter = QLabel("")
        self.counter.setObjectName("FieldCounter")
        top.addWidget(label)
        top.addStretch(1)
        top.addWidget(self.counter)
        layout.addLayout(top)
        self.edit = QLineEdit(value)
        self.edit.setMaxLength(spec.max_len)
        self.edit.setPlaceholderText(spec.hint or f"最多 {spec.max_len} 个字符")
        self.edit.setClearButtonEnabled(True)
        self.edit.textChanged.connect(self._changed)
        layout.addWidget(self.edit)
        self._update_counter(value)

    def _update_counter(self, text: str) -> None:
        self.counter.setText(f"{len(text)}/{self.spec.max_len}")

    def _changed(self, text: str) -> None:
        self._update_counter(text)
        self.on_change(self.spec.key, text)

    def set_bad(self, bad: bool) -> None:
        self.edit.setProperty("bad", bool(bad))
        self.edit.style().unpolish(self.edit)
        self.edit.style().polish(self.edit)
        self.edit.update()


class GenerateWorker(QThread):
    succeeded = Signal(str, object)
    failed = Signal(str)

    def __init__(self, preset: Dict[str, Dict[str, str]], out_path: str, parent=None):
        super().__init__(parent)
        self.preset = copy.deepcopy(preset)
        self.out_path = out_path

    def run(self) -> None:  # noqa: D401
        try:
            info, _report = kit_service.export_package(self.preset, self.out_path)
            self.succeeded.emit(self.out_path, info)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self, restore_settings: bool = True, save_on_close: bool = True):
        super().__init__()
        self.restore_settings = restore_settings
        self.save_on_close = save_on_close
        self.preset = st.default_preset()
        self.current_id = "examiner"
        self.editors: Dict[str, FieldEditor] = {}
        self.item_widgets: Dict[str, TemplateItem] = {}
        self.current_report = compliance.audit_report(self.preset)
        self.worker: Optional[GenerateWorker] = None
        self.preset_path = preferred_preset_path()
        self._loading = False

        self.setWindowTitle(APP_TITLE)
        self.resize(1500, 920)
        self.setMinimumSize(1180, 740)
        icon_path = resource_path("brand_icon.ico")
        if not os.path.isfile(icon_path):
            icon_path = resource_path("brand_icon.png")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._load_user_preset()
        self._build_ui()
        self._apply_style()
        self._install_shortcuts()

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(150)
        self._preview_timer.timeout.connect(self._render_preview)
        self._audit_timer = QTimer(self)
        self._audit_timer.setSingleShot(True)
        self._audit_timer.setInterval(150)
        self._audit_timer.timeout.connect(self._run_audit)

        self._restore_ui_state()
        self._select_initial_template()

    # ------------------------------------------------------------------ #
    # 初始化
    # ------------------------------------------------------------------ #
    def _load_user_preset(self) -> None:
        try:
            if os.path.isfile(self.preset_path):
                self.preset = kit_service.load_preset_file(self.preset_path)
        except Exception:
            self.preset = st.default_preset()

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        # Header
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(88)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(26, 12, 28, 12)
        hl.setSpacing(16)
        logo = QLabel()
        logo.setObjectName("HeaderLogo")
        logo.setFixedSize(58, 58)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = resource_path("brand_icon.png")
        if os.path.isfile(logo_path):
            logo.setPixmap(QPixmap(logo_path).scaled(52, 52, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(1)
        title = QLabel("顺天电竞 · 直播场景配置器")
        title.setObjectName("AppTitle")
        subtitle = QLabel("三角洲护航 · DELTA ESCORT ｜ 固定版式 · 文案可编辑 · 直播伴侣一键导入")
        subtitle.setObjectName("AppSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        hl.addWidget(logo)
        hl.addLayout(title_box)
        hl.addStretch(1)
        version = QLabel(f"DELTA ESCORT  //  LIVE STUDIO v{APP_VERSION}")
        version.setObjectName("VersionPill")
        hl.addWidget(version)
        root.addWidget(header)

        # Body
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(18, 16, 18, 18)
        body_layout.setSpacing(14)
        root.addWidget(body, 1)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName("MainSplitter")
        splitter.setHandleWidth(8)
        body_layout.addWidget(splitter)
        self.splitter = splitter

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Panel")
        sidebar.setMinimumWidth(225)
        sidebar.setMaximumWidth(270)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(12, 14, 12, 12)
        sl.setSpacing(10)
        side_head = QHBoxLayout()
        sh = QLabel("模板库")
        sh.setObjectName("SectionTitle")
        count = QLabel(f"{len(st.TEMPLATE_SPECS)} 套")
        count.setObjectName("SoftPill")
        side_head.addWidget(sh)
        side_head.addStretch(1)
        side_head.addWidget(count)
        sl.addLayout(side_head)
        self.template_list = QListWidget()
        self.template_list.setObjectName("TemplateList")
        self.template_list.setFrameShape(QFrame.Shape.NoFrame)
        self.template_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.template_list.setSpacing(3)
        for spec in st.TEMPLATE_SPECS:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, spec.id)
            item.setSizeHint(QSize(0, 65))
            self.template_list.addItem(item)
            widget = TemplateItem(spec)
            self.item_widgets[spec.id] = widget
            self.template_list.setItemWidget(item, widget)
        self.template_list.currentRowChanged.connect(self._on_template_row_changed)
        sl.addWidget(self.template_list, 1)
        autosave = QLabel("● 文案自动保存，下次打开继续编辑")
        autosave.setObjectName("AutoSaveNote")
        autosave.setWordWrap(True)
        sl.addWidget(autosave)
        row = QHBoxLayout()
        self.btn_import = QPushButton("导入文案")
        self.btn_export_cfg = QPushButton("保存文案")
        self.btn_import.setObjectName("SecondaryButton")
        self.btn_export_cfg.setObjectName("SecondaryButton")
        self.btn_import.clicked.connect(self._import_preset)
        self.btn_export_cfg.clicked.connect(self._export_preset)
        row.addWidget(self.btn_import)
        row.addWidget(self.btn_export_cfg)
        sl.addLayout(row)
        splitter.addWidget(sidebar)

        # Form
        form_panel = QFrame()
        form_panel.setObjectName("Panel")
        form_panel.setMinimumWidth(365)
        form_panel.setMaximumWidth(455)
        fl = QVBoxLayout(form_panel)
        fl.setContentsMargins(14, 14, 10, 14)
        fl.setSpacing(10)
        fh = QHBoxLayout()
        self.form_title = QLabel("")
        self.form_title.setObjectName("FormTitle")
        self.btn_reset = QPushButton("恢复本页默认")
        self.btn_reset.setObjectName("TextButton")
        self.btn_reset.clicked.connect(self._reset_current_template)
        fh.addWidget(self.form_title)
        fh.addStretch(1)
        fh.addWidget(self.btn_reset)
        fl.addLayout(fh)
        self.form_desc = QLabel("")
        self.form_desc.setObjectName("FormDescription")
        self.form_desc.setWordWrap(True)
        fl.addWidget(self.form_desc)
        self.form_scroll = QScrollArea()
        self.form_scroll.setObjectName("FormScroll")
        self.form_scroll.setWidgetResizable(True)
        self.form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.form_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.form_container = QWidget()
        self.form_layout = QVBoxLayout(self.form_container)
        self.form_layout.setContentsMargins(0, 0, 8, 8)
        self.form_layout.setSpacing(12)
        self.form_scroll.setWidget(self.form_container)
        fl.addWidget(self.form_scroll, 1)
        splitter.addWidget(form_panel)

        # Preview / action
        right = QFrame()
        right.setObjectName("Panel")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(10)
        ph = QHBoxLayout()
        preview_title = QLabel("实时预览")
        preview_title.setObjectName("SectionTitle")
        self.preview_name = QLabel("")
        self.preview_name.setObjectName("PreviewName")
        res_pill = QLabel("1920 × 1080 · 16:9")
        res_pill.setObjectName("SoftPill")
        ph.addWidget(preview_title)
        ph.addWidget(self.preview_name)
        ph.addStretch(1)
        ph.addWidget(res_pill)
        rl.addLayout(ph)
        self.preview_canvas = PreviewCanvas()
        self.preview_canvas.setObjectName("PreviewCanvas")
        rl.addWidget(self.preview_canvas, 1)

        info_row = QHBoxLayout()
        for text in ("固定品牌版式", "改字后实时重绘", "游戏区 1440×810 居中零遮挡"):
            pill = QLabel(text)
            pill.setObjectName("InfoPill")
            info_row.addWidget(pill)
        info_row.addStretch(1)
        rl.addLayout(info_row)

        # Audit bar
        self.audit_bar = QFrame()
        self.audit_bar.setObjectName("AuditBar")
        self.audit_bar.setProperty("state", "ok")
        al = QHBoxLayout(self.audit_bar)
        al.setContentsMargins(14, 10, 12, 10)
        al.setSpacing(10)
        self.audit_dot = QLabel("✓")
        self.audit_dot.setObjectName("AuditDot")
        self.audit_dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.audit_dot.setFixedSize(28, 28)
        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(1)
        self.audit_title = QLabel("文案扫描：通过")
        self.audit_title.setObjectName("AuditTitle")
        self.audit_detail = QLabel("")
        self.audit_detail.setObjectName("AuditDetail")
        self.audit_detail.setWordWrap(True)
        text_box.addWidget(self.audit_title)
        text_box.addWidget(self.audit_detail)
        self.btn_fix = QPushButton("一键规范替换")
        self.btn_fix.setObjectName("FixButton")
        self.btn_fix.clicked.connect(self._apply_sanitize)
        al.addWidget(self.audit_dot)
        al.addLayout(text_box, 1)
        al.addWidget(self.btn_fix)
        rl.addWidget(self.audit_bar)

        # Action bar
        action_row = QHBoxLayout()
        action_row.setSpacing(10)
        self.output_note = QLabel(f"输出：output/{PACKAGE_FILENAME}")
        self.output_note.setObjectName("OutputNote")
        self.output_note.setWordWrap(True)
        self.btn_open_output = QPushButton("打开输出目录")
        self.btn_open_output.setObjectName("SecondaryButton")
        self.btn_open_output.clicked.connect(lambda: open_in_explorer(os.path.join(app_dir(), "output")))
        self.btn_save_as = QPushButton("另存为…")
        self.btn_save_as.setObjectName("SecondaryButton")
        self.btn_save_as.clicked.connect(self._generate_save_as)
        self.btn_generate = QPushButton("一键生成导入包")
        self.btn_generate.setObjectName("PrimaryButton")
        self.btn_generate.setMinimumHeight(48)
        self.btn_generate.setMinimumWidth(190)
        self.btn_generate.clicked.connect(self._generate_default)
        action_row.addWidget(self.output_note, 1)
        action_row.addWidget(self.btn_open_output)
        action_row.addWidget(self.btn_save_as)
        action_row.addWidget(self.btn_generate)
        rl.addLayout(action_row)

        self.progress = QProgressBar()
        self.progress.setObjectName("BuildProgress")
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        rl.addWidget(self.progress)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 0)
        splitter.setStretchFactor(2, 1)
        splitter.setSizes([236, 405, 820])

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QWidget {
                color: #eef4ef;
                font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Bahnschrift", sans-serif;
                font-size: 13px;
            }
            QMainWindow, QWidget#centralwidget {
                background: #050708;
            }
            QFrame#Header {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #050708, stop:0.58 #080e0d, stop:1 #0b1413);
                border-bottom: 1px solid rgba(16, 196, 124, 0.38);
            }
            QLabel#HeaderLogo {
                background: #ffffff; border: 1px solid rgba(16, 196, 124, 0.65);
                border-radius: 29px; padding: 4px;
            }
            QLabel#AppTitle {
                font-family: "Bahnschrift", "Microsoft YaHei UI";
                font-size: 24px; font-weight: 800; color: #ffffff; letter-spacing: 1px;
            }
            QLabel#AppSubtitle { font-size: 12px; color: #96a098; }
            QLabel#VersionPill {
                color: #0ff796; background: rgba(16, 196, 124, 0.08);
                border: 1px solid rgba(16, 196, 124, 0.38); border-radius: 2px;
                padding: 7px 14px; font-family: "Consolas"; font-weight: 700; letter-spacing: 1px;
            }
            QFrame#Panel {
                background: rgba(14, 20, 21, 0.94);
                border: 1px solid rgba(233, 245, 238, 0.13); border-radius: 4px;
            }
            QLabel#SectionTitle {
                font-family: "Bahnschrift", "Microsoft YaHei UI";
                font-size: 17px; font-weight: 800; color: #ffffff; letter-spacing: 1px;
            }
            QLabel#SoftPill {
                color: #96a098; background: #141c1e;
                border: 1px solid rgba(233, 245, 238, 0.13); border-radius: 2px;
                padding: 4px 9px; font-size: 11px; font-family: "Consolas";
            }
            QListWidget#TemplateList { background: transparent; outline: 0; }
            QListWidget#TemplateList::item { background: transparent; border: 0; }
            QListWidget#TemplateList::item:selected { background: transparent; }
            QLabel#AutoSaveNote { color: #6f7d76; font-size: 11px; padding: 3px 2px; }
            QPushButton {
                border-radius: 2px; padding: 8px 12px; font-weight: 700; border: 1px solid transparent;
            }
            QPushButton#SecondaryButton {
                background: rgba(5, 7, 8, 0.35); color: #eef4ef;
                border: 1px solid rgba(255, 255, 255, 0.32);
            }
            QPushButton#SecondaryButton:hover {
                background: rgba(16, 196, 124, 0.10); border-color: rgba(15, 247, 150, 0.62); color: #ffffff;
            }
            QPushButton#TextButton {
                background: transparent; color: #96a098; border: 0; padding: 5px 6px; font-weight: 600;
            }
            QPushButton#TextButton:hover { color: #0ff796; }
            QPushButton#PrimaryButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #20e394, stop:1 #0aa968);
                color: #031009; border: 1px solid #0ff796;
                font-family: "Bahnschrift", "Microsoft YaHei UI";
                font-size: 15px; font-weight: 800; letter-spacing: 0.6px; padding: 12px 22px;
            }
            QPushButton#PrimaryButton:hover { background: #4cf0ac; }
            QPushButton#PrimaryButton:pressed { background: #0aa968; }
            QPushButton#PrimaryButton:disabled {
                background: #202927; color: #66736d; border-color: rgba(255, 255, 255, 0.10);
            }
            QPushButton#FixButton {
                background: rgba(244, 207, 103, 0.09); color: #f4cf67;
                border: 1px solid rgba(244, 207, 103, 0.46); padding: 8px 11px;
            }
            QPushButton#FixButton:hover { background: rgba(244, 207, 103, 0.18); color: #fff0c7; }
            QLabel#FormTitle {
                font-family: "Bahnschrift", "Microsoft YaHei UI";
                font-size: 18px; font-weight: 800; color: #ffffff;
            }
            QLabel#FormDescription { color: #96a098; font-size: 12px; padding-bottom: 2px; }
            QScrollArea#FormScroll { background: transparent; }
            QWidget#FormContainer { background: transparent; }
            QFrame#GroupCard {
                background: rgba(20, 28, 30, 0.72);
                border: 1px solid rgba(233, 245, 238, 0.13); border-radius: 4px;
            }
            QLabel#GroupTitle {
                color: #0ff796; font-size: 12px; font-weight: 800; letter-spacing: 0.6px;
            }
            QLabel#FieldLabel { color: #b8c6be; font-size: 12px; font-weight: 600; }
            QLabel#FieldCounter { color: #65736c; font-size: 10px; font-family: "Consolas"; }
            QLineEdit {
                background: #050708; border: 1px solid #28322f; border-radius: 2px;
                padding: 8px 10px; color: #eef4ef; selection-background-color: #0a7f54;
                font-size: 13px;
            }
            QLineEdit:hover { border-color: #3a5047; }
            QLineEdit:focus { border: 1px solid #10c47c; background: #09110f; }
            QLineEdit[bad="true"] { border: 1px solid #ff6b6b; background: #1e1011; }
            QLabel#PreviewName { color: #96a098; font-size: 13px; }
            QLabel#InfoPill {
                color: #96a098; background: rgba(14, 20, 21, 0.9);
                border: 1px solid rgba(233, 245, 238, 0.13); border-radius: 2px;
                padding: 5px 10px; font-size: 11px;
            }
            QFrame#AuditBar {
                background: rgba(16, 196, 124, 0.08);
                border: 1px solid rgba(16, 196, 124, 0.36); border-radius: 4px;
            }
            QFrame#AuditBar[state="bad"] {
                background: rgba(255, 107, 107, 0.07); border-color: rgba(255, 107, 107, 0.38);
            }
            QLabel#AuditDot {
                background: #10c47c; color: #031009; border-radius: 14px; font-weight: 900; font-size: 10px;
            }
            QFrame#AuditBar[state="bad"] QLabel#AuditDot { background: #f4cf67; color: #2b1d03; }
            QLabel#AuditTitle { color: #eef4ef; font-weight: 800; font-size: 13px; }
            QLabel#AuditDetail { color: #96a098; font-size: 11px; }
            QLabel#OutputNote { color: #6f7d76; font-size: 11px; }
            QProgressBar#BuildProgress { background: #141c1e; border: 0; border-radius: 1px; }
            QProgressBar#BuildProgress::chunk { background: #10c47c; border-radius: 1px; }
            QScrollBar:vertical { background: transparent; width: 9px; margin: 2px; }
            QScrollBar::handle:vertical { background: #26342f; min-height: 36px; border-radius: 2px; }
            QScrollBar::handle:vertical:hover { background: #3f5a4f; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSplitter::handle { background: transparent; }
            QToolTip {
                background: #0e1415; color: #eef4ef; border: 1px solid rgba(16, 196, 124, 0.38);
                padding: 6px;
            }
            """
        )

    def _install_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._generate_default)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self._save_preset_quietly)

    def _restore_ui_state(self) -> None:
        if not self.restore_settings:
            return
        settings = QSettings("ShuntianEsports", "LiveSceneStudio")
        geometry = settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        sizes = settings.value("splitter")
        if sizes:
            try:
                self.splitter.setSizes([int(x) for x in sizes])
            except Exception:
                pass
        last_id = settings.value("template_id")
        if isinstance(last_id, str) and last_id in st.TEMPLATE_BY_ID:
            self.current_id = last_id

    def _select_initial_template(self) -> None:
        ids = [s.id for s in st.TEMPLATE_SPECS]
        row = ids.index(self.current_id) if self.current_id in ids else 0
        self.template_list.setCurrentRow(row)
        if self.template_list.currentRow() == row and not self.editors:
            self._switch_template(ids[row])

    # ------------------------------------------------------------------ #
    # 模板 / 表单
    # ------------------------------------------------------------------ #
    def _on_template_row_changed(self, row: int) -> None:
        if row < 0:
            return
        item = self.template_list.item(row)
        template_id = item.data(Qt.ItemDataRole.UserRole)
        if template_id != self.current_id or not self.editors:
            self._switch_template(template_id)
        else:
            self._update_selected_widgets(template_id)

    def _update_selected_widgets(self, selected_id: str) -> None:
        for tid, widget in self.item_widgets.items():
            widget.set_selected(tid == selected_id)

    def _switch_template(self, template_id: str) -> None:
        if template_id not in st.TEMPLATE_BY_ID:
            return
        self.current_id = template_id
        self._update_selected_widgets(template_id)
        self._rebuild_form()
        self._run_audit()
        self._render_preview()

    def _clear_form(self) -> None:
        self.editors.clear()
        while self.form_layout.count():
            item = self.form_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild_form(self) -> None:
        spec = st.TEMPLATE_BY_ID[self.current_id]
        self._loading = True
        self._clear_form()
        self.form_title.setText(spec.menu_title)
        self.form_desc.setText(spec.description)
        self.preview_name.setText(spec.menu_title)
        values = self.preset[self.current_id]
        for group in spec.groups:
            card = QFrame()
            card.setObjectName("GroupCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 11, 12, 12)
            cl.setSpacing(9)
            gt = QLabel(group.title)
            gt.setObjectName("GroupTitle")
            cl.addWidget(gt)
            for field in group.fields:
                editor = FieldEditor(field, values.get(field.key, field.default), self._field_changed)
                self.editors[field.key] = editor
                cl.addWidget(editor)
            self.form_layout.addWidget(card)
        self.form_layout.addStretch(1)
        self._loading = False
        self.form_scroll.verticalScrollBar().setValue(0)

    def _field_changed(self, key: str, value: str) -> None:
        if self._loading:
            return
        self.preset[self.current_id][key] = value
        self._preview_timer.start()
        self._audit_timer.start()

    def _reset_current_template(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("恢复默认")
        box.setText(f"将「{st.TEMPLATE_BY_ID[self.current_id].menu_title}」恢复为默认文案？")
        box.setInformativeText("其他模板的修改不会受影响。")
        yes = box.addButton("恢复默认", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return
        self.preset[self.current_id] = copy.deepcopy(st.default_preset()[self.current_id])
        self._rebuild_form()
        self._run_audit()
        self._render_preview()

    # ------------------------------------------------------------------ #
    # 预览与扫描
    # ------------------------------------------------------------------ #
    def _render_preview(self) -> None:
        if not hasattr(self, "preview_canvas"):
            return
        try:
            image = st.render_preview(self.current_id, self.preset[self.current_id], (1280, 720))
            self.preview_canvas.set_image(image)
        except Exception as exc:  # noqa: BLE001
            self.preview_canvas.set_image(Image.new("RGB", (1280, 720), (34, 16, 18)))
            self.statusBar().showMessage(f"预览失败：{exc}", 5000)

    def _run_audit(self) -> None:
        report = compliance.audit_report(self.preset)
        self.current_report = report
        findings = report["findings"]
        clean = not findings
        self.audit_bar.setProperty("state", "ok" if clean else "bad")
        self.audit_bar.style().unpolish(self.audit_bar)
        self.audit_bar.style().polish(self.audit_bar)
        self.audit_dot.setText("OK" if clean else "!")
        self.btn_fix.setVisible(not clean)
        self.btn_generate.setEnabled(clean)
        self.btn_save_as.setEnabled(clean)
        if clean:
            self.audit_title.setText("文案扫描：通过")
            self.audit_detail.setText(
                f"已扫描 {report['scanned_templates']} 套模板 · {report['scanned_fields']} 个可编辑字段 · 0 项命中"
            )
        else:
            templates = {f["template_id"] for f in findings}
            terms = "、".join(dict.fromkeys(f["term"] for f in findings))
            self.audit_title.setText(f"文案扫描：发现 {len(findings)} 项建议改写")
            self.audit_detail.setText(f"涉及 {len(templates)} 套模板：{terms}。处理后才可生成。")

        bad_keys = {
            f["field_key"] for f in findings if f["template_id"] == self.current_id and f["field_key"] != "__name__"
        }
        for key, editor in self.editors.items():
            editor.set_bad(key in bad_keys)

    def _apply_sanitize(self) -> None:
        before = len(self.current_report.get("findings", []))
        self.preset = compliance.sanitize_preset(self.preset)
        self._rebuild_form()
        self._run_audit()
        self._render_preview()
        if before:
            self.statusBar().showMessage(f"已按建议规范改写 {before} 项文案", 5000)

    # ------------------------------------------------------------------ #
    # 文案配置导入 / 导出
    # ------------------------------------------------------------------ #
    def _import_preset(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入文案配置", app_dir(), "文案配置 (*.json);;所有文件 (*.*)")
        if not path:
            return
        try:
            self.preset = kit_service.load_preset_file(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "导入失败", f"无法读取这份文案配置：\n{exc}")
            return
        self._rebuild_form()
        self._run_audit()
        self._render_preview()
        self.statusBar().showMessage(f"已导入文案配置：{path}", 5000)

    def _export_preset(self) -> None:
        default_path = os.path.join(app_dir(), "顺天电竞_直播文案配置.json")
        path, _ = QFileDialog.getSaveFileName(self, "保存文案配置", default_path, "文案配置 (*.json)")
        if not path:
            return
        try:
            kit_service.save_preset_file(path, self.preset)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "保存失败", str(exc))
            return
        self.statusBar().showMessage(f"文案配置已保存：{path}", 5000)

    def _save_preset_quietly(self) -> None:
        try:
            kit_service.save_preset_file(self.preset_path, self.preset)
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # 生成
    # ------------------------------------------------------------------ #
    def _ensure_clean(self) -> bool:
        self._run_audit()
        if self.current_report["finding_count"] == 0:
            return True
        box = QMessageBox(self)
        box.setWindowTitle("文案需要规范改写")
        box.setText("当前文案仍有需要改写的词。")
        box.setInformativeText("是否按内置建议一键替换后再继续？")
        yes = box.addButton("一键规范替换", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is yes:
            self._apply_sanitize()
        return self.current_report["finding_count"] == 0

    def _generate_default(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not self._ensure_clean():
            return
        out_path = os.path.join(app_dir(), "output", PACKAGE_FILENAME)
        if os.path.isfile(out_path):
            ans = QMessageBox.question(
                self,
                "覆盖已有配置包",
                f"output 里已有：\n{PACKAGE_FILENAME}\n\n是否覆盖并重新生成？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        self._start_generation(out_path)

    def _generate_save_as(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not self._ensure_clean():
            return
        default_path = os.path.join(app_dir(), "output", PACKAGE_FILENAME)
        path, _ = QFileDialog.getSaveFileName(self, "另存导入配置包", default_path, "直播伴侣配置包 (*.zip)")
        if not path:
            return
        if not path.lower().endswith(".zip"):
            path += ".zip"
        self._start_generation(path)

    def _start_generation(self, out_path: str) -> None:
        self._save_preset_quietly()
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        self.btn_generate.setEnabled(False)
        self.btn_save_as.setEnabled(False)
        self.btn_import.setEnabled(False)
        self.progress.show()
        self.statusBar().showMessage("正在按当前文案重绘全部素材并生成导入包…")
        self.worker = GenerateWorker(self.preset, out_path, self)
        self.worker.succeeded.connect(self._generation_done)
        self.worker.failed.connect(self._generation_failed)
        self.worker.start()

    def _end_busy(self) -> None:
        self.progress.hide()
        self.btn_import.setEnabled(True)
        self._run_audit()

    def _generation_done(self, out_path: str, info: dict) -> None:
        self._end_busy()
        size_kb = info.get("size", 0) / 1024.0
        report_path = info.get("report_path", "")
        box = QMessageBox(self)
        box.setWindowTitle("生成完成")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("顺天电竞一键导入包已生成并通过校验。")
        box.setInformativeText(
            f"{os.path.basename(out_path)}\n{size_kb:.1f} KB\n\n"
            f"文案扫描：0 项命中\n{report_path}\n\n"
            "导入：直播伴侣 → 直播设置 → 导出/导入配置 → 导入直播伴侣配置"
        )
        open_btn = box.addButton("打开所在文件夹", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("完成", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        self.statusBar().showMessage(f"已生成并通过校验：{out_path}", 8000)
        if box.clickedButton() is open_btn:
            open_in_explorer(out_path, select_file=True)

    def _generation_failed(self, message: str) -> None:
        self._end_busy()
        QMessageBox.critical(self, "生成失败", f"配置包未生成：\n{message}")
        self.statusBar().showMessage(f"生成失败：{message}", 8000)

    # ------------------------------------------------------------------ #
    # 关闭
    # ------------------------------------------------------------------ #
    def closeEvent(self, event) -> None:  # noqa: N802
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait(30000)
        if self.save_on_close:
            self._save_preset_quietly()
            if self.restore_settings:
                settings = QSettings("ShuntianEsports", "LiveSceneStudio")
                settings.setValue("geometry", self.saveGeometry())
                settings.setValue("splitter", self.splitter.sizes())
                settings.setValue("template_id", self.current_id)
        event.accept()


def install_ui_fonts(app: QApplication) -> None:
    """显式注册系统中文字体，保证 Qt 窗口与离屏预览均能显示中文。"""
    candidates = [
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "msyh.ttc"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "msyhbd.ttc"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "simhei.ttf"),
    ]
    family = ""
    for path in candidates:
        if os.path.isfile(path):
            font_id = QFontDatabase.addApplicationFont(path)
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families and not family:
                family = families[0]
    if family:
        app.setFont(QFont(family, 10))


def run_smoke_test(app: QApplication, screenshot_path: str) -> int:
    window = MainWindow(restore_settings=False, save_on_close=False)
    window.show()
    result = {"code": 1}

    def finish() -> None:
        try:
            if screenshot_path:
                os.makedirs(os.path.dirname(os.path.abspath(screenshot_path)), exist_ok=True)
                window.grab().save(screenshot_path)
            result["code"] = 0 if window.current_report.get("status") == "pass" else 2
        finally:
            window.close()
            app.quit()

    QTimer.singleShot(650, finish)
    app.exec()
    return result["code"]


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # 兼容命令行：打包后的 EXE 也可执行 --verify / --out / --preset。
    if any(a in argv for a in ("--verify", "--out", "--preset", "--detect", "--static-assets")):
        return generator.main(argv)

    smoke_path = ""
    if "--smoke-test" in argv:
        idx = argv.index("--smoke-test")
        if idx + 1 < len(argv) and not argv[idx + 1].startswith("--"):
            smoke_path = argv[idx + 1]
        if not os.environ.get("QT_QPA_PLATFORM"):
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
        clean_args = [a for i, a in enumerate(argv) if i not in (idx, idx + 1 if idx + 1 < len(argv) and not argv[idx + 1].startswith("--") else -1)]
        app = QApplication([sys.argv[0]] + clean_args)
        app.setStyle("Fusion")
        install_ui_fonts(app)
        return run_smoke_test(app, smoke_path)

    app = QApplication([sys.argv[0]] + argv)
    app.setStyle("Fusion")
    install_ui_fonts(app)
    app.setApplicationDisplayName("顺天电竞 · 直播场景配置器")
    app.setOrganizationName("ShuntianEsports")
    app.setApplicationName("LiveSceneStudio")
    icon_path = resource_path("brand_icon.ico")
    if not os.path.isfile(icon_path):
        icon_path = resource_path("brand_icon.png")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    window = MainWindow(restore_settings=True, save_on_close=True)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
