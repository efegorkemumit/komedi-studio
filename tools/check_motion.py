"""Sample every rendered pose; check contact, limb reach, travel continuity and expression beats."""
import hashlib
import json
from studio import ROOT, browser_session, load_project, read, write

def main():
    p,browser,page,server=browser_session()
    report={'renderer_sha256':hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest(),
            'projects':{},'human_listening_review':False,'reference_quality_matched':False}
    try:
        for name in ['reference-01','reference-02']:
            data,out=load_project(name)
            small={**data,'width':180,'height':320}
            page.evaluate('([d,m])=>loadProject(d,m)',[small,read(out/'mouth.json')])
            result=page.evaluate('''d=>{
              let previous={},maxReach=0,maxTravel=0,jumps=[],worstReach=[],feet={},contacts=[],maxInstant=0,discontinuities=[];
              for(let f=0;f<Math.round(d.duration*30);f++){
                drawFrame(f,false);const t=f/30,shot=d.shots.find(s=>t>=s.start&&t<s.end);
                const actors=motionInfo();
                for(const a of actors){
                  const reach=Math.max(...(a.reach||[0]));maxReach=Math.max(maxReach,reach);
                  if(reach>.1&&worstReach.length<30)worstReach.push({t,id:a.id,reach});
                  if(!a.foot)continue;
                  const old=previous[a.id];
                  if(old&&old.f===f-1&&old.shot===shot.start){
                    for(const part of ['left','right','leftElbow','rightElbow']){
                      const delta=Math.hypot(a[part][0]-old.a[part][0],a[part][1]-old.a[part][1]);
                      maxTravel=Math.max(maxTravel,delta);
                      if(delta>90)jumps.push({t,id:a.id,part,pixels:delta});
                    }
                  }
                  previous[a.id]={f,shot:shot.start,a};
                  if(d.reference===1&&shot.id==='reply')feet[f]=a.foot;
                }
                if(d.reference===2&&t>=27.2&&t<30.2){
                  const a=actors.find(a=>a.id==='narrator'),b=actors.find(a=>a.id==='blond');
                  contacts.push(Math.hypot(a.left[0]-b.rightShoulder[0],a.left[1]-b.rightShoulder[1]));
                }
                if(d.reference===2&&shot.id==='friends'){
                  const a=actors.find(a=>a.id==='doctor'),b=actors.find(a=>a.id==='narrator');
                  contacts.push(Math.hypot(a.left[0]-b.rightShoulder[0],a.left[1]-b.rightShoulder[1]));
                }
                // A fast authored gesture is different from an instantaneous pose switch.
                // Probe both sides of each frame boundary, excluding actual edits.
                if(t-shot.start>.001&&shot.end-t>.001){
                  drawFrame(f-.003,false);const before=motionInfo();drawFrame(f+.003,false);const after=motionInfo();
                  for(const a of before){const b=after.find(b=>b.id===a.id);if(!a.foot||!b?.foot)continue;
                    for(const part of ['left','right','leftElbow','rightElbow']){
                      const delta=Math.hypot(a[part][0]-b[part][0],a[part][1]-b[part][1]);maxInstant=Math.max(maxInstant,delta);
                      if(delta>2)discontinuities.push({t,id:a.id,part,pixels:delta});
                    }
                  }
                }
              }
              const f=Object.values(feet),footDrift=f.length?Math.max(...f.map(p=>Math.hypot(p[0]-f[0][0],p[1]-f[0][1]))):null;
              return {frames:Math.round(d.duration*30),max_reach_error:maxReach,worstReach,max_limb_travel_per_frame:maxTravel,jumps,max_travel_over_0_2ms:maxInstant,discontinuities,planted_foot_drift:footDrift,max_shoulder_contact_error:contacts.length?Math.max(...contacts):null};
            }''',data)
            report['projects'][name]=result
            print(name,json.dumps(result,ensure_ascii=False),flush=True)
        write(ROOT/'reports/motion-checks.json',report)
        for item in report['projects'].values():
            assert item['max_reach_error']<.1,'Unreachable wrist target; see report'
            assert not item['jumps'],'Discontinuous gesture; see report'
            assert not item['discontinuities'],'Instantaneous pose switch; see report'
            if item['max_shoulder_contact_error'] is not None:assert item['max_shoulder_contact_error']<2
            if item['planted_foot_drift'] is not None:assert item['planted_foot_drift']<.01
    finally:browser.close();p.stop();server.shutdown();server.server_close()

if __name__=='__main__':main()
