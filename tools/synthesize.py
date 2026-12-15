"""Synthesize language proof lines with the already installed local TTS model."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only');parser.add_argument('--seed',type=int)
    args=parser.parse_args()
    import torch
    import soundfile as sf
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    runtime=json.loads((ROOT/'runtime.local.json').read_text(encoding='utf8'))
    data=json.loads((ROOT/'projects/language-proofs/lines.json').read_text(encoding='utf8'))
    out=ROOT/'outputs/language-proofs/raw';out.mkdir(parents=True,exist_ok=True)
    rows=[r for r in data['lines'] if not args.only or r['id']==args.only]
    rows=[r for r in rows if args.seed is not None or not (out/(r['id']+'.wav')).exists()]
    if not rows:return
    torch.set_num_threads(3)
    model=ChatterboxMultilingualTTS.from_local(runtime['tts_models'],device='cuda' if torch.cuda.is_available() else 'cpu',t3_model='v3')
    for row in rows:
        ref=ROOT/'assets/voices'/(row['voice']+'.wav');seed=args.seed if args.seed is not None else row['seed']
        target=out/(row['id']+(f'-seed{seed}' if args.seed is not None else '')+'.wav')
        torch.manual_seed(seed);started=time.time()
        audio=model.generate(row['text'],language_id=row['lang'],audio_prompt_path=str(ref),temperature=.55,cfg_weight=0,exaggeration=.4,repetition_penalty=1.75)
        a=audio.squeeze().detach().cpu().numpy();sf.write(target,a,model.sr)
        meta={**row,'seed':seed,'seconds':len(a)/model.sr,'elapsed':time.time()-started,'reference_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'source':data['voice_provenance'],'human_listening_review':False}
        target.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({'id':row['id'],'seconds':meta['seconds'],'path':str(target)},ensure_ascii=True),flush=True)
if __name__=='__main__':main()
