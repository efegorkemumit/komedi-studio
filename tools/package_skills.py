"""Create portable skill archives without installation pointers or local backups."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT / 'skills' / 'komedi-studio'
    files = sorted(p for p in source.rglob('*') if p.is_file() and p.suffix in {'.md', '.yaml', '.json'} and p.name != 'project.location.json')
    dest = ROOT / 'dist'
    dest.mkdir(exist_ok=True)
    for platform in ('codex', 'claude'):
        archive = dest / f'komedi-studio-{platform}-skill.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in files:
                z.write(p, p.relative_to(source.parent).as_posix())
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            for p in files:
                assert z.read(p.relative_to(source.parent).as_posix()) == p.read_bytes()
        print(archive.name, len(files))


if __name__ == '__main__':
    main()
