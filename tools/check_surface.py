"""Compare v7 skin patches, dark hair regions and pinch ink against source and saved v6."""
import argparse,base64,hashlib,io,math
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from studio import ROOT,browser_session,load_project,project_key,read,write
from inspect_faces import frame
from check_faces import EYES,eyes,hand,iou,skinmask

TIMES={'spiky':(1,5),'elder':(1,16),'youth':(1,12),'narrator':(2,47.3),'doctor':(2,56.3),'grandfather':(2,8.2),'blond':(2,75.5),'girl':(2,22),'mother':(2,4.9)}
HAIR=[('spiky',1,5,[185,320,640,535]),('youth',1,12,[397,515,640,650]),('narrator',2,47.3,[145,265,590,415])]
# Hand-drawn locations on the source's visible ink, before evaluating v7.
PINCH_INK=[[414,489],[427,488],[419,517],[433,515],[405,529],[429,552],[451,525]]

def patch(im,box):
    a=np.asarray(im.crop(box)).astype(np.float32);lum=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    median=np.median(a.reshape(-1,3),axis=0);valid=(np.linalg.norm(a-median,axis=2)<30).astype('float32')
    smooth=cv2.GaussianBlur(lum*valid,(0,0),1.5)/np.maximum(.001,cv2.GaussianBlur(valid,(0,0),1.5))
    keep=cv2.erode(valid,np.ones((3,3),dtype='uint8'))>0;assert np.mean(keep)>.5,'Patch contains too much non-skin detail'
    residual=(lum-smooth)[keep]
    broad=cv2.GaussianBlur(lum*valid,(0,0),2.5)/np.maximum(.001,cv2.GaussianBlur(valid,(0,0),2.5))
    return {'median_rgb':median.tolist(),'detail_rms':float(np.sqrt(np.mean(residual**2))),'broad_rms':float(np.std(broad[keep])),'skin_coverage':float(np.mean(keep))}

def pinch_hand(im):
    # The legacy union included similarly colored background specks beside the
    # fingertips. Keep finger islands within the palm's horizontal extent.
    x,y,x2,y2=380,440,510,585
    mask=cv2.morphologyEx(skinmask(im)[y:y2,x:x2],cv2.MORPH_OPEN,np.ones((3,3),dtype='uint8'))
    _,labels,stats,centers=cv2.connectedComponentsWithStats(mask)
    options=[i for i,s in enumerate(stats) if i and s[4]>15 and s[4]/(s[2]*s[3])>.35 and s[0]>0 and s[1]>0 and s[0]+s[2]<mask.shape[1] and s[1]+s[3]<mask.shape[0]]
    palms=[i for i in options if stats[i,4]>200];assert palms
    main=min(palms,key=lambda i:math.dist(centers[i]+[x,y],[430,530]));left=stats[main,0]-2;right=stats[main,0]+stats[main,2]+2
    keep=[i for i in options if stats[i,0]>=left and stats[i,0]+stats[i,2]<=right and -43<centers[i,1]-centers[main,1]<8 and stats[i,4]<=stats[main,4]*1.8]
    union=np.isin(labels,keep).astype('uint8')*255
    xx,yy,ww,hh=cv2.boundingRect(union);assert ww>20 and hh>20
    shape=union[yy:yy+hh,xx:xx+ww];scale=112/max(ww,hh);shape=cv2.resize(shape,(round(ww*scale),round(hh*scale)),interpolation=cv2.INTER_NEAREST)
    normalized=np.zeros((128,128),dtype='uint8');ox=(128-shape.shape[1])//2;oy=(128-shape.shape[0])//2;normalized[oy:oy+shape.shape[0],ox:ox+shape.shape[1]]=shape
    return normalized,[float(centers[main,0]+x),float(centers[main,1]+y)],int(np.count_nonzero(union))

def hairmask(im,box):
    a=np.asarray(im.crop(box));mask=((a[:,:,0]<100)&(a[:,:,1]<80)&(a[:,:,2]<65)).astype('uint8')*255
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    assert n>1
    return (labels==1+np.argmax(stats[1:,4])).astype('uint8')*255

