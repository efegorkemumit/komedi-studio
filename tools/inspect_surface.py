"""Aligned source / saved v6 / v7 face and hand crops; final media by default."""
import argparse,base64,io
import cv2
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,browser_session,load_project,read,write

CASES=[
 {'id':'spiky','ref':1,'time':5,'box':[190,325,610,800]},
 {'id':'elder','ref':1,'time':16,'box':[165,480,555,840]},
 {'id':'youth','ref':1,'time':12,'box':[390,500,660,810]},
 {'id':'narrator','ref':2,'time':47.3,'box':[130,260,620,700]},
 {'id':'doctor','ref':2,'time':56.3,'box':[140,250,645,730]},
 {'id':'blond','ref':2,'time':75.5,'box':[320,340,680,720]},
 {'id':'girl','ref':2,'time':22,'box':[115,440,340,810]},
 {'id':'grandfather','ref':2,'time':8.2,'box':[40,290,590,760]},
 {'id':'mother','ref':2,'time':4.9,'box':[205,660,415,907],'source_box':[240,535,425,735]},
 {'id':'point-hand','ref':1,'time':5,'box':[185,470,305,620]},
 {'id':'pinch-hand','ref':2,'time':91.2,'box':[384,450,505,580]},
 {'id':'grip-hand','ref':2,'time':56.3,'box':[555,530,705,735]},
 {'id':'cup-hand','ref':1,'time':54.1,'box':[30,745,140,880]},
 {'id':'tap-hands','ref':2,'time':47.3333333333,'box':[250,735,470,890]},
]

def frame(path,time):
 cap=cv2.VideoCapture(str(path));cap.set(cv2.CAP_PROP_POS_FRAMES,round(time*30));ok,im=cap.read();cap.release();assert ok,(str(path),time)
 return Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).resize((720,1280))

def main():
 a=argparse.ArgumentParser();a.add_argument('--preview',action='store_true');args=a.parse_args()
 folder=ROOT/'analysis/surface-v7';session=browser_session() if args.preview else None
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
 try:
  for c in CASES:
   name=f"reference-{c['ref']:02}";d,out=load_project(name);t=c['time']
   if session:
    session[2].evaluate('([d,m])=>loadProject(d,m)',[d,read(out/'mouth.json')]);raw=session[2].evaluate('f=>drawFrame(f)',round(t*30))
    current=Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB').resize((720,1280))
   else:current=frame(out/'film.mp4',t)
   sheet=Image.new('RGB',(1080,450),'#18201b');dr=ImageDraw.Draw(sheet)
   for i,(label,im) in enumerate([('SOURCE',frame(d['source'],t)),('V6',frame(folder/'baseline-v6'/name/'film.mp4',t)),('V7 PREVIEW' if session else 'V7 FINAL MP4',current)]):
    crop=im.crop(c.get('source_box',c['box']) if i==0 else c['box']);scale=min(352/crop.width,410/crop.height);crop=crop.resize((round(crop.width*scale),round(crop.height*scale)),Image.Resampling.LANCZOS);sheet.paste(crop,(i*360+(352-crop.width)//2,35));dr.text((i*360+8,7),f'{label} {t:.3f}s',font=font,fill='#e6c581')
   sheet.save(folder/f"{c['id']}-{'preview' if session else 'final'}.jpg",quality=97)
  write(folder/'windows.json',CASES);print(folder,flush=True)
 finally:
  if session:session[1].close();session[0].stop();session[3].shutdown();session[3].server_close()

if __name__=='__main__':main()
