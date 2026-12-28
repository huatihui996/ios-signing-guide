"""Read and compare the main app's Info.plist in local IPA files."""
import argparse
import json
from pathlib import Path
import plistlib
import re
import sys
import unicodedata
import zipfile
import zlib
from xml.parsers.expat import ExpatError


MAX_PLIST = 2 * 1024 * 1024
MAIN_INFO = re.compile(r"Payload/[^/\\]+\.app/Info\.plist")
LABELS = {
    "name": "应用名称",
    "bundle_id": "Bundle ID",
    "version": "版本号",
    "build": "构建号",
    "minimum_os": "最低系统版本",
    "profile_present": "内嵌描述文件",
}


def field(info, key):
    value = info.get(key)
    if isinstance(value, str) and value.strip():
        return value.strip()
    if type(value) is int:
        return str(value)
    return None


def read_ipa(path, *, identity=False):
    """Return selected metadata only. Never extract or execute the app."""
    with zipfile.ZipFile(path) as archive:
        candidates = [x for x in archive.infolist() if MAIN_INFO.fullmatch(x.filename)]
        if len(candidates) != 1:
            raise ValueError("需恰好一份 Payload/*.app/Info.plist，请核对导出包。")
        entry = candidates[0]
        if entry.file_size > MAX_PLIST:
            raise ValueError("主应用 Info.plist 超过 2 MiB，已停止读取。")
        if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise ValueError("仅支持存储或 Deflate 压缩的 Info.plist。")
        if entry.flag_bits & 1:
            raise ValueError("无法读取加密的 Info.plist。")
        with archive.open(entry) as stream:
            data = stream.read(MAX_PLIST + 1)
        if len(data) > MAX_PLIST or len(data) != entry.file_size:
            raise ValueError("Info.plist 大小异常。")
        profile = entry.filename.removesuffix("Info.plist") + "embedded.mobileprovision"
        present = profile in archive.namelist()

    try:
        info = plistlib.loads(data)
    except (ValueError, TypeError, ExpatError, OverflowError, RecursionError,
            IndexError, KeyError, OSError) as exc:
        raise ValueError("无法解析主应用 Info.plist。") from exc
    if not isinstance(info, dict):
        raise ValueError("主应用 Info.plist 顶层应为字典。")
    if identity:
        return identity_report(info, present)
    return {
        "name": field(info, "CFBundleDisplayName") or field(info, "CFBundleName"),
        "bundle_id": field(info, "CFBundleIdentifier"),
        "version": field(info, "CFBundleShortVersionString"),
        "build": field(info, "CFBundleVersion"),
        "minimum_os": field(info, "MinimumOSVersion"),
        "profile_present": present,
    }


def identity_report(info, present):
    """Classify a literal namespace. No profile decoding or signer attribution."""
    key = "CFBundleIdentifier"
    raw = info.get(key)
    state = "missing"
    scope = "unclassified"
    if key in info:
        if not isinstance(raw, str):
            state = "wrong_type"
        elif not raw:
            state = "empty"
        elif not re.fullmatch(r"[A-Za-z0-9.-]+", raw):
            state = "outside_charset"
        elif any(not part for part in raw.split(".")):
            state = "empty_segment"
        else:
            state = "comparable"
            parts = raw.lower().split(".")
            if parts[:2] != ["com", "apple"]:
                scope = "other"
            else:
                scope = "root" if len(parts) == 2 else "descendant"
    return {
        "declared_id": raw if isinstance(raw, str) else None,
        "input_type": type(raw).__name__ if key in info else "missing",
        "state": state,
        "namespace": scope,
        "profile_present": present,
        "signature_check": "not_performed",
        "apple_authorship": "undetermined",
    }


def display(value):
    if value is None:
        return "未声明"
    if isinstance(value, bool):
        return "有" if value else "无"
    return "".join(c if not unicodedata.category(c).startswith("C") else "�"
                   for c in value)


def main(argv=None):
    parser = argparse.ArgumentParser(description="本地查看 IPA 元数据，或按旧包、新包顺序对比。")
    parser.add_argument("ipa", type=Path, help="待检查的 IPA 或旧版 IPA")
    parser.add_argument("new", type=Path, nargs="?", help="需要对比的新版 IPA")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--identity", action="store_true",
                        help="单包声明分析，输出 JSON，不验证签名或 Apple 身份。")
    args = parser.parse_args(argv)
    if args.identity and args.new is not None:
        parser.error("--identity 仅分析单个文件。")
    reports = []
    for i, path in enumerate([args.ipa, args.new], 1):
        if path is None:
            continue
        try:
            reports.append(read_ipa(path, identity=args.identity))
        except (OSError, zipfile.BadZipFile, zlib.error, EOFError,
                ValueError, NotImplementedError, RuntimeError) as exc:
            if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError):
                reason = str(exc)
            else:
                reason = "请检查文件权限、路径和 ZIP 完整性。"
            print(f"第 {i} 个文件读取失败。{reason}", file=sys.stderr)
            return 2

    if args.identity:
        print(json.dumps(reports[0], ensure_ascii=True, indent=2))
        return 0

    old, new = reports[0], reports[-1]
    changed = [k for k in LABELS if old[k] != new[k]]
    if args.json:
        result = old if len(reports) == 1 else {
            "before": old, "after": new, "changed": changed
        }
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0

    for key, label in LABELS.items():
        value = display(old[key])
        if key in changed:
            value += " → " + display(new[key])
        print(f"{label}  {value}")
    if len(reports) == 2:
        print(f"共 {len(changed)} 项变化。")
        if "bundle_id" in changed:
            print("请先核对目标 App 和构建环境，Bundle ID 有变化。")
    print("仅显示包内声明，未验证签名、证书有效性或设备安装资格。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
