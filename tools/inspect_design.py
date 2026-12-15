"""Preserve v2; inspect source proportions and candidate mouth regions without reusing artwork."""
from pathlib import Path
import json,shutil
import cv2,numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
def red_mask(bgr):
 b,g,r=cv2.split(bgr.astype(np.float32))
 return ((r>g*1.55+8)&(r>b*1.6+8)&(g<108)&(r>35)&(r<185)).astype('uint8')*255
def main():
 out=ROOT/'analysis/design-v3';out.mkdir(parents=True,exist_ok=True)
 for n in [1,2]:
  name=f'reference-{n:02}';d=json.loads((ROOT/'projects'/name/'project.json').read_text(encoding='utf8'))
  backup=out/'baseline-v2'/name;backup.mkdir(parents=True,exist_ok=True)
  for src in [ROOT/'outputs'/name/'film.mp4',ROOT/'outputs'/name/'mouth.json',ROOT/'projects'/name/'project.json',ROOT/'engine/studio.js']:
   if not (backup/src.name).exists():shutil.copy2(src,backup/src.name)
  cap=cv2.VideoCapture(d['source']);candidates=[]
  for j,s in enumerate(d['shots']):
   # Choose strongest red mouth frame near the middle, avoiding closed-frame annotation.
   best=None
   for t in np.linspace(s['start']+.1,s['end']-.1,7):
    cap.set(cv2.CAP_PROP_POS_MSEC,float(t)*1000);ok,f=cap.read()
    if not ok:continue
    f=cv2.resize(f,(720,1280));mask=red_mask(f);num,lab,stats,cent=cv2.connectedComponentsWithStats(mask)
    boxes=[]
    for k,(x,y,w,h,area) in enumerate(stats[1:],1):
     if 10<area<9000 and 7<w<160 and 3<h<100 and y>300 and y<1120:
      boxes.append([int(x),int(y),int(w),int(h),int(area)])
    score=sum(x[4] for x in boxes)
    if best is None or score>best[0]:best=(score,t,f,boxes)
   _,t,f,boxes=best;im=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB));dr=ImageDraw.Draw(im)
   for k,(x,y,w,h,area) in enumerate(boxes):
    dr.rectangle((x-5,y-5,x+w+5,y+h+5),outline='#ff00ff',width=2);dr.text((x,y-18),str(k),fill='#ff00ff')
   dr.text((10,10),f'{j} {s["id"]} {t:.3f}s',fill='black');im.save(out/f'ref{n}-shot-{j:02}.jpg')
   candidates.append({'shot':s['id'],'start':s['start'],'end':s['end'],'time':float(t),'boxes':boxes})
  cap.release()
  (out/f'reference-{n:02}-candidates.json').write_text(json.dumps(candidates,indent=2),encoding='utf8')
  for group in range((len(candidates)+7)//8):
   sheet=Image.new('RGB',(4*250,2*470),'#18201b');draw=ImageDraw.Draw(sheet)
   for i,c in enumerate(candidates[group*8:group*8+8]):
    j=group*8+i;im=Image.open(out/f'ref{n}-shot-{j:02}.jpg');im.thumbnail((246,438));x=i%4*250;y=i//4*470;sheet.paste(im,(x,y+28));draw.text((x+5,y+5),f'{j}: {c["shot"]} {c["time"]:.2f}',fill='white')
   sheet.save(out/f'ref{n}-atlas-{group}.jpg')
 print(out)
if __name__=='__main__':main()
