"""Build source / saved baseline / revised MP4 evidence from the actual full renders."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
BEATS=[('Parmak kaldırma',1,4.267,5.8),('Kolları çapraz kapama',1,14.267,17.5),
       ('Omuz teması',2,24.6,30.2),('Dalgın bakıştan karara',2,44.4,50.467),
       ('Doktorun gülmesi',2,55.667,59.9),('Birlikte gülme',2,59.9,63.3),
       ('Şaşkınlıktan paniğe',2,93.2,100.267)]

def run(args):subprocess.run([str(x) for x in args],check=True,capture_output=True)
def main():
    out=ROOT/'analysis/motion-v2';clips=out/'review-clips';clips.mkdir(exist_ok=True)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    records=[]
    for i,(title,n,a,b) in enumerate(BEATS):
        name=f'reference-{n:02}';project=json.loads((ROOT/'projects'/name/'project.json').read_text(encoding='utf8'))
        old=out/'baseline'/name/'film.mp4';current=ROOT/'outputs'/name/'film.mp4'
        if not old.exists():raise FileNotFoundError('Saved before-version required: '+str(old))
        start=round(a*30)/30;frames=round(b*30)-round(a*30)
        header=Image.new('RGB',(864,60),'#172019');d=ImageDraw.Draw(header)
        d.text((10,5),f'{title} · {a:.2f}–{b:.2f} s',font=font,fill='#e9c47b')
        for x,label in [(10,'KAYNAK'),(298,'ÖNCE'),(586,'SONRA · v2')]:d.text((x,34),label,font=font,fill='#f2e9d6')
        h=clips/f'header-{i}.png';header.save(h);dest=clips/f'beat-{i}.mp4'
        filt='[0:v]scale=288:512,setsar=1[a];[1:v]scale=288:512,setsar=1[b];[2:v]scale=288:512,setsar=1[c];[a][b][c]hstack=inputs=3,pad=864:572:0:60[base];[base][3:v]overlay=0:0[v]'
        run(['ffmpeg','-y','-v','error','-ss',start,'-i',project['source'],'-ss',start,'-i',old,'-ss',start,'-i',current,'-loop','1','-i',h,'-filter_complex',filt,'-map','[v]','-map','2:a','-t',frames/30,'-r','30','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',dest])
        records.append({'title':title,'reference':n,'start':start,'frames':frames,'current_sha256':hashlib.sha256(current.read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256(old.read_bytes()).hexdigest()})
        print(title,flush=True)
    listing=clips/'concat.txt';listing.write_text(''.join(f"file 'beat-{i}.mp4'\n" for i in range(len(BEATS))),encoding='utf8')
    final=out/'motion-review.mp4'
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',final])
    run(['ffmpeg','-xerror','-v','error','-i',final,'-f','null','-'])
    run(['ffmpeg','-y','-v','error','-ss','2','-i',final,'-frames:v','1','-update','1',out/'review-poster.jpg'])
    (out/'review-manifest.json').write_text(json.dumps({'full_decode':True,'columns':['source','before','after'],'beats':records,'human_listening_review':False},ensure_ascii=False,indent=2),encoding='utf8')
    print(final)
if __name__=='__main__':main()
