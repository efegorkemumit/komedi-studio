"""Prepare, render and inspect the editable comedy reference studies locally."""
from __future__ import annotations
import argparse
import base64
import functools
import hashlib
import http.server
import io
import json
import math
import os
import re
from pathlib import Path
import subprocess
import threading
import wave

ROOT = Path(__file__).resolve().parents[1]

def run(args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True, encoding='utf8')

def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

def write(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')

def load_project(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*',name):
        raise ValueError('Project names use lowercase letters, digits and hyphens')
    path = ROOT / 'projects' / name / 'project.json'
    data = read(path)
    shots = data['shots']
    assert data['fps'] == 30
    assert abs(shots[0]['start']) < 1e-6
    assert abs(shots[-1]['end'] - data['duration']) < .001
    for first, second in zip(shots, shots[1:]):
        assert first['end'] == second['start'], 'Gap or overlap in shot list'
    assert all(s['end'] > s['start'] for s in shots)
    out = ROOT / 'outputs' / name
    out.mkdir(parents=True, exist_ok=True)
    return data, out

def prepare(data, out):
    import numpy as np
    source = ROOT / data['source']
    if not source.is_file():
        raise FileNotFoundError(source)
    run(['ffmpeg','-y','-v','error','-i',source,'-t',str(data['duration']),'-vn','-ac','1','-ar','16000',out/'analysis.wav'])
    run(['ffmpeg','-y','-v','error','-i',source,'-t',str(data['duration']),'-vn','-c:a','aac','-b:a','192k',out/'audio.m4a'])
    with wave.open(str(out/'analysis.wav'),'rb') as wav:
        rate=wav.getframerate(); samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype(float)/32768
    words=[] if data.get('lip_sync',{}).get('mode')=='reference-measured' else [word for seg in read(ROOT/data['transcript'])['segments'] for word in seg['words']]
    count=round(data['duration']*30)
    rms=[]
    for i in range(count):
        center=round((i+.5)*rate/30); a=samples[max(0,center-240):center+240]
        rms.append(float(np.sqrt(np.mean(a*a))) if len(a) else 0)
    peak=max(.04,float(np.percentile(rms,92))); floor=max(.004,peak*.065)
    track=[{} for _ in range(count)]
    vowels='aeıioöuüAEIİOÖUÜ'
    for word in words:
        letters=[ch for ch in word['word'].lower() if ch.isalpha()]
        if not letters or word['end'] <= word['start']:
            continue
        weights=np.array([1.6 if ch in vowels else .8 for ch in letters])
        edges=np.r_[0,weights.cumsum()]/weights.sum()
        start=max(0,math.ceil(word['start']*30-.5)); end=min(count,math.ceil(word['end']*30-.5))
        for i in range(start,end):
            t=(i+.5)/30
            speaker=next((s['id'] for s in data['speakers'] if s['start']<=t<s['end']),None)
            if not speaker or rms[i]<floor:
                continue
            fraction=(t-word['start'])/(word['end']-word['start'])
            char=letters[min(len(letters)-1,max(0,int(np.searchsorted(edges[1:],fraction))))]
            group='closed' if char in 'bmp' else 'round' if char in 'oöuü' else 'teeth' if char in 'fv' else 'open' if char in 'ae' else 'wide'
            track[i][speaker]={'shape':group,'open':0 if group=='closed' else round(min(1,.2+.75*(rms[i]/peak)**.65),3)}
    if data.get('lip_sync',{}).get('mode')=='reference-measured':
        import sys
        runtime=read(ROOT/'runtime.local.json') if (ROOT/'runtime.local.json').exists() else {}
        measurement_python=runtime.get('measurement_python',runtime.get('asr',{}).get('python',sys.executable))
        run([measurement_python,ROOT/'tools/reference_lips.py','--project',data['id'],'--output',out])
        track=read(out/'mouth.json')
    else:
        write(out/'mouth.json',track)
    write(out/'preparation.json',{'key': preparation_key(data)})
    write(out/'provenance.json',{'reference_source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'visuals':'New editable vector/Canvas drawings; no source frames used in animation','audio':('New locally synthesized dialogue, Chatterbox; synthetic voice references' if data.get('audio_mode')=='new_synthetic_local_tts' else 'Retained from user supplied reference for local comparison'),'timing':'ASR word times + estimated grapheme durations; not phoneme alignment','human_listening_review':False})
    if data.get('lip_sync',{}).get('mode')=='reference-measured':
        provenance=read(out/'provenance.json');provenance['timing']='Source video mouth geometry measured at 30fps; no phoneme alignment';provenance['source_pixels_in_render']=False;write(out/'provenance.json',provenance)
    return track

def project_key(data):
    # Location changes do not change staging; the audio/source content has its own key.
    payload={k:v for k,v in data.items() if k not in ['source','transcript','review_times']}
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def preparation_key(data):
    source=Path(data['source'])
    if not source.is_absolute():source=ROOT/source
    if not source.exists():return None
    transcript=ROOT/data['transcript']
    payload={'source':hashlib.sha256(source.read_bytes()).hexdigest(),'transcript':None if data.get('lip_sync',{}).get('mode')=='reference-measured' else hashlib.sha256(transcript.read_bytes()).hexdigest(),'speakers':data['speakers'],'duration':data['duration'],'fps':data['fps']}
    if data.get('lip_sync',{}).get('mode')=='reference-measured':
        payload['lip_config']=hashlib.sha256((ROOT/data['lip_sync']['config']).read_bytes()).hexdigest()
        payload['lip_algorithm']=hashlib.sha256((ROOT/'tools/reference_lips.py').read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def browser_session():
    from playwright.sync_api import sync_playwright
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    runtime=read(ROOT/'runtime.local.json') if (ROOT/'runtime.local.json').exists() else {}
    p=sync_playwright().start()
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH',runtime.get('chromium')),args=['--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':720,'height':1280})
    page.goto(f'http://127.0.0.1:{server.server_port}/engine/index.html')
    return p,browser,page,server

def render(data,out,mode,start=0,end=None):
    from PIL import Image, ImageDraw
    current_key=preparation_key(data)
    stored_key=read(out/'preparation.json').get('key') if (out/'preparation.json').exists() else None
    if not (out/'mouth.json').exists() or (current_key is not None and current_key!=stored_key):
        mouth=prepare(data,out)
    else:
        mouth=read(out/'mouth.json')
    assert len(mouth)==round(data['duration']*30), 'Stale mouth track; prepare from current source'
    renderer_hash=hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest()
    p,browser,page,server=browser_session()
    try:
        errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
        page.evaluate('([data,mouth])=>window.loadProject(data,mouth)',[data,mouth])
        geom=page.evaluate('window.engineChecks()')
        write(out/'rig-checks.json',geom)
        def capture(i):
            return base64.b64decode(page.evaluate('n=>window.drawFrame(n)',i))
        if mode=='preview':
            times=data['review_times'];sheet=Image.new('RGB',(4*240,math.ceil(len(times)/4)*450),'#17191c')
            for idx,t in enumerate(times):
                im=Image.open(io.BytesIO(capture(round(t*30))))
                im.save(out/f'preview-{t:06.2f}.png')
                im.thumbnail((232,414)); x=(idx%4)*240;y=(idx//4)*450
                sheet.paste(im,(x+4,y+25));ImageDraw.Draw(sheet).text((x+7,y+5),f'{t:.2f}s',fill='white')
            sheet.save(out/'preview.jpg',quality=94)
            if errors:raise RuntimeError(errors)
            print(out/'preview.jpg',flush=True);return
        end=data['duration'] if end is None else min(end,data['duration'])
        first=round(start*30);last=round(end*30);count=last-first
        if count<=0:raise ValueError('Empty render interval')
        name='film.mp4' if start==0 and end==data['duration'] else f'proof-{start:g}-{end:g}.mp4'
        dest=out/name; partial=dest.with_suffix('.partial.mp4')
        cmd=['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','-','-ss',str(start),'-i',str(out/'audio.m4a'),'-t',str(count/30),'-map','0:v','-map','1:a','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(partial)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(first,last):
                proc.stdin.write(capture(i))
                if (i-first)%150==0:print(f"{data['id']}: {i-first}/{count}",flush=True)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg encode failed')
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
        if errors:raise RuntimeError(errors)
        run(['ffmpeg','-xerror','-v','error','-i',partial,'-f','null','-'])
        meta=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',partial]).stdout)
        video=next(s for s in meta['streams'] if s['codec_type']=='video')
        audio=next(s for s in meta['streams'] if s['codec_type']=='audio')
        assert int(video['nb_frames'])==count
        assert video['width']==data['width'] and video['height']==data['height']
        assert abs(float(video['duration'])-count/30)<.04
        assert abs(float(audio['duration'])-count/30)<.12
        os.replace(partial,dest)
        write(dest.with_suffix('.qa.json'),{'file':str(dest),'full_decode':True,'frames':count,'duration':count/30,'dimensions':[video['width'],video['height']],'audio_duration':audio['duration'],'visual_review':'pending','human_listening_review':False,'reference_quality_matched':False,'source_start':start,'renderer_sha256':renderer_hash,'preparation_key':current_key or stored_key,'project_key':project_key(data)})
        print(dest,flush=True)
    finally:
        browser.close();p.stop();server.shutdown();server.server_close()

def compare(data,out,start=0,end=None):
    end=data['duration'] if end is None else end
    name='film.mp4' if start==0 and end==data['duration'] else f'proof-{start:g}-{end:g}.mp4'
    dest=out/('compare-'+name)
    filt='[0:v]scale=432:768,setsar=1[a];[1:v]scale=432:768,setsar=1[b];[a][b]hstack=inputs=2[v]'
    run(['ffmpeg','-y','-v','error','-ss',str(start),'-i',data['source'],'-i',out/name,'-filter_complex',filt,'-map','[v]','-map','1:a','-t',str(end-start),'-c:v','libx264','-preset','fast','-crf','19','-c:a','copy','-movflags','+faststart',dest])
    run(['ffmpeg','-y','-v','error','-ss',str(min(5,(end-start)/2)),'-i',dest,'-frames:v','1','-update','1',out/'compare-poster.jpg'])
    run(['ffmpeg','-xerror','-v','error','-i',dest,'-f','null','-'])
    write(dest.with_suffix('.qa.json'),{'full_decode':True,'render_sha256':hashlib.sha256((out/name).read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(data['source']).read_bytes()).hexdigest(),'project_key':project_key(data)})
    print(dest)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('command',choices=['prepare','preview','render','compare'])
    a.add_argument('--project',required=True)
    a.add_argument('--start',type=float,default=0);a.add_argument('--end',type=float)
    args=a.parse_args();data,out=load_project(args.project)
    if args.command=='prepare':prepare(data,out)
    elif args.command=='compare':compare(data,out,args.start,args.end)
    else:render(data,out,args.command,args.start,args.end)

if __name__=='__main__':main()
