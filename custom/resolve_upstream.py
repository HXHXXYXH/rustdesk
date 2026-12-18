#!/usr/bin/env python3
"""
Parse pinned build toolchain versions from RustDesk's upstream workflow files
(.github/workflows/flutter-build.yml and .github/workflows/bridge.yml) so
custom-build.yml automatically tracks future upstream dependency bumps.
"""

import argparse
import os
import re
import sys


def read_text(path: str) -> str:
    if not os.path.isfile(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def read_workflow_ref(target_root: str, filename: str) -> str:
    """Read upstream workflow YAML from .github/workflows/ (upstream_release mode)
    or .github/upstream-workflow-refs/ (cleaned fork_master mode)."""
    for subdir in ("workflows", "upstream-workflow-refs"):
        p = os.path.join(target_root, ".github", subdir, filename)
        if os.path.isfile(p):
            return read_text(p)
    return ""


def extract_env(text: str, key: str, default: str) -> str:
    m = re.search(rf'^\s*{re.escape(key)}:\s*["\']?([^"\'#\r\n]+?)["\']?\s*(?:#.*)?$', text, re.MULTILINE)
    return m.group(1).strip() if m else default


def extract_hash_near(text: str, needle: str, default: str) -> str:
    idx = text.find(needle)
    if idx < 0:
        return default
    window = text[idx : idx + 1200]
    m = re.search(r"'([0-9a-fA-F]{64})'", window)
    return m.group(1) if m else default


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-root", required=True, help="Checked-out RustDesk source root")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args()

    fb = read_workflow_ref(args.target_root, "flutter-build.yml")
    br = read_workflow_ref(args.target_root, "bridge.yml")
    tm = read_workflow_ref(args.target_root, "third-party-RustDeskTempTopMostWindow.yml")

    outputs = {
        "app_version": extract_env(fb, "VERSION", "1.5.5"),
        "rust_version": extract_env(fb, "RUST_VERSION", "1.75"),
        "sciter_rust_version": extract_env(fb, "SCITER_RUST_VERSION", "1.75"),
        "flutter_version": extract_env(fb, "FLUTTER_VERSION", "3.24.5"),
        "android_flutter_version": extract_env(fb, "ANDROID_FLUTTER_VERSION", "3.24.5"),
        "cargo_ndk_version": extract_env(fb, "CARGO_NDK_VERSION", "3.1.2"),
        "llvm_version": extract_env(fb, "LLVM_VERSION", "15.0.6"),
        "vcpkg_commit_id": extract_env(fb, "VCPKG_COMMIT_ID", "9e593bb18ea69cc5095e012465dcd675a822ed0d"),
        "ndk_version": extract_env(fb, "NDK_VERSION", "r28c"),
        "cargo_expand_version": extract_env(br, "CARGO_EXPAND_VERSION", "1.0.95"),
        "frb_version": extract_env(br, "FLUTTER_RUST_BRIDGE_VERSION", "1.80.1"),
        "bridge_rust_version": extract_env(br, "RUST_VERSION", "1.75"),
        "win_engine_sha256": extract_hash_near(
            fb,
            "windows-x64-release.zip",
            "ec8cabf36ee4ff24c8d98de25b00e70781eb03876265aee84d0fe554a110036e",
        ),
        "usbmmidd_sha256": extract_hash_near(
            fb,
            "usbmmidd_v2.zip",
            "629b51e9944762bae73948171c65d09a79595cf4c771a82ebc003fbba5b24f51",
        ),
        "printer_driver_sha256": extract_hash_near(
            fb,
            "checksum_driver",
            "c4cf4d3b48c4d9079b243edc43bb1db03b076282bc259c9f49883e9db20fa8b5",
        ),
        "printer_adapter_sha256": extract_hash_near(
            fb,
            "checksum_adapter",
            "e90e5d52c8807b4c6293c78a52479338715e0bf396b1b34802777b8c452e6781",
        ),
    }

    m_tm = re.search(r"git checkout ([0-9a-fA-F]{40})", tm)
    outputs["topmost_commit"] = m_tm.group(1) if m_tm else "ecd8d6a139eee76845ea66423fb739af450fda90"

    for k, v in outputs.items():
        print(f"{k}={v}")

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as f:
            for k, v in outputs.items():
                f.write(f"{k}={v}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
