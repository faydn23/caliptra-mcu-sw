#!/usr/bin/env python3
"""Resolve official Caliptra-SS main and its recursive pins for an HTG940 build."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from prepare_sources import git

if sys.version_info < (3, 10):
    raise RuntimeError("HTG940 CI preparation requires Python 3.10 or newer")


CONFIG = Path(__file__).resolve().parent
ROOT = CONFIG.parents[2]
SS_PATH = "hw/caliptra-ss"
OVERLAYS = {
    SS_PATH: "hw__caliptra-ss.patch",
    SS_PATH + "/third_party/caliptra-rtl":
        "hw__caliptra-ss__third_party__caliptra-rtl.patch",
    SS_PATH + "/third_party/usb2": "hw__caliptra-ss__third_party__usb2.patch",
}


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def submodule_status():
    return subprocess.run(
        ["git", "-C", str(ROOT / SS_PATH), "submodule", "status", "--recursive"],
        check=True, capture_output=True, text=True,
    ).stdout


def submodules():
    entries = []
    for line in submodule_status().splitlines():
        if line[0] != " ":
            raise RuntimeError(f"Uninitialized or mismatched recursive dependency: {line}")
        commit, path, *_ = line.split()
        entries.append({"path": f"{SS_PATH}/{path}", "commit": commit})
    return entries


def require_clean_dependencies():
    paths = [ROOT / SS_PATH]
    status = submodule_status()
    for line in status.splitlines():
        if line[0] != "-":
            paths.append(ROOT / SS_PATH / line[1:].split()[1])
    for path in paths:
        if git(path, "status", "--porcelain", "--ignore-submodules=all"):
            raise RuntimeError(f"Refusing to replace dirty dependency: {path}")


def resolve(manifest, ss_ref):
    if manifest.exists():
        raise FileExistsError(f"Manifest exists; reuse it with --check: {manifest}")
    if not (ROOT / SS_PATH / ".git").exists():
        run("git", "submodule", "update", "--init", SS_PATH)
    require_clean_dependencies()
    run("git", "-C", SS_PATH, "fetch", "--no-recurse-submodules",
        "https://github.com/chipsalliance/caliptra-ss.git", ss_ref)
    run("git", "-C", SS_PATH, "checkout", "--detach", "FETCH_HEAD")
    run("git", "-C", SS_PATH, "submodule", "update", "--init", "--recursive")
    pins = [{
        "path": SS_PATH,
        "commit": git(ROOT / SS_PATH, "rev-parse", "HEAD"),
        "selection": f"official caliptra-ss {ss_ref}",
    }, *submodules()]
    for pin in pins:
        patch_name = OVERLAYS.get(pin["path"])
        if patch_name:
            patch = CONFIG / "submodule_patches" / patch_name
            pin["patch"] = patch_name
            pin["patch_sha256"] = hashlib.sha256(patch.read_bytes()).hexdigest()
    if not set(OVERLAYS) <= {pin["path"] for pin in pins}:
        raise RuntimeError("The selected subsystem is missing a required FPGA dependency")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("x") as output:
        json.dump(pins, output, indent=2)
        output.write("\n")
    run(sys.executable, str(CONFIG / "prepare_sources.py"), "--apply",
        "--manifest", str(manifest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--resolve", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--ss-ref", default="main")
    args = parser.parse_args()
    manifest = args.manifest.resolve()
    if args.resolve:
        resolve(manifest, args.ss_ref)
    run(sys.executable, str(CONFIG / "prepare_sources.py"), "--check",
        "--manifest", str(manifest))


if __name__ == "__main__":
    main()
