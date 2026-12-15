"""Align each local TTS take, compare words, mix per language and author editable shots."""
import difflib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

def norm(text):return ''.join(re.findall(r'[^\W_]',text.casefold().replace('i\u0307','i')))

def main():
    runtime=json.loads((ROOT/'runtime.local.json').read_text(encoding='utf8'))
    asr=runtime.get('asr')
    if not asr:raise ValueError('Set local asr deps and models in runtime.local.json')
    sys.path.insert(0,asr['deps'])
    from faster_whisper import WhisperModel
    model=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4,download_root=asr['models'],local_files_only=True)
    rows=json.loads((ROOT/'projects/language-proofs/lines.json').read_text(encoding='utf8'))['lines']
    all_checks=[]
    for lang in ['tr','en','de']:
        parts=[];segments=[];speakers=[];shots=[];captions=[];cursor=.25;rate=24000
        parts.append(np.zeros(round(cursor*rate),dtype=np.int16))
        lang_rows=[r for r in rows if r['lang']==lang]
        for j,row in enumerate(lang_rows):
            src=ROOT/'outputs/language-proofs/raw'/(row['id']+'.wav')
            segs,_=model.transcribe(str(src),language=lang,beam_size=5,word_timestamps=True,condition_on_previous_text=False)
            words=[{'start':w.start,'end':w.end,'word':w.word,'probability':w.probability} for s in segs for w in (s.words or [])]
            heard=' '.join(w['word'].strip() for w in words)
            ratio=difflib.SequenceMatcher(None,norm(row['text']),norm(heard)).ratio()
            check={'id':row['id'],'expected':row['text'],'recognized':heard,'similarity':round(ratio,4),'words_match':ratio>=.92,'human_listening_review':False}
            all_checks.append(check);print(json.dumps(check,ensure_ascii=True),flush=True)
            if not words:raise ValueError('No recognized words: '+row['id'])
            # Preserve raw take. Cut only measured outer silence, with a short margin.
            wavpath=src.with_name(src.stem+'-24k.wav')
            subprocess.run(['ffmpeg','-y','-v','error','-i',str(src),'-ac','1','-ar',str(rate),str(wavpath)],check=True)
            with wave.open(str(wavpath),'rb') as wav:samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2')
            begin=max(0,words[0]['start']-.09);end=min(len(samples)/rate,words[-1]['end']+.18)
            selected=samples[round(begin*rate):round(end*rate)]
            target_peak=26000;peak=max(1,int(np.max(np.abs(selected.astype(np.int32)))))
            gain=min(1.6,target_peak/peak);selected=np.clip(selected.astype(float)*gain,-32760,32760).astype('<i2')
            parts.append(selected);duration=len(selected)/rate
            shifted=[{**w,'start':max(cursor,w['start']-begin+cursor),'end':min(cursor+duration,w['end']-begin+cursor)} for w in words]
            segments.append({'start':cursor,'end':cursor+duration,'text':row['text'],'words':shifted})
            speakers.append({'start':cursor,'end':cursor+duration,'id':row['actor']})
            captions.append((cursor,cursor+duration,row['text']))
            shot_start=0 if j==0 else shots[-1]['end']
            shot_end=cursor+duration+(.4 if j==0 else .35)
            shots.append({'id':row['id'],'start':shot_start,'end':shot_end,'set':'fence','actors':[{'id':row['actor'],'position':[362,1250] if j==0 else [405,1220],'scale':1.36 if j==0 else 1.01,'pose':{'right':'chest','look':1,'angry':True} if j==0 else {'left':'up','look':-.6,'leftMotion':{'from':'rest','start':cursor,'end':cursor+.55}}}]})
            gap=.4 if j==0 else .35;parts.append(np.zeros(round(gap*rate),dtype='<i2'));cursor=shot_end
        output=ROOT/'outputs'/('language-'+lang);output.mkdir(parents=True,exist_ok=True)
        audio=np.concatenate(parts);total=math.ceil(len(audio)/rate*30)/30
        audio=np.pad(audio,(0,round(total*rate)-len(audio)))
        mix=output/'dialogue.wav'
        with wave.open(str(mix),'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(rate);wav.writeframes(audio.tobytes())
        normalized=output/'dialogue-normalized.wav'
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(mix),'-af','loudnorm=I=-16:TP=-1.5:LRA=11','-ar',str(rate),'-ac','1',str(normalized)],check=True)
        with wave.open(str(normalized),'rb') as wav:
            assert wav.getnframes()==len(audio), 'Loudness normalization changed duration'
        normalized.replace(mix)
        shots[-1]['end']=total
        transcript=output/'transcript.json';write(transcript,{'method':'local ASR + scripted text comparison; no phoneme alignment','segments':segments})
        project={'id':'language-'+lang,'title':'Selam diyaloğu · '+lang.upper(),'mode':'scene-timeline','language':lang,'duration':total,'width':1080,'height':1920,'fps':30,'source':mix.relative_to(ROOT).as_posix(),'transcript':transcript.relative_to(ROOT).as_posix(),'audio_mode':'new_synthetic_local_tts','shots':shots,'speakers':speakers,'review_times':[min(.7,total-.1),(shots[0]['end']-.6),shots[1]['start']+.7,total-.6],'review_status':'prototype_not_accepted','known_limits':['Synthetic voices differ from reference performance','Grapheme mouth approximation; not phoneme forced alignment','Listening review pending']}
        write(ROOT/'projects'/('language-'+lang)/'project.json',project)
        def stamp(t):
            ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
        (output/'dialogue.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{text}' for i,(a,b,text) in enumerate(captions))+'\n',encoding='utf8')
    write(ROOT/'reports/language-checks.json',all_checks)
if __name__=='__main__':main()
