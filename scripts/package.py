"""生成完整的本地模型包，或仅含转换制品的 Release 附件及其校验清单。"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "model-lock.json").read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def build(output, platform, kind, files):
    author = "ogkalu" if kind == "detector" else "kha-white"
    repo = next(r for r in LOCK["sources"] if r.startswith(author + "/"))
    revision = LOCK["sources"][repo]["revision"]
    notice = (
        f"Source: https://huggingface.co/{repo}/tree/{revision}\n"
        f"Model author: {author}\nLicense declared by the author: Apache-2.0\n"
        f"PiPixiv modifications: converted to {platform}, optimized for on-device manga recognition.\n"
    )
    name = f"manga-{kind}-{platform}-v1.zip"
    target = output / name
    with ZipFile(target, "x") as archive:
        for path, file in sorted(files.items()):
            archive.writestr(ZipInfo(path), file.read_bytes())
        archive.writestr(ZipInfo("LICENSE.txt"), (ROOT / "LICENSE-APACHE-2.0.txt").read_bytes())
        archive.writestr(ZipInfo("NOTICE.txt"), notice.encode("utf-8"))
    sha = digest(target)
    print(name, target.stat().st_size, sha)
    return name, target.stat().st_size, sha


def coreml_files(directory, names):
    files = {}
    for name in names:
        package = directory / "coreml-q8" / (name + ".mlpackage")
        for local in ("Manifest.json", "Data/com.apple.CoreML/model.mlmodel", "Data/com.apple.CoreML/weights/weight.bin"):
            files[f"{package.name}/{local}"] = package / local
        if digest(package / "Data/com.apple.CoreML/weights/weight.bin") != LOCK["coreml"]["coreml-q8"][package.name]["weightsSha256"]:
            raise ValueError(f"{name} 的 Core ML 权重不匹配")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ort", type=Path)
    parser.add_argument("coreml", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="验证发布格式和清单，不配置正式下载地址。")
    mode.add_argument("--release-tag", help="正式构建使用当前版本标签。默认生成自带词表的本地包。")
    args = parser.parse_args()
    tag = args.release_tag
    if tag is not None and not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.-]+)?", tag):
        parser.error("无效版本标签")
    # 本地包自带词表，验证包使用空标签并保留与正式包相同的校验和词表。
    if args.preview:
        tag = ""
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    vocab = args.ort / "manga-ocr-base/vocab.txt"
    repo = "kha-white/manga-ocr-base"
    source = LOCK["sources"][repo]
    words = next(e for e in source["files"] if e["file"] == "vocab.txt")
    if digest(vocab) != words["sha256"]:
        raise ValueError("OCR 词表不匹配")
    detector = {"detect.ort": args.ort / "ort/detect.ort"}
    ocr = {f"ocr-{k}.ort": args.ort / "ort" / f"ocr-{k}.ort" for k in ("enc", "dec")}
    ios_ocr = coreml_files(args.coreml, ("ocr-enc", "kv"))
    if tag is None:
        ocr["vocab.txt"] = vocab
        ios_ocr["vocab.txt"] = vocab
    archives = [
        build(out, "ort", "detector", detector),
        build(out, "ort", "ocr", ocr),
        build(out, "coreml", "detector", coreml_files(args.coreml, ("detect",))),
        build(out, "coreml", "ocr", ios_ocr),
    ]
    manifest = {
        "schemaVersion": 1,
        "tag": tag or "",
        "runtimeConfigSha256": digest(ROOT.parent / "visual.config"),
        "archives": {
            name: {"sizeBytes": size, "sha256": sha}
            for name, size, sha in archives
        },
    }
    if tag is not None:
        manifest["vocabulary"] = {
            "url": f"https://huggingface.co/{repo}/resolve/{source['revision']}/vocab.txt",
            "file": {"sizeBytes": words["bytes"], "sha256": words["sha256"]},
        }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
