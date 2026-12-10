# Agent 安装与开始指南

用户把本仓库链接发来并要求安装、制作年刊时，按此入口工作。单独发送链接却没有明确目标时，先简短确认是制作年刊还是了解项目。阅读仓库说明不等于取得用户私人资料访问权。

## 1. 检查环境并选择安装方式

确认能运行终端、读取本地文件，且 Python 为 3.9+（Windows 可能用 `py -3`）。不要默认存在 Git、浏览器插件、平台连接器或图片生成服务。

- **有 Git**：克隆本公开仓库到用户允许的工作目录；已有 checkout 先检查是否有本地改动，不用 reset/clean 覆盖。
- **没有 Git**：下载 [GitHub 源码 ZIP](https://github.com/Olandooooes/annual-footprints/archive/refs/heads/main.zip) 并解压，确认找到 `tools/install.py`。不要为了此任务强装 Git。
- **只有技能 Release ZIP**：解压后直接安装其中的 `annual-footprints/`，跳过仓库工具；可以从技能路径手动执行下方演示命令。
- **没有终端或文件写入能力**：如实说明无法在当前宿主安装。仍可基于用户自愿提供的文字做编辑稿，交付可转交给具备文件工具的 Agent 的稿件与缺口；不要声称已生成 HTML。

可直接读取的入口：[原始 SKILL.md](https://raw.githubusercontent.com/Olandooooes/annual-footprints/main/annual-footprints/SKILL.md)。技能名称与文件夹名均为 `annual-footprints`。

缺少 Python 时先说明需要 Python 3.9+，按用户所在环境选择已允许的安装方式；不要在未知权限下默默修改系统。网络或 GitHub 不可达时可让用户提供下载包，不把网络失败写成项目安装成功。

## 2. 显式安装并验证

以下以 Codex 为例，先切到下载后的仓库根目录：

```bash
python3 --version
python3 tools/install.py --target "$HOME/.codex/skills"
python3 tools/verify_install.py --skill "$HOME/.codex/skills/annual-footprints"
```

其他宿主应先查明其真实技能目录，不把 `$HOME/.codex/skills` 当通用默认。更新需使用 `--replace`；旧版会备份。不要绕过宿主的文件权限要求。

验证命令在临时目录生成虚构双语年刊，并用另一组虚构人物数据生成新稿；不写入用户材料，不代表已经完成用户的年刊。它只验证运行链路，不验证宿主是否发现技能或版面质量。

若只拿到技能 ZIP，可执行（把路径换成实际安装位置）：

```bash
python3 /actual/skills/annual-footprints/scripts/render_magazine.py /actual/skills/annual-footprints/assets/demo-issue.json --translations /actual/skills/annual-footprints/assets/demo-en.json --output /new/path/synthetic-demo
```

不要把演示当作用户成品。确认宿主能发现 `$annual-footprints`；如需刷新或重开会话，告知用户具体原因。即使暂未自动发现，只要宿主允许读取技能，也可明确加载安装路径的 SKILL.md 继续当前制作，不伪称已注册。

## 3. 进入真实制作

立即读取安装后的 `SKILL.md`，沿用已知偏好，按[第一次制作](docs/first-issue.md)执行。先读取已授权素材；没有材料时请用户用自然语言讲述，不要求社交平台账号、完整履历或先学 JSON。

新用户的最低起点：年份与称呼、一段真实经历、允许使用的材料或明确仅用本人讲述。未知事实留待补问；没有照片可用姓名字版封面。不要把示例的故事、引语、日期或 sharing 批准复制给用户。

用户需要社交平台取材时，立即读取技能内的 `references/platform-collection.md` 并执行 `scripts/collect_sources.py` 的 doctor 流程，再按状态接入、登录、核验与采集；不能把接入指南转发给用户就停下。仅用户需要的平台才安装依赖。

## 4. 完成标准

安装路径与验证结果清楚；个人稿来自真实授权材料；输出新目录的 `index.html` 与 `review.md`；用户要求双语时覆盖所有最终文案；实际打开检查后再说视觉已通过。不能浏览时明确尚未视觉验收。默认私藏，未经具体发布授权不上传个人成品。

报告实际完成了什么、成品位置、资料覆盖和仍待确认事项。安装完成不能替代成刊，演示跑通也不能替代个人稿。

[首页](README.md) · [第一次制作](docs/first-issue.md)
