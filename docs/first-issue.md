# 第一次制作：从本人讲述到个人初稿

本页供 Agent 在安装后衔接真实制作。命令中的路径必须改为本次实际路径，执行位置不要依赖用户当前目录。技能安装在 `<skill>`，私人工作目录为 `<work>`；它们应与公开源码分开。

## 有材料，先读；没有材料，也能开始

沿用本次已知年份、称呼、语言与授权。只补问缺少的信息，可以合成一条自然问题：

> 你想回顾哪一年，刊物里怎么称呼你？这一年最想留下的经历是什么？可以先讲一两件，也可以指定这次允许我看的照片或记录。有哪些姓名、账号或细节不要出现？

不要要求用户先填写 JSON、先开通平台连接器或购买图片生成服务。只给了一句话时，以它为起点补问一个场景或选择；有足够资料就直接推进，不为可选采访反复停工。没有真实材料时不能用虚构内容冒充个人年刊。

需要朋友圈、小红书、抖音或B站记录时，Agent 应执行[采集程序](../annual-footprints/references/platform-collection.md)，而不是让用户手动写 JSON。必要的扫码、浏览器扩展批准由本人完成；没有资料时仍可先做已知故事。

## 从素材形成个人初稿

1. 在 `<work>/private/` 保存证据索引和 issue.json；在 `<work>/selected-media/` 只放获准使用的选定图片。成品放独立的 `<work>/issue-v1/`。
2. 提炼少量故事，按用户最重视的经历排序。只有一篇也可成稿；不要为了页数虚构其他领域。
3. 按[字段格式](../annual-footprints/references/issue-format.md)建立自己的数据：本人讲述来源用 `basis: "self_report"`，实际文件用 `artifact`，来源 id 与故事 `source_ids` 对齐。只有虚构演示才用 `demo: true`；真实年刊应省略 demo 或设为 false。
4. 本人讲述可以支持本人感受和回忆，但不能证明外部结果。使用直接引语时保留原句，不把编辑润色当成确认引语。
5. 新数据不照抄演示的 `sharing.approved`、分享标志、虚构人物、事件、引语、日期或身份。没有照片不妨碍生成；封面先用获准称呼的字版，之后可替换认可肖像。

## 从任意目录运行安装后的脚本

以下是路径占位示意，先将 `<skill>` 和 `<work>` 换成真实绝对路径。推荐 Agent 用自己的文件工具写 JSON，不让用户手工改模板。

```bash
python3 '<skill>/scripts/render_magazine.py' '<work>/private/issue.json' --media-root '<work>/selected-media' --output '<work>/issue-v1'
```

没有配图时可省略 `--media-root`。输出已有 index.html 或 review.md 时换新目录。

双语版先导出**这份个人稿**的清单，再填写所有译文值；不能沿用 demo-en.json 当个人稿翻译：

```bash
python3 '<skill>/scripts/render_magazine.py' '<work>/private/issue.json' --media-root '<work>/selected-media' --list-text '<work>/private/en.json'
python3 '<skill>/scripts/render_magazine.py' '<work>/private/issue.json' --media-root '<work>/selected-media' --translations '<work>/private/en.json' --output '<work>/issue-bilingual-v1'
```

真实填写前不要运行第二条命令。每次改中文稿后重新导出到新清单并合并译文，避免覆盖已填写的翻译。共享版文案可能不同，需要自己的清单。

## 验收与交付

- 打开真正生成的 HTML，不只看文件存在；检查封面、页界、图片、长文、页码、手机与打印预览。
- 双语切换检查标题、正文、图注、alt 与来源；原图中的文字不变。
- 检查用户不希望出现的信息，原图也要看；review.md 不应随手作为公开附件。
- 给用户可点击的成品路径或当前宿主支持的附件；说明来源实际覆盖，不说“已收集完整全年”。

若工具链卡住，交代具体失败环节与可继续的内容。若只有文字、没有照片与平台账号，仍可完成一份短的真实人物初稿；不要为了“完整”编造全年。

[安装入口](../install.md) · [材料准备](materials.md) · [文档中心](README.md)
