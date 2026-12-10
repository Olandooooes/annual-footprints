# 架构与目录职责

```text
授权材料 → Agent 选题与核实 → issue JSON → 分享范围投影
                                         ↓
                               文本清单 → Agent 译文
                                         ↓
                              分页 HTML + review.md
                                         ↓
                              浏览器审看 → 新版交付
```

## 三个层次

1. **技能层 `annual-footprints/`**：安装包唯一主体。SKILL.md 调度，references 按需读取，agents 放发现元数据。这里不依赖某个作者、个人路径或真实素材。
2. **生产层 `annual-footprints/scripts/` 与 assets**：离线清洗、结构化校验、私藏/分享投影、HTML 渲染与双语切换。它执行数据契约，不决定人物的意义。
3. **项目层 `docs/`、`examples/`、`tools/`、`.github/`**：面向使用者、贡献者和发布流程。不会全部复制进宿主技能目录。

## 关键文件

| 文件 | 职责 |
|---|---|
| `collect_sources.py` | 环境、依赖、登录、本人核验、四站适配与断点采集 |
| `render_magazine.py` | 分页版、文字清单、双语映射、内嵌图片 |
| `render_issue.py` | 基础验证、分享投影、连续页面兼容输出 |
| `import_moments.py` | 已选本人朋友圈离线记录清洗 |
| `normalize_social_records.py` | 已适配社交记录的规范化与合并 |
| `assets/paged.css` | 可见纸页、页眉页码、图片和打印样式 |
| `assets/language-switch.js` | 离线语言切换的参考资源 |
| `tools/install.py` | 显式目标、旧版备份、失败回滚 |
| `tools/package.py` | 白名单打包与 SHA256SUMS |

渲染使用标准库 HTML 转义与受限图片嵌入；分享投影后的文字清单用于过滤译文；内嵌脚本使用 CSP 哈希。相关行为有单元测试，但不能取代编辑审查和原图隐私检查。

## 扩展原则

联网能力通过可选第三方 CLI 取得；本项目的测试会模拟其 JSON 协议，实号验证状态另列，不把模拟测试称作真实平台通过。

新增平台先写清来源、授权、字段适配、时间范围和无法取得内容，再考虑自动化。新增版式应保留既有数据兼容及离线能力。改变双语逻辑时重点检查私有译文隔离。不要为了目录完整而添加没有实现的连接器、API、插件或后台服务。

[贡献指南](../CONTRIBUTING.md) · [文档中心](README.md)
