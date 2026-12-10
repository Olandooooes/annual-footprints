# 年度足迹 · Annual Footprints

**把这一年，做成一本值得读的人物年刊。**

从用户已有授权的数字足迹、照片和本人讲述中，发现生活、朋友、学习、工作与创作故事，制作有事实依据、独立分页、可离线中英切换的个人年度人物特刊。一个可直接交给AI agent使用的通用skill；不是《时代》官方产品，不使用其TIME刊头。

[English](README.en.md) · [下载技能包](https://github.com/Olandooooes/annual-footprints/releases/latest) · [合成演示HTML](docs/demo/index.html) · [编辑规范](annual-footprints/references/editorial-production.md)

![完全虚构的双语演示](docs/preview.png)

## 导航

[快速开始](docs/quickstart.md) · [材料准备](docs/materials.md) · [制作流程](docs/workflow.md) · [命令参考](docs/cli.md) · [常见问题](docs/faq.md) · [隐私与分享](docs/privacy.md) · [贡献](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 适合谁

希望把一年留下来的照片、讲述与作品，整理成一本有个人辨识度的年刊的人。既可以交给 Agent 完成编辑流程，也可以自行准备 JSON 后运行脚本。它尤其适合“有很多零散材料，但不知道怎样讲这一年”的起点。

你会拿到可离线打开的 `index.html` 和供核查修改的 `review.md`。需要公开时，另做经确认的分享版；本项目不会自动把个人成品发布到网上。

## 把链接发给 Agent 就能开始吗？

可以，把仓库链接和“请安装并用它为我做年度人物特刊”一起发给具备本地文件与终端能力的 Agent。Agent 应先读 [安装与开始指南](install.md)，验证安装后，再进入 [第一次制作](docs/first-issue.md)。没有平台账号或照片也能从本人讲述开始；只有聊天能力的宿主则无法直接安装或生成文件。

## 直接让Agent开始

安装后说：

```text
用 $annual-footprints 为我做今年的年度人物特刊。
从我已经授权的资料与本人讲述开始，以整个人为主角。
先给我年度故事候选，再选封面并制作可离线中英切换的分页年刊。
默认用我的昵称，不出现真名和账号；未经我确认，不公开发布。
```

也可以直接把本仓库链接交给Agent：

```text
请读取 https://github.com/Olandooooes/annual-footprints 的README，
按 install.md 安装并验证 annual-footprints/，保留已有版本，
然后用它为我制作个人年度人物特刊。
```

已有明确授权与偏好会直接沿用。用户只需补充少量真正影响叙事的问题，不必先填一份全年履历。技能本身不赋予任何个人资料访问权限。

## 安装

需要支持读取SKILL.md及本地文件操作的Agent。脚本需要 **Python 3.9+**，离线渲染与测试仅用标准库；联网采集按需安装下述 Node.js 后端。双语切换需要现代浏览器启用JavaScript，单语阅读不需要。

```bash
git clone https://github.com/Olandooooes/annual-footprints.git
cd annual-footprints
python3 tools/install.py --target "$HOME/.codex/skills"
```

其他支持Agent Skills的宿主可将目标改为其技能目录，例如`$HOME/.agents/skills`。不同产品的技能发现机制可能不同；这不是所有Agent的统一安装命令。重新安装时使用`--replace`，旧版会先保存在目标目录的`.backups`中，不静默覆盖。也可从Release下载zip，解压后把`annual-footprints/`交给宿主安装。

## 它会做什么

- **先找故事，再排版。** 朋友、旅行、学习、游戏、照料与普通日常，都可以比项目和奖项更重要。
- **人物特稿，而非项目说明书。** 默认第三人称叙述，以具体场景、选择和本人原话展开；可按要求改为自述。不会虚构记者采访或未知心理。
- **肖像先认可，再应用。** 优先已授权实拍；只有明确授权且需要时才生成本人编辑肖像，并诚实标注。已认可封面沿用。
- **真正看得到页界。** 独立纸页、页码、页眉、首段红色放大首字；照片按原比例，支持合照、大截图与九宫格。
- **完整双语切换。** Agent提供译文后，正文、封面、目录、图注和替代文字在同一离线HTML切换，尽量保留位置并记住语言。图片原件不改字。
- **更正与隐私跟着整刊走。** 本人新更正同步标题、正文、图注与英文；分享版先筛内容再嵌译文，不把私人文字藏在脚本中。

## 自动检查、登录与平台采集（1.1.1）

新增可执行的 `collect_sources.py`，由 Agent 检查环境、隔离安装依赖、探测登录、核实本人账号、逐批取材、保存断点并导出统一年度记录。[完整接入流程](annual-footprints/references/platform-collection.md) · [验证与限制](docs/collection-validation.md)

| 平台 | 已实现路径 | 必要人工步骤 / 边界 |
|---|---|---|
| 朋友圈，优先 | Agent WeChat 本人相册分页、年度筛选、原件下载 | 首次手机扫码；新的第三方客户端登录可能影响其他桌面登录；不承诺历史全量 |
| 小红书 | 本人创作者列表、主页 ID 交叉核验、可读笔记全文与媒体 | 浏览器桥批准与必要登录；自动发现本人主页；不可读正文保留 title_only |
| 抖音 | 本人已发布作品描述、时间、状态与作品 ID | 浏览器桥批准与必要登录；不含视频转写或自动下载 |
| B站 | 本人投稿视频、简介、日期、BV号与封面 | 浏览器桥批准与必要登录；当前不含动态、专栏或字幕 |

```bash
python3 annual-footprints/scripts/collect_sources.py --workspace /path/to/private-annual doctor
```

采集编排使用 Python 标准库；联网分别依赖按需安装的 `@agent-wechat/cli@4.3.0`（Node ≥24.16）与 `@jackwener/opencli@2.1.0`（Node ≥20.18.1），不随技能 ZIP 捆绑。安装到私人工作目录，未全局替换工具。**朋友圈文字已实号验证：10页、88条年度记录及私有导出；媒体在本网络因非公网DNS映射被后端拒绝。三站也已实号读取：小红书7条文字正文、抖音15条描述、B站5条投稿简介，并验证小红书媒体和B站封面下载**；不是四站全年全量抓取保证。

已有授权导出仍可离线导入，不必为做年刊额外登录。海外平台暂缓。不提取微信密钥、不重签客户端、不调用聊天、评论、点赞或发送接口。来源失败保留已成功页；`report.json` 明确日期范围、正文覆盖、媒体状态和失败原因，不能把标题当正文或把视频简介当作看过视频。取材后的 `annual-records.json` 再进入人物选题与编辑，不直接拼成正文。

## 可以直接运行的演示

```bash
python3 annual-footprints/scripts/render_magazine.py \
  annual-footprints/assets/demo-issue.json \
  --translations annual-footprints/assets/demo-en.json \
  --output /tmp/annual-footprints-demo
```

打开输出中的`index.html`，点击中文/English。演示中的人物、事件、引语和依据全部虚构，不含作者或任何用户的年度材料。

实际制作时由Agent按[数据格式](annual-footprints/references/issue-format.md)写`issue.json`，用`--media-root`限制图片目录，用`--list-text`导出最终文字供翻译。新成品保存到新目录。需要分享时另选公开范围、配置`sharing`，再用`--audience shared`生成；不能把私藏版直接发出去。

渲染器不会自动完成采访、翻译或任意长度的排版。Agent必须实际看桌面、手机与打印预览；长文用`page_breaks`在段落间拆页，大图可用`media_page`独立成页。

## 开发与检查

```bash
python3 -m unittest discover -s annual-footprints/scripts -p 'test_*.py' -v
python3 tools/package.py --output dist
```

测试覆盖来源与引语校验、图片目录边界、公开投影、私有译文隔离、CSP脚本哈希、分页与离线导入。自动测试不能代替编辑判断、人物身份确认与浏览器验看。

## 完整使用路线

**授权与材料 → 故事候选 → 核实与补问 → 人物稿 → 封面认可 → 分页与翻译 → 实际审看 → 交付。**

第一次使用读[快速开始](docs/quickstart.md)；不确定该给什么资料，读[材料准备](docs/materials.md)；想理解为什么不能直接把动态拼成年度总结，读[制作流程](docs/workflow.md)。已有成品需要改稿时，沿用已确认封面和事实，保存新版本。

| 环节 | Agent 负责 | 脚本负责 |
|---|---|---|
| 取材 | 确认授权、辨认覆盖范围 | 离线清洗与规范化 |
| 写作 | 选题、核实、保留本人语气 | 字段与来源约束 |
| 视觉 | 选图、分段、实际审看 | 按配置渲染纸页与图片 |
| 双语 | 提供完整、忠实译文 | 离线切换与缺译检查 |
| 分享 | 确认公开范围、检查原图 | 内容投影与译文过滤 |

## 常见问题入口

- [能自动抓取所有平台吗？](docs/faq.md) 不能保证，首次认证、实际可见范围与接口限制仍需处理。
- [为什么照片、长文仍需人工审看？](docs/faq.md) 任意素材不能靠同一布局自动排好。
- [一定用第三人称吗？](docs/faq.md) 默认人物特稿，也可选择自述。
- [切到英文还有中文怎么办？](docs/faq.md) 重新导出最终文字并补齐映射；原图文字不变。

## 文档与参与

[文档中心](docs/README.md)汇总教程和技术说明。[示例目录](examples/README.md)包含中文、双语与分享版的可运行命令。遇到问题可按[贡献指南](CONTRIBUTING.md)提交虚构最小复现；涉及隐私先看[安全说明](SECURITY.md)。

## 仓库结构

```text
annual-footprints/       可直接安装的skill
  SKILL.md              Agent入口
  agents/               发现与调用元数据
  references/           取材、编辑、隐私和字段说明
  scripts/              清洗、规范化、制刊与测试
  assets/               离线模板、分页样式、切换脚本、合成双语数据
docs/                   快速开始、流程、CLI、FAQ、隐私与架构
  demo/                 可直接下载打开的合成演示
examples/               可运行样例与说明
tools/                  安装、打包与文档检查
.github/                CI、issue 与 PR 模板
AGENTS.md               仓库维护时的 Agent 指引
CONTRIBUTING.md          贡献与验收流程
CHANGELOG.md             主分支及发行版更新记录
```

MIT License · Copyright 2026 Olandooooes。发布包不含个人照片、真名、账号、原始私有依据、机器路径、密钥或真实个人特刊。
