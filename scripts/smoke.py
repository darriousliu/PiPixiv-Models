"""使用真实推理引擎验证应用依赖的输入输出、词表和有状态解码。"""

import argparse
from pathlib import Path

import coremltools as ct
import numpy as np
import onnxruntime as ort


def check(tensor, shape):
    if tensor.shape != shape or not np.isfinite(tensor).all():
        raise ValueError(f"推理输出异常，预期 {shape}，实际 {tensor.shape}")


def check_ort(root, page, image):
    def load(name):
        return ort.InferenceSession(str(root / "ort" / f"{name}.ort"), providers=["CPUExecutionProvider"])

    words = (root / "manga-ocr-base/vocab.txt").read_text(encoding="utf-8").splitlines()
    if len(words) != 6144 or words[2:4] != ["[CLS]", "[SEP]"]:
        raise ValueError("词表与应用解码器不兼容")
    labels, boxes, scores = load("detect").run(["labels", "boxes", "scores"], {
        "images": page, "orig_target_sizes": np.array([[640, 640]], dtype=np.int64),
    })
    check(labels, (1, 300))
    check(boxes, (1, 300, 4))
    check(scores, (1, 300))
    memory, = load("ocr-enc").run(["result"], {"src": image})
    check(memory, (1, 197, 768))
    decoder = load("ocr-dec")
    tokens = [2]
    for _ in range(2):
        result, = decoder.run(["result"], {"ids": np.array([tokens], dtype=np.int64), "memory": memory})
        check(result, (1, 6144))
        tokens.append(int(result.argmax()))


def check_coreml(root, page, image):
    def load(name, units=ct.ComputeUnit.ALL):
        return ct.models.MLModel(str(root / "coreml-q8" / f"{name}.mlpackage"), compute_units=units)

    result = load("detect").predict({"images": page})
    check(result["boxes"], (1, 300, 4))
    check(result["logits"], (1, 300, 3))
    memory = load("ocr-enc").predict({"images": image})["result"]
    check(memory, (1, 197, 768))
    try:
        decoder = load("kv", ct.ComputeUnit.CPU_ONLY)
        state = decoder.make_state()
    except Exception as error:
        # 与 iOS 加载策略一致，部分系统无法为有状态模型生成纯 CPU 执行计划。
        print(f"CPU 加载失败，切换自动调度：{error}")
        decoder = load("kv")
        state = decoder.make_state()
    token = 2
    for step in range(2):
        logits = decoder.predict({
            "ids": np.array([[token]], dtype=np.int32),
            "memory": memory,
            "position": np.array([step], dtype=np.int32),
        }, state=state)["result"]
        check(logits, (1, 6144))
        token = int(logits.argmax())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ort", type=Path)
    parser.add_argument("coreml", type=Path)
    args = parser.parse_args()
    page = np.zeros((1, 3, 640, 640), dtype=np.float32)
    image = np.zeros((1, 3, 224, 224), dtype=np.float32)
    check_ort(args.ort, page, image)
    check_coreml(args.coreml, page, image)
    print("ORT 和 Core ML 推理通过")
