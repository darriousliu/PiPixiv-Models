"""从指定的已发布版本复用输入和转换工具未变化的组件。"""

import argparse
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

from package import LOCK, ROOT, digest


def unchanged(old, kind):
    detector = kind == "detector"
    repo = "ogkalu/comic-text-and-bubble-detector" if detector else "kha-white/manga-ocr-base"

    def inputs(lock):
        graphs = [item for item in lock["intermediate"] if item["file"].startswith("detect") == detector]
        weights = {
            (group, name): entry
            for group, packages in lock["coreml"].items()
            for name, entry in packages.items()
            if name.startswith("detect") == detector
        }
        return lock["sources"][repo], graphs, weights

    return inputs(old) == inputs(LOCK)


def restore(base, work, manifest, kind):
    for platform in ("ort", "coreml"):
        name = f"manga-{kind}-{platform}-v1.zip"
        path = base / name
        entry = manifest["archives"][name]
        if path.stat().st_size != entry["sizeBytes"] or digest(path) != entry["sha256"]:
            raise ValueError(f"{name} 与上一版清单不匹配")
        if platform == "ort":
            target = work / "ort/ort"
            files = ["detect.ort"] if kind == "detector" else ["ocr-enc.ort", "ocr-dec.ort"]
        else:
            target = work / "coreml/coreml-q8"
            packages = ["detect"] if kind == "detector" else ["ocr-enc", "kv"]
            files = [f"{package}.mlpackage/{part}" for package in packages for part in (
                "Manifest.json", "Data/com.apple.CoreML/model.mlmodel", "Data/com.apple.CoreML/weights/weight.bin",
            )]
        with ZipFile(path) as archive:
            for file in files:
                dest = target / file
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.read(file))
        print("已复用", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.tag):
        parser.error("复用版本必须为 vX.Y.Z")
    ref = "refs/tags/" + args.tag
    old = json.loads(subprocess.check_output(["git", "show", ref + ":scripts/model-lock.json"]))
    changed = subprocess.check_output([
        "git", "diff", "--name-only", ref, "--", "visual.config", "scripts/requirements.txt",
        "scripts/prepare_ort.py", "scripts/prepare_coreml.py",
    ])
    if changed:
        print("转换工具或算子配置变化，执行完整构建")
        return
    release = json.loads(subprocess.check_output([
        "gh", "release", "view", args.tag, "--json", "isDraft,isPrerelease",
    ]))
    if release["isDraft"] or release["isPrerelease"]:
        raise ValueError("只允许复用稳定版")
    base = args.work / "baseline"
    base.mkdir()

    def download(pattern):
        subprocess.run(["gh", "release", "download", args.tag, "-p", pattern, "-D", str(base)], check=True)

    download("manifest.json")
    manifest = json.loads((base / "manifest.json").read_text())
    if (manifest["tag"] != args.tag or manifest["schemaVersion"] != 1 or
            manifest["runtimeConfigSha256"] != digest(ROOT.parent / "visual.config")):
        raise ValueError("基线清单与指定标签或运行时不一致")
    for kind in ("detector", "ocr"):
        if unchanged(old, kind):
            download(f"manga-{kind}-*.zip")
            restore(base, args.work, manifest, kind)


if __name__ == "__main__":
    main()
