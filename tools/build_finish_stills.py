"""Create source/v3/v4 still comparisons from decoded videos, without altering artwork."""
import json,cv2
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
CASES=[('spiky',1,4.5,(180,310,620,800)),('thinking',2,45.5,(130,235,610,735)),('laugh',2,57.5,(125,225,625,740)),('bed',2,75.5,(0,340,720,760)),('worry',2,95.5,(0,320,720,790))]

def main():
 out=ROOT/'analysis/finish-v4';font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17);records=[]
 for key,n,t,box in CASES:
  name=f'reference-{n:02}';data=json.loads((ROOT/'projects'/name/'project.json').read_text(encoding='utf8'));paths=[data['source'],out/'baseline-v3'/name/'film.mp4',ROOT/'outputs'/name/'film.mp4']
  full=Image.new('RGB',(1080,680),'#18201b');detail=Image.new('RGB',(1260,500),'#18201b')
  for col,(label,file) in enumerate(zip(['KAYNAK','V3','V4'],paths)):
   cap=cv2.VideoCapture(str(file));cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*30));ok,frame=cap.read();cap.release();assert ok
   im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((720,1280),Image.Resampling.LANCZOS)
   full.paste(im.resize((360,640)),(col*360,40));ImageDraw.Draw(full).text((col*360+10,10),f'{label} / {t:.1f}s',font=font,fill='#e5bc72')
   crop=im.crop(box);crop.thumbnail((415,455));detail.paste(crop,(col*420,40));ImageDraw.Draw(detail).text((col*420+10,10),label,font=font,fill='#e5bc72')
  full.save(out/f'{key}-compare.jpg',quality=96);detail.save(out/f'{key}-detail.jpg',quality=96);records.append({'project':name,'time':t,'crop':box,'columns':['source','v3','v4']})
 (out/'stills.json').write_text(json.dumps(records,indent=2));print(len(records),'decoded still comparisons')
if __name__=='__main__':main()
