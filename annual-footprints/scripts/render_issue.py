#!/usr/bin/env python3
"""Render an evidence-backed annual issue. Standard library only; no network."""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = [
    ('stories', '人物专题', 'stories', 'FEATURE STORIES'),
    ('delights', '年度侧记', 'delights', 'SIDEBARS & VIGNETTES'),
    ('unfinished', '留白与未竟', 'unfinished', 'UNFINISHED NOTES'),
]
BASIS = {
    'artifact': '记录与作品',
    'self_report': '本人讲述',
    'inference': '待确认的解读',
    'demo': '合成演示',
}
LAYOUTS = {'lead', 'split', 'standard'}


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def paragraphs(value) -> str:
    return ''.join('<p>' + esc(p) + '</p>' for p in str(value).split('\n\n') if p.strip())


def require_text(obj: dict, key: str) -> str:
    if not isinstance(obj.get(key), str) or not obj[key].strip():
        raise ValueError('缺少非空文字字段：' + key)
    return obj[key]


def safe_url(value) -> str:
    try:
        p = urlsplit(str(value))
        if p.scheme == 'https' and p.hostname and not p.username and not p.password:
            return urlunsplit((p.scheme, p.netloc, p.path, '', ''))
    except ValueError:
        pass
    return ''


def refs(item: dict, sources: dict) -> list[str]:
    ids = item.get('source_ids', [])
    if not isinstance(ids, list) or not ids or any(not isinstance(i, str) or i not in sources for i in ids):
        raise ValueError('每条故事/发现/节点需要有效source_ids：' + str(item.get('title', item.get('label', ''))))
    return ids


def _validate_image_dict(img: dict, label: str) -> None:
    if not isinstance(img, dict):
        raise ValueError('图片字段必须为对象：' + label)
    require_text(img, 'path')
    require_text(img, 'alt')


def validate(data: dict) -> dict:
    if data.get('schema_version') != 1:
        raise ValueError('schema_version必须为1')
    if not isinstance(data.get('year'), int) or not 2000 <= data['year'] <= 2100:
        raise ValueError('year必须为2000–2100的年份')
    for key in ('owner', 'title', 'subtitle', 'opening', 'closing', 'as_of', 'timezone'):
        require_text(data, key)
    dt.date.fromisoformat(data['as_of'])
    if data['as_of'][:4] != str(data['year']):
        raise ValueError('as_of必须是回顾年度内的截止日')

    if 'cover_kicker' in data:
        require_text(data, 'cover_kicker')
    if 'masthead' in data:
        require_text(data, 'masthead')

    sources = {}
    for source in data.get('sources', []):
        sid = require_text(source, 'id')
        if sid in sources:
            raise ValueError('来源ID重复：' + sid)
        require_text(source, 'label')
        if source.get('basis') not in BASIS:
            raise ValueError('来源basis无效：' + sid)
        sources[sid] = source

    for cl in data.get('cover_lines', []):
        if not isinstance(cl, dict):
            raise ValueError('cover_lines元素必须为对象')
        require_text(cl, 'title')

    for pf in data.get('profile_facts', []):
        if not isinstance(pf, dict):
            raise ValueError('profile_facts元素必须为对象')
        require_text(pf, 'label')
        require_text(pf, 'value')
        refs(pf, sources)

    if data.get('portrait'):
        _validate_image_dict(data['portrait'], 'portrait')

    if not isinstance(data.get('stories'), list) or not data['stories']:
        raise ValueError('至少需要一个有依据的故事')

    for key, _, _, _ in SECTIONS:
        items = data.get(key, [])
        if not isinstance(items, list):
            raise ValueError(key + '必须是数组')
        for item in items:
            for field in ('title', 'body'):
                require_text(item, field)
            if 'lead' in item and item['lead'] is not None:
                require_text(item, 'lead')
            if 'layout' in item and item['layout'] not in LAYOUTS:
                raise ValueError('layout无效：' + str(item['layout']))
            refs(item, sources)
            if item.get('image'):
                _validate_image_dict(item['image'], item['title'])
            for g in item.get('gallery', []):
                _validate_image_dict(g, item['title'] + '.gallery')
            for moment in item.get('moments', []):
                require_text(moment, 'label')
                require_text(moment, 'date_label')
                refs(moment, sources)
            if item.get('quote'):
                q = item['quote']
                require_text(q, 'text')
                require_text(q, 'attribution')
                if q.get('confirmed') is not True:
                    raise ValueError('引语必须逐字核对并确认；拟写文案请放body')
                refs(q, sources)

    for row in data.get('coverage', []):
        require_text(row, 'domain')
        if row.get('status') not in ('checked', 'partial', 'unavailable', 'excluded'):
            raise ValueError('coverage.status无效')
    return sources


