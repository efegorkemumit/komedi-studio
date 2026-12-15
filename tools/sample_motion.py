"""Create time-labelled reference strips for mouth, gesture and reaction review."""
from pathlib import Path
import json
import cv2
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
entries = json.loads((ROOT/'analysis/references/index.json').read_text(encoding='utf8'))
for entry, starts in zip(entries, [[4.5, 25, 54], [19, 44, 98]]):
    cap = cv2.VideoCapture(entry['source'])
    dest = Path(entry['folder'])
    for start in starts:
        sheet = Image.new('RGB', (960, 468), '#17191c')
        for idx in range(12):
            t = start + idx / 6
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if not ok:
                continue
            x, y = (idx % 6)*160, (idx // 6)*234
            # Crop around the occupied middle of each portrait for readable acting.
            crop = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).crop((0, 230, 720, 1160))
            crop.thumbnail((156, 410))
            sheet.paste(crop, (x+2, y+24))
            ImageDraw.Draw(sheet).text((x+5, y+5), f'{t:.3f}s', fill='white')
        sheet.save(dest/f'motion-{start:05.1f}.jpg', quality=96)
    cap.release()
