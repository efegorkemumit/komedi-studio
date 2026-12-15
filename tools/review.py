"""Extract final-MP4 evidence and check audio; this does not certify artistic quality."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import cv2
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--project',required=True);args=a.parse_args()
    project=json.loads((ROOT/'projects'/args.project/'project.json').read_text(encoding='utf8'))
    out=ROOT/'outputs'/args.project;film=out/'film.mp4';cap=cv2.VideoCapture(str(film))
    times=project['review_times'];sheet=Image.new('RGB',(4*240,math.ceil(len(times)/4)*450),'#17191c')
    for idx,t in enumerate(times):
        cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,frame=cap.read()
        if not ok:raise RuntimeError(f'Failed to decode review frame {t}')
        im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));im.save(out/f'final-{t:06.2f}.jpg',quality=94)
        im.thumbnail((232,414));x=idx%4*240;y=idx//4*450;sheet.paste(im,(x+4,y+25));ImageDraw.Draw(sheet).text((x+7,y+5),f'{t:.2f}s',fill='white')
    sheet.save(out/'final-contact.jpg',quality=94)
    for j,shot in enumerate(project['shots'][:4]):
        start=min(shot['start']+.15,shot['end']-.2);duration=min(1.5,shot['end']-start)
        cells=12;tile=Image.new('RGB',(6*180,2*345),'#17191c')
        for n in range(cells):
            t=start+n*duration/cells;cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,frame=cap.read()
            if not ok:raise RuntimeError('Missing motion frame')
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));im.thumbnail((176,313));x=n%6*180;y=n//6*345;tile.paste(im,(x+2,y+24));ImageDraw.Draw(tile).text((x+3,y+4),f'{t:.3f}s',fill='white')
        tile.save(out/f'motion-{j+1}.jpg',quality=94)
    cap.release()
    res=subprocess.run(['ffmpeg','-hide_banner','-i',str(film),'-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True,encoding='utf8',check=True)
    found=re.findall(r'\{\s*"input_i"[\s\S]*?\}',res.stderr)
    levels=json.loads(found[-1]) if found else {}
    report={'project':args.project,'source':'Final MP4 decoded frames','review_frames':times,'motion_samples':min(4,len(project['shots'])),'loudness_measured':levels,'human_listening_review':False,'visual_acceptance':'pending'}
    (out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'project':args.project,'loudness':levels.get('input_i'),'true_peak':levels.get('input_tp')},ensure_ascii=True))
if __name__=='__main__':main()
