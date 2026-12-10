# 多平台统一取材记录

平台连接器、浏览器抽取或经过检查的导出映射，先产出以下JSON。不执行导出包里的JS/HTML脚本；X的JS包裹档案须按数据解析，不用eval。未知原生格式先报告缺失适配，不声称自动兼容。

```json
{
  "schema_version": 1,
  "coverage": "selected_pages",
  "records": [{
    "platform": "bilibili",
    "account_id": "confirmed-account-id",
    "id": "content-id",
    "kind": "video",
    "authorship": "original",
    "state": "published",
    "title": "A year of making",
    "text": "Original description",
    "published_at": "2026-05-01T10:00:00+09:00",
    "source_url": "https://www.bilibili.com/video/content-id",
    "media": [{"kind":"image","path":"selected/cover.jpg"}]
  }]
}
```

字段：platform是平台标识（wechat/douyin/xiaohongshu/bilibili；其他来源可后续扩展）；account_id由当前登录或选定账户导出核实，不能只用重名昵称；id为平台内容ID。kind可为post/article/video/short/live/story/photo/thread等；authorship保留original/repost/quote/collaboration/unknown，state保留published/draft/scheduled/unverified/rejected/unknown。

published_at须带明确时区。只有日期时用published_date（YYYY-MM-DD），保留原始本地日期精度；缺年份或时区不明的datetime保留undated_candidates，不猜。date记录的是发布时点，不自动等于照片拍摄、事件发生或原始创作日。source_url只用已选公开定位；本地回查路径留私有evidence。认证URL、cookie和token不得放进结构化输入。

media只列关联素材，path为选定媒体根下的相对路径。单独记录类型与available状态；URL不是媒体已下载，只有标题不是视频已观看。封面、原图、视频本体与字幕区分。路径逃逸与符号链接不被允许。其他原生字段由适配层白名单映射，不整份复制。

规范化：
```bash
python3 scripts/normalize_social_records.py selected-records.json --account bilibili:confirmed-account-id --year 2026 --as-of 2026-12-09 --timezone America/New_York --media-root /path/to/selected-media --output /path/to/private/social-2026.json
```

多个本人账号重复--account。只使用用户已确认的账号列表，未确认账号不进入输出。--previous可给上次规范化文件，计算新增、更新与复用记录数；这不会联网采集或改变平台内容。输出拒绝覆盖已有文件，包含records、undated_candidates、coverage与导入统计。它验证结构、筛选年份与账户并去重，不证明文字真实性、原创归属或授权，也不是全球平台登录工具。
