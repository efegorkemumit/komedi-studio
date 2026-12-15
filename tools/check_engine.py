"""Check deterministic seek, pose geometry and one-hour timeline addressing without rendering an hour."""
import copy
import hashlib
import json
from studio import ROOT, browser_session, load_project, read, write

def main():
    p,browser,page,server=browser_session()
    report={'deterministic_seek':[],'rig_errors':[],'one_hour_timeline_addressing':False,'one_hour_render_tested':False}
    try:
        for name in ['reference-01','reference-02','language-tr','language-en','language-de']:
            data,out=load_project(name);mouth=read(out/'mouth.json') if (out/'mouth.json').exists() else []
            page.evaluate('([d,m])=>window.loadProject(d,m)',[data,mouth])
            first=round(data['review_times'][1]*30)
            a=page.evaluate('n=>window.drawFrame(n)',first)
            page.evaluate('n=>window.drawFrame(n)',round(data['review_times'][-1]*30))
            b=page.evaluate('n=>window.drawFrame(n)',first)
            assert a==b, 'Non-deterministic seek: '+name
            report['deterministic_seek'].append(name)
        geometry=page.evaluate('window.engineChecks()')
        report['rig_errors']=[x for x in geometry if x['reach_error']>.1]
        assert not report['rig_errors'],report['rig_errors']
        long=copy.deepcopy(data);long['duration']=3600;long['shots']=[copy.deepcopy(data['shots'][0]),copy.deepcopy(data['shots'][-1])]
        long['shots'][0].update(start=0,end=3590);long['shots'][-1].update(start=3590,end=3600)
        page.evaluate('d=>window.loadProject(d,[])',long)
        value=page.evaluate('window.drawFrame(107999)')
        info=page.evaluate('window.frameInfo(3599.9666666667)')
        assert len(value)>1000 and info['shot']==long['shots'][-1]['id']
        report['one_hour_timeline_addressing']=True
        write(ROOT/'reports/engine-checks.json',report)
        print(json.dumps(report),flush=True)
    finally:browser.close();p.stop();server.shutdown();server.server_close()
if __name__=='__main__':main()
