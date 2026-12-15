"""Inspect action phases against source at exact timestamps; preview or decoded final frames."""
import argparse,base64,io,json,math
from pathlib import Path
import cv2
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,browser_session,load_project,read
WINDOWS=[
 {'id':'car','ref':1,'times':[49.5,50.5,51.8,53.7,54.1,56.3],'box':[0,80,720,1200]},
 {'id':'hands','ref':2,'times':[47.1,47.3,47.433333,47.6,47.733333,48.2,48.333333,50.1],'box':[190,690,560,1030]},
 {'id':'chop','ref':2,'times':[94.3,94.4,94.5,94.666667,94.833333,95,95.166667,96.5],'box':[90,0,720,400]},
 {'id':'pinch','ref':2,'times':[90.4,90.53,90.67,90.8,91.2,92.4],'box':[110,380,520,870]},
 {'id':'pen','ref':2,'times':[55.7,56.3,57,57.6,58.1,59.5],'box':[110,260,720,900]},
 {'id':'patient','ref':2,'times':[73,75.5,90.5,94,95.5,99],'box':[200,360,720,1000]},
]

def read_frame(cap,t):
 cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*30));ok,f=cap.read();assert ok,t
 return Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)).resize((720,1280))

def main():
 a=argparse.ArgumentParser();a.add_argument('--preview',action='store_true');a.add_argument('--revision',choices=['v5','v6','v7'],default='v7');args=a.parse_args();out=ROOT/{'v7':'analysis/surface-v7','v6':'analysis/faces-v6','v5':'analysis/actions-v5'}[args.revision];out.mkdir(exist_ok=True)
 session=browser_session() if args.preview else None
 try:
  for window in WINDOWS:
   name=f"reference-{window['ref']:02}";data,folder=load_project(name);source=cv2.VideoCapture(data['source']);final=None if args.preview else cv2.VideoCapture(str(folder/'film.mp4'))
   if session:session[2].evaluate('([d,m])=>loadProject(d,m)',[data,read(folder/'mouth.json')])
   sheet=Image.new('RGB',(len(window['times'])*210,610),'#18201b');draw=ImageDraw.Draw(sheet)
   for i,t in enumerate(window['times']):
    before=read_frame(source,t)
    after=Image.open(io.BytesIO(base64.b64decode(session[2].evaluate('f=>drawFrame(f)',round(t*30))))).convert('RGB').resize((720,1280)) if session else read_frame(final,t)
    for row,(label,im) in enumerate([('SOURCE',before),('PREVIEW' if session else 'FINAL MP4',after)]):
     crop=im.crop(window['box']);crop.thumbnail((204,260));x=i*210;y=row*305;sheet.paste(crop,(x+3,y+40));draw.text((x+4,y+4),f'{label} {t:.3f}s',fill='#e5bc72')
   sheet.save(out/f"{window['id']}-{'preview' if session else 'final'}.jpg",quality=96);source.release()
   if final:final.release()
  (out/('action-windows.json' if args.revision!='v5' else 'windows.json')).write_text(json.dumps(WINDOWS,indent=2));print(out)
 finally:
  if session:session[1].close();session[0].stop();session[3].shutdown();session[3].server_close()
if __name__=='__main__':main()