def select(data: dict, audience: str):
    sources = validate(data)
    if audience == 'private':
        return data, sources

    meta = data.get('sharing', {})
    if meta.get('approved') is not True:
        raise ValueError('分享版需要明确选择公开范围并设置sharing.approved=true')

    selected = {k: data[k] for k in ('schema_version', 'year', 'as_of', 'timezone')}
    selected['demo'] = data.get('demo') is True
    for key in ('owner', 'title', 'subtitle', 'opening', 'closing'):
        selected[key] = require_text(meta, key)
    if meta.get('cover_kicker'):
        selected['cover_kicker'] = require_text(meta, 'cover_kicker')
    if meta.get('masthead'):
        selected['masthead'] = require_text(meta, 'masthead')

    selected['cover_lines'] = [
        {k: cl[k] for k in ('kicker', 'title') if k in cl}
        for cl in data.get('cover_lines', [])
        if cl.get('share') is True
    ]

    used = set()
    selected['profile_facts'] = []
    for pf in data.get('profile_facts', []):
        if pf.get('share') is True:
            pf_ids = refs(pf, sources)
            if any(sources[s].get('share') is not True or sources[s]['basis'] == 'inference' for s in pf_ids):
                raise ValueError('公开人物档案切片引用了私有/待确认依据')
            selected['profile_facts'].append({
                'label': pf['label'],
                'value': pf['value'],
                'source_ids': pf_ids,
            })
            used.update(pf_ids)

    for key, _, _, _ in SECTIONS:
        selected[key] = []
        for item in data.get(key, []):
            if item.get('share') is not True:
                continue
            ids = refs(item, sources)
            for sid in ids:
                if sources[sid].get('share') is not True or sources[sid]['basis'] == 'inference':
                    raise ValueError('公开条目引用了私有/待确认依据：' + sid)
            out = {k: item[k] for k in ('title', 'body', 'kicker', 'layout', 'page_breaks', 'gallery_layout', 'media_page') if k in item}
            if 'lead' in item and item.get('lead_share', True) is True:
                out['lead'] = item['lead']
            out['source_ids'] = ids
            out['moments'] = []
            used.update(ids)
            for m in item.get('moments', []):
                if m.get('share') is True:
                    mids = refs(m, sources)
                    if any(sources[s].get('share') is not True or sources[s]['basis'] == 'inference' for s in mids):
                        raise ValueError('公开节点引用私有/待确认依据')
                    out['moments'].append({k: m[k] for k in ('date_label', 'label', 'detail', 'source_ids') if k in m})
                    used.update(mids)
            q = item.get('quote')
            if q and q.get('share') is True:
                qids = refs(q, sources)
                if any(sources[s].get('share') is not True or sources[s]['basis'] == 'inference' for s in qids):
                    raise ValueError('公开引语引用私有/待确认依据')
                out['quote'] = {k: q[k] for k in ('text', 'attribution', 'confirmed', 'source_ids')}
                used.update(qids)
            image = item.get('image')
            if image and image.get('share') is True:
                out['image'] = {k: image[k] for k in ('path', 'alt', 'caption') if k in image}
            gallery = [
                {k: g[k] for k in ('path', 'alt', 'caption') if k in g}
                for g in item.get('gallery', [])
                if g.get('share') is True
            ]
            if gallery:
                out['gallery'] = gallery
            selected[key].append(out)

    if not selected['stories']:
        raise ValueError('未选定任何公开故事')
    if meta.get('portrait') and meta['portrait'].get('share') is True:
        selected['portrait'] = {k: meta['portrait'][k] for k in ('path', 'alt', 'caption', 'framing') if k in meta['portrait']}
    selected['coverage'] = [
        {k: c[k] for k in ('domain', 'status', 'detail') if k in c}
        for c in data.get('coverage', [])
        if c.get('share') is True
    ]

    # Never copy private locators, queries, source IDs or unselected fields to public HTML.
    clean_sources = {}
    for sid in used:
        source = sources[sid]
        clean = {k: source[k] for k in ('label', 'basis', 'note') if k in source}
        if safe_url(source.get('public_url', '')):
            clean['public_url'] = safe_url(source['public_url'])
        clean_sources[sid] = clean
    return selected, clean_sources


