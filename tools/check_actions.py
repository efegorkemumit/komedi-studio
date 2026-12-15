"""Check observed action timing, rendered contact and actual encoded motion."""
import argparse, hashlib, math
import cv2
import numpy as np
from studio import ROOT, browser_session, load_project, project_key, read, write


def decoded_change(path, start, end, box):
    cap=cv2.VideoCapture(str(path));cap.set(cv2.CAP_PROP_POS_FRAMES,round(start*30))
    previous=None;changes=[]
    for frame in range(round(start*30),round(end*30)):
        ok,im=cap.read();assert ok,(str(path),frame)
        im=cv2.resize(im,(720,1280));x1,y1,x2,y2=box
        crop=im[y1:y2,x1:x2].astype(np.float32)
        if previous is not None:changes.append(float(np.abs(crop-previous).mean()))
        previous=crop
    cap.release()
    return {'frames':len(changes)+1,'mean_frame_difference':float(np.mean(changes)),
            'changing_pairs':sum(x>.15 for x in changes),'max_frame_difference':max(changes)}


def main():
    a=argparse.ArgumentParser();a.add_argument('--preview',action='store_true');a.add_argument('--revision',choices=['v5','v6','v7'],default='v7');args=a.parse_args()
    report={'renderer_sha256':hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest(),
            'project_keys':{},'method':'Action-specific regression using measured source positions and phases, plus decoded MP4 changes. These are fitted examples, not an independent quality score.',
            'reference_quality_matched':False,'human_listening_review':False}
    p,b,page,server=browser_session()
    try:
        d,out=load_project('reference-02');report['project_keys'][d['id']]=project_key(d)
        page.evaluate('([d,m])=>loadProject(d,m)',[{**d,'width':360,'height':640},read(out/'mouth.json')])
        samples=[]
        for row in read(ROOT/'analysis/actions-v5/source-hand-measurements.json'):
            parts=[v for v in row['parts'] if v['area']>3000 and 790<v['y']<820]
            if parts:samples.append({'frame':row['frame'],'x':max(parts,key=lambda v:v['area'])['x']})
        states=page.evaluate('''rows=>rows.map(r=>{drawFrame(r.frame,false);return {...r,actor:motionInfo().find(a=>a.id==='narrator'),action:actionInfo().find(a=>a.kind==='fist-tap')}})''',samples)
        errors=[s['actor']['right'][0]-s['x'] for s in states]
        fit=read(ROOT/'analysis/actions-v5/source-hand-fit.json')
        contacts=[]
        for i in range(11):
            t=fit['first_peak']+fit['period']*(i+.5)
            if t>=50.4666667:break
            record=page.evaluate('t=>{drawFrame(t*30,false);return actionInfo().find(a=>a.kind==="fist-tap")}',t)
            assert record and record['contact'] and record['contactGap']<.1
            contacts.append({'time':t,'gap':record['contactGap']})
        report['hands']={'source_samples':len(samples),'source_frequency_hz':fit['frequency_hz'],
                         'wrist_x_vs_source_visible_hand_centroid_rmse':float(np.sqrt(np.mean(np.square(errors)))),
                         'right_wrist_excursion':max(s['actor']['right'][0] for s in states)-min(s['actor']['right'][0] for s in states),
                         'left_wrist_excursion':max(s['actor']['left'][0] for s in states)-min(s['actor']['left'][0] for s in states),
                         'contact_events':contacts,'contact_definition':'Front and rear hand overlap anchors in 720x1280 design space; not collision physics.'}
        assert report['hands']['wrist_x_vs_source_visible_hand_centroid_rmse']<2
        assert report['hands']['right_wrist_excursion']>50 and report['hands']['left_wrist_excursion']>50
        assert len(contacts)>=10

        chop=page.evaluate('''()=>{let rows=[];for(let f=2826;f<2916;f++){drawFrame(f,false);rows.push({frame:f,action:actionInfo().find(a=>a.kind==='chop')||null})}return rows}''')
        assert all(s['action'] is None for s in chop if s['frame']<=2829)
        first=next(s['frame'] for s in chop if s['action']);assert first==2830
        hits=[]
        for f in range(2835,2916,10):
            s=next(s for s in chop if s['frame']==f)['action']
            gap=math.dist(s['bladeBottom'],s['meatTop']);assert gap<.01,(f,gap)
            hits.append({'time':f/30,'gap':gap})
        for f in range(2840,2916,10):assert next(s for s in chop if s['frame']==f)['action']['flash']
        active=[s['action'] for s in chop if s['action']]
        report['chop']={'first_visible_frame':first,'frequency_hz':3,'contact_events':hits,
                        'blade_excursion_local_pixels':max(s['bladeLift'] for s in active),
                        'max_meat_bounce_local_pixels':max(s['meatBounce'] for s in active),
                        'source_flash_phase_checked':True,'bubble_absent_before_action':True}
        assert report['chop']['blade_excursion_local_pixels']>33
        assert report['chop']['max_meat_bounce_local_pixels']>6
        poses=page.evaluate('''()=>[90.4,90.8].map(t=>{drawFrame(t*30,false);return motionInfo().find(a=>a.id==='narrator')})''')
        assert poses[0]['hands'][1]==poses[1]['hands'][1]=='pinch'
        report['pinch']={'lift_pixels':poses[0]['right'][1]-poses[1]['right'][1],
                         'wrist_rotation_radians':poses[1]['angles'][1]-poses[0]['angles'][1],
                         'raised_wrist':poses[1]['right']}
        assert report['pinch']['lift_pixels']>(250 if args.revision=='v5' else 220) and report['pinch']['wrist_rotation_radians']>1.5
        if args.revision=='v6':assert math.dist(poses[1]['right'],[430,531])<2
        if args.revision=='v7':assert math.dist(poses[1]['right'],read(ROOT/'analysis/surface-v7/pinch-source-motion.json')['first_wrist_target'])<2

        d,out=load_project('reference-01');report['project_keys'][d['id']]=project_key(d)
        page.evaluate('([d,m])=>loadProject(d,m)',[{**d,'width':360,'height':640},read(out/'mouth.json')])
        charmfit=read(ROOT/'analysis/actions-v5/source-charm-fit.json')
        pendulum=page.evaluate('''rows=>rows.map(r=>{drawFrame(r[0]*30,false);return {source:r,action:actionInfo().find(a=>a.kind==='pendulum')}})''',charmfit['samples'])
        errors=[v['source'][1]-v['action']['end'][0] for v in pendulum]
        lengths=[math.dist(v['action']['pivot'],v['action']['end']) for v in pendulum]
        report['charm']={'samples':len(pendulum),'period_seconds':charmfit['period'],
                         'x_rmse_source_pixels':float(np.sqrt(np.mean(np.square(errors)))),
                         'max_cord_length_error':max(abs(v-146) for v in lengths)}
        assert report['charm']['x_rmse_source_pixels']<1 and report['charm']['max_cord_length_error']<.01
        poses=page.evaluate('''()=>[53.7,54.1].map(t=>{drawFrame(t*30,false);return motionInfo().find(a=>a.id==='elder')})''')
        assert poses[0]['hands']==poses[1]['hands']==['cupped','cupped']
        report['prayer']={'left_hand_lift':poses[0]['left'][1]-poses[1]['left'][1],
                          'right_hand_lift':poses[0]['right'][1]-poses[1]['right'][1]}
        assert min(report['prayer'].values())>90

        # The reusable timeline path must execute the same actions outside the two reference switches.
        example=read(ROOT/'skills/komedi-studio/examples/actions.scene.json')
        demo={**d,**example,'width':360,'height':640,'acting':[]}
        page.evaluate('d=>loadProject(d,[])',demo)
        reusable=page.evaluate('''()=>{drawFrame(30,false);const first=actionInfo();drawFrame(165,false);return {first,second:actionInfo()}}''')
        assert any(v['kind']=='fist-tap' for v in reusable['first'])
        assert any(v['kind']=='chop' for v in reusable['second'])
        report['reusable_timeline_example']=True
    finally:b.close();p.stop();server.shutdown();server.server_close()

    if not args.preview:
        evidence=[]
        for title,name,a,z,box in [
            ('hands','reference-02',47.3,50.4,[250,760,450,865]),
            ('cleaver','reference-02',95.0,97.1,[455,115,580,210]),
            ('charm','reference-01',52,56.5,[480,245,610,340])]:
            film=ROOT/'outputs'/name/'film.mp4';qa=read(film.with_suffix('.qa.json'))
            assert qa['renderer_sha256']==report['renderer_sha256'] and qa['project_key']==report['project_keys'][name]
            current=decoded_change(film,a,z,box)
            old=decoded_change(ROOT/'analysis/actions-v5/baseline-v4'/name/'film.mp4',a,z,box)
            assert current['mean_frame_difference']>1 and current['changing_pairs']>current['frames']*.8,(title,current)
            # Old action regions were static. Reject a tiny codec flicker masquerading as motion.
            assert current['mean_frame_difference']>old['mean_frame_difference']*3+.3,(title,current,old)
            evidence.append({'action':title,'crop':box,'start':a,'end':z,'v4':old,args.revision:current,
                             'film_sha256':hashlib.sha256(film.read_bytes()).hexdigest()})
        report['encoded_motion']=evidence
    prefix={'v7':'surface-actions','v6':'faces-actions','v5':'actions'}[args.revision]
    write(ROOT/f'reports/{prefix}{"-preview" if args.preview else ""}-checks.json',report)
    print({k:v for k,v in report.items() if k not in ['method','project_keys']},flush=True)


if __name__=='__main__':main()
