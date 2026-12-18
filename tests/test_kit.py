#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib
import json
import os
import sys
import tempfile
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from PIL import Image  # noqa: E402

import compliance  # noqa: E402
import generator  # noqa: E402
import kit_service  # noqa: E402
import scene_templates as st  # noqa: E402


class TemplateKitTests(unittest.TestCase):
    def test_default_assets_and_geometry(self):
        result = kit_service.validate_generated_assets(st.default_preset())
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["assets"], 12)
        self.assertEqual(result["compliance"]["finding_count"], 0)

    def test_custom_copy_is_rerendered_into_package(self):
        preset = st.default_preset()
        preset["examiner"]["left_title"] = "单考 · 自定义标题"
        preset["runner"]["left_hero"] = "自定义"
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = os.path.join(tmp, "custom.zip")
            info, report = kit_service.export_package(preset, zip_path)
            self.assertEqual(report["status"], "pass")
            self.assertEqual(len(info["function"]["sceneWithSource"]["scenes"]), 7)
            self.assertEqual(generator.verify_package(zip_path), [])
            with zipfile.ZipFile(zip_path) as z:
                with z.open("files/template_examiner_frame.png") as f:
                    custom_examiner = f.read()
                with z.open("files/template_runner_frame.png") as f:
                    custom_runner = f.read()
            default_dir = os.path.join(tmp, "default")
            st.render_all_assets(st.default_preset(), default_dir)
            with open(os.path.join(default_dir, "template_examiner_frame.png"), "rb") as f:
                default_examiner = f.read()
            self.assertNotEqual(
                hashlib.sha1(custom_examiner).hexdigest(),
                hashlib.sha1(default_examiner).hexdigest(),
            )
            with open(os.path.join(default_dir, "template_runner_frame.png"), "rb") as f:
                self.assertNotEqual(custom_runner, f.read())
            # 新模板的游戏区在打包图片中依然全透明
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as nf:
                nf.write(custom_examiner)
                img_path = nf.name
            try:
                with Image.open(img_path) as im:
                    self.assertTrue(st.overlay_hole_is_clean(im))
            finally:
                os.unlink(img_path)

    def test_blocked_terms_are_found_and_rewritten(self):
        preset = st.default_preset()
        preset["trial"]["left_hero"] = "体验单"
        preset["examiner"]["equip_left"] = "考核打手 纯绿 不卡保底"
        findings = compliance.scan_preset(preset)
        self.assertGreaterEqual(len(findings), 4)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                kit_service.export_package(preset, os.path.join(tmp, "bad.zip"))
        cleaned = compliance.sanitize_preset(preset)
        self.assertEqual(cleaned["trial"]["left_hero"], "体验局")
        self.assertIn("试训队员", cleaned["examiner"]["equip_left"])
        self.assertIn("绿玩", cleaned["examiner"]["equip_left"])
        self.assertIn("上不封顶", cleaned["examiner"]["equip_left"])
        self.assertEqual(compliance.scan_preset(cleaned), [])

    def test_config_roundtrip(self):
        preset = st.default_preset()
        preset["solo3"]["left_hero"] = "自定义单三"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "preset.json")
            kit_service.save_preset_file(path, preset)
            loaded = kit_service.load_preset_file(path)
        self.assertEqual(loaded["solo3"]["left_hero"], "自定义单三")


class QtUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication(["test"])
        cls.app.setStyle("Fusion")
        import qt_app

        qt_app.install_ui_fonts(cls.app)

    def test_edit_audit_sanitize_and_preview(self):
        import qt_app

        win = qt_app.MainWindow(restore_settings=False, save_on_close=False)
        win.show()
        self.app.processEvents()
        self.assertIn("left_title", win.editors)
        win.editors["left_title"].edit.setText("考核标准")
        self.app.processEvents()
        self.assertEqual(win.preset["examiner"]["left_title"], "考核标准")
        win._run_audit()
        self.assertEqual(win.current_report["status"], "blocked")
        self.assertFalse(win.btn_generate.isEnabled())
        win._apply_sanitize()
        self.assertEqual(win.preset["examiner"]["left_title"], "试训标准")
        self.assertEqual(win.current_report["status"], "pass")
        self.assertTrue(win.btn_generate.isEnabled())
        self.assertIsNotNone(win.preview_canvas._pixmap)
        win.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
