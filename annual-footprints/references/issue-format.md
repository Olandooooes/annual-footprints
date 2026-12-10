# 数据格式与生成

生成器 `scripts/render_issue.py` 与朋友圈导入器 `scripts/import_moments.py` 均仅使用 Python 3.9+ 标准库，无需安装第三方包，全程零网络请求。数据只描述本次回顾，不含任何账号凭据或财务敏感信息。

## 生成命令

`assets/demo-issue.json` 为完整合成演示样例，运行：

```bash
python3 scripts/render_issue.py assets/demo-issue.json --output /tmp/annual-demo-private
python3 scripts/render_issue.py assets/demo-issue.json --output /tmp/annual-demo-shared --audience shared
```

输出目录须为全新版本目录（拒绝静默覆盖已有 `index.html` / `review.md`）。生成的 `index.html` 内置严格 CSP（`default-src 'none'; img-src data:; style-src 'unsafe-inline'`），完全离线自包含。原始 `issue.json`、`evidence.json` 与清洗后的 `moments-2026.json` 保存在输出目录之外的私有工作目录。

## `issue.json` 字段规范（`schema_version: 1`）

### 顶层必填
- `schema_version`: `1`。
- `year`: 四位年份整数；`as_of`: 年度内截止日 `YYYY-MM-DD`；`timezone`: 用户 IANA 时区（如 `Asia/Shanghai`）。
- `owner`: 封面人物称呼；`title`: 封面主标题（凝练有文学张力，支持 `\n` 换行）；`subtitle`: 封面导语；`opening`: 卷首特写（段落以 `\n\n` 分隔，首段宜用具体场景冷开场）；`closing`: 卷末寄语。所有文本纯字符串，禁止内嵌 HTML。
- `sources`: 依据数组，每项必填 `id`、`label`、`basis`（`artifact` / `self_report` / `inference` / `demo`）。可选 `locator`（私有回查路径或 URL）、`note`（**所有事实核查范围、版本边界、未验证说明统一写在这里，切勿写进正文**）、`share: true`、`public_url`（仅限 HTTPS，自动剥离查询串与凭据）。
- `stories`: 人物专题数组（至少 1 篇）。

### 顶层可选（杂志增强版式）
- `demo`: 布尔值，合成样例必须为 `true`。
- `masthead`: 封面大刊头英文/字标，默认 `"ANNUAL"`（不冒用 `TIME`）。
- `cover_kicker`: 封面人物铭牌红标，默认 `"PERSON OF THE YEAR · 年度人物"`。
- `portrait`: 封面本人真实肖像 `{path, alt, caption}`，须实际查看并获准使用；若是依用户授权生成的本人编辑肖像，alt/caption须明示AI生成，不作事件证据。通过 `--media-root` 以 base64 data URI 嵌入；缺省自动使用庄重姓名字版。透明去背肖像在深色聚光封面上会自动与大刊头形成前后叠压层次。
- `portrait.framing`: 可设`full_bleed`，用于带完整背景的实拍或生成肖像；缺省沿用透明抠图层次。完整背景模式让刊头位于照片之上，避免照片遮掉刊头。
- `cover_lines`: 封面右上侧导读数组（最多显示 3 条），每项 `{kicker, title, share}`。
- `profile_facts`: 目录页下方的**人物年度坐标栏**数组，每项 `{label, value, source_ids, share}`（如常驻城市、个人签名、白昼与夜晚身份、年度代表作）。
- `delights`: 年度侧记数组（双栏杂志短章，适合手感原型、开源方法、生活小趣味）。
- `unfinished`: 留白与未竟数组（暖纸档案卡样式，诚实安放暂停或探索中的想法）。
- `coverage`: 资料覆盖附录数组，每项 `{domain, status, detail, share}`，`status` 为 `checked` / `partial` / `unavailable` / `excluded`。

