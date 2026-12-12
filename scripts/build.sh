#!/usr/bin/env bash
# 每次都使用新的导出目录，保留已经校验的源文件缓存。
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
work=$(mktemp -d build/export.XXXXXXXX)
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python scripts/fetch.py build/sources
if [[ -n "${2:-}" ]]; then
  python scripts/reuse.py "$2" "$work"
fi
python scripts/prepare_ort.py build/sources "$work/ort"
python scripts/prepare_coreml.py build/sources "$work/coreml"
python scripts/smoke.py "$work/ort" "$work/coreml"
tag="${1:-}"
mode=(--preview)
if [[ -n "$tag" ]]; then
  mode=(--release-tag "$tag")
fi
python scripts/package.py "$work/ort" "$work/coreml" "$work/output" "${mode[@]}"
python scripts/verify_release.py "$work/output" "$work/output/manifest.json" "$tag"
echo "模型目录 $work/output"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "directory=$work/output" >> "$GITHUB_OUTPUT"
fi
