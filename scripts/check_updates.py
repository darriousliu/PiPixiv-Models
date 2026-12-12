"""仅比较上游元数据。下载新权重、调整算子或接受新许可均需单独审核。"""

import json
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
lock = json.loads((root / "model-lock.json").read_text())
changes = []
for repo, source in lock["sources"].items():
    url = f"https://huggingface.co/api/models/{repo}"
    data = json.loads(subprocess.check_output([
        "curl", "-fsSL", "--retry", "3", "--max-time", "60", "--proto", "=https", url,
    ]))
    revision = data["sha"]
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("无效的上游提交")
    license_id = (data.get("cardData") or {}).get("license")
    if revision == source["revision"] and license_id == source["license"]:
        continue
    changes.append(f"- [{repo}](https://huggingface.co/{repo}/commits/{revision}) "
                   f"`{source['revision']}` → `{revision}`")
    if license_id != source["license"]:
        changes.append("  - 许可声明已改变或缺失，请暂停分发并复核。")
    source["revision"] = revision

if changes:
    Path("updates.md").write_text("\n".join(changes) + "\n\n请审核许可、文件大小和摘要，重新验证转换、识别结果和运行时兼容性。\n")
    Path("candidate.json").write_text(json.dumps(lock, indent=2) + "\n")
    print(*changes, sep="\n")
else:
    print("上游版本和许可与锁定记录一致")
