import os
import tempfile
import unittest

from foxbuild import configs, runtime


class ParseRamTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(runtime.parse_ram("1G"), 1024)
        self.assertEqual(runtime.parse_ram("512M"), 512)
        self.assertEqual(runtime.parse_ram("1024"), 1024)
        self.assertEqual(runtime.parse_ram(2048), 2048)

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            runtime.parse_ram("viel")

    def test_rejects_tiny_heap(self):
        with self.assertRaises(ValueError):
            runtime.jvm_flags(256)

    def test_flags_contain_limits(self):
        flags = runtime.jvm_flags(1024)
        self.assertIn("-XX:MaxMetaspaceSize=256M", flags)
        self.assertIn("-XX:G1HeapRegionSize=1M", flags)
        self.assertIn("-Xss512k", flags)

    def test_region_grows_with_heap(self):
        self.assertIn("-XX:G1HeapRegionSize=1M", runtime.jvm_flags(1024))
        self.assertIn("-XX:G1HeapRegionSize=4M", runtime.jvm_flags(4096))
        self.assertIn("-XX:G1HeapRegionSize=8M", runtime.jvm_flags(16384))


class StartScriptTest(unittest.TestCase):
    def test_scripts_reference_jar(self):
        sh = runtime.render_start_sh("fox.jar", 1024)
        bat = runtime.render_start_bat("fox.jar", 1024)
        self.assertIn('-jar "fox.jar"', sh)
        self.assertIn('-jar "fox.jar"', bat)
        self.assertIn(":-1024M", sh)
        self.assertIn("set RAM=1024M", bat)
        self.assertIn("MaxMetaspaceSize=256M", sh)
        self.assertIn("MaxMetaspaceSize=256M", bat)

    def test_bat_uses_crlf_once(self):
        bat = runtime.render_start_bat("fox.jar", 1024)
        self.assertNotIn("\r\r", bat)
        self.assertIn("\r\n", bat)

    def test_write_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            sh_path, bat_path = runtime.write_start_scripts(tmp, "fox.jar", 1024)
            self.assertTrue(os.path.isfile(sh_path))
            self.assertTrue(os.path.isfile(bat_path))
            self.assertTrue(os.access(sh_path, os.X_OK))
            with open(bat_path, "rb") as handle:
                raw = handle.read()
            self.assertNotIn(b"\r\r", raw)


class ConfigTest(unittest.TestCase):
    def test_templates_exist(self):
        for source_rel, _ in configs.TEMPLATES:
            path = os.path.join(configs.TEMPLATE_DIR, source_rel)
            self.assertTrue(os.path.isfile(path), path)

    def test_write_and_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = configs.write_configs(tmp)
            self.assertEqual(len(written), len(configs.TEMPLATES))
            self.assertTrue(os.path.isdir(os.path.join(tmp, "plugins")))
            self.assertTrue(os.path.isdir(os.path.join(tmp, "mods")))

            marker = os.path.join(tmp, "server.properties")
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write("motd=geaendert\n")

            written = configs.write_configs(tmp, overwrite=False)
            self.assertEqual(written, [])
            with open(marker, encoding="utf-8") as handle:
                self.assertIn("geaendert", handle.read())

            configs.write_configs(tmp, overwrite=True)
            with open(marker, encoding="utf-8") as handle:
                self.assertNotIn("geaendert", handle.read())

    def test_no_secret_in_template(self):
        path = os.path.join(configs.TEMPLATE_DIR, "server.properties")
        with open(path, encoding="utf-8") as handle:
            content = handle.read()
        self.assertNotIn("management-server-secret=", content)

    def test_eula_default_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = configs.write_eula(tmp, accept=False)
            with open(path, encoding="utf-8") as handle:
                self.assertIn("eula=false", handle.read())

    def test_tune_arclight(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(configs.tune_arclight(tmp))
            path = os.path.join(tmp, "arclight.conf")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("optimization {\n    goal-selector-update-interval=2\n}\n")
            self.assertTrue(configs.tune_arclight(tmp, goal_selector_interval=4))
            with open(path, encoding="utf-8") as handle:
                self.assertIn("goal-selector-update-interval=4", handle.read())
            self.assertFalse(configs.tune_arclight(tmp, goal_selector_interval=4))


if __name__ == "__main__":
    unittest.main()
