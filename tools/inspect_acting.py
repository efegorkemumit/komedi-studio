"""Time-matched reference / render evidence for expression, gesture and contact revisions."""
import argparse,json,shutil
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
WINDOWS=[
 {'id':'r1-greeting','ref':1,'times':[.2,1.1,1.9,2.7,3.5,4.0],'src':[0,380,720,1220],'dst':[0,380,720,1220]},
 {'id':'r1-finger','ref':1,'times':[4.33,4.6,4.83,5.13,6.3,8.0],'src':[190,330,640,920],'dst':[190,330,640,920]},
 {'id':'r1-elder','ref':1,'times':[13.3,14.5,15.2,16.0,17.1,18.1],'src':[90,360,650,1130],'dst':[90,360,650,1130]},
 {'id':'r1-point','ref':1,'times':[23.0,25.0,26.5,28.4,30.0,31.2],'src':[0,350,720,1160],'dst':[0,350,720,1160]},
 {'id':'r1-car','ref':1,'times':[49.7,50.6,51.7,53.9,55.1,56.3],'src':[0,450,720,1150],'dst':[0,450,720,1150]},
 {'id':'r2-shoulder','ref':2,'times':[24.4,25.4,26.3,27.2,28.2,29.3],'src':[0,340,720,1200],'dst':[0,340,720,1200]},
 {'id':'r2-deadpan','ref':2,'times':[44.6,45.4,46.4,47.4,48.4,49.5],'src':[130,240,650,1100],'dst':[130,240,650,1100]},
 {'id':'r2-punchline','ref':2,'times':[50.5,51.5,52.5,54.5,56.0,57.2],'src':[0,330,720,1190],'dst':[0,330,720,1190]},
 {'id':'r2-laugh','ref':2,'times':[58.2,59.3,60.3,62.2,64.2,65.4],'src':[0,380,720,1200],'dst':[0,380,720,1200]},
 {'id':'r2-panic','ref':2,'times':[93.6,95.0,96.5,98.1,99.5,100.8],'src':[0,380,720,1240],'dst':[0,380,720,1240]}
]

def frame(cap,t,box):
    cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,im=cap.read()
    if not ok:raise ValueError(f'Missing frame {t}')
    im=cv2.resize(im,(720,1280));return Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).crop(box)

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',action='store_true');p.add_argument('--only');a=p.parse_args()
    out=ROOT/'analysis/motion-v2';out.mkdir(parents=True,exist_ok=True)
    if a.baseline:
        for name in ['reference-01','reference-02']:
            dst=out/'baseline'/name;dst.mkdir(parents=True,exist_ok=True)
            for source in [ROOT/'outputs'/name/'film.mp4',ROOT/'projects'/name/'project.json']:
                if not (dst/source.name).exists():shutil.copy2(source,dst/source.name)
        for name in ['studio.js','index.html']:
            dst=out/'baseline'/name
            if not dst.exists():shutil.copy2(ROOT/'engine'/name,dst)
    for w in WINDOWS:
        if a.only and w['id']!=a.only:continue
        name=f"reference-{w['ref']:02}";data=json.loads((ROOT/'projects'/name/'project.json').read_text(encoding='utf8'))
        source=cv2.VideoCapture(data['source']);dest=cv2.VideoCapture(str(out/'baseline'/name/'film.mp4' if a.baseline else ROOT/'outputs'/name/'film.mp4'))
        sheet=Image.new('RGB',(6*210,2*300+48),'#18201b');draw=ImageDraw.Draw(sheet)
        for row,(cap,box,title) in enumerate([(source,w['src'],'SOURCE'),(dest,w['dst'],'BASELINE' if a.baseline else 'REVISION')]):
            draw.text((8,row*324+2),title,fill='#ebc779')
            for i,t in enumerate(w['times']):
                im=frame(cap,t,box);im.thumbnail((204,272));x=i*210;y=row*324+47
                sheet.paste(im,(x+(210-im.width)//2,y));draw.text((x+8,row*324+27),f'{t:.3f}s',fill='white')
        source.release();dest.release();sheet.save(out/(w['id']+('-before' if a.baseline else '-after')+'.jpg'),quality=95)
    (out/'windows.json').write_text(json.dumps(WINDOWS,indent=2),encoding='utf8')
    print(out)
if __name__=='__main__':main()
