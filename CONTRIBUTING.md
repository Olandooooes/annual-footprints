# 贡献指南

欢迎改进编辑规范、文档、离线处理和版面。先阅读[架构](docs/architecture.md)与[隐私边界](docs/privacy.md)。

## 提交问题

使用 [Issues](https://github.com/Olandooooes/annual-footprints/issues) 描述目标、预期和实际结果。错误反馈附 Python/系统版本、所用命令和虚构的最小数据。不要附真实年度资料、姓名、账号、社交导出或密钥。安全与隐私问题见 [SECURITY.md](SECURITY.md)。

## 本地开发

Python 3.9+，无运行时 pip 依赖。从仓库根目录运行：

```bash
python3 -m unittest discover -s annual-footprints/scripts -p 'test_*.py' -v
python3 -m unittest discover -s tools -p 'test_*.py' -v
python3 tools/verify_install.py --skill annual-footprints
python3 tools/check_docs.py
python3 annual-footprints/scripts/render_magazine.py annual-footprints/assets/demo-issue.json --translations annual-footprints/assets/demo-en.json --output /tmp/annual-contribution-demo
python3 tools/package.py --output dist
```

最后一条生成安装 ZIP 和校验和。不要提交 dist 或个人输出。新数据样例须全为虚构，并明确标记；编辑规则应表达通用原则，不绑定某位用户。

## 何时需要什么验证

| 变化 | 验证 |
|---|---|
| 文档 | 相对链接检查、命令参数核对 |
| 解析与投影 | 相关单元测试、私藏/分享差异 |
| 模板与 CSS | 桌面、手机、打印实际审看 |
| 双语 | 两种语言、缺译报错、私人译文不进入分享版 |
| 安装打包 | 临时目录安装、旧版备份、包内容及校验和 |

## PR 应说明

说明具体问题、用户可见变化及验证结果。截图只用虚构素材。范围较大的改动可先开 issue 讨论；小修可以直接 PR。不需要为了简单文字修改写镜像测试。

## 编辑验收

人物主线与用户排序一致；场景和引语有依据；没有虚构内心；新更正进入所有语言；照片比例合适、截图可读、页界清楚；禁用信息不出现在正文与隐藏字段；已认可封面不被无故替换。

[返回首页](README.md)
