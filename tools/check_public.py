"""Check distributable videos, links and skill archives without the local reference files."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href', 'src', 'poster') and value:
                target = urlsplit(value)
                if not target.scheme and target.path:
                    self.paths.append(unquote(target.path))


def main():
    pages = [ROOT / 'index.html', ROOT / 'engine/index.html']
    for folder in ('docs', 'codex', 'claude'):
        pages.extend((ROOT / folder).glob('*.html'))
    count = 0
    for page in pages:
        links = Links()
        links.feed(page.read_text(encoding='utf8'))
        for rel in links.paths:
            dest = (page.parent / rel).resolve()
            assert dest.is_relative_to(ROOT) and dest.is_file(), (page.name, rel)
            count += 1

    videos = [ROOT / 'outputs' / name / 'film.mp4' for name in
              ('reference-01', 'reference-02', 'language-tr', 'language-en', 'language-de')]
    videos += list((ROOT / 'analysis').glob('*/baseline-*/reference-*/film.mp4'))
    videos.append(ROOT / 'analysis/surface-v7/surface-review.mp4')
    for film in videos:
        info = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(film)
        ]))
        video, = [s for s in info['streams'] if s['codec_type'] == 'video']
        audio = [s for s in info['streams'] if s['codec_type'] == 'audio']
        assert len(audio) == int(film.parent.name.startswith('language-')), film
        if film.parent.parent == ROOT / 'outputs':
            qa = json.loads(film.with_suffix('.qa.json').read_text(encoding='utf8'))
            assert qa['frames'] == int(video['nb_frames']), film
            assert qa['dimensions'] == [video['width'], video['height']], film
            assert qa['renderer_sha256'] == hashlib.sha256((ROOT / 'engine/studio.js').read_bytes()).hexdigest()
            assert qa['sha256'] == hashlib.sha256(film.read_bytes()).hexdigest(), film
    for project in ('reference-01', 'reference-02'):
        track = ROOT / 'outputs' / project / 'audio.m4a'
        samples = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(track),
                                           '-ac', '1', '-ar', '8000', '-f', 's16le', '-'])
        assert samples and not any(samples), track

    source = ROOT / 'skills' / 'komedi-studio'
    expected = {p.relative_to(source.parent).as_posix(): p.read_bytes()
                for p in source.rglob('*') if p.is_file() and p.suffix in ('.md', '.yaml', '.json')
                and p.name != 'project.location.json'}
    for platform in ('codex', 'claude'):
        with ZipFile(ROOT / 'dist' / f'komedi-studio-{platform}-skill.zip') as z:
            assert z.testzip() is None
            assert set(z.namelist()) == set(expected)
            for name, content in expected.items():
                assert z.read(name) == content, name
    print(f'{len(pages)} pages, {count} local links, {len(videos)} videos, 2 skill archives checked')


if __name__ == '__main__':
    main()
