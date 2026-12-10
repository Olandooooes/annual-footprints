#!/usr/bin/env python3
"""Render paged, optionally bilingual annual profiles. Python standard library only."""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
from html.parser import HTMLParser
import json
import re
from pathlib import Path
import render_issue as core

ROOT = Path(__file__).resolve().parent.parent

class TextInventory(HTMLParser):
    """Only actual, selected document text is eligible for a translation payload."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.texts = []
    def add(self, text):
        text = text.strip()
        if text and text not in self.texts:
            self.texts.append(text)
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        if not self.skip:
            for key, value in attrs:
                if key in ('alt', 'aria-label', 'title') and value:
                    self.add(value)
    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip -= 1
    def handle_data(self, text):
        if not self.skip:
            self.add(text)

def inventory(document):
    parser = TextInventory()
    parser.feed(document)
    return parser.texts

def validate_layout(d):
    for section, *_ in core.SECTIONS:
        for item in d.get(section, []):
            layout = item.get('gallery_layout', 'natural')
            if layout not in ('natural', 'paired', 'nine'):
                raise ValueError('gallery_layout须为natural、paired或nine')
            if layout == 'nine' and len(item.get('gallery', [])) != 9:
                raise ValueError('nine画廊需要9张已选照片，不代表9场活动')
            count = len(item['body'].split('\n\n'))
            breaks = item.get('page_breaks', [])
            if (not isinstance(breaks, list) or any(type(x) is not int for x in breaks)
                    or breaks != sorted(set(breaks)) or any(x <= 0 or x >= count for x in breaks)):
                raise ValueError('page_breaks须为递增的段落起始索引，不能切开段落或超出正文')
            if 'media_page' in item and type(item['media_page']) is not bool:
                raise ValueError('media_page须为布尔值')

def evidence(item, sources, audience):
    ids = list(item['source_ids'])
    for moment in item.get('moments', []):
        ids.extend(moment['source_ids'])
    if item.get('quote'):
        ids.extend(item['quote']['source_ids'])
    rows = []
    for sid in dict.fromkeys(ids):
        source = sources[sid]
        loc = (core.safe_url(source.get('public_url', '')) if audience == 'shared'
               else source.get('locator', core.safe_url(source.get('public_url', ''))))
        rows.append('<li><strong>'+core.esc(source['label'])+'</strong>'
                    +('<p class="ev-loc">'+core.esc(loc)+'</p>' if loc else '')
                    +core.paragraphs(source.get('note', ''))+'</li>')
    return '<details class="evidence"><summary>资料与依据</summary><ul>'+''.join(rows)+'</ul></details>'

def media(item, media_root):
    result = core._render_figure(item['image'], media_root) if item.get('image') else ''
    gallery = item.get('gallery', [])
    if gallery:
        style = item.get('gallery_layout', 'natural')
        result += '<div class="gallery-grid gallery-'+style+'">'+''.join(
            core._render_figure(img, media_root, 'gallery-item') for img in gallery)+'</div>'
    return result

def render_pages(data, audience='private', media_root=None):
    d, sources = core.select(data, audience)
    validate_layout(d)
    old, markdown = core.render(data, audience, media_root)
    cover = old[old.index('<div class="cover-wrap">'):old.index('<nav class="chapter-nav"')]
    style = re.search(r'<style>(.*?)</style>', old, re.S).group(1)
    style += '\n'+(ROOT/'assets/paged.css').read_text(encoding='utf8')
    pages = []
    def page(anchor, title, body, kicker='', cls=''):
        pages.append(dict(anchor=anchor, title=title, body=body, kicker=kicker, cls=cls))
    page('contents', '本期目录', '')
    page('opening', '这一年，以你为主角。', '<div class="prose dropcap">'+core.paragraphs(d['opening'])+'</div>', 'THE PROFILE')
    toc = []
    for key, label, _, _ in core.SECTIONS:
        for number, item in enumerate(d.get(key, []), 1):
            anchor = key+'-'+str(number)
            toc.append((len(pages)+2, anchor, item['title']))
            title = item['title']
            visual = media(item, media_root)
            if item.get('media_page') and visual:
                page(anchor, title, visual, item.get('kicker', label), 'media-page')
                anchor += '-text'
            blocks = item['body'].split('\n\n')
            boundaries = [0]+item.get('page_breaks', [])+[len(blocks)]
            for i, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
                body = ''
                if i == 0:
                    if item.get('lead'):
                        body += '<p class="story-lead">'+core.esc(item['lead'])+'</p>'
                    if not item.get('media_page'):
                        body += visual
                columns = ' columns' if item.get('layout') == 'standard' else ''
                body += '<div class="prose dropcap'+columns+'">'+core.paragraphs('\n\n'.join(blocks[start:end]))+'</div>'
                if i == len(boundaries)-2:
                    q = item.get('quote')
                    if q:
                        body += '<blockquote class="pull-quote"><p>'+core.esc(q['text'])+'</p><cite>'+core.esc(q['attribution'])+'</cite></blockquote>'
                    if item.get('moments'):
                        body += '<ol class="timeline">'+''.join('<li><time>'+core.esc(x['date_label'])+'</time><div><b>'+core.esc(x['label'])+'</b>'+core.paragraphs(x.get('detail',''))+'</div></li>' for x in item['moments'])+'</ol>'
                    body += evidence(item, sources, audience)
                page(anchor if i == 0 else anchor+'-'+str(i+1), title, body, item.get('kicker', label))
    toc_html = '<ol class="toc-list">'+''.join('<li><a href="#'+a+'"><b>'+f'{n:02d}'+'</b><span>'+core.esc(t)+'</span></a></li>' for n,a,t in toc)+'</ol>'
    if d.get('profile_facts'):
        toc_html += '<dl class="profile-dossier">'+''.join('<div class="dossier-cell"><dt>'+core.esc(x['label'])+'</dt><dd>'+core.esc(x['value'])+'</dd></div>' for x in d['profile_facts'])+'</dl>'
    pages[0]['body'] = toc_html
    closing = '<div class="prose dropcap">'+core.paragraphs(d['closing'])+'</div>'
    if d.get('coverage'):
        closing += '<details class="evidence"><summary>资料覆盖</summary><ul>'+''.join('<li><b>'+core.esc(x['domain'])+'</b>'+core.paragraphs(x.get('detail',''))+'</li>' for x in d['coverage'])+'</ul></details>'
    page('closing', '路还在前面。', closing, 'CLOSING')
    total = len(pages)+1
    rendered = []
    for number, p in enumerate(pages, 2):
        rendered.append('<section class="page '+p['cls']+'" id="'+p['anchor']+'" aria-label="第'+str(number)+'页">'
            +'<div class="page-rail"><span>ANNUAL / '+core.esc(d['owner'])+'</span><span>'+str(d['year'])+' · PERSONAL EDITION</span></div>'
            +('<p class="eyebrow">'+core.esc(p['kicker'])+'</p>' if p['kicker'] else '')
            +'<h2>'+core.esc(p['title'])+'</h2>'+p['body']
            +'<div class="page-folio"><span>'+core.esc(d['owner'])+' · 年度人物特刊</span><span>'+f'{number:02d} / {total:02d}'+'</span></div></section>')
    notice = ('合成演示 · 人物与事件均为虚构' if d.get('demo') else '私藏版' if audience=='private' else '本人审定的分享版')
    document = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>'+core.esc(d['owner'])+' · '+str(d['year'])+' 年度人物特刊</title><style>'+style+'</style></head><body><div class="notice">'+notice+'</div>'+cover+'<nav class="page-nav"><a href="#contents">目录</a><a href="#opening">卷首</a><a href="#closing">卷末</a></nav><main class="magazine">'+''.join(rendered)+'</main></body></html>'
    return document, markdown

def add_language(document, translation):
    language = translation.get('language')
    if not isinstance(language, str) or not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', language) or language=='zh-CN':
        raise ValueError('译文language需要有效的第二语言代码，例如en')
    text = translation.get('text')
    if not isinstance(text, dict):
        raise ValueError('译文须含text字典；用--list-text导出实际需要翻译的文字')
    selected = {}
    missing = []
    # Crucially filter AFTER public projection. Never embed private translation entries.
    for key in inventory(document):
        value = text.get(key)
        if isinstance(value, str) and value.strip():
            selected[key] = value
        elif re.search(r'[\u4e00-\u9fff]', key):
            missing.append(key)
        else:
            selected[key] = key
    if missing:
        raise ValueError('译文未覆盖可见文字/图注/依据：'+json.dumps(missing[:5], ensure_ascii=False))
    title = html.unescape(re.search(r'<title>(.*?)</title>', document, re.S).group(1))
    config = dict(primary='zh-CN', secondary=language, text=selected, titlePrimary=title, titleSecondary=selected.get(title,title))
    encoded = json.dumps(config,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    script = (ROOT/'assets/language-switch.js').read_text(encoding='utf8').replace('__CONFIG__',encoded)
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    document = document.replace("style-src 'unsafe-inline';", "style-src 'unsafe-inline'; script-src 'sha256-"+digest+"'; connect-src 'none';", 1)
    bar = '<div class="language-bar" role="group" aria-label="Language / 语言"><button type="button" data-language="zh-CN" aria-pressed="true" lang="zh-CN">中文</button><button type="button" data-language="'+language+'" aria-pressed="false" lang="'+language+'">'+core.esc(translation.get('label',language))+'</button></div>'
    document = document.replace('<body>','<body class="bilingual">'+bar,1)
    return document.replace('</body>','<script>'+script+'</script></body>')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--audience',choices=['private','shared'],default='private')
    parser.add_argument('--media-root',type=Path)
    parser.add_argument('--translations',type=Path)
    parser.add_argument('--list-text',type=Path,help='Export selected text for agent translation; no original files are copied')
    args=parser.parse_args()
    data=json.loads(args.input.read_text(encoding='utf8'))
    document,markdown=render_pages(data,args.audience,args.media_root)
    if args.list_text:
        args.list_text.parent.mkdir(parents=True,exist_ok=True)
        args.list_text.write_text(json.dumps({'language':'en','label':'English','text':dict.fromkeys(inventory(document),'')},ensure_ascii=False,indent=2),encoding='utf8')
        print('Text inventory exported to '+str(args.list_text))
        if not args.output:return
    if not args.output:parser.error('provide --output or --list-text')
    if args.translations:document=add_language(document,json.loads(args.translations.read_text(encoding='utf8')))
    args.output.mkdir(parents=True,exist_ok=True)
    for name in ('index.html','review.md'):
        if (args.output/name).exists():raise ValueError('选择新的版本目录，不能覆盖：'+str(args.output/name))
    (args.output/'index.html').write_text(document,encoding='utf8')
    (args.output/'review.md').write_text(markdown,encoding='utf8')
    print('Generated '+str(args.output/'index.html'))

if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,OSError) as error:raise SystemExit('无法生成：'+str(error))
