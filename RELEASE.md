## 漫画识别模型

Android arm64 和桌面使用两个 ORT 包，iOS 18 及以上使用两个 Core ML 包。无需解压。请使用已内置本版清单的 PiPixiv，OCR 词表由应用从锁定的上游提交下载。

- [检测器](https://huggingface.co/ogkalu/comic-text-and-bubble-detector) · ORT 使用 RT-DETRv2 S，Core ML 使用 R50
- [Manga OCR](https://huggingface.co/kha-white/manga-ocr-base) · INT8
- 附件 manifest.json 记录大小、SHA-256、运行时算子配置摘要和词表来源。各 ZIP 包含许可和来源声明。

## Manga recognition models

Use both ORT archives on Android arm64 and desktop, or both Core ML archives on iOS 18+. Import the ZIP files directly in a PiPixiv build that pins this release. The app fetches the OCR vocabulary from the upstream revision pinned in manifest.json.
