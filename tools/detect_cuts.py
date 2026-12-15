"""Propose source cuts from adjacent 30 fps frames; visually review before changing project shots."""
import argparse,json
import cv2
import numpy as np
from PIL import Image,ImageDraw
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser();a.add_argument('--project',required=True);a.add_argument('--threshold',type=float,default=13);args=a.parse_args()
    p=json.loads((ROOT/'projects'/args.project/'project.json').read_text(encoding='utf8'));cap=cv2.VideoCapture(p['source'])
    fps=cap.get(cv2.CAP_PROP_FPS);prev=None;cuts=[0];i=0
    while True:
        ok,f=cap.read()
        if not ok:break
        thumb=cv2.resize(f,(90,160))[:125].astype(float)
        if prev is not None and np.mean(np.abs(thumb-prev))>args.threshold:cuts.append(i/fps)
        prev=thumb;i+=1
    cuts=[t for t in cuts if t<p['duration']]+[p['duration']]
    sheet=Image.new('RGB',(900,((len(cuts)-1+4)//5)*340),'#202820');draw=ImageDraw.Draw(sheet)
    for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
        cap.set(cv2.CAP_PROP_POS_MSEC,(a+b)*500);ok,f=cap.read()
        if not ok:raise ValueError('Missing source frame')
        im=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB));im.thumbnail((176,312));x=j%5*180;y=j//5*340;sheet.paste(im,(x,y+25));draw.text((x+2,y+3),f'{a:.2f}-{b:.2f}',fill='white')
    cap.release();out=ROOT/'analysis/motion-v2';out.mkdir(exist_ok=True)
    sheet.save(out/f'{args.project}-cuts.jpg');(out/f'{args.project}-cuts.json').write_text(json.dumps(cuts,indent=2),encoding='utf8');print(cuts)
if __name__=='__main__':main()