def ink_distance(im,dy=0):
    a=np.asarray(im);ink=(a[:,:,0]<100)&(a[:,:,1]<80)&(a[:,:,2]<65)
    distances=cv2.distanceTransform((~ink).astype('uint8'),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    return float(np.mean([distances[round(y+dy),x] for x,y in PINCH_INK]))

def finger_gaps(im,center):
    result=[]
    for box in [[-14,-33,-8,-16],[0,-34,6,-17]]:
        x,y,x2,y2=[round(v+center[i%2]) for i,v in enumerate(box)]
        a=np.asarray(im)[y:y2,x:x2].astype(float);r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
        result.append(int(np.count_nonzero((r>130)&(r<235)&(r-g>18)&(r-g<45)&(g-b>8)&(g-b<37))))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');args=ap.parse_args()
    folder=ROOT/'analysis/surface-v7';session=browser_session() if args.preview else None;cache={};keys={};films={}
    renderer=hashlib.sha256((ROOT/'engine/studio.js').read_bytes()).hexdigest()
    def images(n,t):
        k=(n,t)
        if k in cache:return cache[k]
        name=f'reference-{n:02}';d,out=load_project(name);keys[name]=project_key(d)
        if session:
            session[2].evaluate('([d,m])=>loadProject(d,m)',[d,read(out/'mouth.json')]);raw=session[2].evaluate('f=>drawFrame(f)',round(t*30))
            current=Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB').resize((720,1280))
        else:
            qa=read(out/'film.qa.json');assert qa['renderer_sha256']==renderer and qa['project_key']==keys[name]
            current=frame(out/'film.mp4',t);films[name]=hashlib.sha256((out/'film.mp4').read_bytes()).hexdigest()
        cache[k]=(frame(d['source'],t),frame(folder/'baseline-v6'/name/'film.mp4',t),current)
        return cache[k]
    report={'revision':'v7','renderer_sha256':renderer,'project_keys':keys,'skin':[],'hair':[],'pinch':[],'eyes':[],
            'pinch_mask_method':'Same palm-bounded finger component union on source/v6/v7; excludes similarly colored background islands outside the palm horizontal extent. Different from the historical v6 union.',
            'method':'Authored source patches, fitted hair regions, and manually observed pinch ink landmarks. These are development/regression diagnostics, not independent perceptual or whole-film quality scores.',
            'reference_quality_matched':False,'human_listening_review':False}
    sheet=Image.new('RGB',(960,9*130),'#18201b');draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
    try:
        for index,row in enumerate(read(folder/'skin-patches.json')):
            ims=images(*TIMES[row['id']]);boxes=[row['source_box'],row['current_box'],row['current_box']];v=[patch(im,box) for im,box in zip(ims,boxes)]
            record={'id':row['id'],'source_box':boxes[0],'current_box':boxes[1],'source':v[0],'v6':v[1],'v7':v[2]}
            for j,rev in [(1,'v6'),(2,'v7')]:
                record[rev+'_rgb_error']=math.dist(v[0]['median_rgb'],v[j]['median_rgb']);record[rev+'_detail_error']=abs(v[0]['detail_rms']-v[j]['detail_rms']);record[rev+'_broad_error']=abs(v[0]['broad_rms']-v[j]['broad_rms'])
            report['skin'].append(record)
            for j,(im,box) in enumerate(zip(ims,boxes)):
                draw.text((j*320+6,index*130+3),f"{row['id']} · {['SOURCE','V6','V7'][j]}",font=font,fill='#e6c581');sheet.paste(im.crop(box).resize((304,102)),(j*320+6,index*130+24))
        sheet.save(folder/f"skin-patches-{'preview' if args.preview else 'final'}.jpg",quality=96)
        for name,n,t,box in HAIR:
            masks=[hairmask(im,box) for im in images(n,t)]
            report['hair'].append({'id':name,'time':t,'box':box,'v6_dark_region_iou':iou(masks[0],masks[1]),'v7_dark_region_iou':iou(masks[0],masks[2])})
            cv2.imwrite(str(folder/f'{name}-hair-masks.png'),np.hstack(masks))
        for t in [90.8,91.2,92.4]:
            ims=images(2,t);v=[pinch_hand(im) for im in ims]
            cv2.imwrite(str(folder/f'pinch-{t}-skin-masks.png'),np.hstack([q[0] for q in v]))
            dy=v[0][1][1]-530.5111111111111
            report['pinch'].append({'time':t,'v6_skin_iou':iou(v[0][0],v[1][0]),'v7_skin_iou':iou(v[0][0],v[2][0]),'v6_ink_anchor_error':ink_distance(ims[1],dy),'v7_ink_anchor_error':ink_distance(ims[2],dy),'v6_center_error':math.dist(v[0][1],v[1][1]),'v7_center_error':math.dist(v[0][1],v[2][1]),'finger_gap_pixels':{rev:finger_gaps(im,xy[1]) for rev,im,xy in zip(['source','v6','v7'],ims,v)}})
        for name,n,times,box,expected in EYES:
            for t in times:
                v=[eyes(im,box,expected) for im in images(n,t)]
                report['eyes'].append({'id':name,'time':t,'v6_box_error':float(np.abs(np.asarray(v[0])-np.asarray(v[1])).mean()),'v7_box_error':float(np.abs(np.asarray(v[0])-np.asarray(v[2])).mean())})
    finally:
        if session:session[1].close();session[0].stop();session[3].shutdown();session[3].server_close()
    report['summary']={}
    for rev in ['v6','v7']:
        report['summary'][rev+'_skin_rgb_error']=float(np.mean([r[rev+'_rgb_error'] for r in report['skin']]))
        report['summary'][rev+'_skin_detail_error']=float(np.mean([r[rev+'_detail_error'] for r in report['skin']]))
        report['summary'][rev+'_skin_broad_error']=float(np.mean([r[rev+'_broad_error'] for r in report['skin']]))
        report['summary'][rev+'_hair_iou']=float(np.mean([r[rev+'_dark_region_iou'] for r in report['hair']]))
        report['summary'][rev+'_pinch_iou']=float(np.mean([r[rev+'_skin_iou'] for r in report['pinch']]))
        report['summary'][rev+'_eye_box_error']=float(np.mean([r[rev+'_box_error'] for r in report['eyes']]))
    if not args.preview:
        report['film_sha256']=films;motion=read(folder/'pinch-source-motion.json');positions={}
        for rev,path in [('v6',folder/'baseline-v6/reference-02/film.mp4'),('v7',ROOT/'outputs/reference-02/film.mp4')]:
            cap=cv2.VideoCapture(str(path));cap.set(cv2.CAP_PROP_POS_FRAMES,2724);positions[rev]=[]
            for row in motion['samples']:
                ok,raw=cap.read();assert ok
                im=Image.fromarray(cv2.cvtColor(raw,cv2.COLOR_BGR2RGB)).resize((720,1280));xy=pinch_hand(im)[1];positions[rev].append(xy)
            cap.release()
        source=np.array([v[1:3] for v in motion['samples']]);report['encoded_pinch_motion']={'samples':len(source),'source_frequency_hz':motion['active_frequency_hz']}
        for rev in positions:report['encoded_pinch_motion'][rev+'_palm_y_rmse']=float(np.sqrt(np.mean((np.array(positions[rev])[:,1]-source[:,1])**2)))
    write(ROOT/f"reports/surface{'-preview' if args.preview else ''}-checks.json",report)
    print(report['summary'],flush=True)
    for key in ['skin','hair','pinch']:print(key,report[key],flush=True)
    s=report['summary']
    assert s['v7_skin_rgb_error']<s['v6_skin_rgb_error']
    assert s['v7_skin_detail_error']<s['v6_skin_detail_error']
    assert s['v7_pinch_iou']>s['v6_pinch_iou']
    assert s['v7_eye_box_error']<=s['v6_eye_box_error']+1,'Eye geometry regression'
    assert s['v7_hair_iou']>s['v6_hair_iou']
    assert all(min(row['finger_gap_pixels']['v7'])>0 for row in report['pinch']),'A finger gap disappeared'
    if not args.preview:assert report['encoded_pinch_motion']['v7_palm_y_rmse']<2

if __name__=='__main__':main()
