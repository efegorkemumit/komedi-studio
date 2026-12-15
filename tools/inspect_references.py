"""Inspect user-supplied comedy references without modifying the originals."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis' / 'references'
SOURCES = ROOT / 'references'

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, encoding='utf8')

def inspect():
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    OUT.mkdir(parents=True, exist_ok=True)
    videos = [SOURCES / f'reference-{number:02}.mp4' for number in (1,2)]
    results = []
    for number, src in enumerate(videos, 1):
        dest = OUT / f'ref{number:02}'
        dest.mkdir(exist_ok=True)
        data = json.loads(run('ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(src)).stdout)
        duration = float(data['format']['duration'])
        data['source'] = str(src)
        (dest / 'metadata.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
        capture = cv2.VideoCapture(str(src))
        times = list(range(0, int(duration), 5)) + [round(duration - .3, 2)]
        tiles = []
        for idx, t in enumerate(times):
            capture.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = capture.read()
            if not ok:
                continue
            im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            im.save(dest / f'frame-{t:06.2f}.jpg', quality=92)
            im.thumbnail((216, 384))
            tile = Image.new('RGB', (232, 416), '#202328')
            tile.paste(im, ((232-im.width)//2, 26))
            ImageDraw.Draw(tile).text((8, 6), f'Ref {number} | {t:.2f} s', fill='white')
            tiles.append(tile)
        capture.release()
        for page, offset in enumerate(range(0, len(tiles), 12), 1):
            subset = tiles[offset:offset+12]
            sheet = Image.new('RGB', (232 * 4, 416 * ((len(subset)+3)//4)), '#111111')
            for idx, tile in enumerate(subset):
                sheet.paste(tile, ((idx%4)*232, (idx//4)*416))
            sheet.save(dest / f'contact-{page}.jpg', quality=94)
        run('ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vn', '-ac', '1', '-ar', '16000', str(dest / 'speech.wav'))
        results.append({'reference': number, 'source': str(src), 'duration': duration, 'folder': str(dest), 'sample_times': times})
    (OUT / 'index.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(results, ensure_ascii=True, indent=2))

def transcribe():
    runtime = json.loads((ROOT/'runtime.local.json').read_text(encoding='utf8'))['asr']
    sys.path.insert(0, runtime['deps'])
    from faster_whisper import WhisperModel
    model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=6, download_root=runtime['models'], local_files_only=True)
    for entry in json.loads((OUT / 'index.json').read_text(encoding='utf8')):
        dest = Path(entry['folder'])
        segments, info = model.transcribe(str(dest / 'speech.wav'), language='tr', beam_size=5, word_timestamps=True, condition_on_previous_text=False)
        rows = []
        for seg in segments:
            row = {'start': seg.start, 'end': seg.end, 'text': seg.text, 'avg_logprob': seg.avg_logprob, 'words': [{'start': w.start, 'end': w.end, 'word': w.word, 'probability': w.probability} for w in (seg.words or [])]}
            rows.append(row)
            print(f"ref{entry['reference']:02} {seg.start:6.2f}-{seg.end:6.2f} {seg.text}", flush=True)
        (dest / 'transcript.json').write_text(json.dumps({'method':'local faster-whisper small; automatic transcript, not a human listening review', 'language':info.language,'segments':rows}, ensure_ascii=False, indent=2), encoding='utf8')
        (dest / 'transcript.txt').write_text('\n'.join(f"[{r['start']:.2f}-{r['end']:.2f}] {r['text']}" for r in rows), encoding='utf8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--transcribe', action='store_true')
    args = parser.parse_args()
    transcribe() if args.transcribe else inspect()
