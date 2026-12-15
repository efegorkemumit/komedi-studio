"""Render a timeline in resumable pieces; preserve one continuous audio master when joining."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
from studio import ROOT, load_project, prepare, preparation_key, read, render, run, write

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True);p.add_argument('--chunk-seconds',type=float,default=12);p.add_argument('--end',type=float);args=p.parse_args()
    if args.chunk_seconds<1:raise ValueError('Chunks must last at least one second')
    data,out=load_project(args.project)
    key_now=preparation_key(data)
    key_saved=read(out/'preparation.json').get('key') if (out/'preparation.json').exists() else None
    if not (out/'mouth.json').exists() or (key_now is not None and key_now!=key_saved):prepare(data,out)
    end=min(data['duration'],args.end) if args.end else data['duration'];last=round(end*30)
    hashes={str(path.relative_to(ROOT)):digest(path) for path in [ROOT/'projects'/args.project/'project.json',ROOT/'engine/studio.js',ROOT/'tools/studio.py',out/'mouth.json',out/'audio.m4a']}
    key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    cache=out/'chunks'/key[:16];cache.mkdir(parents=True,exist_ok=True)
    for name in ['audio.m4a','mouth.json','preparation.json']:
        if not (cache/name).exists():shutil.copyfile(out/name,cache/name)
    receipt=cache/'receipt.json';state=read(receipt) if receipt.exists() else {'key':key,'hashes':hashes,'chunks':{}}
    files=[];rendered=reused=0;step=round(args.chunk_seconds*30)
    for first in range(0,last,step):
        stop=min(last,first+step);a=first/30;b=stop/30
        name='film.mp4' if first==0 and b==data['duration'] else f'proof-{a:g}-{b:g}.mp4'
        file=cache/name;record=state['chunks'].get(name)
        if file.exists() and record and record['sha256']==digest(file) and record['frames']==stop-first:
            reused+=1
        else:
            render(data,cache,'render',a,b)
            state['chunks'][name]={'sha256':digest(file),'frames':stop-first};write(receipt,state);rendered+=1
        files.append(file)
    concat=cache/'concat.txt'
    concat.write_text('\n'.join("file '"+file.name.replace("'","'\\''")+"'" for file in files)+'\n',encoding='utf8')
    final=out/('chunked-film.mp4' if last==round(data['duration']*30) else f'chunk-test-{last/30:g}.mp4');partial=final.with_suffix('.partial.mp4')
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',concat,'-i',out/'audio.m4a','-map','0:v','-map','1:a','-t',str(last/30),'-c','copy','-movflags','+faststart',partial])
    run(['ffmpeg','-xerror','-v','error','-i',partial,'-f','null','-'])
    meta=json.loads(run(['ffprobe','-v','error','-show_streams','-of','json',partial]).stdout)
    video=next(s for s in meta['streams'] if s['codec_type']=='video')
    assert int(video['nb_frames'])==last
    assert abs(float(video['duration'])-last/30)<.04
    os.replace(partial,final)
    report={'file':str(final),'frames':last,'duration':last/30,'full_decode':True,'chunk_count':len(files),'rendered_now':rendered,'reused_now':reused,'cache_key':key,'continuous_audio_master':True,'one_hour_render_tested':last>=108000}
    write(final.with_suffix('.qa.json'),report);print(json.dumps(report),flush=True)
if __name__=='__main__':main()
