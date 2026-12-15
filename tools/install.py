"""Install the project skill for Codex, Claude Code, or both, preserving differing copies."""
import argparse
import json
from pathlib import Path
import shutil
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('platform',choices=['codex','claude','both']);p.add_argument('--global',dest='global_install',action='store_true');p.add_argument('--update',action='store_true',help='Back up and replace differing installed skill files');a=p.parse_args()
    targets=['codex','claude'] if a.platform=='both' else [a.platform]
    src=ROOT/'skills/komedi-studio'
    for platform in targets:
        base=(Path.home()/('.codex' if platform=='codex' else '.claude')) if a.global_install else (ROOT/('.agents' if platform=='codex' else '.claude'))
        dest=base/'skills/komedi-studio'
        files=[f for f in src.rglob('*') if f.is_file()]
        # Check every existing file before mutating this platform's copy.
        for file in files:
            target=dest/file.relative_to(src)
            if target.exists() and target.read_bytes()!=file.read_bytes() and not a.update:
                raise SystemExit(f'Existing skill differs; compare before updating: {target}')
        backup=base/'skill-backups'/('komedi-studio-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        for file in files:
            target=dest/file.relative_to(src);target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists() and target.read_bytes()!=file.read_bytes():
                saved=backup/file.relative_to(src);saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
            if not target.exists() or a.update:shutil.copyfile(file,target)
        pointer=dest/'project.location.json'
        if not pointer.exists():pointer.write_text(json.dumps({'root':str(ROOT)},indent=2),encoding='utf8')
        print(dest)
if __name__=='__main__':main()
