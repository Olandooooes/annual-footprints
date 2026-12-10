---
name: annual-footprints
description: 从已有授权的数字足迹、照片与本人讲述中发现年度故事，制作有事实依据、可离线阅读、可中英切换的个人年度人物特刊。用于“做我的年度人物特刊”“做自己的时代年刊”“看看这一年留下什么”；以整个人为主角，不把普通项目总结扩为个人资料采集。
---

# 年度足迹

制作值得阅读、可信、有个人辨识度的年度人物特刊。工作、朋友、关系、旅行、学习、兴趣与创作平等取材；AI和产品仅在本人经历中重要时成为主线。参考庄重人物年刊的编辑与视觉，不冒用TIME刊头或暗示官方报道。

## 一句话即可开始

用户可直接调用 `$annual-footprints`，或说“帮我做今年的个人年度人物特刊”。先沿用已知年份、时区、称呼、主次与授权；缺失的关键项集中问一次，同时读取已明确属于任务的资料。不要要求先填全年履历，也不要求某个自媒体工作台。

只使用本任务已有授权的来源。Skill不授予全盘、邮箱、照片库、私聊、健康或财务访问权；不扫描凭据、不提取微信密钥、不重签或调试客户端。发现能力与登录状态后择路，不承诺全平台自动抓取。当前平台路由聚焦微信朋友圈、抖音、小红书、B站，海外平台暂缓。

需要社交平台材料时，先按[可执行采集](references/platform-collection.md)运行环境检测、复用已有会话、引导必要登录、核实本人账号并采集；再读取 export 生成的年度记录进入编辑。缺少依赖按需隔离安装，必要的扩展授权与扫码由本人完成；不要只回一份操作说明。

取材时读[来源发现](references/source-discovery.md)；需要接入或增量更新时读[自动取材](references/automatic-intake.md)、[平台路由](references/platform-sources.md)与[统一记录](references/social-records.md)。优先已有离线导出，朋友圈清洗脚本剥离他人评论与点赞。一个来源失败不阻断其余工作。

## 从材料到人物

1. **索引与依据**：在成品目录外维护私有evidence.json，记录来源、事件日期及精度、阶段、本人贡献、可用画面、公开范围、矛盾和更正。mtime不是发生日期，订阅不是使用，讨论不是完成，fork不是独立原创。跨平台去重。当年未结束则标截至日，不将本机缓存当全年全量。
2. **先给年度发现**：提出一个有人物反差的主问题、少量主故事、生活侧记和覆盖缺口。依据本人意义和故事完整度排序，不按代码量、文件数或奖项排名。用户指定朋友或生活首篇时直接落实，不把项目固定第一。
3. **再补人的视角**：按[人物采访](references/profile-reporting.md)集中问最多2–3个真正影响叙事的问题。已有感受与事实可用，未知对白、心理、关系和结果不代写。直接成稿请求不被可选采访卡住，用准确白描完成。
4. **编辑成稿**：默认第三人称人物报道、本人原话保留第一人称；自述模式听用户选择。第三人称本身不是“时代风格”。读[编辑制刊规范](references/editorial-production.md)，用场景、动作、具体选择和前后变化推进，避免流水账、功能清单、通用励志和反复解释意义。不虚构记者在场或采访。

本人新更正优先于旧宣传稿：同时更正标题、正文、图注、依据、英文和脚本内译文。称呼、真名/账号显示权限、考试等敏感主题、被排除照片保存在本期配置，不写进通用skill。事实真实不等于必须公开。

## 封面先认可，内页有纸页

按[封面选片](references/cover-portrait.md)先筛本人实拍。无合适照片或本人不满意，且已有明确授权时，才依据本人参考生成编辑肖像并标明属性；未授权用姓名字版。先交封面预览，认可后应用整刊，后续直接沿用并保留旧版。

默认独立ANNUAL刊头、红框、彩色肖像；内页清楚分页、页眉页码、留白、首段红色放大首字。照片与截图按实际比例排版，合照优先看清人，横竖图不硬裁成同排；重要截图不要缩成缩略图。九宫格是可选的影像组织，不是活动计数。图注写事情，不写“原拼图完整保留”等制作说明。

## 生成离线特刊

按[字段与命令](references/issue-format.md)写issue.json。优先使用分页生成器：

```bash
python3 scripts/render_magazine.py /path/to/issue.json --output /path/to/issue-v1 --media-root /path/to/selected-media
```

正文过长时在段落间配置page_breaks；大图可用media_page独立成页；画廊支持natural、paired和nine。图片须实际查看并获准使用，保存在本期选定媒体目录；不把原始私人资料整批复制进成品。

用户要求中英双语时，先导出**最终选定版本**的文字清单，由agent完整翻译，再嵌入：

```bash
python3 scripts/render_magazine.py /path/to/issue.json --list-text /path/to/private-work/texts.json --media-root /path/to/selected-media
python3 scripts/render_magazine.py /path/to/issue.json --output /path/to/issue-bilingual-v1 --translations /path/to/private-work/en.json --media-root /path/to/selected-media
```

第二语言切换包括正文、封面、目录、图注与替代文字；英文引语标明译自中文，原始截图不改字。渲染器不提供自动翻译服务。图片、字体和译文离线内嵌，双语脚本CSP哈希放行，无CDN与追踪。旧的连续网页生成器render_issue.py保留兼容，不能把长卷称为已分页。

## 验证、版本与分享

按[制刊验收](references/editorial-production.md)检查内容与视觉。运行scripts下test_render_issue.py、test_render_magazine.py、test_import_moments.py、test_normalize_social_records.py；实际打开桌面、手机、双语与打印预览。检查首字、图片、人像、页脚、目录、切换位置和隐私；长页拆正文，不裁掉文字。没有实际查看就如实说明。

输出全新版本目录的index.html与review.md，保留旧版。源材料、身份配置、证据和译文工作数据在成品外。默认私藏，提醒不直接外发。需要分享时明确审定范围，独立sharing元数据并用`--audience shared`；未标share:true的条目、图片与依据物理剔除。译文字典同样在分享投影后筛选，禁止私有文本藏在脚本。仅公开版可外发，仍不自动上传、群发或定时运行。

通用skill、演示和压缩包只含可移植代码、规范与合成样例；不含本期人物姓名、账号、电脑路径、个人照片、真实依据或个人特刊。
