#!/usr/bin/env python3
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("import_moments", HERE / "import_moments.py")
im = importlib.util.module_from_spec(spec)
spec.loader.exec_module(im)


AGENT_WECHAT_SAMPLE_HTML = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>朋友圈导出</title></head><body>
<div class="notice">本产物覆盖 <b>2025-11-01 ~ 2026-12-07</b>，共 <b>4</b> 条动态。<br><b>这是微信本地缓存窗口，不是完整历史</b></div>
<div class="post"><div><span class="who">示例作者</span><span class="when">2026-12-07 21:15</span></div>
<div class="text">md！创意真好！我怎么想不到！</div>
<div class="link"><a href="https://example.com/tree" target="_blank" rel="noopener noreferrer nofollow">我的圣诞树刚种好，谁来挂第一个祝福？</a><span class="host">example.com</span></div>
<div class="likes">♥ 好友甲，好友乙</div>
<div class="cmts"><div>好友甲：哈哈太真实了</div><div>好友乙 回复 好友甲：确实[表情评论]</div></div></div>
<div class="post"><div><span class="who">好友丙</span><span class="when">2026-08-10 12:00</span></div>
<div class="text">这是朋友发的动态，不应进入本人年报</div></div>
<div class="post"><div><span class="who">示例作者</span><span class="when">2026-04-18 16:40</span></div>
<div class="text">春天去崇明吹了一下午江风。</div>
<div class="media"><img src="media/2026-04/photo1.jpg" loading="lazy" alt=""></div>
<div class="media"><img src="../secret.jpg" loading="lazy" alt=""></div>
<div class="ph">[远程，未下载：image]</div></div>
<div class="post"><div><span class="who">示例作者</span><span class="when">2025-12-31 23:50</span></div>
<div class="text">去年的跨年记录</div></div>
</body></html>"""


class ImportMomentsTests(unittest.TestCase):
    def test_agent_wechat_html_filters_owner_year_and_strips_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "media" / "2026-04").mkdir(parents=True)
            (root / "media" / "2026-04" / "photo1.jpg").write_bytes(b"jpg")
            html_file = root / "index.html"
            html_file.write_text(AGENT_WECHAT_SAMPLE_HTML, encoding="utf-8")

            res = im.import_path(html_file, owner="示例作者", year=2026, tz_name="Asia/Shanghai")
            self.assertEqual(res["summary"]["matched_year_posts"], 2)
            self.assertEqual(res["summary"]["skipped_other_authors"], 1)
            self.assertEqual(res["summary"]["skipped_other_years"], 1)
            self.assertEqual(res["summary"]["months_with_posts"], ["2026-04", "2026-12"])

            serialized = json.dumps(res, ensure_ascii=False)
            self.assertNotIn("好友甲", serialized)
            self.assertNotIn("好友乙", serialized)
            self.assertNotIn("好友丙", serialized)
            self.assertNotIn("secret.jpg", serialized)

            apr, dec = res["posts"][0], res["posts"][1]
            self.assertEqual(apr["date_label"], "2026-04-18 16:40")
            self.assertEqual(apr["media"], [{"path": "media/2026-04/photo1.jpg", "exists": True, "kind": "image"}])
            self.assertEqual(apr["unfetched_media_count"], 1)
            self.assertEqual(dec["link"]["title"], "我的圣诞树刚种好，谁来挂第一个祝福？")

    def test_json_export_handles_epoch_and_partial_ui_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            jf = Path(tmp) / "moments.json"
            payload = {
                "owner": "示例作者",
                "coverage": "仅主页首屏",
                "items": [
                    {
                        "createTime": 1775001600,  # 2026-04-01 08:00 Asia/Shanghai
                        "nickname": "ExampleAlias",
                        "content": "四月第一天的记录",
                        "comments": [{"nickname": "路人", "content": "私密评论"}],
                    },
                    {
                        "visible_date": "05 Dec.",
                        "visible_text_fragment": "夏去了又回来之四人精品小团",
                        "limits": "底部截断，年份待核",
                    },
                ],
            }
            jf.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            res = im.import_path(jf, owner="示例作者", aliases=["ExampleAlias"], year=2026, tz_name="Asia/Shanghai")
            self.assertEqual(len(res["posts"]), 1)
            self.assertEqual(res["posts"][0]["text"], "四月第一天的记录")
            self.assertEqual(len(res["undated_candidates"]), 1)
            self.assertEqual(res["undated_candidates"][0]["date_precision"], "partial_unverified_year")
            self.assertNotIn("私密评论", json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
