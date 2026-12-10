#!/usr/bin/env python3
"""Check repository-relative Markdown file/image links (not remote URLs or anchors)."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent

def main():
    errors = []
    count = 0
    for path in ROOT.rglob('*.md'):
        if any(part in {'.git', 'dist', 'work', '__pycache__'} for part in path.relative_to(ROOT).parts):
            continue
        source = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        for match in re.finditer(r'!?\[[^\]\n]*\]\(([^)\n]+)\)', source):
            raw = match.group(1).strip().split(' "', 1)[0].strip('<>')
            link = urlsplit(raw)
            if link.scheme or link.netloc or not link.path:
                continue
            count += 1
            target = (path.parent / unquote(link.path)).resolve()
            if ROOT not in target.parents and target != ROOT:
                errors.append(str(path.relative_to(ROOT)) + ': link escapes repository: ' + raw)
            elif not target.exists():
                errors.append(str(path.relative_to(ROOT)) + ': missing target: ' + raw)
    if errors:
        raise SystemExit('\n'.join(errors))
    print('Checked ' + str(count) + ' local Markdown links; all targets exist. Remote URLs and fragments were not checked.')

if __name__ == '__main__':
    main()
