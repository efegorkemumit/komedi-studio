"""Compare manually inspected source mouth states with both generations and decoded final pixels."""
import json,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,browser_session,load_project,read,write,run

def crop_frame(film,t,box):
    import io
    import subprocess
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(film),'-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True,check=True).stdout
    return Image.open(io.BytesIO(raw)).convert('RGB').crop(box)

def main():
    labels=read(ROOT/'analysis/design-v3/lip-labels.json')['labels'];p,browser,page,server=browser_session();results=[];crops=[];jaw_checks=[]
    try:
        for name in ['reference-01','reference-02']:
            data,out=load_project(name);new=read(out/'mouth.json');old=read(ROOT/'analysis/design-v3/baseline-v2'/name/'mouth.json')
            page.evaluate('([d,m])=>loadProject(d,m)',[data,new]);subset=[r for r in labels if r['project']==name]
            jaw=page.evaluate('''count=>{const c=document.querySelector('#film'),w=c.width,h=c.height;c.width=180;c.height=320;let measured=0,bad=0;for(let f=0;f<count;f++){drawFrame(f,false);for(const m of mouthInfo()){if(m.insideJaw!==undefined){measured++;if(!m.insideJaw)bad++}}}c.width=w;c.height=h;return {measured_open_mouths:measured,outside_jaw:bad}}''',round(data['duration']*30))
            jaw_checks.append({'project':name,**jaw});assert jaw['outside_jaw']==0
            for row in subset:
                f=row['frame'];actor=row['actor'];before=old[f].get(actor,{});after=new[f].get(actor,{})
                page.evaluate('f=>drawFrame(f,false)',f);paint=page.evaluate('mouthInfo()');mouth=next((m for m in paint if m['id']==actor),None)
                # The state score is deliberately separate from actual final pixel review.
                result={**row,'v2_track_open':before.get('open',0)>.03 and before.get('shape') not in ['rest','closed'],'v3_track_open':after.get('open',0)>.03,'painted_open':mouth['open'] if mouth else None}
                results.append(result)
                if mouth and row['frame']//30 in [5,7,8,12,14,16,20,45,47,48,58,60,64,71,75,95,99]:
                    x,y=mouth['center'];im=crop_frame(out/'film.mp4',f/30,(round(x*1.5-85),round(y*1.5-55),round(x*1.5+85),round(y*1.5+85)))
                    a=np.array(im);r,g,b=[a[:,:,i].astype(float) for i in range(3)];mask=(r>g*1.7)&(r>b*1.6)&(r>55)&(r<180)
                    # Pixel evidence is displayed for review; red clothing can enter a loose crop.
                    result['encoded_crop_red_pixels']=int(mask.sum());crops.append((name,f/30,actor,row['open'],im))
        summaries=[]
        for name in ['reference-01','reference-02']:
            rows=[r for r in results if r['project']==name];summaries.append({'project':name,'samples':len(rows),'v2_track_agreement':sum(r['v2_track_open']==r['open'] for r in rows),'v3_track_agreement':sum(r['v3_track_open']==r['open'] for r in rows),'rendered_actor_samples':sum(r['painted_open'] is not None for r in rows),'v3_painter_agreement':sum(r['painted_open']==r['open'] for r in rows if r['painted_open'] is not None),'mismatches':[r for r in rows if r['v3_track_open']!=r['open']]})
        evidence=ROOT/'analysis/design-v3';font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
        for k in range(math.ceil(len(crops)/32)):
            batch=crops[k*32:(k+1)*32];sheet=Image.new('RGB',(8*174,math.ceil(len(batch)/8)*178),'#18201b');draw=ImageDraw.Draw(sheet)
            for j,(name,t,actor,expected,im) in enumerate(batch):
                x=j%8*174;y=j//8*178;sheet.paste(im,(x,y+36));draw.text((x,y),f'{name[-2:]} {t:g}s {actor}',font=font,fill='white');draw.text((x,y+17),'source: '+('open' if expected else 'closed'),font=font,fill='#e5bc72')
            sheet.save(evidence/f'encoded-mouths-{k}.jpg',quality=95)
        holdout=[]
        for name in ['reference-01','reference-02']:
            track=read(ROOT/'outputs'/name/'mouth.json');rows=[r for r in read(ROOT/'analysis/design-v3/holdout-labels.json')['labels'] if r['project']==name]
            errors=[r for r in rows if (track[r['frame']].get(r['actor'],{}).get('open',0)>.03)!=r['open']]
            holdout.append({'project':name,'samples':len(rows),'agreement':len(rows)-len(errors),'mismatches':errors})
        report={'reviewed_on':'2026-12-06','method':'Assistant visually labeled source integer-second crops used during development; separate fresh half-second source crop sample after settings frozen; not phoneme or human listening evaluation','source_label_count':len(labels),'summaries':summaries,'fresh_timestamp_check':holdout,'final_encoded_crops':len(crops),'renderer_sha256':hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest(),'results':results,'reference_quality_matched':False}
        report['jaw_checks']=jaw_checks
        write(ROOT/'reports/design-checks.json',report);print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=True))
        assert all(s['v3_track_agreement']/s['samples']>=.90 for s in summaries),'Inspect mouth mismatches before delivery'
    finally:browser.close();p.stop();server.shutdown();server.server_close()

if __name__=='__main__':main()
