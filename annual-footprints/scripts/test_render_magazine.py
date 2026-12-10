#!/usr/bin/env python3
import base64
import copy
import hashlib
import json
from pathlib import Path
import re
import unittest
import render_magazine as m

class MagazineTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((m.ROOT/'assets/demo-issue.json').read_text())
    def translation(self, document):
        return {'language':'en','label':'English','text':{s:'Translated '+s if re.search('[\u4e00-\u9fff]',s) else s for s in m.inventory(document)}}
    def test_explicit_paragraph_pages_and_toc(self):
        self.data['stories'][0]['body']='First paragraph.\n\nSecond paragraph.\n\nThird paragraph.'
        self.data['stories'][0]['page_breaks']=[1]
        doc,_=m.render_pages(self.data)
        self.assertIn('id="stories-1-2"',doc)
        first=doc.split('id="stories-1"')[1].split('</section>')[0]
        second=doc.split('id="stories-1-2"')[1].split('</section>')[0]
        self.assertIn('First paragraph.',first)
        self.assertNotIn('Second paragraph.',first)
        self.assertIn('Second paragraph.',second)
        self.assertIn('Third paragraph.',second)
        self.assertNotIn('资料与依据',first)
        self.assertIn('资料与依据',second)
        self.assertIn('href="#stories-1"',doc)
        self.assertIn('class="page-folio"',doc)
    def test_invalid_boundaries_rejected(self):
        for value in [[0],[99],[1,1],[1.0],[-1],'1']:
            d=copy.deepcopy(self.data);d['stories'][0]['page_breaks']=value
            with self.assertRaises(ValueError):m.render_pages(d)
    def test_nine_grid_requires_nine_selected_images(self):
        self.data['stories'][0]['gallery_layout']='nine'
        self.data['stories'][0]['gallery']=[]
        with self.assertRaises(ValueError):m.render_pages(self.data)
    def test_bilingual_incomplete_translation_fails(self):
        doc,_=m.render_pages(self.data)
        with self.assertRaises(ValueError):m.add_language(doc,{'language':'en','text':{}})
    def test_script_hash_and_inert_script_breakout(self):
        doc,_=m.render_pages(self.data)
        translation=self.translation(doc)
        key=self.data['stories'][0]['body'].split('\n\n')[0]
        translation['text'][key]='</script><script>alert("not executable")</script>'
        bilingual=m.add_language(doc,translation)
        scripts=re.findall(r'<script>(.*?)</script>',bilingual,re.S)
        self.assertEqual(len(scripts),1)
        digest=base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()
        self.assertIn("script-src 'sha256-"+digest+"'",bilingual)
        self.assertNotIn('</script><script>',bilingual)
        self.assertIn('\\u003c/script>',scripts[0])
        self.assertNotIn('<script src=',bilingual)
    def test_private_translation_entries_never_embedded_in_shared(self):
        private,_=m.render_pages(self.data)
        shared,_=m.render_pages(self.data,'shared')
        translation=self.translation(shared)
        for text in m.inventory(private):
            if text not in translation['text']:translation['text'][text]='PRIVATE-TRANSLATION-CANARY'
        translation['text']['not selected at all']='SECRET-PAYLOAD-CANARY'
        result=m.add_language(shared,translation)
        self.assertNotIn('CANARY',result)
        self.assertNotIn('private-subscriptions.md',result)
        self.assertNotIn('garden-notes.md',result)
    def test_layout_settings_survive_shared_projection(self):
        self.data['stories'][0].update(page_breaks=[1],media_page=True,gallery_layout='natural')
        d,_=m.core.select(self.data,'shared')
        self.assertEqual(d['stories'][0]['page_breaks'],[1])
        self.assertTrue(d['stories'][0]['media_page'])
        self.assertEqual(d['stories'][0]['gallery_layout'],'natural')

if __name__=='__main__':unittest.main(verbosity=2)
