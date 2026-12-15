"""Build an actual-MP4 source / v5 / v6 close-up reel without replacing prior evidence."""
import hashlib,json,subprocess
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,load_project,write

BEATS=[
 ('Sivri saç: yüz ve işaret parmağı',1,4.4,6.4,[180,320,620,820]),
 ('İhtiyar: göz, burun ve şapka',1,14.8,17,[165,470,555,850]),
 ('Genç: saç, çene ve burun',1,11.3,13.3,[390,500,660,810]),
 ('Anlatıcı: göz kapağı ve kaş',2,47.2333333,49.2333333,[130,260,620,700]),
 ('Doktor: yüz, gözlük ve kalem tutuşu',2,56,58,[140,250,710,760]),
 ('Hasta: göz yönü ve yüz hattı',2,73.4,75.7,[320,340,720,790]),
 ('Genç kız: saç, kirpik ve yüz ölçeği',2,21.2,23.2,[110,440,345,820]),
 ('Dede: gözlük, yan saç ve bıyık',2,7.8,8.9666667,[40,280,590,770]),
 ('Azıcık işareti: katlanan parmaklar',2,90.4,93.2,[190,420,515,820]),
 ('Dua: avuç ve parmak boğumları',1,53.7,55.7,[0,500,720,1035])]

def run(args):subprocess.run([str(x) for x in args],check=True,capture_output=True)

def main():
 out=ROOT/'analysis/faces-v6';clips=out/'review-clips';clips.mkdir(exist_ok=True)
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17);records=[]
 for i,(title,n,a,b,box) in enumerate(BEATS):
  name=f'reference-{n:02}';d,folder=load_project(name);old=out/'baseline-v5'/name/'film.mp4';new=folder/'film.mp4'
  start=round(a*30)/30;count=round(b*30)-round(a*30);x,y,x2,y2=box
  header=Image.new('RGB',(864,60),'#172019');draw=ImageDraw.Draw(header)
  draw.text((10,4),f'{title} · {start:.2f}–{b:.2f} s',font=font,fill='#e9c47b')
  for px,label in [(10,'KAYNAK'),(298,'ÖNCE · v5'),(586,'SONRA · v6')]:draw.text((px,34),label,font=font,fill='#f2e9d6')
  h=clips/f'header-{i}.png';header.save(h)
  panels=';'.join(f'[{j}:v]scale=720:1280,crop={x2-x}:{y2-y}:{x}:{y},scale=288:420:force_original_aspect_ratio=decrease,pad=288:420:(ow-iw)/2:(oh-ih)/2:color=0x172019,setsar=1[p{j}]' for j in range(3))
  filt=panels+';[p0][p1][p2]hstack=inputs=3,pad=864:480:0:60[base];[base][3:v]overlay=0:0[v]'
  run(['ffmpeg','-y','-v','error','-ss',start,'-i',d['source'],'-ss',start,'-i',old,'-ss',start,'-i',new,'-loop','1','-i',h,'-filter_complex',filt,'-map','[v]','-map','2:a','-t',count/30,'-r','30','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',clips/f'beat-{i}.mp4'])
  records.append({'title':title,'reference':n,'start':start,'frames':count,'crop_design_pixels':box,'current_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256(old.read_bytes()).hexdigest()});print(i+1,len(BEATS),flush=True)
 listing=clips/'concat.txt';listing.write_text(''.join(f"file 'beat-{i}.mp4'\n" for i in range(len(BEATS))),encoding='utf8')
 final=out/'faces-review.mp4'
 run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',final])
 run(['ffmpeg','-xerror','-v','error','-i',final,'-f','null','-'])
 run(['ffmpeg','-y','-v','error','-ss','1','-i',final,'-frames:v','1','-update','1',out/'review-poster.jpg'])
 write(out/'review-manifest.json',{'full_decode':True,'columns':['source','v5','v6'],'beats':records,'human_listening_review':False});print(final)

if __name__=='__main__':main()
