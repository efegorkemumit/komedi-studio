"""Check v4 source-label regression, additional timestamps, jaw bounds and texture determinism."""
import argparse,hashlib,json,math
from datetime import date
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,browser_session,load_project,project_key,read,write
from check_design import crop_frame

GROUPS={
 'development-v3':['analysis/design-v3/lip-labels.json'],
 'regression-v4':['analysis/design-v3/holdout-labels.json','analysis/finish-v4/fresh-labels.json','analysis/finish-v4/holdout-labels.json','analysis/finish-v4/validation-labels.json'],
 'fresh-v4':['analysis/finish-v4/final-labels.json']}
KEYS={('reference-01',135),('reference-02',2265),('reference-01',1478),('reference-01',1628),('reference-02',1358),('reference-02',1418),('reference-01',796),('reference-01',1732),('reference-02',3105)}

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--revision',choices=['v4','v5','v6','v7'],default='v7');args=a.parse_args()
 current=args.revision;previous={'v7':'v6','v6':'v5','v5':'v4','v4':'v3'}[current]
 evidence=ROOT/{'v7':'analysis/surface-v7','v6':'analysis/faces-v6','v5':'analysis/actions-v5','v4':'analysis/finish-v4'}[current]
 baseline=evidence/('baseline-'+previous);project_keys={}
 labels=[dict(row,group=group) for group,files in GROUPS.items() for file in files for row in read(ROOT/file)['labels']]
 p,browser,page,server=browser_session();results=[];jaws=[];crops=[];stability=[]
 try:
  for name in ['reference-01','reference-02']:
   data,out=load_project(name);new=read(out/'mouth.json');old=read(baseline/name/'mouth.json');project_keys[name]=project_key(data)
   page.evaluate('([d,m])=>loadProject(d,m)',[data,new])
   f=135 if name.endswith('01') else 2265
   before=page.evaluate('f=>drawFrame(f)',f)
   jaw=page.evaluate('''count=>{const c=document.querySelector('#film'),w=c.width,h=c.height;c.width=180;c.height=320;let measured=0,bad=0;for(let f=0;f<count;f++){drawFrame(f,false);for(const m of mouthInfo()){if(m.insideJaw!==undefined){measured++;if(!m.insideJaw)bad++}}}c.width=w;c.height=h;return {measured_open_mouths:measured,outside_jaw:bad}}''',round(data['duration']*30))
   after=page.evaluate('f=>drawFrame(f)',f);info=page.evaluate('finishInfo()')
   assert before==after,'Texture or contour changed after cache turnover'
   assert info['inkCache']<=2401 and not info['temporalSeed']
   stability.append({'project':name,'same_frame_after_full_film_seek':True,**info});jaws.append({'project':name,**jaw})
   assert jaw['outside_jaw']==0
   for row in [r for r in labels if r['project']==name]:
    f=row['frame'];actor=row['actor'];page.evaluate('f=>drawFrame(f,false)',f);m=next((m for m in page.evaluate('mouthInfo()') if m['id']==actor),None)
    item={**row,previous+'_open':old[f].get(actor,{}).get('open',0)>.03,current+'_open':new[f].get(actor,{}).get('open',0)>.03,'painted_open':m['open'] if m else None};results.append(item)
    if (name,f) in KEYS and m:
     x,y=m['center'];box=(round(x*1.5-100),round(y*1.5-65),round(x*1.5+100),round(y*1.5+85));im=crop_frame(out/'film.mp4',f/30,box)
     crops.append((name,f,actor,row['open'],im))
  summaries=[]
  for group in GROUPS:
   rows=[r for r in results if r['group']==group];bad=[r for r in rows if r[current+'_open']!=r['open']];painted=[r for r in rows if r['painted_open'] is not None]
   summaries.append({'group':group,'samples':len(rows),previous+'_agreement':sum(r[previous+'_open']==r['open'] for r in rows),current+'_agreement':len(rows)-len(bad),'painted_samples':len(painted),'painted_agreement':sum(r['painted_open']==r['open'] for r in painted),'mismatches':bad})
  font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13);sheet=Image.new('RGB',(4*210,math.ceil(len(crops)/4)*195),'#18201b');draw=ImageDraw.Draw(sheet)
  for i,(name,f,actor,expected,im) in enumerate(crops):
   x=i%4*210;y=i//4*195;sheet.paste(im,(x,y+40));draw.text((x,y),f'{name[-2:]} {f/30:.3f}s {actor}',font=font,fill='white');draw.text((x,y+18),'source: '+('open' if expected else 'closed'),font=font,fill='#e5bc72')
  sheet.save(evidence/'encoded-fixes.jpg',quality=96)
  original=[r for r in results if (r['project'],r['frame']) in {('reference-01',135),('reference-02',2265)}]
  report={'revision':current,'project_keys':project_keys,'reviewed_on':date.today().isoformat(),'renderer_sha256':hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest(),'method':'Assistant source-crop labels: development and regression are not held out. Additional timestamps were visually labeled before predictions; other regression examples subsequently guided small detector refinements, so this is not an independent held-out test. Binary mouth states, not phoneme alignment or general quality score.','summaries':summaries,'original_two_regressions':original,'jaw_checks':jaws,'texture_stability':stability,'final_encoded_crops':len(crops),'results':results,'reference_quality_matched':False,'human_listening_review':False}
  report['film_sha256']={name:hashlib.sha256((ROOT/'outputs'/name/'film.mp4').read_bytes()).hexdigest() for name in project_keys}
  write(ROOT/{'v7':'reports/surface-lips-checks.json','v6':'reports/faces-lips-checks.json','v5':'reports/actions-lips-checks.json','v4':'reports/finish-checks.json'}[current],report);print(json.dumps({k:v for k,v in report.items() if k!='results'}),flush=True)
  assert all(s[current+'_agreement']==s['samples'] and s['painted_agreement']==s['painted_samples'] for s in summaries),'Review mouth mismatch evidence'
  assert len(original)==2 and all(r[current+'_open']==r['open'] for r in original)
  if current=='v4':assert all(r[previous+'_open']!=r['open'] for r in original)
 finally:browser.close();p.stop();server.shutdown();server.server_close()

if __name__=='__main__':main()
