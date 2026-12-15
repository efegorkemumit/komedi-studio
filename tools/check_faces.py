"""Measure source-relative visible eyes and hand silhouettes from actual pixels (v6)."""
import argparse,base64,hashlib,io,itertools,math
import cv2
import numpy as np
from PIL import Image
from studio import ROOT,browser_session,load_project,project_key,read,write
from inspect_faces import frame

EYES=[
 ('spiky',1,[5,5.6],[260,490,480,615],[[342,566],[430,560]]),
 ('elder',1,[16,15.3],[260,590,460,705],[[307,650],[418,650]]),
 ('narrator',2,[47.3,48.2],[235,410,480,530],[[296,478],[422,478]]),
 ('doctor',2,[56.3,55.9],[220,380,500,530],[[300,464],[435,464]]),
 ('blond',2,[75.5,73.4],[390,460,590,625],[[445,575],[528,533]]),
 ('girl',2,[22,23],[130,560,320,735],[[219,689],[276,689]]),
 ('grandfather',2,[8.2,8.6],[180,400,450,645],[[261,478],[385,469]])]
HANDS=[
 ('point',1,5,[185,465,310,630],[243,543]),
 ('pinch',2,91.2,[380,440,510,585],[430,530]),
 ('grip',2,56.3,[550,525,712,735],[630,645]),
 ('cup',1,54.1,[28,738,142,890],[92,809])]

def rgb(im):return np.asarray(im.convert('RGB'))

def eyes(im,box,expected):
 a=rgb(im);x,y,x2,y2=box;hsv=cv2.cvtColor(a[y:y2,x:x2],cv2.COLOR_RGB2HSV)
 mask=cv2.inRange(hsv,(0,0,190),(180,62,255));_,_,stats,_=cv2.connectedComponentsWithStats(mask)
 options=[]
 for u,v,w,h,area in stats[1:]:
  if 80<area<8000 and .4<w/h<1.45 and w>12 and h>15:options.append([float(x+u+w/2),float(y+v+h/2),int(w),int(h)])
 assert len(options)>=2,('Two visible eyes required',box,options)
 return min(itertools.permutations(options,2),key=lambda pair:sum(math.dist(p[:2],q) for p,q in zip(pair,expected)))

def skinmask(im):
 a=rgb(im).astype(float);r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
 return ((r>125)&(r>g*1.19)&(g>b*1.22)&(g<b*2.2)).astype('uint8')*255

def hand(im,box,expected,pose):
 x,y,x2,y2=box;mask=cv2.morphologyEx(skinmask(im)[y:y2,x:x2],cv2.MORPH_OPEN,np.ones((3,3),dtype='uint8'))
 _,labels,stats,centers=cv2.connectedComponentsWithStats(mask)
 options=[i for i,s in enumerate(stats) if i and s[4]>15 and s[4]/(s[2]*s[3])>.35 and s[0]>0 and s[1]>0 and s[0]+s[2]<mask.shape[1] and s[1]+s[3]<mask.shape[0]]
 assert options,('No hand skin',box)
 palms=[i for i in options if stats[i,4]>200];assert palms,('No visible palm',box)
 main=min(palms,key=lambda i:math.dist(centers[i]+[x,y],expected))
 # Include separate finger pads near the palm; exclude background/face components.
 keep=[i for i in options if abs(centers[i,0]-centers[main,0])<34 and ({'pinch':-43,'cup':-45}.get(pose,-60))<centers[i,1]-centers[main,1]<8 and stats[i,4]<=stats[main,4]*1.8]
 union=np.isin(labels,keep).astype('uint8')*255
 xx,yy,ww,hh=cv2.boundingRect(union);assert ww>20 and hh>20,(box,expected,stats[main].tolist(),[(i,stats[i].tolist(),centers[i].tolist()) for i in options])
 shape=union[yy:yy+hh,xx:xx+ww];scale=112/max(ww,hh);shape=cv2.resize(shape,(round(ww*scale),round(hh*scale)),interpolation=cv2.INTER_NEAREST)
 normalized=np.zeros((128,128),dtype='uint8');ox=(128-shape.shape[1])//2;oy=(128-shape.shape[0])//2;normalized[oy:oy+shape.shape[0],ox:ox+shape.shape[1]]=shape
 return normalized,[float(centers[main,0]+x),float(centers[main,1]+y)],int(np.count_nonzero(union))