def embed_image(image: dict, media_root) -> str:
    if not media_root:
        raise ValueError('使用图片须显式提供--media-root，不能自动读取其他目录')
    root = Path(media_root).resolve(strict=True)
    source = Path(image['path'])
    p = (source if source.is_absolute() else root / source).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError('图片超出本次选定媒体目录')
    if p.stat().st_size > 5 * 1024 * 1024:
        raise ValueError('单张图片限5MiB，请先生成适当尺寸副本')
    raw = p.read_bytes()
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        mime = 'image/png'
    elif raw.startswith(b'\xff\xd8\xff'):
        mime = 'image/jpeg'
    elif raw[:4] == b'RIFF' and raw[8:12] == b'WEBP':
        mime = 'image/webp'
    else:
        raise ValueError('仅接受PNG/JPEG/WebP，不加载SVG、远程图片或主动内容')
    require_text(image, 'alt')
    return 'data:' + mime + ';base64,' + base64.b64encode(raw).decode('ascii')


def _render_figure(image: dict, media_root, extra_cls: str = 'media-plate') -> str:
    url = embed_image(image, media_root)
    cap = f'<figcaption><span class="cap-dot" aria-hidden="true"></span>{esc(image["caption"])}</figcaption>' if image.get('caption') else ''
    return f'<figure class="{extra_cls}"><div class="plate-frame"><img src="{url}" alt="{esc(image["alt"])}" loading="lazy"></div>{cap}</figure>'


