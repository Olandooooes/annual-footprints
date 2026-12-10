#!/usr/bin/env python3
"""Install the skill into an explicitly chosen host directory, preserving old versions."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',required=True,type=Path,help='Host skill directory, not an account or data directory')
    parser.add_argument('--replace',action='store_true',help='Back up an existing skill before installing')
    args=parser.parse_args()
    source=Path(__file__).resolve().parent.parent/'annual-footprints'
    if not (source/'SKILL.md').is_file():raise SystemExit('Missing annual-footprints/SKILL.md')
    target=args.target.expanduser().resolve()
    destination=target/source.name
    resolved=destination.resolve()
    if resolved == source or source in resolved.parents or resolved in source.parents:
        raise SystemExit('Install target overlaps skill source. Choose a separate host skill directory.')
    target.mkdir(parents=True,exist_ok=True)
    if destination.exists() or destination.is_symlink():
        if not args.replace:raise SystemExit('Skill already exists. Use --replace to back it up first.')
        folder=target/'.backups';folder.mkdir(exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup=folder/(source.name+'-'+stamp)
        shutil.move(str(destination),str(backup));print('Previous version preserved at '+str(backup))
    try:shutil.copytree(source,destination,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
    except Exception:
        if destination.exists():shutil.rmtree(destination)
        if 'backup' in locals():shutil.move(str(backup),str(destination))
        raise
    print('Installed '+str(destination))
    print('Invoke with $annual-footprints in a host that supports skill discovery.')
if __name__=='__main__':main()
