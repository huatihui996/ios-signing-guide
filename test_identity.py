"""Black-box contract tests: only ZIP fixtures, process exit codes and stdout."""
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
import zipfile

CLI = Path(__file__).with_name("ipa_info.py").resolve()
MAIN = "Payload/Lab.app/Info.plist"
MISSING = object()
CASES = [
    ("com.apple", "comparable", "root"),
    ("com.apple.lab", "comparable", "descendant"),
    ("COM.Apple.Lab", "comparable", "descendant"),
    ("com.apple.lab.widget", "comparable", "descendant"),
    ("com.appledemo.lab", "comparable", "other"),
    ("com.apple-lab", "comparable", "other"),
    ("org.lab.com.apple", "comparable", "other"),
    ("org.example.lab", "comparable", "other"),
    ("com.apple.", "empty_segment", "unclassified"),
    ("com.apple..lab", "empty_segment", "unclassified"),
    (" com.apple.lab ", "outside_charset", "unclassified"),
    ("com.apple.测试", "outside_charset", "unclassified"),
    ("", "empty", "unclassified"),
    (42, "wrong_type", "unclassified"),
    (MISSING, "missing", "unclassified"),
]


class IdentityCLI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture.ipa"

    def build(self, value, fmt=plistlib.FMT_XML, marker=False, extra=None):
        info = {} if value is MISSING else {"CFBundleIdentifier": value}
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(MAIN, plistlib.dumps(info, fmt=fmt))
            if marker:
                z.writestr("Payload/Lab.app/embedded.mobileprovision", b"fixture only")
            if extra:
                z.writestr(extra, plistlib.dumps({"CFBundleIdentifier": "com.apple.lab"}))

    def call(self, *args, status=0):
        p = subprocess.run([sys.executable, str(CLI), str(self.path), *args],
                           capture_output=True, timeout=10, check=False)
        self.assertEqual(p.returncode, status, p.stderr)
        if status:
            self.assertFalse(p.stdout)
            self.assertTrue(p.stderr)
            return
        return json.loads(p.stdout)

    def test_prefix_baselines(self):
        # Compare only the 13 string inputs. No signer labels exist here.
        rows = [(v, n in ("root", "descendant")) for v, _, n in CASES
                if isinstance(v, str)]
        for rule, fp, fn in [
            (lambda v: v.startswith("com.apple"), 5, 1),
            (lambda v: v.lower().startswith("com.apple."), 3, 1),
        ]:
            self.assertEqual(sum(rule(v) and not y for v, y in rows), fp)
            self.assertEqual(sum(not rule(v) and y for v, y in rows), fn)

    def test_matrix(self):
        for value, state, namespace in CASES:
            for fmt in (plistlib.FMT_XML, plistlib.FMT_BINARY):
                for marker in (False, True):
                    with self.subTest(value=value, fmt=fmt, marker=marker):
                        self.build(value, fmt, marker)
                        self.assertEqual(self.call("--identity"), {
                            "declared_id": value if isinstance(value, str) else None,
                            "input_type": "missing" if value is MISSING else type(value).__name__,
                            "state": state, "namespace": namespace,
                            "profile_present": marker,
                            "signature_check": "not_performed",
                            "apple_authorship": "undetermined",
                        })

    def test_same_legacy_output_distinct_input(self):
        for left, right in [(" com.apple.lab ", "com.apple.lab"), (42, "42")]:
            self.build(left)
            old, new = self.call("--json"), self.call("--identity")
            self.build(right)
            self.assertEqual(old, self.call("--json"))
            self.assertNotEqual(new, self.call("--identity"))

    def test_extension_is_not_main_app(self):
        self.build("org.example.lab", extra="Payload/Lab.app/PlugIns/W.appex/Info.plist")
        self.assertEqual(self.call("--identity")["namespace"], "other")

    def test_ambiguous_main_app_and_cli(self):
        self.build("org.example.lab", extra="Payload/Other.app/Info.plist")
        self.call("--identity", status=2)
        self.build("org.example.lab")
        self.call(str(self.path), "--identity", status=2)


if __name__ == "__main__":
    unittest.main()
