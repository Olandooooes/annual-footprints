#!/usr/bin/env python3
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('render_issue', HERE / 'render_issue.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class IssueTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE.parent / 'assets/demo-issue.json').read_text())

    def test_complete_private_and_share_projection(self):
        private, pm = m.render(self.data)
        public, sm = m.render(self.data, 'shared')
        self.assertIn('私人订阅整理笔记', private)
        self.assertIn('private-subscriptions.md', pm)
        for artifact in (public, sm):
            self.assertNotIn('私人订阅整理笔记', artifact)
            self.assertNotIn('private-subscriptions.md', artifact)
            self.assertNotIn('年度最爱工具', artifact)
            self.assertNotIn('garden-notes.md', artifact)
        self.assertIn('合成演示', public)
        self.assertIn('翻看这段故事的依据', public)

    def test_metadata_does_not_leak_to_shared(self):
        self.data['opening'] = 'PRIVATE-METADATA-CANARY'
        self.data['owner'] = 'PRIVATE-OWNER-CANARY'
        self.data['sources'][0]['locator'] = '/Users/private/SECRET-CANARY.txt'
        for artifact in m.render(self.data, 'shared'):
            self.assertNotIn('CANARY', artifact)

    def test_full_photo_mode_is_selected_and_not_inherited_by_shared(self):
        self.data['sharing']['portrait'] = {'path':'approved.png', 'alt':'Approved portrait', 'share':True, 'framing':'full_bleed'}
        self.assertEqual(m.select(self.data, 'shared')[0]['portrait']['framing'], 'full_bleed')
        self.data['portrait'] = {'path':'private.png', 'alt':'Private', 'framing':'full_bleed'}
        del self.data['sharing']['portrait']
        self.assertNotIn('portrait',m.select(self.data, 'shared')[0])

    def test_cover_portrait_needs_separate_public_permission(self):
        self.data['portrait'] = {'path':'private-person.png', 'alt':'PRIVATE-PORTRAIT', 'share':True}
        for artifact in m.render(self.data, 'shared'):
            self.assertNotIn('PRIVATE-PORTRAIT', artifact)
            self.assertNotIn('private-person.png', artifact)
        selected, _ = m.select(self.data, 'shared')
        self.assertNotIn('portrait', selected)
        self.data['sharing']['portrait'] = {'path':'approved.png', 'alt':'Approved portrait', 'share':True}
        self.assertEqual(m.select(self.data, 'shared')[0]['portrait']['path'], 'approved.png')

    def test_unapproved_sharing_and_private_refs_fail(self):
        self.data['sharing']['approved'] = False
        with self.assertRaises(ValueError): m.render(self.data, 'shared')
        self.data['sharing']['approved'] = True
        self.data['stories'][0]['source_ids'].append('private-mail')
        with self.assertRaises(ValueError): m.render(self.data, 'shared')

    def test_nested_projection_does_not_inherit_permission(self):
        self.data['stories'][0]['moments'][0]['detail'] = 'PRIVATE-MOMENT-CANARY'
        self.data['stories'][0]['moments'][0]['share'] = False
        self.data['stories'][0]['quote']['text'] = 'PRIVATE-QUOTE-CANARY'
        self.data['stories'][0]['quote']['share'] = False
        for artifact in m.render(self.data, 'shared'):
            self.assertNotIn('CANARY', artifact)

    def test_unknown_and_duplicate_sources_fail(self):
        d = copy.deepcopy(self.data)
        d['stories'][0]['source_ids'] = ['made-up-source']
        with self.assertRaises(ValueError): m.render(d)
        self.data['sources'].append(copy.deepcopy(self.data['sources'][0]))
        with self.assertRaises(ValueError): m.render(self.data)

    def test_unconfirmed_quote_rejected(self):
        self.data['stories'][0]['quote']['confirmed'] = False
        with self.assertRaises(ValueError): m.render(self.data)

    def test_text_is_escaped_no_external_requests(self):
        self.data['stories'][0]['body'] = '<script>alert("x")</script>'
        page, _ = m.render(self.data)
        self.assertNotIn('<script>', page)
        self.assertIn('&lt;script&gt;', page)
        self.assertNotIn('<script src=', page)
        self.assertNotIn('@import', page)
        self.assertNotIn('<link ', page)

    def test_media_root_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = root / 'selected'; media.mkdir()
            # A tiny actual PNG fixture; no image library dependency.
            import base64
            png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l9sAAAAASUVORK5CYII=')
            (media / 'chosen.png').write_bytes(png)
            image = {'path':'chosen.png', 'alt':'测试图像'}
            self.assertTrue(m.embed_image(image, media).startswith('data:image/png;base64,'))
            with self.assertRaises(ValueError): m.embed_image(image, None)
            (root / 'outside.png').write_bytes(png)
            (media / 'escape.png').symlink_to(root / 'outside.png')
            with self.assertRaises(ValueError): m.embed_image({'path':'escape.png','alt':'x'}, media)
            (media / 'active.svg').write_text('<svg onload="alert(1)"></svg>')
            with self.assertRaises(ValueError): m.embed_image({'path':'active.svg','alt':'x'}, media)

    def test_public_url_strips_query_credentials_and_bad_scheme(self):
        self.assertEqual(m.safe_url('https://example.com/work?token=secret#x'), 'https://example.com/work')
        self.assertEqual(m.safe_url('javascript:alert(1)'), '')
        self.assertEqual(m.safe_url('https://user:pass@example.com/'), '')

    def test_editorial_v4_fields_and_shared_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            media = Path(temp)
            import base64
            png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l9sAAAAASUVORK5CYII=')
            (media / 'g1.png').write_bytes(png)
            (media / 'g2.png').write_bytes(png)
            self.data['cover_kicker'] = 'PRIVATE-KICKER-CANARY'
            self.data['cover_lines'] = [
                {'kicker': 'COVER', 'title': 'PUBLIC-TEASER', 'share': True},
                {'kicker': 'SECRET', 'title': 'PRIVATE-TEASER-CANARY', 'share': False},
            ]
            self.data['profile_facts'] = [
                {'label': '状态', 'value': '公开侧写', 'source_ids': ['garden'], 'share': True},
                {'label': '私密', 'value': 'PRIVATE-FACT-CANARY', 'source_ids': ['private-mail'], 'share': False},
            ]
            self.data['stories'][0]['lead'] = '这是一段杂志导语'
            self.data['stories'][0]['lead_share'] = False
            self.data['stories'][0]['layout'] = 'lead'
            self.data['stories'][0]['gallery'] = [
                {'path': 'g1.png', 'alt': '公开画廊图', 'caption': '公开说明', 'share': True},
                {'path': 'g2.png', 'alt': 'PRIVATE-GALLERY-CANARY', 'caption': '私密说明', 'share': False},
            ]
            priv_html, _ = m.render(self.data, 'private', media)
            self.assertIn('PRIVATE-KICKER-CANARY', priv_html)
            self.assertIn('PRIVATE-TEASER-CANARY', priv_html)
            self.assertIn('PRIVATE-FACT-CANARY', priv_html)
            self.assertIn('这是一段杂志导语', priv_html)
            self.assertIn('PRIVATE-GALLERY-CANARY', priv_html)

            pub_html, pub_md = m.render(self.data, 'shared', media)
            self.assertIn('PUBLIC-TEASER', pub_html)
            self.assertIn('公开侧写', pub_html)
            self.assertIn('公开画廊图', pub_html)
            for out in (pub_html, pub_md):
                self.assertNotIn('CANARY', out)
                self.assertNotIn('这是一段杂志导语', out)

if __name__ == '__main__':
    unittest.main(verbosity=2)
