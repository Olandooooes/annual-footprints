# 命令参考

以下命令在仓库根目录运行。脚本只负责其描述的处理环节，选题、核实、翻译和视觉审看由 Agent 完成。完整字段以[格式参考](../annual-footprints/references/issue-format.md)为准。

## 联网采集

```bash
python3 annual-footprints/scripts/collect_sources.py --workspace /path/to/private-annual doctor
```

按[平台采集](../annual-footprints/references/platform-collection.md)执行 init、setup、whoami/login、authorize、collect、export。联网需要可选 Node.js 后端；扫码与浏览器扩展由本人批准。

## 分页制刊

```bash
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --output /tmp/annual-monolingual-demo
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --translations annual-footprints/assets/demo-en.json --output /tmp/annual-bilingual-demo
```

| 参数 | 含义 |
|---|---|
| `input` | 已核实的 issue JSON |
| `--output` | 新输出目录，不能覆盖既有目录 |
| `--media-root` | 显式限定可嵌入图片的根目录 |
| `--audience private` | 私藏版，默认 |
| `--audience shared` | 使用 sharing 配置和 share 字段投影的分享版 |
| `--translations` | 完整英文文本映射 JSON |
| `--list-text` | 导出所选版本待翻译文本 |

先导出待译文字，再准备译文（不会自动调用翻译服务）：

```bash
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --list-text /tmp/annual-text-list.json
```

分享版也可使用覆盖其最终文案的完整译文文件；私藏版和分享版的封面文案不同，需分别补齐。示例使用 `examples/shared-en.json`；渲染器先筛分享内容，再保留所需译文。仍须审看用户允许分享的内容，不能仅凭 `share: true` 推断用户同意公开。

```bash
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --audience shared --translations examples/shared-en.json --output /tmp/annual-sharing-demo
```

## 本人朋友圈离线导入

```bash
python3 annual-footprints/scripts/import_moments.py selected-export.json --owner '本人昵称' --year 2026 --timezone Asia/Shanghai --output moments-normalized.json
```

支持的离线格式及边界见[朋友圈指南](../annual-footprints/references/social-records.md)。`--alias` 可重复传入本人曾用标识。`--ocr-macos` 是可选的本机 Vision OCR 路径，需 macOS 相应环境；并非跨平台必备依赖。脚本不登录微信、不提取密钥、不联网抓取。

## 社交记录规范化

```bash
python3 annual-footprints/scripts/normalize_social_records.py selected-records.json --account '本人账号标识' --year 2026 --as-of 2026-12-09 --timezone Asia/Shanghai --output social-normalized.json
```

这里的输入必须符合[统一记录约定](../annual-footprints/references/platform-sources.md)，不自动识别任意平台原生导出。`--previous` 可指定旧规范化记录进行增量合并，`--media-root` 限制素材目录。命令中的账号是内部匹配标识，不代表可以印在刊物上。

## 安装、测试、打包

```bash
python3 tools/install.py --target /tmp/annual-test-skills
python3 tools/verify_install.py --skill /tmp/annual-test-skills/annual-footprints
python3 -m unittest discover -s tools -p 'test_*.py' -v
python3 -m unittest discover -s annual-footprints/scripts -p 'test_*.py' -v
python3 tools/check_docs.py
python3 tools/package.py --output dist
```

旧 `render_issue.py` 提供连续页面输出；新人物年刊优先用 `render_magazine.py`。各脚本的 `--help` 是参数名称的直接依据。

[常见问题](faq.md) · [文档中心](README.md)
