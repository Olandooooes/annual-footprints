#!/usr/bin/env python3
"""Package only portable skill resources. No personal issue or original media directory."""
import argparse
import hashlib
from pathlib import Path
import zipfile

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    repo=Path(__file__).resolve().parent.parent;source=repo/'annual-footprints';version=(repo/'VERSION').read_text().strip()
    exact={'SKILL.md','LICENSE','agents/openai.yaml','assets/issue-template.html','assets/demo-issue.json','assets/demo-en.json','assets/paged.css','assets/language-switch.js'}
    files=[]
    for path in source.rglob('*'):
        if not path.is_file():continue
        rel=path.relative_to(source).as_posix()
        allowed=rel in exact or (path.parent.name=='references' and path.suffix=='.md') or (path.parent.name=='scripts' and path.suffix=='.py')
        if not allowed:continue
        if path.is_symlink():raise SystemExit('Refusing symlink in release: '+rel)
        files.append(path)
    if not (source/'SKILL.md').is_file():raise SystemExit('Missing skill entrypoint')
    args.output.mkdir(parents=True,exist_ok=True);archive=args.output/('annual-footprints-v'+version+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(files):
            entry=zipfile.ZipInfo('annual-footprints/'+path.relative_to(source).as_posix(),(2026,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100644<<16;bundle.writestr(entry,path.read_bytes())
    checksum=hashlib.sha256(archive.read_bytes()).hexdigest();(args.output/'SHA256SUMS').write_text(checksum+'  '+archive.name+'\n')
    print(str(archive));print(str(len(files))+' portable files; sha256 '+checksum)
if __name__=='__main__':main()
