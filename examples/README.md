# 可运行的虚构示例

以下例子都复用经过测试的合成数据，不包含真实个人资料。从仓库根目录执行，输出目录需尚不存在。

| 示例 | 输入 | 能看到什么 |
|---|---|---|
| 中文分页版 | demo-issue.json | 人物开篇、故事、未完成与依据 |
| 中英切换版 | 同一数据 + demo-en.json | 离线切换正文、目录与说明 |
| 分享版 | 同一数据 + sharing 配置 + shared-en.json | 私藏内容从最终 HTML 中移除 |

```bash
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --output /tmp/annual-example-zh
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --translations annual-footprints/assets/demo-en.json --output /tmp/annual-example-bilingual
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --audience shared --translations examples/shared-en.json --output /tmp/annual-example-shared
```

[中文数据](../annual-footprints/assets/demo-issue.json) · [英文映射](../annual-footprints/assets/demo-en.json) · [分享版英文映射](shared-en.json) · [成品 HTML](../docs/demo/index.html) · [预览图](../docs/preview.png)

浏览器打开成品，不是直接阅读 HTML 源码。示例用于检查数据与排版，并非真实年度人物报道的写作模板；不要把虚构人物的经历套给自己。实际数据见[字段格式](../annual-footprints/references/issue-format.md)。
