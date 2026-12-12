# PiPixiv Models

[PiPixiv](https://github.com/darriousliu/PiPixiv) 的漫画检测和日文 OCR 模型。模型单独版本化，应用构建不运行 Python 转换工具。安装说明见 [Release](https://github.com/darriousliu/PiPixiv-Models/releases)。

## 跟踪与审核

每周一或手动运行 Check model sources。比较 [锁定清单](scripts/model-lock.json) 与 Hugging Face 的提交和许可。发现变化时建 Issue，允许 Actions 创建 PR 时可提交草稿 PR。许可有变化时仅建 Issue。候选 revision 沿用旧摘要，必须复核源文件、署名和许可，更新实际变化的摘要。机器人创建的 PR 由维护者推送审核后的改动触发验证。

- [ogkalu/comic-text-and-bubble-detector](https://huggingface.co/ogkalu/comic-text-and-bubble-detector)
- [kha-white/manga-ocr-base](https://huggingface.co/kha-white/manga-ocr-base)

两个模型卡标注 Apache-2.0。转换脚本来自 PiPixiv。仓库不提交权重。visual.config 与应用 native/manga-vision/visual.config 配套，算子变化时需先验证并重建应用运行库。

## 本地转换

在 Apple Silicon Mac 上使用 Python 3.12。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r scripts/requirements.txt
python scripts/check_updates.py
bash scripts/build.sh v1.0.0
```

省略版本号生成仅供导入的预览清单。输出目录位于 build/export.*/output。原始文件按大小和摘要复用，转换前验证权重，转换后核对 ONNX 中间图、ORT 算子、Core ML 权重和最终 ZIP。两种格式均执行检测、编码和连续两步解码，验证输出形状与数值。需要自带词表的离线包时，在同一导出目录下用 python scripts/package.py 跟随 ort、coreml 和新的输出目录，不传版本选项。重建后序列化摘要可能变化，须配套使用同批清单。

## 增量构建

可在工作流中指定 baseline，或在本地使用 `bash scripts/build.sh v1.1.0 v1.0.0`。本地需要 GitHub CLI、对应的 Git 标签和干净的工作区。留空时完整导出。

分别比较检测器和 OCR 的源文件、提交、中间图和权重锁定记录。转换脚本、工具版本或算子清单发生变化时完整导出。未变化的组件从指定稳定版下载，逐包校验摘要，仅提取固定路径的模型。复用和重新转换的组件一起通过算子检查、推理测试及最终打包验证。复用失败不会悄悄替换为新制品。

## 发布

在 main 手动运行 Build manga models，填写未使用的 vX.Y.Z。留空只上传验证产物。工作流在 macOS 转换，在 Linux 复核四个 ZIP 和 manifest.json 后创建草稿。审核来源许可、设备识别效果、性能和兼容性后手动发布。不要覆盖已发布的标签或附件。发布后由主项目拉取固定清单，旧版应用继续使用原先锁定的制品。