### 故事条目字段（`stories` / `delights` / `unfinished`）
- 必填：`title`、`body`（纯人物特稿叙事，`stories` 双换行分段，禁止混入审计免责声明）、`source_ids`。
- 可选：
  - `kicker`: 栏目标签（如 `"封面主文 / 年度人物"`）。
  - `lead`: 专题导语（Standfirst），显示在标题下方、双栏正文上方，提炼本章核心反差或画面。可选 `lead_share: false` 单独控制分享版是否保留导语。
  - `layout`: 仅对 `stories` 生效，可选 `"lead"`（首篇封面大开页，带首字下沉与跨栏排版）、`"split"`（左文右图/引语杂志并排分栏）、`"standard"`（标准跨栏双栏）。省略时首篇默认 `"lead"`，后续单图章节自动交替 `"split"` 与 `"standard"`。
  - `image`: 单幅主配图 `{path, alt, caption, share}`，画框自动控高（绝不撑爆整屏）。
  - `gallery`: 多图画廊数组 `[{path, alt, caption, share}, ...]`，自动按 2 栏或 3 栏杂志接触印相（Contact Sheet）排版，适合创作工作台对照或生活影像组图。所有图片限选定 `--media-root` 目录内 PNG/JPEG/WebP，单张 ≤ 5 MiB，拒绝符号链接逃逸与 SVG。
  - `quote`: 逐字核对过的本人原话 `{text, attribution, source_ids, confirmed: true, share}`，渲染为上下双线杂志大字引语（Pull Quote）。
  - `moments`: 时间轴节点数组 `[{date_label, label, detail, source_ids, share}]`，日期精度诚实呈现，detail 用简洁白描，不写免责套话。
  - `share`: 布尔值，是否允许进入分享版。

## 分享版安全投影（`--audience shared`）

顶层必须提供 `sharing` 对象：`approved: true` 及独立审定过的公开 `owner/title/subtitle/opening/closing`（可选 `cover_kicker`、`masthead`、`portrait`），绝不从私藏版自动继承封面肖像或顶层文案。

`cover_lines`、`profile_facts`、`stories/delights/unfinished` 及其内部的 `moments`、`quote`、`image`、`gallery`、`coverage` 均采取**逐项显式白名单**（各自 `share: true` 才会输出，不因父级允许而自动全量继承）；所引用的 `sources` 也必须 `share: true` 且 `basis != "inference"`。私有 `locator` 在分享版 HTML 与 `review.md` 中物理剔除。

## 自动化测试

修改模板或脚本后运行：

```bash
python3 scripts/test_render_issue.py
python3 scripts/test_import_moments.py
```

## 分页与双语生成器（推荐入口）

`render_magazine.py`接受同一schema_version:1，调用既有事实与分享投影后生成独立纸页。它不采集资料、不调用翻译模型。旧render_issue.py仍为连续阅读版。

每条story/delight/unfinished新增可选字段：

- `page_breaks: [2, 5]`：正文按双换行分段，从第0段计数，在第2段和第5段之前换页；数组递增、无重复、不能切开段落或越界。依据、引语和时间轴只放本篇末页。
- `media_page: true`：主图或整组画廊独立成页，正文随后开始，适合大截图、合照或九宫格。
- `gallery_layout: "natural" | "paired" | "nine"`：默认natural按原比例逐图排；paired适合比例相近的两图；nine要求恰好九图，格子统一且object-fit:contain，不改成九场活动。全都保留原画面。
- `layout: "standard"`：分页版正文两栏；其他既有值采用单栏。多栏页也要检查首字和段落衔接。

页码与目录锚点自动生成；默认桌面纸页为860×1120 CSS像素，手机保留页界但随正文增长，打印为A4。生成器**不承诺任意长度自动适配**。实际检查正文是否高于页脚；用page_breaks拆页、media_page分离图文，不裁字、不一味缩字号。

### 完整翻译协议

```bash
python3 scripts/render_magazine.py issue.json --list-text private-work/texts.json
```

可同时传`--audience shared`与`--media-root`。导出文件中的text键来自最终选定HTML，包含正文段落、标题、图注、alt/aria、折叠说明与UI。Agent把值填写为自然译文，保留键逐字不变；已经是英文的专名和数字可同值。`language`为第二语言代码（例如en），`label`为按钮文字（例如English）。不得留下空译文。

```json
{"language":"en","label":"English","text":{"本期目录":"Contents","小林（虚构人物）":"Lin (fictional subject)"}}
```

这是结构片段，不是完整可运行译文。包内assets/demo-en.json是完整合成译文，与assets/demo-issue.json一起可直接运行：

```bash
python3 scripts/render_magazine.py assets/demo-issue.json --translations assets/demo-en.json --output /tmp/annual-demo-bilingual
```

切换按钮全程本地运行，保持所在页相对位置并尝试记住语言；`?lang=en`可直接打开英文。禁止为补翻译而引入远程脚本。未覆盖的中文文字会报错，不静默混成半本中文；专名可保留中文。输出脚本字典只包含投影后实际出现的键，私有译文不会因同一个en.json而进入分享版。

**分享版必须用其自己的文字清单补齐翻译**：公开封面文案与私藏版不同，不能假定一份清单自动覆盖二者。新改稿、隐私排除与本人事实更正后重新导出并检查两种语言。
