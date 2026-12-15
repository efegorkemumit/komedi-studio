"""Build an actual-MP4 v6 / v7 close-up reel without replacing prior evidence."""
import hashlib,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,load_project,write

BEATS=[
 ('Sivri saç: ayrı ön tutamlar ve ten',1,4.4,6.4,[180,320,620,820]),
 ('Genç: kıvırcık saç sınırı ve ten',1,11.3,13.3,[390,500,660,810]),
 ('Anlatıcı: saç çizgisi ve ten dokusu',2,47.2333333,49.2333333,[130,260,620,700]),
 ('Doktor: ten rengi ve yumuşak doku',2,56,58,[140,250,710,760]),
 ('Sarışın: ön saç ve tepe kıvrımı',2,73.4,75.7,[320,340,720,790]),
 ('Azıcık: parmak boşlukları ve el hareketi',2,90.4,93.2,[190,420,515,820]),
 ('Azıcık: el yakın planı',2,90.8,93.2,[380,440,510,585])]


def run(args):subprocess.run([str(x) for x in args],check=True,capture_output=True)

def main():
 out=ROOT/'analysis/surface-v7';clips=out/'review-clips';clips.mkdir(exist_ok=True)
 font=ImageFont.truetype('arial.ttf' if Path('C:/Windows/Fonts/arial.ttf').exists() else 'DejaVuSans.ttf',17);records=[]
 for i,(title,n,a,b,box) in enumerate(BEATS):
  name=f'reference-{n:02}';d,folder=load_project(name);old=out/'baseline-v6'/name/'film.mp4';new=folder/'film.mp4'
  start=round(a*30)/30;count=round(b*30)-round(a*30);x,y,x2,y2=box
  header=Image.new('RGB',(864,60),'#172019');draw=ImageDraw.Draw(header)
  draw.text((10,4),f'{title} · {start:.2f}–{b:.2f} s',font=font,fill='#e9c47b')
  for px,label in [(10,'ÖNCE · v6'),(442,'SONRA · v7')]:draw.text((px,34),label,font=font,fill='#f2e9d6')
  h=clips/f'header-{i}.png';header.save(h)
  panels=';'.join(f'[{j}:v]scale=720:1280,crop={x2-x}:{y2-y}:{x}:{y},scale=432:420:force_original_aspect_ratio=decrease,pad=432:420:(ow-iw)/2:(oh-ih)/2:color=0x172019,setsar=1[p{j}]' for j in range(2))
  filt=panels+';[p0][p1]hstack=inputs=2,pad=864:480:0:60[base];[base][2:v]overlay=0:0[v]'
  run(['ffmpeg','-y','-v','error','-ss',start,'-i',old,'-ss',start,'-i',new,'-loop','1','-i',h,'-filter_complex',filt,'-map','[v]','-an','-t',count/30,'-r','30','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',clips/f'beat-{i}.mp4'])
  records.append({'title':title,'reference':n,'start':start,'frames':count,'crop_design_pixels':box,'current_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256(old.read_bytes()).hexdigest()});print(i+1,len(BEATS),flush=True)
 listing=clips/'concat.txt';listing.write_text(''.join(f"file 'beat-{i}.mp4'\n" for i in range(len(BEATS))),encoding='utf8')
 final=out/'surface-review.mp4'
 run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',final])
 run(['ffmpeg','-xerror','-v','error','-i',final,'-f','null','-'])
 run(['ffmpeg','-y','-v','error','-ss','1','-i',final,'-frames:v','1','-update','1',out/'review-poster.jpg'])
 write(out/'review-manifest.json',{'full_decode':True,'columns':['v6','v7'],'beats':records,'human_listening_review':False});print(final)

if __name__=='__main__':main()
