#!/usr/bin/env python3
"""Verify an installed skill from an unrelated working directory using fictional data."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(skill, cwd, *args):
    result = subprocess.run([sys.executable, str(skill/'scripts/render_magazine.py'), *map(str, args)],
                            cwd=str(cwd), capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or result.stdout.strip() or 'Renderer failed')


def verify(skill):
    if sys.version_info < (3, 9):
        raise ValueError('Python 3.9+ required')
    skill = skill.expanduser().resolve()
    for name in ['SKILL.md', 'scripts/render_magazine.py', 'assets/demo-issue.json', 'assets/demo-en.json']:
        if not (skill/name).is_file():
            raise ValueError('Missing installed resource: '+name)
    with tempfile.TemporaryDirectory(prefix='annual-install-check-') as temp:
        work = Path(temp)
        run(skill, work, skill/'assets/demo-issue.json', '--translations', skill/'assets/demo-en.json', '--output', work/'demo')
        # A separate fictional brief proves rendering is not tied to demo content or cwd.
        issue = {
            'schema_version': 1, 'year': 2026, 'as_of': '2026-12-09',
            'timezone': 'Etc/UTC', 'demo': True, 'owner': 'Robin (fictional)',
            'title': 'A year of walking with friends', 'subtitle': 'A fictional installation check.',
            'opening': 'Robin joined a walk with friends. This is a synthetic fixture.',
            'closing': 'Another walk remains an idea for next year.',
            'sources': [{'id': 'brief', 'basis': 'demo', 'label': 'Fictional personal account'}],
            'stories': [{'title': 'A walk together', 'body': 'Robin joined a walk with friends.\n\nThey decided to arrange another walk.', 'source_ids': ['brief']}]
        }
        input_path = work/'own-issue.json'
        input_path.write_text(json.dumps(issue), encoding='utf-8')
        run(skill, work, input_path, '--list-text', work/'text.json')
        inventory = json.loads((work/'text.json').read_text(encoding='utf-8'))
        reference = json.loads((skill/'assets/demo-en.json').read_text(encoding='utf-8'))['text']
        reference.update({
            'Robin (fictional) · 2026 年度人物特刊': 'Robin (fictional) · 2026 Personal Annual',
            'Robin (fictional)的个人年度人物封面': 'Personal annual cover of Robin (fictional)',
            'Robin (fictional) · 年度人物特刊': 'Robin (fictional) · Personal Annual',
            '人物专题': 'Profile',
        })
        missing = []
        for key in inventory['text']:
            if any('\u4e00' <= char <= '\u9fff' for char in key):
                if key not in reference:
                    missing.append(key)
                else:
                    inventory['text'][key] = reference[key]
            else:
                inventory['text'][key] = key
        if missing:
            raise ValueError('Check fixture needs UI translations: '+repr(missing))
        (work/'en.json').write_text(json.dumps(inventory), encoding='utf-8')
        run(skill, work, input_path, '--translations', work/'en.json', '--output', work/'own')
        document = (work/'own/index.html').read_text(encoding='utf-8')
        assert issue['title'] in document and 'data-language="en"' in document
        assert (work/'own/review.md').is_file()
    if (skill/'scripts/collect_sources.py').exists():
        with tempfile.TemporaryDirectory(prefix='annual-intake-check-') as temp:
            result=subprocess.run([sys.executable,str(skill/'scripts/collect_sources.py'),'--workspace',str(Path(temp)/'private'),'doctor','--offline'],capture_output=True,text=True)
            if result.returncode or 'providers' not in json.loads(result.stdout):
                raise ValueError('Packaged collector offline preflight failed')
    print('PASS: installed resources, offline bilingual demo, separate fictional issue and translation export.')
    print('Temporary outputs removed. Host discovery and visual inspection are separate checks.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill', type=Path, required=True, help='Installed annual-footprints directory')
    args = parser.parse_args()
    try:
        verify(args.skill)
    except (ValueError, OSError, AssertionError) as error:
        raise SystemExit('Installation check failed: '+str(error))


if __name__ == '__main__':
    main()
