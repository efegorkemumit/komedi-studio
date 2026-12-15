"""Check retained-reference audio delay at start, middle and end of each encoded film."""
import json,subprocess
import numpy as np
from studio import ROOT,load_project,write

def pcm(path,duration):
    raw=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-t',str(duration),'-vn','-ac','1','-ar','8000','-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,dtype='<f4').astype(float)

def main():
    checks=[]
    for name in ['reference-01','reference-02']:
        d,out=load_project(name);original=pcm(d['source'],d['duration']);final=pcm(out/'film.mp4',d['duration']);windows=[]
        for t in [2,d['duration']*.5,d['duration']-3]:
            start=round(t*8000);length=8000;radius=240
            a=original[start:start+length];b=final[start-radius:start+length+radius]
            dots=np.correlate(b,a,mode='valid');energies=np.convolve(b*b,np.ones(length),mode='valid')
            scores=dots/np.maximum(1e-12,np.sqrt(energies*np.dot(a,a)));index=int(np.argmax(scores));lag=index-radius
            windows.append({'start_seconds':t,'lag_ms':lag/8,'waveform_similarity':float(scores[index])})
            assert abs(lag)<=8,'Encoded audio delay exceeds one millisecond'
            assert scores[index]>.95,'Audio differs from retained source'
        checks.append({'project':name,'windows':windows});print(name,windows,flush=True)
    write(ROOT/'reports/audio-sync-checks.json',{'method':'8kHz mono waveform cross-correlation in three one-second windows, +/-30ms search; not perceptual or phoneme evaluation','checks':checks,'human_listening_review':False})

if __name__=='__main__':main()