def render(data: dict, audience: str = 'private', media_root=None):
    d, sources = select(data, audience)
    headings, content, md = [], [], []
    md += [
        f"# {d['year']} · {d['title']}",
        '',
        d['subtitle'],
        '',
        f"{d['owner']}｜截至 {d['as_of']}（{d['timezone']}）",
        '',
    ]
    if d.get('demo'):
        md.insert(0, '> 合成演示：人物、事件、来源与引语均为虚构，非真实年度回顾。\n')

    if d.get('profile_facts'):
        md += ['## 人物档案', '']
        for pf in d['profile_facts']:
            md += [f"- **{pf['label']}**：{pf['value']}"]
        md += ['']

    md += ['## 卷首', '', d['opening'], '']

    for key, title, anchor, en_label in SECTIONS:
        items = d.get(key, [])
        if not items:
            continue
        headings.append(f'<a href="#{anchor}">{esc(title)}</a>')
        md += ['## ' + title, '']
        cards = []
        for i, item in enumerate(items):
            evidence = []
            linked_ids = list(item['source_ids'])
            for m in item.get('moments', []):
                linked_ids.extend(m['source_ids'])
            if item.get('quote'):
                linked_ids.extend(item['quote']['source_ids'])
            dedup_ids = list(dict.fromkeys(linked_ids))
            for sid in dedup_ids:
                s = sources[sid]
                loc = safe_url(s.get('public_url', ''))
                location = (loc if audience == 'shared' else str(s.get('locator', loc)))
                extra = '<p class="ev-loc">' + esc(location) + '</p>' if location else ''
                evidence.append(
                    f'<li><div class="ev-head"><strong>{esc(s["label"])}</strong>'
                    f'<span class="basis">{esc(BASIS[s["basis"]])}</span></div>'
                    f'{extra}{paragraphs(s.get("note", ""))}</li>'
                )

            timeline = ''.join(
                f'<li><time>{esc(m["date_label"])}</time>'
                f'<div><b>{esc(m["label"])}</b>{paragraphs(m.get("detail", ""))}</div></li>'
                for m in item.get('moments', [])
            )
            q = item.get('quote')
            quote = (
                f'<blockquote class="pull-quote"><p>{esc(q["text"])}</p>'
                f'<cite>— {esc(q["attribution"])}</cite></blockquote>'
                if q else ''
            )

            image = item.get('image')
            picture = _render_figure(image, media_root) if image else ''

            gallery_items = item.get('gallery', [])
            gallery_html = ''
            if gallery_items:
                g_cols = 'cols-3' if len(gallery_items) >= 3 else 'cols-2'
                plates = ''.join(_render_figure(g, media_root, 'gallery-item') for g in gallery_items)
                gallery_html = f'<div class="gallery-grid {g_cols}">{plates}</div>'

            lead_html = f'<p class="story-lead">{esc(item["lead"])}</p>' if item.get('lead') else ''
            eyebrow_html = f'<p class="eyebrow">{esc(item["kicker"])}</p>' if item.get('kicker') else ''
            timeline_html = f'<ol class="timeline">{timeline}</ol>' if timeline else ''
            evidence_html = (
                f'<details class="evidence"><summary>翻看这段故事的依据（{len(dedup_ids)} 项档案）</summary>'
                f'<ul>{"".join(evidence)}</ul></details>'
            )

            if key == 'stories':
                layout = item.get('layout') or ('lead' if i == 0 else ('split' if (image and not gallery_items and i % 2 == 1) else 'standard'))
                head_html = (
                    f'<div class="story-head"><span class="folio">{i+1:02d}</span>'
                    f'<div class="story-titles">{eyebrow_html}<h3>{esc(item["title"])}</h3>{lead_html}</div></div>'
                )
                if layout == 'split' and picture:
                    body_zone = (
                        f'<div class="split-body">'
                        f'<div class="prose prose-single">{paragraphs(item["body"])}</div>'
                        f'<aside class="split-aside">{picture}{quote}</aside>'
                        f'</div>'
                        f'{gallery_html}{timeline_html}{evidence_html}'
                    )
                else:
                    body_zone = (
                        f'{picture}{gallery_html}'
                        f'<div class="prose">{paragraphs(item["body"])}</div>'
                        f'{quote}{timeline_html}{evidence_html}'
                    )
                cards.append(f'<article id="{key}-{i+1}" class="feature layout-{layout}">{head_html}{body_zone}</article>')
            else:
                card_cls = 'note-card' if key == 'unfinished' else 'small-card'
                cards.append(
                    f'<article id="{key}-{i+1}" class="{card_cls}">'
                    f'<div class="story-head"><span class="folio">{i+1:02d}</span>'
                    f'<div class="story-titles">{eyebrow_html}<h3>{esc(item["title"])}</h3>{lead_html}</div></div>'
                    f'{picture}{gallery_html}<div class="prose">{paragraphs(item["body"])}</div>'
                    f'{quote}{timeline_html}{evidence_html}</article>'
                )

            md += ['### ' + item['title'], '']
            if item.get('lead'):
                md += ['*' + item['lead'] + '*', '']
            md += [item['body'], '']
            if q:
                md += ['> ' + q['text'] + ' — ' + q['attribution'], '']
            for m in item.get('moments', []):
                md += ['- ' + m['date_label'] + ' · ' + m['label'] + ('：' + m['detail'] if m.get('detail') else '')]
            if image:
                md += ['', '图像：' + image['alt'] + '（嵌入图片见网页）']
            for g in gallery_items:
                md += ['', '画廊图像：' + g['alt'] + '（嵌入图片见网页）']
            md += ['', '依据：' + '；'.join(sources[s]['label'] + '（' + BASIS[sources[s]['basis']] + '）' for s in dedup_ids), '']
            if audience == 'private':
                md += ['  ' + sources[s].get('locator', '') for s in dedup_ids if sources[s].get('locator')]

        cls = 'features' if key == 'stories' else ('unfinished-grid' if key == 'unfinished' else 'cards')
        content.append(
            f'<section id="{anchor}" class="mag-section" aria-labelledby="{anchor}-title">'
            f'<div class="section-heading"><h2 id="{anchor}-title">{esc(title)}</h2>'
            f'<p class="eyebrow">{esc(en_label)}</p></div>'
            f'<div class="{cls}">{"".join(cards)}</div></section>'
        )

    coverage = []
    status = {'checked': '已查阅', 'partial': '部分覆盖', 'unavailable': '未能访问', 'excluded': '未纳入'}
    for c in d.get('coverage', []):
        coverage.append(
            f'<li><div class="cov-top"><b>{esc(c["domain"])}</b>'
            f'<span class="cov-badge cov-{esc(c["status"])}">{status[c["status"]]}</span></div>'
            f'<p>{esc(c.get("detail", ""))}</p></li>'
        )
    if coverage:
        content.append(
            '<details class="coverage"><summary>附录：本期特刊的资料覆盖与核查边界</summary>'
            '<p class="cov-intro">数字足迹只照亮被记录下来的片段；未被记录的日常与生活，同样真实存在。</p>'
            '<ul>' + ''.join(coverage) + '</ul></details>'
        )
        md += ['## 资料覆盖', ''] + [f'- {c["domain"]}：{status[c["status"]]}。{c.get("detail", "")}' for c in d['coverage']] + ['']

    md += ['## 留给这一年的话', '', d['closing'], '']
    notice = (
        '合成演示 · 人物与事件均为虚构'
        if d.get('demo')
        else ('私藏典藏版 · 含原始资料依据，仅供本人阅览' if audience == 'private' else '公开分享版 · 仅含本人审定公开的章节')
    )
    portrait = d.get('portrait')
    portrait_html = (
        ('<img src="' + embed_image(portrait, media_root) + '" alt="' + esc(portrait['alt']) + '">')
        if portrait
        else '<div class="portrait-fallback"><span>' + esc(d['owner']) + '</span></div>'
    )
    contents = ''.join(
        f'<li><a href="#stories-{i+1}"><span class="toc-num">{i+1:02d}</span>'
        f'<div>' + (f'<em class="toc-kicker">{esc(item["kicker"])}</em>' if item.get('kicker') else '')
        + f'<b>{esc(item["title"])}</b></div></a></li>'
        for i, item in enumerate(d['stories'])
    )

    cover_lines_html = ''
    if d.get('cover_lines'):
        teasers = ''.join(
            '<div class="teaser">'
            + (f'<span>{esc(cl["kicker"])}</span>' if cl.get('kicker') else '')
            + f'<b>{esc(cl["title"])}</b></div>'
            for cl in d['cover_lines'][:3]
        )
        cover_lines_html = f'<div class="cover-teasers">{teasers}</div>'

    dossier_html = ''
    if d.get('profile_facts'):
        cells = ''.join(
            f'<div class="dossier-cell"><dt>{esc(pf["label"])}</dt><dd>{esc(pf["value"])}</dd></div>'
            for pf in d['profile_facts']
        )
        dossier_html = f'<dl class="profile-dossier" aria-label="人物年度坐标">{cells}</dl>'

    values = dict(
        PORTRAITCLASS=" photo-full" if portrait and portrait.get("framing")=="full_bleed" else "",
        PORTRAIT=portrait_html,
        PORTRAITNOTE=esc(portrait.get('caption', '')) if portrait else '无本人照片时采用姓名字版呈现，不生成身份替身。',
        CONTENTS=contents,
        COVERLINES=cover_lines_html,
        DOSSIER=dossier_html,
        MASTHEAD=esc(d.get('masthead', 'ANNUAL')),
        COVERKICKER=esc(d.get('cover_kicker', 'PERSON OF THE YEAR · 年度人物')),
        TITLE=esc(d['title']),
        OWNER=esc(d['owner']),
        YEAR=str(d['year']),
        SUBTITLE=esc(d['subtitle']),
        OPENING=paragraphs(d['opening']),
        CLOSING=paragraphs(d['closing']),
        ASOF=esc(d['as_of']),
        TIMEZONE=esc(d['timezone']),
        NOTICE=esc(notice),
        NAV=''.join(headings),
        CONTENT=''.join(content),
        LANG='zh-CN',
    )
    template = (ROOT / 'assets/issue-template.html').read_text(encoding='utf8')
    result = re.sub(r'@@([A-Z]+)@@', lambda m: values[m[1]], template)
    return result, '\n'.join(md)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--audience', choices=['private', 'shared'], default='private')
    parser.add_argument('--media-root', type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf8'))
    document, markdown = render(data, args.audience, args.media_root)
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ('index.html', 'review.md'):
        if (args.output / name).exists():
            raise ValueError('输出已存在，请选择新版本目录：' + str(args.output / name))
    (args.output / 'index.html').write_text(document, encoding='utf8')
    (args.output / 'review.md').write_text(markdown, encoding='utf8')
    print('Generated ' + str(args.output / 'index.html'))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as e:
        raise SystemExit('无法生成：' + str(e))