def iou(a,b):return float(np.count_nonzero((a>0)&(b>0))/max(1,np.count_nonzero((a>0)|(b>0))))

def main():
 a=argparse.ArgumentParser();a.add_argument('--preview',action='store_true');args=a.parse_args()
 session=browser_session() if args.preview else None;cache={};keys={}
 def images(n,t):
  key=(n,t)
  if key in cache:return cache[key]
  name=f'reference-{n:02}';d,out=load_project(name);keys[name]=project_key(d)
  if session:
   session[2].evaluate('([d,m])=>loadProject(d,m)',[d,read(out/'mouth.json')]);raw=session[2].evaluate('f=>drawFrame(f)',round(t*30))
   current=Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB').resize((720,1280))
  else:
   qa=read(out/'film.qa.json');assert qa['renderer_sha256']==hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest() and qa['project_key']==project_key(d),'Re-render before checking faces'
   current=frame(out/'film.mp4',t)
  cache[key]=(frame(d['source'],t),frame(ROOT/'analysis/faces-v6/baseline-v5'/name/'film.mp4',t),current)
  return cache[key]
 report={'renderer_sha256':hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest(),
         'project_keys':keys,'method':'Visible white-eye boxes and normalized skin silhouettes in authored regions. Source pixels are inspection data only. Fitted examples plus another time in each shot; not an independent perceptual benchmark.',
         'eyes':[],'hands':[],'reference_quality_matched':False}
 try:
  for name,n,times,box,expected in EYES:
   for t in times:
    ims=images(n,t);measure=[eyes(im,box,expected) for im in ims]
    old=float(np.abs(np.asarray(measure[1])-np.asarray(measure[0])).mean());new=float(np.abs(np.asarray(measure[2])-np.asarray(measure[0])).mean())
    report['eyes'].append({'character':name,'time':t,'source':measure[0],'v5':measure[1],'v6':measure[2],'v5_mean_absolute_box_error':old,'v6_mean_absolute_box_error':new})
  for name,n,t,box,expected in HANDS:
   ims=images(n,t);m=[hand(im,box,expected,name) for im in ims]
   report['hands'].append({'pose':name,'time':t,'v5_normalized_skin_iou':iou(m[0][0],m[1][0]),'v6_normalized_skin_iou':iou(m[0][0],m[2][0]),
                           'source_skin_center':m[0][1],'v5_skin_center':m[1][1],'v6_skin_center':m[2][1],
                           'v5_center_error':math.dist(m[0][1],m[1][1]),'v6_center_error':math.dist(m[0][1],m[2][1]),'visible_skin_pixels':[v[2] for v in m]})
   strip=np.hstack([q[0] for q in m]);cv2.imwrite(str(ROOT/f'analysis/faces-v6/{name}-skin-masks.png'),strip)
 finally:
  if session:session[1].close();session[0].stop();session[3].shutdown();session[3].server_close()
 report['summary']={'eye_pairs':len(report['eyes']),'v5_eye_box_error':float(np.mean([v['v5_mean_absolute_box_error'] for v in report['eyes']])),
                    'v6_eye_box_error':float(np.mean([v['v6_mean_absolute_box_error'] for v in report['eyes']])),
                    'v5_hand_iou':float(np.mean([v['v5_normalized_skin_iou'] for v in report['hands']])),
                    'v6_hand_iou':float(np.mean([v['v6_normalized_skin_iou'] for v in report['hands']]))}
 if not args.preview:
  report['film_sha256']={f'reference-{n:02}':hashlib.sha256((ROOT/f'outputs/reference-{n:02}/film.mp4').read_bytes()).hexdigest() for n in [1,2]}
 write(ROOT/('reports/faces-preview-checks.json' if args.preview else 'reports/faces-checks.json'),report)
 print(report['summary'],flush=True)
 for item in report['eyes']:print(item['character'],item['time'],item['v5_mean_absolute_box_error'],item['v6_mean_absolute_box_error'])
 for item in report['hands']:print(item['pose'],item['v5_normalized_skin_iou'],item['v6_normalized_skin_iou'])
 assert report['summary']['v6_eye_box_error']<report['summary']['v5_eye_box_error']*.65
 assert report['summary']['v6_hand_iou']>report['summary']['v5_hand_iou']
 assert all(v['v6_normalized_skin_iou']>.45 for v in report['hands'])
 assert all(v['v6_center_error']<v['v5_center_error'] for v in report['hands'])

if __name__=='__main__':main()
