# 年度足迹 · Annual Footprints

**把这一年，做成一本值得读的人物年刊。**

从用户已有授权的数字足迹、照片和本人讲述中，发现生活、朋友、学习、工作与创作故事，制作有事实依据、独立分页、可离线中英切换的个人年度人物特刊。一个可直接交给AI agent使用的通用skill；不是《时代》官方产品，不使用其TIME刊头。

[English](README.en.md) · [下载技能包](https://github.com/Olandooooes/annual-footprints/releases/latest) · [合成演示HTML](docs/demo/index.html) · [编辑规范](annual-footprints/references/editorial-production.md)

![完全虚构的双语演示](docs/preview.png)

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
把 annual-footprints/ 安装为可调用skill，保留已有版本，
然后用它为我制作个人年度人物特刊。
```

已有明确授权与偏好会直接沿用。用户只需补充少量真正影响叙事的问题，不必先填一份全年履历。技能本身不赋予任何个人资料访问权限。

## 安装

需要支持读取SKILL.md及本地文件操作的Agent。脚本需要 **Python 3.9+**，运行与测试仅用标准库，无运行时依赖。双语切换需要现代浏览器启用JavaScript，单语阅读不需要。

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

## 支持的资料与实际限制

优先已有任务授权的本地项目、作品记录、笔记、本人社交导出、选定照片和本人补充。当前路由聚焦微信朋友圈、抖音、小红书与B站；海外平台接入暂缓。**平台指南不等于内置登录、爬虫或全平台全自动抓取。** 是否可读由宿主连接器、已有登录、官方导出与本次授权决定。

包内提供朋友圈离线JSON/HTML清洗、统一社交记录规范化、增量合并和制刊脚本。不会提取微信密钥、重签客户端、读他人评论/私聊、全盘扫描或默默读取财务资料。本机缓存和可见月份不能冒充完整全年；截图和标题不能冒充看过全文或视频。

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

## 仓库结构

```text
annual-footprints/       可直接安装的skill
  SKILL.md              Agent入口
  agents/               发现与调用元数据
  references/           取材、编辑、隐私和字段说明
  scripts/              清洗、规范化、制刊与测试
  assets/               离线模板、分页样式、切换脚本、合成双语数据
docs/demo/              可直接下载打开的合成演示
tools/                  安装与打包工具
```

MIT License · Copyright 2026 Olandooooes。发布包不含个人照片、真名、账号、原始私有依据、机器路径、密钥或真实个人特刊。
