"""Self-contained tests. Every archive is generated in a temporary directory."""
import io
import json
import plistlib
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from ipa_info import MAX_PLIST, main, read_ipa


INFO = "Payload/Example.app/Info.plist"
SAMPLE = {
    "CFBundleDisplayName": "仓库助手",
    "CFBundleIdentifier": "com.example.stock",
    "CFBundleShortVersionString": "1.3.0",
    "CFBundleVersion": "42",
    "MinimumOSVersion": "16.0",
}


class TestIPA(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def make(self, entries, name="测试 包.ipa"):
        path = self.folder / name
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for key, data in entries.items():
                archive.writestr(key, data)
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(x) for x in args])
        return code, out.getvalue(), err.getvalue()

    def test_binary_and_extension(self):
        path = self.make({
            INFO: plistlib.dumps(SAMPLE, fmt=plistlib.FMT_BINARY),
            "Payload/Example.app/PlugIns/Share.appex/Info.plist": b"ignore",
            "Payload/Example.app/embedded.mobileprovision": b"do not print",
        })
        code, out, err = self.run_cli(path, "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), dict(
            name="仓库助手", bundle_id="com.example.stock", version="1.3.0",
            build="42", minimum_os="16.0", profile_present=True,
        ))
        self.assertNotIn("do not print", out)

    def test_xml_fallback(self):
        data = read_ipa(self.make({INFO: plistlib.dumps({"CFBundleName": "Stock"})}))
        self.assertEqual(data["name"], "Stock")
        self.assertIsNone(data["build"])
        self.assertFalse(data["profile_present"])

    def test_compare(self):
        old = self.make({INFO: plistlib.dumps(SAMPLE)})
        updated = dict(SAMPLE, CFBundleVersion="43", MinimumOSVersion="17.0")
        new = self.make({INFO: plistlib.dumps(updated)}, "new.ipa")
        code, out, err = self.run_cli(old, new, "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["changed"], ["build", "minimum_os"])
        self.assertIn("42 → 43", self.run_cli(old, new)[1])
        self.assertIn("共 0 项变化", self.run_cli(old, old)[1])

    def test_bundle_change(self):
        old = self.make({INFO: plistlib.dumps(SAMPLE)})
        other = dict(SAMPLE, CFBundleIdentifier="com.example.staging")
        new = self.make({INFO: plistlib.dumps(other)}, "staging.ipa")
        self.assertIn("Bundle ID 有变化", self.run_cli(old, new)[1])

    def test_invalid_inputs(self):
        for entries in (
            {}, {INFO: b"bad"}, {INFO: plistlib.dumps([])},
            {INFO: b"x" * (MAX_PLIST + 1)},
            {INFO: plistlib.dumps(SAMPLE), "Payload/Other.app/Info.plist": b"x"},
            {"../" + INFO: plistlib.dumps(SAMPLE)},
        ):
            with self.subTest(names=list(entries)):
                code, out, err = self.run_cli(self.make(entries))
                self.assertEqual((code, out), (2, ""))
                self.assertIn("读取失败", err)

    def test_missing_and_bad_zip(self):
        path = self.folder / "missing.ipa"
        self.assertEqual(self.run_cli(path)[0], 2)
        path.write_bytes(b"broken")
        self.assertEqual(self.run_cli(path)[0], 2)

    def test_console_control_characters(self):
        raw = dict(SAMPLE, CFBundleDisplayName="Demo\nTest")
        path = self.make({INFO: plistlib.dumps(raw)})
        self.assertIn("Demo�Test", self.run_cli(path)[1])


if __name__ == "__main__":
    unittest.main()
