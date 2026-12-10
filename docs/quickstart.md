# 快速开始

先给 Agent 看[安装与开始指南](../install.md)，安装成功后按[第一次制作](first-issue.md)进入个人稿。

## 方式一：交给 Agent

将下面这段发给能够读取网页、操作本地文件并安装技能的 Agent：

```text
请阅读 https://github.com/Olandooooes/annual-footprints 的 README，
按 docs/quickstart.md 安装 annual-footprints/，保留已有版本。
然后为我制作今年的年度人物特刊。
先使用本任务已有授权的材料，给我故事候选和少量必要补问。
用我确认的称呼，不公开真名或账号；封面先预览认可再应用。
交付可离线阅读、可中英切换、有明确页界的 HTML。
```

已安装时，直接说“用 $annual-footprints 为我做年度人物特刊”。不同宿主的调用语法可能不同；请让 Agent 确认技能已被发现，而不是仅声称安装成功。

## 方式二：手动安装

需要 Git、Python 3.9+，以及支持 SKILL.md 的 Agent。运行脚本无需 pip 安装依赖。

```bash
git clone https://github.com/Olandooooes/annual-footprints.git
cd annual-footprints
python3 tools/install.py --target "$HOME/.codex/skills"
python3 tools/verify_install.py --skill "$HOME/.codex/skills/annual-footprints"
```

其他宿主应使用其实际技能目录。更新时加 `--replace`，原版先移入目标目录的 `.backups/`；不加该选项会拒绝覆盖。若宿主尚未识别技能，按该宿主的刷新或重启说明操作。

也可[下载 Release](https://github.com/Olandooooes/annual-footprints/releases/latest)，校验 SHA256SUMS 后，将 ZIP 中的 `annual-footprints/` 安装到宿主技能目录。Release 是固定版本，主分支文档可能更新得更快。

## 先运行一份虚构演示

在仓库根目录执行；输出目录必须尚不存在：

```bash
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --translations annual-footprints/assets/demo-en.json --output /tmp/annual-footprints-first-demo
```

用浏览器打开输出的 `index.html`，测试中文/English 切换；`review.md` 用于编辑审看。Windows 用户将 `/tmp/...` 换为尚不存在的本地路径。只运行脚本得到的是演示；自己的故事仍需要 Agent 依据材料编辑。

需要社交资料时，Agent 还应执行[平台接入](../annual-footprints/references/platform-collection.md)：自动检查环境、按需安装后端、引导本人登录并采集，然后再编辑。

## 第一次只需说明这些

年份、喜欢的称呼、可用材料位置、不能出现的信息，以及最想留下的一两件事。其余由 Agent 在审看资料后补问，见[材料准备](materials.md)。无需先整理完整人生简历。

[文档中心](README.md)
