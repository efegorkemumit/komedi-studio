"""Measure scalar mouth controls from authored source ROIs; never export source artwork to the renderer."""
import argparse,hashlib,json
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
VERSION='source-mouth-v2'

def roi_at(track,t):
    keys=track.get('roi_keys')
    if not keys:return track['roi']
    if t<=keys[0]['t']:return keys[0]['value']
    for a,b in zip(keys,keys[1:]):
        if t<b['t']:
            u=(t-a['t'])/(b['t']-a['t']);u=u if track.get('ease')=='linear' else u*u*(3-2*u)
            return [round(x+(y-x)*u) for x,y in zip(a['value'],b['value'])]
    return keys[-1]['value']

def measure(frame,track,t):
    x0,y0,x1,y1=roi_at(track,t);x0=max(0,x0);x1=min(frame.shape[1],x1);y0=max(0,y0);y1=min(frame.shape[0],y1)
    if x1<=x0 or y1<=y0:return {'shape':'rest','open':0,'measured':True},np.zeros((20,40,3),dtype='uint8'),None
    crop=frame[y0:y1,x0:x1]
    b,g,r=cv2.split(crop.astype(np.float32))
    # Fades lift the red cavity toward white. Their tracks use a relaxed chroma
    # ratio while retaining a red-over-green/blue margin to reject skin.
    mask=((r>g*track.get('red_green_ratio',1.5)+15)&(r>b*track.get('red_blue_ratio',1.3)+15)&(g<track.get('max_green',95))&(r>track.get('min_red',65))&(r<track.get('max_red',180))).astype('uint8')*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
    num,lab,stats,cent=cv2.connectedComponentsWithStats(mask)
    candidates=[];fw=track['face_width']
    for k,(x,y,w,h,area) in enumerate(stats[1:],1):
        # A slanted or shallow cavity occupies little of an axis-aligned box.
        # Test the colored component's hull as well; keep width/thickness guards
        # so a curved closed-mouth line is not accepted just for being connected.
        dense=area/(w*h)>.38
        if not dense and area>max(18,fw*fw*.0008):
            ys,xs=np.nonzero(lab[y:y+h,x:x+w]==k)
            points=np.column_stack((xs,ys)).astype(np.float32)
            hull_area=cv2.contourArea(cv2.convexHull(points)) if len(points)>=3 else 0
            dense=hull_area>0 and area/hull_area>.42 and w>fw*.12 and area>fw*fw*.002
        if area>max(18,fw*fw*.0008) and w>fw*track.get('min_width_ratio',.045) and h>fw*track.get('min_height_ratio',.035) and area/w>fw*track.get('min_thickness_ratio',.021) and dense:
            candidates.append((int(area),int(x),int(y),int(w),int(h),k))
    if not candidates:return {'shape':'rest','open':0,'measured':True},crop,None
    area,x,y,w,h,k=max(candidates)
    if h/w<.11:return {'shape':'rest','open':0,'measured':True},crop,None
    # Include a light tooth band above the cavity, excluding skin by low chroma.
    teeth=False;tooth_h=0
    if track.get('teeth'):
        upper=crop[max(0,y-14):y+3,x:x+w].astype(float)
        if upper.size:
            light=(upper.min(2)>150)&((upper.max(2)-upper.min(2))<66)
            occupied=np.count_nonzero(light,axis=1)>w*.38
            tooth_h=int(np.count_nonzero(occupied));teeth=tooth_h>=2
    shape='round' if h/w>.78 else 'open' if h/w>.34 else 'wide'
    control={'shape':shape,'open':round(min(1,(h+tooth_h)/(fw*.24)),4),'measured':True,'widthRatio':round(w/fw,5),'heightRatio':round((h+tooth_h)/fw,5),'upperTeeth':bool(teeth)}
    return control,crop,[x0+x,y0+y,w,h,area]

def build(data,out):
    config=json.loads((ROOT/data['lip_sync']['config']).read_text(encoding='utf8'))
    cap=cv2.VideoCapture(data['source']);fps=cap.get(cv2.CAP_PROP_FPS)
    assert abs(fps-30)<.01,'Source measurement currently expects 30fps references'
    count=round(data['duration']*30);frames=[];samples=[];areas=[];held_tail=0;last_image=None
    for i in range(count):
        ok,im=cap.read()
        if not ok:
            if last_image is None or count-i>5:raise RuntimeError(f'Source ended at frame {i}')
            im=last_image.copy();held_tail+=1
        else:last_image=im
        im=cv2.resize(im,(720,1280));t=i/30;row={}
        for tr in config['tracks']:
            if not tr['start']<=t<tr['end']:continue
            value,crop,box=measure(im,tr,t);row[tr['actor']]=value
            if i%30==0:
                samples.append((t,tr['actor'],crop.copy(),value))
            areas.append({'frame':i,'actor':tr['actor'],'box':box,'open':value['open']})
        frames.append(row)
    cap.release();out.mkdir(parents=True,exist_ok=True)
    (out/'mouth.json').write_text(json.dumps(frames,separators=(',',':')),encoding='utf8')
    evidence=ROOT/'analysis/finish-v4';evidence.mkdir(exist_ok=True)
    # Small source mouth crops are analysis evidence only, never renderer input.
    for group in range((len(samples)+59)//60):
        batch=samples[group*60:group*60+60];sheet=Image.new('RGB',(8*150,((len(batch)+7)//8)*100),'#18201b');draw=ImageDraw.Draw(sheet)
        for j,(t,actor,crop,value) in enumerate(batch):
            image=Image.fromarray(cv2.cvtColor(crop,cv2.COLOR_BGR2RGB));image.thumbnail((142,64));x=j%8*150;y=j//8*100;sheet.paste(image,(x,y+30));draw.text((x+3,y+3),f'{t:.0f} {actor}',fill='white');draw.text((x+3,y+16),f'{value["shape"]} {value["open"]:.2f}',fill='#e5bc72')
        sheet.save(evidence/f'{data["id"]}-mouth-audit-{group}.jpg',quality=95)
    report={'method':VERSION,'source_sha256':hashlib.sha256(Path(data['source']).read_bytes()).hexdigest(),'frames':count,'held_video_tail_frames':held_tail,'measured_actor_frames':len(areas),'open_actor_frames':sum(x['open']>0 for x in areas),'frame_offset':0,'source_pixels_in_render':False,'phoneme_alignment':False,'roi_review_evidence':'Source crops under analysis/finish-v4; this run alone does not constitute visual acceptance.','measurements':areas}
    (out/'lip-measurements.json').write_text(json.dumps(report,separators=(',',':')),encoding='utf8')
    print({k:v for k,v in report.items() if k!='measurements'})
    return frames

def main():
    a=argparse.ArgumentParser();a.add_argument('--project',required=True);a.add_argument('--output');args=a.parse_args();p=ROOT/'projects'/args.project/'project.json';d=json.loads(p.read_text(encoding='utf8'));build(d,Path(args.output) if args.output else ROOT/'outputs'/args.project)
if __name__=='__main__':main()
