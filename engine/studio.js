/* Editable Canvas artwork and articulated actors. Drawn for the supplied reference studies.
   No source video frames are used by this renderer. Time is seekable and deterministic. */
(() => {
'use strict';
const canvas=document.querySelector('#film'), g=canvas.getContext('2d');
const W=720,H=1280, INK='#302015';
let project, speech=[], backgrounds=new Map(), rigRecords=[], mouthRecords=[], actionRecords=[];
const world=(m,p)=>[(m.a*p[0]+m.c*p[1]+m.e)*W/canvas.width,(m.b*p[0]+m.d*p[1]+m.f)*H/canvas.height];
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
const lerp=(a,b,t)=>a+(b-a)*t;
function rng(seed){return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}}
// Static pigment and gently uneven contours live in drawing coordinates.
// No time seed: surface detail follows the actor instead of boiling every frame.
const inkCache=new Map(),paintCache=new Map(),noiseFields=new Map();let skinColors=new Set();
const profile=()=>project?.reference===1?'bold':'paper';
function field(style){if(noiseFields.has(style))return noiseFields.get(style);const size=256,values=new Float32Array(size*size),r=rng(style==='bold'?491:991),octaves=[];
 for(const [cell,weight]of [[64,.43],[24,.25],[8,.17],[2,.1],[1,.05]]){const n=Math.ceil(size/cell),grid=Array.from({length:n*n},()=>r()*2-1);octaves.push({n,cell,weight,grid})}
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){let value=0;for(const o of octaves){const fx=x/size*o.n,fy=y/size*o.n,ix=Math.floor(fx),iy=Math.floor(fy),u=ease(fx-ix),v=ease(fy-iy),at=(a,b)=>o.grid[(b%o.n)*o.n+(a%o.n)];value+=lerp(lerp(at(ix,iy),at(ix+1,iy),u),lerp(at(ix,iy+1),at(ix+1,iy+1),u),v)*o.weight}values[y*size+x]=value}
 noiseFields.set(style,values);return values}
function pigment(color){if(typeof color!=='string'||!/^#[0-9a-f]{6}$/i.test(color))return color;const style=profile(),key=style+color;if(paintCache.has(key))return paintCache.get(key);const rgb=[1,3,5].map(i=>parseInt(color.slice(i,i+2),16));if(Math.max(...rgb)<62)return color;
 const c=document.createElement('canvas');c.width=c.height=256;const ctx=c.getContext('2d'),im=ctx.createImageData(256,256),values=field(style);const strength=skinColors.has(color)?(style==='paper'?9:2.5):style==='paper'?23:11;
 for(let i=0;i<values.length;i++){const delta=values[i]*strength;for(let k=0;k<3;k++)im.data[i*4+k]=clamp(rgb[k]+delta*(k===2?.83:1),0,255);im.data[i*4+3]=255}ctx.putImageData(im,0,0);const pattern=g.createPattern(c,'repeat');paintCache.set(key,pattern);return pattern}
const pathProbe=document.createElementNS('http://www.w3.org/2000/svg','path');
function inkPath(d,width){const style=profile(),key=style+'|'+Math.round(width*10)+'|'+d;if(inkCache.has(key))return inkCache.get(key);const result=new Path2D(),parts=d.match(/[Mm][^Mm]*/g)||[d];
 for(const part of parts){pathProbe.setAttribute('d',part);let length;try{length=pathProbe.getTotalLength()}catch{result.addPath(new Path2D(part));continue}if(!Number.isFinite(length)||length<5){result.addPath(new Path2D(part));continue}const steps=Math.min(420,Math.max(4,Math.ceil(length/6))),closed=/[Zz]\s*$/.test(part),a=pathProbe.getPointAtLength(0),phase=a.x*.023+a.y*.017;const amp=Math.min(style==='paper'?1.05:.65,.16*width+.18)*Math.min(1,length/60);
  for(let j=0;j<=steps;j++){const distance=length*j/steps,p=pathProbe.getPointAtLength(distance),b=pathProbe.getPointAtLength(Math.min(length,distance+.8)),c=pathProbe.getPointAtLength(Math.max(0,distance-.8)),dx=b.x-c.x,dy=b.y-c.y,len=Math.hypot(dx,dy)||1;const envelope=closed?1:Math.sin(Math.PI*j/steps);const offset=amp*(Math.sin(distance*.087+phase)+.3*Math.sin(distance*.211+phase*2))*envelope;const x=p.x-dy/len*offset,y=p.y+dx/len*offset;j?result.lineTo(x,y):result.moveTo(x,y)}if(closed)result.closePath()}
 if(inkCache.size>2400)inkCache.delete(inkCache.keys().next().value);inkCache.set(key,result);return result}
function path(d,fill,stroke=INK,width=4){let p=inkPath(d,width);if(fill){g.fillStyle=pigment(fill);g.fill(p)}if(stroke){g.strokeStyle=pigment(stroke);g.lineWidth=width;g.lineJoin='round';g.lineCap='round';g.stroke(p)}}
function oval(x,y,rx,ry){const p=new Path2D(),steps=48;for(let j=0;j<=steps;j++){const a=j/steps*Math.PI*2,k=1+.009*Math.sin(a*3+.7)+.006*Math.sin(a*7+1.3),xx=x+Math.cos(a)*Math.max(.1,rx)*k,yy=y+Math.sin(a)*Math.max(.1,ry)*k;j?p.lineTo(xx,yy):p.moveTo(xx,yy)}p.closePath();return p}
function ellipse(x,y,rx,ry,fill,stroke=INK,lw=4){const p=oval(x,y,rx,ry);if(fill){g.fillStyle=pigment(fill);g.fill(p)}if(stroke){g.strokeStyle=pigment(stroke);g.lineWidth=lw;g.stroke(p)}}
function rect(x,y,w,h,c,stroke=null,lw=3){g.fillStyle=pigment(c);g.fillRect(x,y,w,h);if(stroke)path(`M${x} ${y}h${w}v${h}h${-w}Z`,null,stroke,lw)}
function line(a,b,c=INK,w=4){path(`M ${a[0]} ${a[1]} L ${b[0]} ${b[1]}`,null,c,w)}
function label(text,x,y,size,color=INK,align='center',font='Georgia'){g.font=`bold ${size}px ${font}`;g.textAlign=align;g.textBaseline='middle';g.fillStyle=color;g.fillText(text,x,y)}
function grain(seed=731){const n=document.createElement('canvas');n.width=W;n.height=H;const c=n.getContext('2d'),im=c.createImageData(W,H),r=rng(seed);for(let i=0;i<im.data.length;i+=4){const v=110+r()*135;im.data[i]=v;im.data[i+1]=v;im.data[i+2]=v;im.data[i+3]=24+r()*24}c.putImageData(im,0,0);return n}
const paper=grain();
function wash(seed,color){let r=rng(seed);g.save();g.globalAlpha=.055;for(let i=0;i<850;i++)ellipse(r()*W,r()*H,8+r()*75,2+r()*24,color,null);g.restore()}
function sky(){const grad=g.createLinearGradient(0,0,0,700);grad.addColorStop(0,'#dfc58e');grad.addColorStop(1,'#f0d6a3');rect(0,0,W,H,grad);wash(1,'#a58f65');g.save();g.globalAlpha=.55;for(let [x,y] of [[145,78],[480,48]]){ellipse(x,y,105,28,'#f3e3bf',null);ellipse(x-55,y-5,35,21,'#f3e3bf',null)}g.restore();path('M0 215 Q90 161 180 198 T370 203 T590 195 L720 180 L720 700 L0 700Z','#a9a06a',null);path('M0 252 Q130 185 280 249 T560 241 L720 210 L720 700L0 700Z','#939161',null)}
function ground(y=985){rect(0,y,W,H-y,'#b59a68');const r=rng(22);for(let i=0;i<130;i++){const x=r()*W,yy=y+r()*(H-y);ellipse(x,yy,2+r()*8,1+r()*5,'#aa956e','#54422c',1.3)}wash(34,'#937848')}
function fence(sign=false,jars=false){sky();for(let x=-25,i=0;x<W;x+=100,i++){path(`M ${x}  985V225L ${x+48}   ${198+(i%3)*4} L ${x+100}  225V985Z`,['#96653d','#93623b','#8d5d38'][i%3],INK,3.8);ellipse(x+48,254,3,3,INK,null);for(let k=0;k<5;k++)path(`M ${x+18}   ${360+k*112} q22 8 56 1`,null,'#785339',1.4)}rect(0,285,720,31,'#79502e',INK,4);rect(0,904,720,32,'#825a36',INK,4);ground();if(sign){g.save();g.translate(125,359);g.rotate(-.045);path('M-117-87L127-91L125 79L-121 84Z','#e5d4a5','#4d3c23',4);ellipse(-108,-74,4,4,INK,null);ellipse(111,-77,4,4,INK,null);label('DİKKAT!',3,-39,34,'#a13d2c');label('YILAN VAR',3,27,27);path('M-95 57l25 11 25-12 25 10 25-12 25 10 25-12 25 9 24-12',null,'#5d7c38',4);g.restore()}if(jars){rect(0,505,325,21,'#70502f',INK,3);[[13,374,81,130],[112,340,84,165],[216,385,78,120]].forEach(([x,y,w,h])=>{rect(x,y,w,h,'#a29c7e',INK,3);rect(x-4,y-8,w+8,18,'#73613b',INK,3);line([x+12,y+28],[x+12,y+h-20],'#ded6b8',6);line([x+w-10,y+12],[x+w-10,y+h],'#716a50',3)})}}
function brickWall(){rect(0,0,W,H,'#d2c499');wash(42,'#8d7a50');const r=rng(44);g.save();g.globalAlpha=.25;for(let row=0;row<12;row++)for(let col=-1;col<6;col++){const x=col*150+(row%2)*75,y=455+row*76;path(`M ${x+7}   ${y+5} h128q10 0 10 12v43q0 10-12 10H ${x+9} q-8 0-8-10v-42q0-13 6-13Z`,'#eee1b8',null)}g.restore();rect(0,0,W,450,'#caba8c');wash(23,'#947449')}
function chair(x,y,s=1){g.save();g.translate(x,y);g.scale(s,s);path('M-95 310L-92-52l12-14 10 14-4 362M93 310L91-51l-12-15-10 15 4 361',null,'#745130',14);for(let yy=0;yy<160;yy+=53)path(`M-98  ${yy} L98  ${yy+2} L95  ${yy+21} L-96  ${yy+19} Z`,'#a16b38',INK,3);g.restore()}
function terrace(close=false){brickWall();if(close){chair(188,281,1.05);chair(610,281,1.05);rect(0,0,30,610,'#67452b',INK,5)}else{rect(220,20,215,555,'#65472d',INK,4);rect(244,51,165,260,'#8eafb0',INK,4);line([326,51],[326,310],'#d3dad0',3);ellipse(407,380,7,7,'#ba9e4d',INK,2);rect(510,20,196,290,'#8daeb0',INK,4);line([608,20],[608,310],INK,4);chair(570,603,.68);chair(295,603,.68);path('M0 0Q50 80 98 20Q144 82 190 15Q230 58 280 6Q340 76 390 20Q430 65 480 12Q530 65 580 5Q650 70 720 16L720 0Z','#5e7b43',INK,3)} }
function table(x=360,y=900,s=1){g.save();g.translate(x,y);g.scale(s,s);path('M-450 0L450 0L442 99Q220 93 0 100L-440 93Z','#8c572e',INK,5);rect(-450,-40,900,40,'#e3d9b3');for(let xx=-450;xx<450;xx+=81)rect(xx,-40,39,40,'#bb5849');line([-450,-40],[450,-40],INK,4);path('M-340-43L-334-137L-60-136L-49-43Z','#9e6a3a',INK,4);for(let k=0;k<6;k++)path(`M ${-326+k*45}  -47l21-78 21 78Z`,k%2?'#e9dab2':'#62351f',null);ellipse(-224,-89,13,13,'#f1e9d1',null);ellipse(-168,-88,13,13,'#31231a',null);path('M77-47l2-70-8-19 10-13 33 0 11 13-10 18v71Z','#973a29',INK,3);rect(80,-140,10,73,'#c6644d');ellipse(96,-43,39,9,'#ece3c9',INK,3);g.restore()}
function office(){rect(0,0,W,H,'#a8b89a');wash(7,'#637d5f');rect(0,450,W,760,'#99af95');line([0,451],[720,452],'#5d6046',5);line([0,1210],[720,1208],'#5b5440',5);rect(0,1213,W,67,'#c3b58b');rect(30,35,132,164,'#855c36',INK,4);rect(39,45,114,143,'#e2dab8',INK,3);for(let i=0;i<6;i++)line([54,76+i*13],[129,76+i*13],'#9d9474',2);ellipse(123,163,10,10,'#b85938',null);rect(500,75,220,280,'#c3d4ce',INK,4);for(let y=93;y<350;y+=23)rect(502,y,218,9,'#d7cdb0');path('M-15-20H273V290L-15 288Z','#e5dcc1','#554734',4);path('M73-30L68 130 1 249M68 130L143 249',null,'#635747',6)}
function hospital(){rect(0,0,W,H,'#bbd4cb');wash(15,'#7d9988');rect(0,230,720,700,'#d2c89f',INK,5);for(let y=280;y<660;y+=140)for(let x=40;x<720;x+=140){rect(x,y,95,105,'#9bbbc0',INK,4);line([x+18,y+8],[x+18,y+94],'#b7d0cf',4)}rect(230,740,270,190,'#4f6660',INK,5);rect(180,620,370,85,'#466d7a',INK,4);rect(142,625,50,70,'#b64037',INK,3);label('H',167,660,39,'#f2ebd5','center','Arial');label('ÖZEL HASTANE',369,661,29,'#f2ebd5','center','Arial');rect(0,935,W,345,'#aa9e82');ellipse(95,875,47,54,'#5d7c4a',INK,3);path('M65 895l8 55h45l9-55Z','#aa5a34',INK,3)}
function theatre(){rect(0,0,W,H,'#9db5a1');const r=rng(12);for(let y=0;y<H;y+=110)for(let x=0;x<W;x+=110){rect(x+1,y+1,108,108,`rgba(220,226,183,${.015+r()*.045})`);line([x,y],[x+110,y],'#849c88',1);line([x,y],[x,y+110],'#849c88',1)}rect(0,1020,W,260,'#a3aa8b');ellipse(341,90,170,59,'#ded7b8','#5e6550',5);ellipse(341,110,139,31,'#f5e9be',null);ellipse(66,251,61,61,'#d5dfd2','#5e6b58',4);line([66,251],[66,205],'#68765f',3);line([66,251],[96,261],'#68765f',3);rect(610,275,110,190,'#4d5d4f',INK,4);path('M624 383l20 0 6-35 9 70 8-45h43',null,'#90b46d',3)}
function bed(){path('M235 850L720 836V1010L222 1026Z','#9db9a6','#4f6451',5);path('M283 881q125-20 220-18t217 0V1010L222 1026Z','#96b39f','#4f6451',4);line([300,1020],[289,1175],'#766d53',13);line([666,1011],[670,1164],'#766d53',13)}
function home(){rect(0,0,W,H,'#c8b784');for(let x=0;x<W;x+=44){line([x,0],[x,H],'#baaa78',1);for(let y=16;y<H;y+=60)ellipse(x+15,y,2,3,'#b6a372',null)}rect(330,180,295,345,'#72949d',INK,4);line([478,180],[478,520],'#ddd0a4',9);line([330,346],[620,346],'#ddd0a4',9);path('M305 170Q275 310 293 520L341 550Q371 350 350 180Z','#a64c3c',INK,4);path('M607 170Q650 330 628 530L578 551Q568 310 579 180Z','#a64c3c',INK,4);rect(54,270,94,128,'#765235',INK,4);rect(66,282,70,104,'#b99c72');ellipse(88,317,11,14,'#5d4634',null);ellipse(116,319,11,14,'#5d4634',null);rect(77,331,50,40,'#5d4634');rect(0,860,W,420,'#9c7051');path('M140 958L600 958L720 1280H0Z','#9c3f31',INK,4);for(let y=990;y<1280;y+=75)for(let x=80;x<720;x+=110){path(`M ${x}   ${y} l30 30-30 30-30-30Z`,'#dab85b','#475b57',7)}}
function park(){rect(0,0,W,H,'#ddc18e');sky();rect(0,760,W,520,'#7b9257');path('M255 700L430 700L650 1280H34Z','#cdbd92',null);path('M550 850L565 275L601 262L620 850Z','#7b512d',INK,4);[[580,180,130,130],[665,260,110,123],[505,285,110,105],[618,355,100,90]].forEach(a=>ellipse(...a,'#6b8d4d','#385735',3));rect(30,220,20,680,'#6d5033',INK,3);rect(13,200,55,82,'#e7d6a7',INK,4)}
function car(){rect(0,0,W,H,'#b6af8d');rect(0,151,W,750,'#4c4031');rect(35,286,650,465,'#e1c795',INK,5);g.save();g.beginPath();g.rect(35,286,650,465);g.clip();g.translate(0,270);sky();g.restore();path('M30 275L72 166 110 170 83 279Z','#72634e',null);rect(296,103,124,37,'#4a514b',INK,5);rect(306,111,104,20,'#a9bcb8');for(let yy=780;yy<1060;yy+=23)for(let xx=80;xx<310;xx+=23)ellipse(xx,yy,7,8,'#ad8b51','#635038',2);line([357,142],[347,326],'#aa4f35',2);ellipse(348,335,16,17,'#e3ddbf','#376390',5);ellipse(348,335,7,7,'#314659',null)}
function carFront(){rect(0,993,720,287,'#3e392f');path('M31 1080L33 1021H282V1082Z','#cfccb4',INK,3);ellipse(535,1015,128,96,null,'#25251e',18);ellipse(535,1015,22,21,'#534834',INK,5);line([535,1015],[426,1004],'#25251e',14);line([535,1015],[639,1004],'#25251e',14);line([535,1015],[549,1101],'#25251e',14)}
function carRear(close){
 rect(0,0,W,H,'#ada88c');rect(0,174,720,430,'#dfbb82');wash(19,'#a78d60');
 path('M0 485Q110 418 238 469T480 477T720 440V680H0Z','#a69c65',null);path('M0 525Q115 454 238 492T490 510T720 477V680H0Z','#958e5c',null);ground(600);
 if(close)path('M0 165H94L42 1033H0Z','#ada88c',INK,4);else rect(0,710,W,570,'#36332c');
 const x=close?447:327;rect(x+93,86,14,33,'#3a2c21',INK,3);rect(x,117,200,46,'#3e3528',INK,4);rect(x+12,126,177,29,'#91a7a4');
}
function rearCharm(t,close){
 const a=project.actions?.carCharm||{},pivot=[close?546:426,163],period=a.period||1.4,peak=a.rightPeak||53.7,angle=(a.amplitude||38)/146*Math.cos((t-peak)/period*Math.PI*2),end=[pivot[0]+Math.sin(angle)*146,pivot[1]+Math.cos(angle)*146];
 line(pivot,end,'#a74b36',2.5);ellipse(...end,21,23,'#1c467c',INK,3);ellipse(...end,15,17,'#e1e0c9',null);ellipse(...end,9,11,'#5296b1',null);ellipse(...end,4,6,'#203c5d',null);line([end[0]-2,end[1]+22],[end[0]-8,end[1]+47],'#a74b36',2);line([end[0]+2,end[1]+22],[end[0]+8,end[1]+47],'#a74b36',2);
 actionRecords.push({kind:'pendulum',pivot,end,angle});
}
function rearSnake(t,close){
 if(t<50.1)return;const enter=ease((t-50.1)/.4),y=close?0:(1-enter)*330;g.save();g.translate(0,y);
 path('M720 1040Q646 954 585 913Q527 875 523 790',null,INK,49);path('M720 1040Q646 954 585 913Q527 875 523 790',null,'#739545',35);
 for(let i=0;i<22;i++){const u=i/21,x=520+194*u*u,yy=792+243*u;ellipse(x,yy,6,8,'#bdc568',null)}
 ellipse(509,758,38,49,'#6b963b',INK,7);ellipse(496,745,13,19,'#e7e7c5',INK,3);ellipse(524,741,13,19,'#e7e7c5',INK,3);ellipse(493,746,6,10,INK,null);ellipse(524,742,6,10,INK,null);path('M485 781Q508 800 533 774',null,INK,4);g.restore();
}
function backdrop(kind){const key=profile()+'-'+kind+'-'+canvas.width+'x'+canvas.height;if(backgrounds.has(key)){g.drawImage(backgrounds.get(key),0,0,W,H);return}const transform=g.getTransform();g.save();g.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);({fence:()=>fence(true),jars:()=>fence(false,true),terrace:()=>terrace(false),terrace_close:()=>terrace(true),office,hospital,theatre,home,park,car,car_rear_wide:()=>carRear(false),car_rear_close:()=>carRear(true)}[kind]||office)();const c=document.createElement('canvas');c.width=canvas.width;c.height=canvas.height;c.getContext('2d').drawImage(canvas,0,0);g.restore();backgrounds.set(key,c);g.drawImage(c,0,0,W,H)}

// Arms use constant bone lengths and solved elbows. Hands follow the wrist.
function solveArm(a,target,l1,l2,bend){let dx=target[0]-a[0],dy=target[1]-a[1],dist=Math.hypot(dx,dy);const d=clamp(dist,Math.abs(l1-l2)+.1,l1+l2-.1),angle=Math.atan2(dy,dx),offset=Math.acos(clamp((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1)),el=[a[0]+Math.cos(angle+bend*offset)*l1,a[1]+Math.sin(angle+bend*offset)*l1];return {el,wrist:[a[0]+Math.cos(angle)*d,a[1]+Math.sin(angle)*d],reach_error:Math.max(0,dist-(l1+l2))}}
function hand(x,y,skin,pose='relaxed',angle=0,heavy=4){
 g.save();g.translate(x,y);g.rotate(angle);const bold=profile()==='bold';if(bold)heavy*=1.3;
 if(pose==='point'&&bold){path('M-9-17L-10-42Q-9-51-2-50Q6-49 6-42L7-16Z',skin,INK,heavy*.75);ellipse(0,1,23,23,skin,INK,heavy*1.2)}
 else if(pose==='point'){path('M-20 10L-20-8-9-15-9-35Q-8-44-2-43Q5-43 5-36L5-14 18-12 24-1 20 17 5 23-13 19Z',skin,INK,heavy);path('M5-14L6 3M-10 1L-8 12',null,INK,heavy*.65)}
 else if(pose==='open'){path('M-17 13L-25-7Q-28-17-19-13L-12-3-14-31Q-14-40-8-37L-4-17-3-40Q0-47 5-40L7-17 12-34Q17-41 21-33L17-12 25-25Q34-29 33-19L22 9Q17 26-3 23Z',skin,INK,heavy)}
 else if(pose==='cupped'){for(const [xx,yy]of [[-26,-20],[-15,-29],[-1,-33],[11,-32]])ellipse(xx,yy,7.3,7.3,skin,INK,heavy*.8);ellipse(27,-2,6,9,skin,INK,heavy*.8);ellipse(0,0,24,24,skin,INK,heavy*1.4)}
 else if(pose==='grip'){path('M-20-10L-27-22-24-35-12-29-6-18Z',skin,INK,heavy);path('M-22-12L-6-23 12-19 25-7 25 9 15 23-3 29-21 19-27 4Z',skin,INK,heavy)}
 else if(pose==='tap-front'){path('M-23-14L-7-24 16-18 26-18 30-10 23-2 15 21-13 20-27 2Z',skin,INK,heavy);path('M-21-7L-4-2M-23 3L-7 7M16-18L23-2',null,INK,2)}
 else if(pose==='tap-back'){path('M-20-15L-5-23 18-15 23 9 8 23-16 18-25 0Z',skin,INK,heavy);path('M2-10L6 10',null,INK,2)}
 else if(pose==='pinch'){heavy*=2.3;path('M-25-9L-20-21-16-43-8-27-2-44 5-25 15-21 23-7 19 7 6 19-10 19-24 10Z',skin,INK,heavy);path('M-14-33L-13-20-11-17Z','#c09f89',null);path('M0-33L1-20 3-17Z','#c09f89',null);path('M-20-21L-11-13-8-27 3-15 5-25',null,INK,heavy)}
 else if(pose==='fist'){path('M-22-10L-8-20 10-18 23-7 24 10 10 24-10 22-24 8Z',skin,INK,heavy);path('M-17-2L-3 3M-16 7L-4 11',null,INK,heavy*.65)}
 else{ellipse(0,0,21,19,skin,INK,heavy);if(!bold)path('M-12 6h23',null,INK,2.5)}
 g.restore();
}
const looks={
 spiky:{skin:'#c48d59',shirt:'#eee3c2',pants:'#715238',hair:'#4a3b2e',style:'angular',headY:-632,headW:105,headH:139,mouthY:64,mouthW:45,bodyY:-481,bodyEnd:-209,shoulder:77,l1:123,l2:116,arm:48,ink:8.5},
 elder:{skin:'#d5a06d',shirt:'#e7e0c5',pants:'#4e4837',hair:'#e4dcc4',style:'round',headY:-492,headW:122,headH:112,mouthY:62,mouthW:35,bodyY:-388,bodyEnd:-161,shoulder:91,l1:107,l2:103,arm:49,ink:7.3},
 youth:{skin:'#d69c65',shirt:'#c99a2e',pants:'#3f4b67',hair:'#30231a',style:'slim',headY:-507,headW:94,headH:124,mouthY:66,mouthW:32,bodyY:-387,bodyEnd:-166,shoulder:73,l1:104,l2:100,arm:39,ink:6.3},
 narrator:{skin:'#d8a674',shirt:'#bc8b28',pants:'#70503a',hair:'#2b201a',style:'soft',headY:-570,headW:128,headH:120,mouthY:68,mouthW:29,bodyY:-465,bodyEnd:-230,shoulder:99,l1:123,l2:117,arm:48,ink:2.8},
 blond:{skin:'#e4bb85',shirt:'#527f91',pants:'#456879',hair:'#d9b756',style:'soft',headY:-582,headW:110,headH:122,mouthY:66,mouthW:31,bodyY:-460,bodyEnd:-225,shoulder:95,l1:130,l2:126,arm:44,ink:2.8},
 girl:{skin:'#dda978',shirt:'#ba6650',pants:'#49634d',hair:'#71503b',style:'soft',headY:-555,headW:107,headH:119,mouthY:65,mouthW:31,bodyY:-438,bodyEnd:-217,shoulder:85,l1:116,l2:110,arm:39,ink:2.8},
 doctor:{skin:'#d2a272',shirt:'#709789',pants:'#6e694b',hair:'#887052',style:'soft',headY:-550,headW:128,headH:109,mouthY:65,mouthW:38,bodyY:-445,bodyEnd:-215,shoulder:95,l1:120,l2:114,arm:43,ink:2.8},
 mother:{skin:'#d8ab79',shirt:'#6b833d',pants:'#746141',hair:'#8a586f',style:'soft',headY:-524,headW:123,headH:124,bodyY:-404,bodyEnd:-122,shoulder:100,l1:112,l2:106,arm:45,ink:2.8}
};
// Character-specific feature proportions; the source channels use different face systems.
Object.assign(looks.spiky,{faceX:6,eyeX:42,eyeY:-18,eyeRX:27,eyeRY:29});
Object.assign(looks.elder,{headW:113,eyeX:40,eyeY:-9,eyeRX:20.5,eyeRY:21.5});
Object.assign(looks.youth,{faceX:-14,headY:-482,headW:76,headH:112,eyeX:31,eyeY:-12,eyeRX:19,eyeRY:27,mouthY:54,mouthW:24,bodyY:-371});
Object.assign(looks.narrator,{faceX:-3,headW:124,eyeX:38.5,eyeY:-2,eyeRX:18,eyeRY:21,browWidth:6.2});
Object.assign(looks.doctor,{skin:'#d9a675',headY:-535,headW:145,headH:134,eyeX:44,eyeY:-11,eyeRX:18.5,eyeRY:24,browWidth:3.5,browColor:'#5a3d2b',eyeGazeX:12});
Object.assign(looks.blond,{eyeX:37,eyeY:3,eyeRX:20.5,eyeRY:25,eyeGazeX:10});
Object.assign(looks.girl,{eyeX:35,eyeY:6,eyeRX:17,eyeRY:21,browWidth:3.5,browGap:22});
Object.assign(looks.mother,{eyeRX:18,eyeRY:22,browWidth:5.5,browColor:'#322319',mouthW:43});
looks.grandfather={...looks.doctor,skin:'#c4a274',shirt:'#776144',pants:'#5c4d3c',hair:'#c9c8ae',browColor:'#c9c8ae',eyeGazeX:8,eyeX:44,eyeY:-9,eyeRX:19,eyeRY:24};
// Skin uses a quiet pigment field; paper/clothing retain their stronger wash.
for(const [id,skin]of Object.entries({spiky:'#c88e62',elder:'#dea271',youth:'#d09261',narrator:'#d79968',doctor:'#dba170',blond:'#f0c9a6',girl:'#e0af88',grandfather:'#ce9c76',mother:'#e1a97b'}))looks[id].skin=skin;
skinColors=new Set(Object.values(looks).map(v=>v.skin));
function sleeve(a,target,L,bend){const solved=solveArm(a,target,L.l1,L.l2,bend);const d=`M${a[0]} ${a[1]}L${solved.el[0]} ${solved.el[1]}L${solved.wrist[0]} ${solved.wrist[1]}`;path(d,null,INK,L.arm+L.ink*2);path(d,null,L.skin,L.arm);if(L.id!=='spiky')path(d,null,L.shirt,L.arm-1);return solved.wrist}
function shoe(x,L){if(L.style!=='soft'){ellipse(x,-13,49,19,L.id==='youth'?'#e6deca':'#48382a',INK,L.ink);return}path(`M${x-42} -23L${x-19} -33 ${x+21} -31 ${x+44} -16 ${x+44} -2 ${x+10} 8 ${x-29} 5 ${x-44} -8Z`,L.id==='blond'||L.id==='doctor'?'#e5dcc7':'#6a4c37',INK,L.ink)}
function legs(L){const e=L.bodyEnd;path(`M-67  ${e-17} L-70-20Q-44-10-14-19L-3  ${e+15} L14-17Q44-5 70-21L62  ${e-18} Z`,L.pants,INK,L.ink);line([0,e+25],[-5,-22],INK,L.ink*.65);shoe(-45,L);shoe(47,L)}
function body(L){const top=L.bodyY,e=L.bodyEnd;path(`M-79  ${top} Q-114  ${top+14} -104  ${top+75} L-82  ${e} Q0  ${e+17} 86  ${e} L106  ${top+66} Q110  ${top+4} 76  ${top} Z`,L.shirt,INK,L.ink);if(L.id==='spiky'){for(const x of [-53,37])path(`M ${x}   ${top+11} L ${x-5}   ${e-8} q8 13 21 0l-1  ${top-e+19} Z`,'#ac3730',INK,3);line([-10,top+10],[-6,e-5],'#a99e82',2)}else if(L.id==='elder'){path(`M-73  ${top+2} L-11  ${top+24} -47  ${e+3} H-80L-95  ${top+65} Z`,'#625b42',INK,4);path(`M68  ${top+3} L12  ${top+26} 17  ${e+3} H84L96  ${top+58} Z`,'#625b42',INK,4);path(`M-62  ${top} L-5  ${top+21} -26  ${top+47} Z`,'#ece5cf',INK,3);path(`M54  ${top} L8  ${top+23} 28  ${top+41} Z`,'#ece5cf',INK,3);for(let y=top+75;y<e;y+=55)ellipse(13,y,4,4,'#bea14e',INK,1)}else if(L.id==='youth'){path(`M-28  ${top} L0  ${top+25} L29  ${top} `,null,INK,3);line([0,top+25],[0,e],INK,3);line([-34,e-45],[-61,e-15],INK,2)}else if(L.id==='narrator'){path(`M-36  ${top+3} L0  ${top+91} L39  ${top+1} Z`,'#e9dfbf',INK,3);for(let x=-62;x<82;x+=24)line([x,e-35],[x+2,e-5],'#8b6a29',1.8)}else if(L.id==='blond'){path(`M-93  ${top+4} Q0  ${top+46} 94  ${top+4} L86  ${top-27} Q0  ${top-3} -87  ${top-26} Z`,'#46758b',INK,3);line([-22,top+31],[-23,top+91],'#d5ccaf',2);line([20,top+31],[20,top+91],'#d5ccaf',2);path(`M-48  ${e-75} H48V ${e-21} H-48Z`,null,'#385b6e',3)}else if(L.id==='doctor'){path(`M-32  ${top} L-8  ${top+62} L12  ${top+8} L35  ${top+55} L54  ${top} `,null,INK,3);line([4,top+50],[4,e],INK,2);rect(42,top+78,27,35,L.shirt,INK,2)}else if(L.id==='mother'){path(`M-73  ${top+5} Q0  ${top+70} 75  ${top+2} L109  ${top+110} Q0  ${top+85} -109  ${top+110} Z`,'#a1744d',INK,3)}}
function hairBack(L){const y=L.headY;if(L.id==='spiky'){path(`M-109 ${y+96}L-143 ${y+68} -134 ${y+8} -181 ${y-13} -164 ${y-49} -173 ${y-106} -119 ${y-127} -104 ${y-204} -42 ${y-196}L4 ${y-238} 45 ${y-196} 102 ${y-204} 121 ${y-143} 187 ${y-115} 179 ${y-53} 128 ${y-38} 129 ${y+95} 71 ${y+120}Z`,L.hair,INK,8)}else if(L.id==='youth'){const r=rng(41);for(let i=0;i<13;i++){const a=Math.PI+i/12*Math.PI,x=Math.cos(a)*97,yy=y+Math.sin(a)*125;ellipse(x,yy,30+r()*14,30+r()*12,L.hair,INK,3)}}else if(L.id==='girl'){path(`M-114 ${y+10}Q-120 ${y-105}-24 ${y-121}Q76 ${y-132}116 ${y-64}L118 ${y+42}Q98 ${y+108}20 ${y+126}Q-91 ${y+132}-114 ${y+10}Z`,L.hair,INK,3)}else if(L.id==='mother'){ellipse(0,y-5,150,158,L.hair,INK,3)}}
function face(L,state){
 const y=L.headY,w=L.headW,h=L.headH;g.save();g.translate((state.headX||0)+(L.faceX||0),y+(state.headY||0));g.translate(0,h-15);g.rotate(state.headTilt||0);g.translate(0,-h+15);if(L.id==='youth'){g.save();g.translate(6,0);g.scale(.8084,.86);hairBack({...L,headY:0});g.restore()}else hairBack({...L,headY:0});
 if(L.style==='soft'){
  for(const side of [-1,1]){g.save();g.scale(side,1);path(`M${w-7} -24L${w+9} -35 ${w+17} -19 ${w+15} 19 ${w+3} 33 ${w-7} 23Z`,L.skin,INK,L.ink);g.restore()}
 }else{const er=L.id==='elder'?13:23,eh=L.id==='elder'?26:35;ellipse(-w-6,11,er,eh,L.skin,INK,L.ink);ellipse(w+6,11,er,eh,L.skin,INK,L.ink)}
 const outline=L.id==='spiky'?`M${-w} -80Q-78 ${-h-5} 0 ${-h}Q${w} ${-h+2} ${w} -68L${w-14} 53Q74 106 5 ${h}Q-53 115-88 61Z`:
 (L.id==='doctor'||L.id==='grandfather')?'M-140-50L-128-97Q-91-132-28-141Q38-144 90-110L131-74 145-20Q143 47 100 93Q58 132 0 137Q-68 133-111 81Q-140 39-140-50Z':
 L.id==='narrator'?`M${-w} -42Q${-w-2} -101-67-118Q0-136 76-119Q${w+5}-82 ${w}-21L${w-9} 38Q${w-24} 83 37 112Q6 128-27 114Q-91 96-116 49Z`:
 L.id==='girl'?'M-100-35Q-103-93-53-100Q0-112 62-94Q105-66 101-10L96 40Q83 88 29 116Q-12 127-58 103Q-96 72-100-35Z':
 L.id==='youth'?`M${-w}-60Q-79-113-9-118Q71-120 ${w}-60L${w-7} 42Q${w-23} 84 0 ${h}Q${-w+20} 80 ${-w+7} 36Z`:
 L.id==='blond'?`M${-w}-42Q-110-116-61-122Q8-140 75-121Q112-91 110-22L105 40Q83 105 28 120Q-21 132-67 94Q-101 68-105 25Z`:
 (L.style==='angular'||L.style==='slim')?`M${-w} -80Q-78 ${-h-5} 0 ${-h}Q${w} ${-h+2} ${w} -68L${w-14} 53Q${w-30} 111 0 ${h}Q${-w+42} 104 ${-w+11} 49Z`:
 `M${-w} -42Q${-w-3} ${-h+5} -67 ${-h+2}Q0 ${-h-20} 76 ${-h+1}Q${w+5} ${-h+38} ${w} -21L${w-8} 40Q${w-23} ${h-26} 38 ${h-6}L4 ${h}Q${-w+25} ${h-15} ${-w+9} 46Z`;
 path(outline,L.skin,INK,L.ink);
 // The mask follows the painted jaw; texture must never spill beyond it.
 g.save();g.clip(new Path2D(outline));g.globalAlpha=.08;g.globalCompositeOperation='multiply';g.drawImage(paper,-w,-h,w*2,h*2);g.restore();
 g.save();g.clip(new Path2D(outline));for(const side of [-1,1]){g.save();g.translate(side*w*.62,45);g.scale(28,18);const blush=g.createRadialGradient(0,0,.1,0,0,1);const alpha=['blond','girl'].includes(L.id)?.26:L.style==='soft'?.035:.32;blush.addColorStop(0,`rgba(188,103,78,${alpha})`);blush.addColorStop(.5,`rgba(188,103,78,${alpha*.65})`);blush.addColorStop(1,'rgba(188,103,78,0)');ellipse(0,0,1,1,blush,null);g.restore()}g.restore();
if(L.id==='spiky'){path('M-101 4.7Q-106-51.9-91-84.1Q-76.9-120.3-43.5-139.9Q-20-150 20-145Q55-137 86.1-78L95.5-35.1 107-96 62-178 15-214-43-188-91-162-123-104Z',L.hair,INK,7);path('M-43.1-180.5L-25.2-95.7-34.5-142.6-9.6-120ZM5.1-200.7L2.9-106.7 17.1-175.5 29.3-126.6ZM41.4-191.5L28.5-101.8 43.7-170.6 53-123.8ZM66.3-165.9L48.7-86.3 86.1-78Z',L.hair,null);path('M-43.1-180.5L-25.2-95.7-34.5-142.6-9.6-120M5.1-200.7L2.9-106.7 17.1-175.5 29.3-126.6M41.4-191.5L28.5-101.8 43.7-170.6 53-123.8M66.3-165.9L48.7-86.3 86.1-78',null,INK,9);const rr=rng(52);for(let i=0;i<70;i++){const xx=(rr()-.5)*130,yy=50+rr()*78;if(Math.abs(xx)>34||yy>100)ellipse(xx,yy,1.6+rr()*1.3,2.1,'#8c6349',null)}}
if(L.id==='elder'){g.save();g.scale(.88,1);path('M-135-51Q-137-123-28-129Q84-141 126-75L145-49Q0-29-135-51Z','#555f43',INK,7);path('M-132-53Q-18-45 143-51Q62-32-122-31Z','#3d4635',INK,5);const r=rng(82);g.save();g.clip(new Path2D('M-135-51Q-137-123-28-129Q84-141 126-75L145-49Q0-29-135-51Z'));g.globalAlpha=.35;for(let i=0;i<70;i++){let xx=(r()-.5)*205,yy=-60-r()*70;if((xx*xx)/(105*105)+((yy+75)*(yy+75))/(66*66)<1)ellipse(xx,yy,1.5+r()*1.8,2,'#b7b491',null)}g.restore();g.restore();for(const side of [-1,1]){g.save();g.scale(side,1);path('M95-40L119-34Q124-4 110 0Q91 0 95-40Z','#dedbc2',INK,5);g.restore()}}
if(L.id==='narrator'){path(`M${-w}-8Q${-w-10}-100-67-119Q-14-137 51-125Q125-119 ${w+2}-55L${w} 8Q108-28 83-63Q59-69 40-61L5-71Q-36-79-68-66Q-99-56-111-30Z`,L.hair,INK,3);path('M-81-42l5-13 18 7v17M-55-73l11-17 17 6v14M-14-89l10-14 15 5v16M29-73l12-10 16 6v14M66-32l8-16 17 6v15',null,'#5a4032',2)}
if(L.id==='blond'){path(`M ${-w} -16Q ${-w-13} ${-h+15} -62 ${-h-6} Q3 ${-h-22} 86 ${-h-7} Q${w+15} ${-h+14} ${w} 3L${w-20}-76Q77-87 66-84L35-71 8-87Q-10-94-28-88L-57-72-98-61Z`,L.hair,INK,3);path(`M7 ${-h-9} C5 ${-h-32} 17 ${-h-43} 31 ${-h-34} Q40 ${-h-28} 31 ${-h-22}`,null,INK,6);path(`M7 ${-h-9} C5 ${-h-32} 17 ${-h-43} 31 ${-h-34} Q40 ${-h-28} 31 ${-h-22}`,null,'#dfc46c',3.5)}
if(L.id==='blond'){for(const [fx,fy]of [[-64,46],[-51,59],[-67,68],[63,43],[50,57],[66,66]])ellipse(fx,fy,2.4,2.8,'#b16e52',null)}
if(L.id==='girl'){path(`M ${-(w)} -25Q-110-110-29-120Q87-132 ${w} -56L81-52Q47-65 20-72Q-12-80-39-67L-78-46-100-14Z`,L.hair,INK,4);path('M100-69L77-85 75-51 100-59 120-48 121-83Z','#bd4d42',INK,2);rect(97,-70,11,14,'#bd4d42',INK,2)}
if(L.id==='youth'){g.save();g.translate(6,0);g.scale(.94,1);path('M-95-64Q-110-118-8-132Q93-134 99-54L55-54 36-62 3-68-28-62-55-47Z',L.hair,null);for(const [x,y,r]of [[-65,-46,31],[-45,-78,31],[-14,-94,30],[26,-87,30],[61,-65,28],[-76,-26,23],[72,-33,26]])ellipse(x,y,r,r,L.hair,null);path('M-50-77Q-22-70-17-59Q-18-53-32-54L-46-53Z',L.hair,null);path('M18-76Q42-74 43-59Q37-52 20-54Q11-56 13-64Z',L.hair,null);g.restore()}
if(L.id==='grandfather'){for(const side of [-1,1]){g.save();g.scale(side,1);path('M112-90L128-83 142-57 143-17 130 13 114-10 104-43Z','#c9c8ae',INK,3);g.restore()}path('M-66 44L-41 34-13 38 30 32 55 38 68 52 23 47-18 47-68 55Z','#d8d4b8',INK,3);path('M-72-126Q-59-133-47-128',null,'#e4d5b0',3)}
if(L.id==='doctor'){g.save();g.translate(-24,0);path('M-107-72Q-124-48-115-4Q-107 12-100 12L-88-18-91-53Z','#69503d',INK,3);g.restore();g.save();g.translate(24,0);path('M102-77Q120-59 120-19Q116 2 105 6L94-17 93-57Z','#69503d',INK,3);g.restore();path('M-75-99Q-62-108-51-103',null,'#e4d5b0',3)}
if(L.id==='mother'){path('M-127-23Q-129-150 0-153Q140-144 129-23L95-84Q0-122-101-77Z',L.hair,INK,3);path('M-124-74Q-110-130-8-131Q94-131 125-77',null,'#4e3147',4);for(const [xx,yy]of [[-66,-98],[6,-119],[70,-91]])ellipse(xx,yy,6,6,'#e8cb82',null)}
// Eye pose: authored gaze and blinks, not a looping idle bob.

const blink=clamp(state.blink||0),look=clamp(state.look||0,-1,1),lookY=clamp(state.lookY||0,-1,1);
const dead=state.deadpan||0, laugh=state.laugh||0, worry=state.worry||0, wide=state.wide||0;
const eyeY=L.eyeY??(L.style==='soft'?-8:-12),ex=L.eyeX??(L.style==='soft'?40:43),rx=(L.eyeRX??(L.style==='soft'?20.5:27))*(1+wide*.5),ry=(L.eyeRY??(L.style==='soft'?25:34))*(1+wide*.45);
for(const side of [-1,1]){
 const x=ex*side,squeeze=clamp((state.squint||0)+laugh),lid=clamp(blink+dead*.59+squeeze*.28+(side<0?(state.lidLeft||0):(state.lidRight||0)));
 g.save();g.translate(x,eyeY);
 if(blink>.88||squeeze>.82){path(`M${-rx} 5Q0 ${squeeze>.82?-20:13} ${rx} 5`,null,INK,L.ink*.75)}
 else {
  const ep=eyePath(rx,ry,L.style==='soft'),cut=-ry+ry*2*lid;g.save();if(lid>.02){g.beginPath();g.rect(-rx-5,cut,rx*2+10,ry*2+10);g.clip()}g.fillStyle=pigment('#f3edda');g.fill(ep);g.strokeStyle=INK;g.lineWidth=L.ink*(L.style==='soft'?.85:1);g.stroke(ep);g.restore();
  g.save();g.clip(eyePath(rx,ry,L.style==='soft'));if(lid>.02){g.beginPath();g.rect(-rx-5,cut,rx*2+10,ry*2+10);g.clip()}
  const px=look*(L.eyeGazeX??(rx-11)),py=lookY*12;
  if(L.id==='blond')ellipse(px,py,12-wide*2,14-wide*3,'#6d9fa7',null);
  ellipse(px,py,L.style==='soft'?9-wide*4:11-wide*2,13-wide*5,'#251b13',null);ellipse(px-3,py-5,2.5,3.5,'#f7f0d5',null);
  
  if(squeeze>.02){const yy=ry*(1-squeeze*.9);rect(-rx-4,yy,rx*2+8,ry,L.skin);path(`M${-rx} ${yy+4}Q0 ${yy-10} ${rx} ${yy+4}`,null,INK,3)}
  g.restore();if(lid>.02)line([-rx-2,cut],[rx+2,cut],INK,3);
 }
 g.restore();
 const by=eyeY-ry-(L.browGap||13)+(L.id==='narrator'?-5:0)-(state.browRaise||0)*17-worry*5;
 const slope=(state.angry?-12:0)+worry*15+(state.browAngle||0)*12;
 const asym=(state.browAsym||0)*side*13;
 const brow=`M${x-rx} ${by-side*slope+asym}L${x-rx*.3} ${by-3+asym} ${x+rx} ${by+side*slope+asym}`;if(L.id==='spiky'){path(brow,null,INK,22);path(brow,null,L.hair,14)}else if(L.id!=='elder')path(brow,null,L.browColor||L.hair,L.browWidth||4.7);if(L.id==='girl'){line([x-rx*.7,eyeY-ry*.7],[x-rx-5,eyeY-ry-3],INK,2.5);line([x+rx*.7,eyeY-ry*.7],[x+rx+4,eyeY-ry-3],INK,2.5)}
}

if(L.id==='doctor'||L.id==='grandfather'){for(const side of [-1,1]){g.save();g.translate(side*ex,eyeY);g.strokeStyle='#5c4835';g.lineWidth=3;g.stroke(eyePath(32,34,true));g.restore()}path(`M${-ex+32} ${eyeY}Q0 ${eyeY-2} ${ex-32} ${eyeY}`,null,'#5c4835',3)}
if(L.style==='soft'){if(['narrator','blond'].includes(L.id))ellipse(0,25,13,9,'#c69e72',null);path(L.id==='mother'?'M-13 23Q0 43 15 23':'M-13 24L1 36 16 24',null,INK,L.id==='mother'?4:3)}else if(L.id==='spiky')ellipse(0,33,19,28,L.skin,INK,6);else if(L.id==='elder')ellipse(0,27,22,21,L.skin,INK,5.2);else if(L.id==='youth')path('M-4 8Q25 29 7 32L-8 31',null,INK,5.5);else path('M-19 29Q-2 8 22 31',L.skin,INK,5);
mouth(0,L.mouthY||68,state.mouth,L,state);
if(L.id==='elder')path('M-56 55Q-45 28-11 41Q25 24 54 54L57 67Q26 44 0 54Q-30 43-57 67Z','#e0dcc1',INK,5);
if(L.id==='narrator')path('M-55 53L-37 38-13 36 0 41 15 36 38 39 56 54Q29 52 0 48Q-27 53-55 53Z','#302019',INK,3);
if(state.cap){const capShape='M-147-58Q-149-139-24-144Q115-149 146-66L140-28Q0-41-142-25Z';path(capShape,'#86a9b6',INK,3);g.save();g.clip(new Path2D(capShape));for(let x=-114;x<135;x+=29)path(`M ${x} -123q-8 28-4 80`,null,'#597e8c',2);g.restore()}
g.restore()}

function eyePath(rx,ry,faceted){const p=new Path2D();if(!faceted)return oval(0,0,rx,ry);p.moveTo(-rx,-ry*.38);p.lineTo(-rx*.4,-ry);p.lineTo(rx*.35,-ry*.94);p.lineTo(rx, -ry*.35);p.lineTo(rx*.92,ry*.38);p.lineTo(rx*.29,ry);p.lineTo(-rx*.48,ry*.91);p.lineTo(-rx,ry*.32);p.closePath();return p}
function mouth(x,y,m,L,state){
 g.save();g.translate(x,y);m=m||{shape:'rest',open:0};
 const measured=m.measured===true,laugh=measured?0:state.laugh||0,shock=measured?0:state.shock||0,smile=state.smile??(state.angry?-.5:.25);
 let f=clamp(Math.max(m.open||0,laugh*.85,shock)),shape=shock>.2?'round':laugh>.2?'open':m.shape;
 let w=(L.mouthW||35)*(1+Math.max(0,smile)*.15+ laugh*.2),h=4+f*36;
 if(shape==='round'){w=14+f*17;h=6+f*47}
 if(shape==='wide'||shape==='teeth')h=5+f*17;
 if(measured&&f>0){w=L.headW*m.widthRatio;h=Math.max(3,2*L.headW*m.heightRatio-4)}
 // Measured height is a full cavity height, not the older curve's lower control point.
 // Keep an exaggerated round mouth inside the nose-to-chin space of the new rig.
 if(measured&&f>.03&&shape!=='closed'&&shape!=='rest'){
  w=Math.min(w,L.headW*.68);h=Math.min(2*L.headW*m.heightRatio,L.headH-46);
  const top=Math.max(-h*.35,38-y);h=Math.max(3,Math.min(h,L.headH-10-y-top));const bottom=top+h;
  mouthRecords.push({id:L.id,open:true,shape,center:world(g.getTransform(),[0,top+h*.5]),width:2*w,height:h,insideJaw:y+bottom<=L.headH-9.99});
  g.save();const cavity=new Path2D();
  if(shape==='round')cavity.ellipse(0,top+h*.5,w,h*.5,0,0,Math.PI*2);
  else{cavity.moveTo(-w,top);cavity.quadraticCurveTo(0,top-2,w,top);cavity.quadraticCurveTo(w*.8,bottom,0,bottom);cavity.quadraticCurveTo(-w*.75,bottom,-w,top);cavity.closePath()}
  g.fillStyle=pigment('#63231d');g.fill(cavity);g.strokeStyle=INK;g.lineWidth=L.ink*.6;g.stroke(cavity);g.clip(cavity);
  if(m.upperTeeth)path(`M${-w} ${top}L${w} ${top} ${w-4} ${top+h*.2}Q0 ${top+h*.28} ${-w+4} ${top+h*.2}Z`,'#f3e5c7',null);
  if(h>16)ellipse(0,bottom-h*.02,w*.48,h*.17,'#bd6560',null);
  g.restore();g.restore();return;
 }
 mouthRecords.push({id:L.id,open:!((shape==='closed'||shape==='rest'||f<.03)&&laugh<.1&&shock<.1),shape,center:world(g.getTransform(),[0,Math.max(4,h*.35)]),width:2*w,height:h+16});
 if((shape==='closed'||shape==='rest'||f<.03)&&laugh<.1&&shock<.1){
  path(`M${-w*(L.id==='spiky'?.88:L.id==='narrator'?1.05:.9)} 2Q0 ${smile*(L.id==='spiky'?34:21)} ${w*(L.id==='spiky'?.88:L.id==='narrator'?1.05:.9)} ${2-(state.smirk||0)*8}`,null,INK,L.ink*(L.id==='mother'?1.8:L.style==='soft'?.95:.65));
 }else if(shape==='round'){
  ellipse(0,h*.35,w,h*.65,'#63231d',INK,L.ink*.6);if(f>.65)path(`M${-w*.58} ${h*.78}Q0 ${h*.47} ${w*.58} ${h*.78}`,null,'#bd6560',5);
 }else{
  const corner=-6-Math.max(0,smile)*7;
  path(`M${-w} ${corner}Q0 -10 ${w} ${corner}Q${w*.8} ${h} 0 ${h+4}Q${-w*.7} ${h+3} ${-w} ${corner}Z`,'#63231d',INK,L.ink*.6);
  if(shape!=='round'&&(!measured||m.upperTeeth))path(`M${-w+4} ${corner+2}Q0 -7 ${w-4} ${corner+2}L${w-9} 5Q0 10 ${-w+8} 5Z`,'#f3e5c7',null);
  if(h>20)path(`M${-w*.5} ${h-3}Q0 ${h-17} ${w*.5} ${h-3}Q0 ${h+5} ${-w*.5} ${h-3}Z`,'#bd6560',null);
 }
 g.restore();
}

function snakeOnNeck(L,t){let y=L.headY;path(`M-122  ${y+215} Q-101  ${y+144} -91  ${y+125} Q-30  ${y+162} 38  ${y+128} Q135  ${y+102} 137  ${y+21} `,null,INK,30);path(`M-122  ${y+215} Q-101  ${y+144} -91  ${y+125} Q-30  ${y+162} 38  ${y+128} Q135  ${y+102} 137  ${y+21} `,null,'#658744',21);for(let k=0;k<20;k++){let a=k/19;ellipse(-90+a*205,y+139-Math.sin(a*Math.PI)*4-a*a*44,5,6,'#c1bd66',null)}ellipse(137,y+7,22,35,'#5b7d3b',INK,5);ellipse(144,y-2,10,13,'#e7e4b9',INK,2);ellipse(147,y,4,6,INK,null);path(`M132  ${y+25} q13 10 24-1`,null,INK,2)}

function armPose(kind,L,side,t){
 const base=[side*(L.shoulder+6),L.bodyY+33+L.l1+L.l2-1.5];
 if(kind==='up')return {p:[side*(L.headW+55),L.headY-30],hand:'point',bend:side,angle:side*.05};
 if(kind==='raised')return {p:L.id==='blond'?[side*(L.headW-20),L.headY-L.headH*.7]:[side*(L.headW+55),L.headY-25],hand:'fist',bend:side,angle:0};
 if(kind==='point')return {p:[side*(L.shoulder+Math.min(205,L.l1+L.l2-2)),L.bodyY+37],hand:'point',bend:side,angle:side*Math.PI/2};
 if(kind==='open')return {p:[side*(L.shoulder+156),L.bodyY+73],hand:'open',bend:side,angle:side*.65};
 if(kind==='plead')return {p:[side*(L.shoulder+70),L.bodyY-30],hand:'open',bend:side,angle:side*.12};
 if(kind==='cross')return {p:[-side*65,L.bodyY+93+(side===1?20:0)],hand:'relaxed',bend:-side,angle:side*Math.PI/2};
 if(kind==='chest')return {p:[side*10,L.bodyY+116],hand:'fist',bend:-side,angle:side*.4};
 if(kind==='temple')return {p:[side*(L.headW+23),L.headY+24],hand:'fist',bend:side,angle:0};
 if(kind==='hip')return {p:[side*96,L.bodyEnd-64],hand:'fist',bend:-side,angle:0};
 return {p:base,hand:L.style==='soft'?'fist':'relaxed',bend:-side,angle:0};
}
// Every limb samples absolute time. Both hands support curved transitions and keyed targets.
function resolvedArm(L,side,st){
 const key=side===-1?'left':'right',to=armPose(st[key],L,side,st.t),target=st[key+'Target'];
 if(target)to.p=[...target];
 if(st[key+'X']!==undefined)to.p[0]=st[key+'X'];
 if(st[key+'Y']!==undefined)to.p[1]=st[key+'Y'];
 if(st[key+'Hand'])to.hand=st[key+'Hand'];
 if(st[key+'Angle']!==undefined)to.angle=st[key+'Angle'];
 if(st[key+'Bend']!==undefined)to.bend=st[key+'Bend'];
 const m=st[key+'Motion'];
 if(m){
  const from=armPose(m.from,L,side,st.t),u=ease((st.t-m.start)/(m.end-m.start));
  const control=m.control||(st[key]==='up'||st[key]==='raised'||st[key]==='temple'?[side*(L.headW+190),L.bodyY+50]:null);
  to.p=to.p.map((v,i)=>control?(1-u)**2*from.p[i]+2*(1-u)*u*control[i]+u*u*v:lerp(from.p[i],v,u));
  to.angle=lerp(from.angle,to.angle,u);
  // Keep a single elbow branch throughout the travel; no left/right IK flip.
 }
 to.solved=solveArm([side*L.shoulder,L.bodyY+33],to.p,L.l1,L.l2,to.bend);
 return to;
}
function limb(a,p,L){const q=p.solved;const d=`M${a[0]} ${a[1]}L${q.el[0]} ${q.el[1]}L${q.wrist[0]} ${q.wrist[1]}`;path(d,null,INK,L.arm+L.ink*2);path(d,null,L.id==='spiky'?L.skin:L.shirt,L.arm);}
function positionedLegs(L,posture,step){
 if(step&&step.u>0&&step.u<1){
  for(const side of [-1,1]){
   const u=ease((step.u-(side===-1?0:.42))/.58),hip=[side*45,L.bodyEnd],ankle=[side*45+step.dx*(u-step.u),-30+step.dy*(u-step.u)-Math.sin(u*Math.PI)*22];
   // Front-view step: project knee flexion vertically instead of spreading knees sideways.
   const q={el:[lerp(hip[0],ankle[0],.5),lerp(hip[1],ankle[1],.5)+Math.sin(Math.PI*u)*8],wrist:ankle};
   const d=`M${hip[0]} ${hip[1]}L${q.el[0]} ${q.el[1]}L${q.wrist[0]} ${q.wrist[1]}`;
   path(d,null,INK,53);path(d,null,L.pants,43);ellipse(q.wrist[0],q.wrist[1]+17,46,17,'#48382a',INK,L.ink);
  }return;
 }
 if(!posture){legs(L);return}
 if(posture==='kneel'){
  path(`M-57 ${L.bodyEnd-4}L-79 -28L-151 -28M43 ${L.bodyEnd-5}L143 ${L.bodyEnd+31}L141 -24`,null,INK,58);
  path(`M-57 ${L.bodyEnd-4}L-79 -28L-151 -28M43 ${L.bodyEnd-5}L143 ${L.bodyEnd+31}L141 -24`,null,L.pants,47);
  ellipse(-158,-15,43,17,'#e6deca',INK,L.ink);ellipse(152,-15,43,17,'#e6deca',INK,L.ink);
 }else{
  for(const side of [-1,1]){path(`M${side*46} ${L.bodyEnd}L${side*106} ${L.bodyEnd+45}L${side*106} -22`,null,INK,57);path(`M${side*46} ${L.bodyEnd}L${side*106} ${L.bodyEnd+45}L${side*106} -22`,null,L.pants,45);ellipse(side*114,-13,45,17,'#48382a',INK,L.ink)}
 }
}
function ringBox(w){g.save();g.translate(w[0],w[1]-20);path('M-27-8L24-8 29 15-26 15Z','#a34238',INK,3);path('M-27-8L-30-41 20-41 24-8Z','#c05248',INK,3);ellipse(0,-15,10,12,null,'#e9d48b',4);ellipse(0,-28,5,5,'#efe8d5',INK,1);g.restore()}
function heldPen(p){g.save();g.translate(...p.solved.wrist);g.rotate(p.angle);line([-17,28],[20,-30],'#345b9f',3);line([20,-30],[23,-35],'#b9bbc0',2);g.restore()}
function gesturePose(L,input){
 const beat=input.gesture;if(beat?.kind!=='fist-tap')return input;
 const st={...input},period=beat.period??2/7,first=beat.firstApart??beat.start+.2;
 const phase=((st.t-first)%period+period)%period,spread=(1+Math.cos(phase/period*Math.PI*2))/2;
 Object.assign(st,{left:'chest',right:'chest',leftX:-3-33*spread,leftY:L.bodyY+104,rightX:-11+33*spread,rightY:L.bodyY+95,leftHand:'tap-back',rightHand:'tap-front',leftAngle:-.2,rightAngle:.3,handScale:1.2,leftMotion:{from:'rest',start:beat.start,end:beat.enterEnd??first},rightMotion:{from:'rest',start:beat.start,end:beat.enterEnd??first},gesturePhase:phase,gestureContact:spread<.05&&st.t>=(beat.enterEnd??first)});
 return st;
}

function actor(id,x,y,scale,st={}){
 const L={...looks[id],id};if(!L.skin)throw Error('Unknown actor '+id);
 if(st.posture==='kneel'){L.bodyY+=118;L.headY+=118;L.bodyEnd+=118}
 g.save();g.translate(x+(st.offsetX||0),y+(st.offsetY||0));g.scale(scale,scale);if(st.flip)g.scale(-1,1);if(st.rotation)g.rotate(st.rotation);
 const baseTransform=g.getTransform(),world=(m,p)=>[(m.a*p[0]+m.c*p[1]+m.e)*W/canvas.width,(m.b*p[0]+m.d*p[1]+m.f)*H/canvas.height];
 positionedLegs(L,st.posture,st.step);g.save();g.translate(0,L.bodyEnd);g.rotate(st.lean||0);g.translate(0,-L.bodyEnd);body(L);
 st=gesturePose(L,st);const tf=g.getTransform(),left=resolvedArm(L,-1,st),right=resolvedArm(L,1,st);
 for(const [side,p]of [[-1,left],[1,right]])limb([side*L.shoulder,L.bodyY+33],p,L);
 face(L,st);if(id==='spiky'&&st.left==='up'){const a=left.solved.el,b=left.solved.wrist,d=`M${a[0]} ${a[1]}L${b[0]} ${b[1]}`;path(d,null,INK,L.arm+L.ink*2);path(d,null,L.skin,L.arm)}if(id==='spiky')snakeOnNeck(L,st.t||0);
 for(const [side,p]of [[-1,left],[1,right]]){const prop=st[side===-1?'leftProp':'rightProp'];g.save();g.translate(...p.solved.wrist);g.scale(st.handScale||1,st.handScale||1);hand(0,0,L.skin,p.hand,p.angle,L.ink*.7);g.restore();if(prop==='pen')heldPen(p);if(prop==='ring')ringBox(p.solved.wrist)}
 if(st.gesture?.kind==='fist-tap'){const a=world(tf,left.solved.wrist),b=world(tf,[right.solved.wrist[0]+8,right.solved.wrist[1]+9]);actionRecords.push({kind:'fist-tap',id,phase:st.gesturePhase,contact:st.gestureContact,contactGap:Math.hypot(a[0]-b[0],a[1]-b[1]),activeHand:a,receivingHand:b})}
 rigRecords.push({id,foot:world(baseTransform,[0,0]),head:world(tf,[st.headX||0,L.headY+(st.headY||0)]),left:world(tf,left.solved.wrist),right:world(tf,right.solved.wrist),leftElbow:world(tf,left.solved.el),rightElbow:world(tf,right.solved.el),leftShoulder:world(tf,[-L.shoulder,L.bodyY+33]),rightShoulder:world(tf,[L.shoulder,L.bodyY+33]),reach:[left.solved.reach_error,right.solved.reach_error],face:{look:st.look||0,lookY:st.lookY||0,deadpan:st.deadpan||0,laugh:st.laugh||0,wide:st.wide||0,headTilt:st.headTilt||0},hands:[left.hand,right.hand],angles:[left.angle,right.angle]});
 g.restore();g.restore();
}
function patient(x,y,scale,st){
 g.save();g.translate(x,y);g.scale(scale,scale);g.rotate(st.rotation??-.15);
 const L={...looks.blond,id:'blond',headY:0};
 path('M-82 110Q0 92 76 117L190 289-93 289Z','#c6d9c5',INK,3);path('M-45 111L-12 155 19 119',null,INK,2);
 face(L,st);
 const rise=st.panicArm||0,shoulder=[95,155],target=[lerp(155,166,rise),lerp(222,-120,rise)];
 const arm=solveArm(shoulder,target,160,150,1),d=`M95 155L${arm.el[0]} ${arm.el[1]}L${arm.wrist[0]} ${arm.wrist[1]}`;
 path(d,null,INK,38);path(d,null,'#c6d9c5',31);hand(...arm.wrist,L.skin,'fist',-.25,3);
 // In side views the far arm is behind the blanket, the near forearm in front.
 if(st.sheetMode==='side'){path('M170 20L620 185 580 530 80 300Q50 270 90 225Z','#96b39f',INK,3);path('M170 20Q142 138 139 232M240 50L228 260',null,'#739382',2)}
 path('M-10 140L-12 250 94 160',null,INK,34);path('M-10 140L-12 250 94 160',null,'#c6d9c5',27);hand(94,160,L.skin,'tap-front',-.4,3);
 rigRecords.push({id:'patient',panicArm:rise,face:{wide:st.wide||0,shock:st.shock||0,headTilt:st.headTilt||0},reach:[arm.reach_error]});g.restore();
}

function basket(x,y,variant=0,t=0){let bend=Math.sin(t*1.2+variant)*6;path(`M ${x}   ${y-13} Q ${x+22}   ${y-90}  ${x+bend}   ${y-177} `,null,INK,26);path(`M ${x}   ${y-13} Q ${x+22}   ${y-90}  ${x+bend}   ${y-177} `,null,variant?'#a2964e':'#668b3c',19);if(variant===1)ellipse(x+bend,y-169,28,40,'#a89b50',INK,4);ellipse(x+bend,y-183,13,22,variant?'#a2964e':'#668b3c',INK,3);ellipse(x+bend+5,y-191,5,8,'#ede5c4',INK,2);path(`M ${x-51}   ${y-9} L ${x-40}   ${y+74} Q ${x}   ${y+86}  ${x+40}   ${y+74} L ${x+52}   ${y-9} Z`,'#b49556',INK,3);ellipse(x,y-9,52,13,'#493724',INK,3);for(let j=0;j<8;j++)line([x-43+j*12,y+4],[x-35+j*10,y+72],'#78653d',1);for(let j=0;j<5;j++)line([x-45+j,y+9+j*14],[x+45-j,y+9+j*14],'#78653d',1)}
function getMouth(id,t){const index=Math.min(speech.length-1,Math.max(0,Math.round(t*30)));return speech[index]?.[id]||{shape:'rest',open:0}}
function state(id,t,extra={}){const blinkTimes={spiky:[3.5,8.9,12.4,23.1,31.1,38.1,58.1],elder:[1.8,9.5,13.2,16.1,20.2,41,49.2,53.5],youth:[2.7,10.9,14.5,21.6,40.1,46.6,58.6],narrator:[18.9,20.7,24.2,31.7,36.2,44.7,49.3,54.8,59.1,66.5,72.7,77.9,84.4,89.4,98.7,103.7],blond:[1.7,7,12.6,21.7,26.8,34.1,40.5,51.7,64.1,76.2,80.2,94.3],doctor:[38.1,41.9,51.2,56.6,62.3,83.8],girl:[2,6.7,13.7,22.1],mother:[4.7,9.7]};let blink=0;for(const bt of blinkTimes[id]||[]){let d=Math.abs(t-bt);blink=Math.max(blink,Math.max(0,1-d/.09))}const result={t,mouth:getMouth(id,t),blink,...extra};for(const cue of project.acting||[]){if(cue.actor!==id||t<cue.start||t>=cue.end)continue;Object.assign(result,cue.pose||{});for(const [key,keys]of Object.entries(cue.tracks||{}))result[key]=sampleKeys(keys,t,result[key]||0)}if(result.mouth?.measured!==true&&getMouth(id,t).measured)result.mouth=getMouth(id,t);return result}

function roadCar(t){
 sky();ground(898);
 actor('spiky',250,1060,.35,state('spiky',t,{left:'rest',look:1}));actor('elder',365,1065,.37,state('elder',t,{look:1,angry:true}));
 path('M109 811L171 674H470L553 813 675 841 686 972H54L48 852Z','#a1ab84',INK,6);
 path('M171 690L124 806H319V690Z',null,INK,8);path('M337 690H460L528 806H337Z','#536050bb',INK,8);
 rect(71,841,601,19,'#e2cb95',INK,3);ellipse(176,968,62,62,'#383a32',INK,6);ellipse(176,968,37,37,'#b8bca9',INK,3);ellipse(564,968,62,62,'#383a32',INK,6);ellipse(564,968,37,37,'#b8bca9',INK,3);
 for(let k=0;k<6;k++){const a=k*Math.PI/3+t*4;line([176+12*Math.cos(a),968+12*Math.sin(a)],[176+34*Math.cos(a),968+34*Math.sin(a)],'#575c50',4)}
}
function drawRef1(t){
 const shot=project.shots.find(s=>t>=s.start&&t<s.end)||project.shots.at(-1);backdrop(shot.id==='car_elder'?'car_rear_wide':shot.id==='prayer'?'car_rear_close':shot.set);if(['car_elder','prayer'].includes(shot.id))rearCharm(t,shot.id==='prayer');
 switch(shot.id){
 case 'arrival':actor('elder',157,1126,.82,state('elder',t,{right:'up',look:1}));actor('youth',-8,1129,.76,state('youth',t,{look:1}));rect(483,968,194,142,'#a78a51',INK,3);label('NAK',581,1010,27,'#6f4f31');actor('spiky',566,1188,.82,state('spiky',t,{look:-1,left:'hip',posture:'sit'}));break;
 case 'reply':actor('spiky',385,1220,1.01,state('spiky',t,{left:'up',leftTarget:[-143,-675],leftMotion:{from:'rest',start:4.6,end:5.03},look:-.5}));break;
 case 'pair':actor('elder',231,1122,.95,state('elder',t,{right:'temple',look:1}));actor('youth',531,1122,.95,state('youth',t,{look:-1}));break;
 case 'elder':actor('elder',362,1332,1.36,state('elder',t,{left:'cross',right:'cross',angry:true,look:.7}));break;
 case 'question':actor('youth',55,1130,.73,state('youth',t,{look:1}));actor('elder',284,1141,.8,state('elder',t,{right:'point',look:1}));rect(517,1028,174,100,'#a78a51',INK,3);actor('spiky',594,1180,.77,state('spiky',t,{look:-1,posture:'sit'}));break;
 case 'snakes':actor('spiky',110,1179,.9,state('spiky',t,{right:'point',look:1}));basket(480,998,0,t);if(t>26.3)basket(659,1069,1,t);if(t>28.2){path('M351 1163q25-17 70 0',null,'#392f1b',6);for(let i=0;i<8;i++)line([357+i*8,1163],[351+i*8,1174],'#392f1b',2)}break;
 case 'taunt':actor('spiky',360,1213,1.03,state('spiky',t,{left:'open',leftHand:'fist',look:-1}));break;
 case 'leave':actor('elder',216,1135,.97,state('elder',t,{left:'rest',look:1,angry:true}));actor('youth',521,1135,.95,state('youth',t,{look:-1}));break;
 case 'car_exterior':roadCar(t);break;
 case 'car':actor('elder',190,1180,.75,state('elder',t,{left:'cross',right:'cross',angry:true,look:1}));actor('youth',538,1180,.75,state('youth',t,{left:'up',right:'up',look:-1}));carFront();break;
 case 'car_spiky':actor('spiky',360,1220,.88,state('spiky',t,{left:'hip',right:'hip',look:-1}));rect(0,1146,720,134,'#6d4b37');break;
 case 'car_elder':case 'prayer':{const close=shot.id==='prayer';actor('elder',close?330:335,close?1268:1145,close?1.18:.91,state('elder',t,{look:close?0:1,angry:!close}));rearSnake(t,close);if(close)path('M0 1037Q360 1004 720 1041V1280H0Z','#36332c',INK,4);else{for(let yy=906;yy<1280;yy+=26)for(let xx=146;xx<535;xx+=26)ellipse(xx,yy,10,10,'#ae8c55','#685536',2)}break;}
 case 'car_final':actor('spiky',362,1064,.58,state('spiky',t,{left:'up'}));actor('elder',190,1180,.75,state('elder',t,{right:'up',angry:true}));actor('youth',538,1180,.75,state('youth',t,{look:-1}));carFront();break;
 }return shot.id;
}

function thought(t,x=415,y=340,scale=1,config={}){
 const start=config.start??94.3,end=config.end??97.2;if(t<=start||t>=end)return;
 const pop=sampleKeys([{t:start,value:0,ease:'linear'},{t:start+4/30,value:1.02},{t:start+.2,value:1.1},{t:start+11/30,value:1}],t,1);
 const period=config.period??10/30,first=config.firstContact??94.5,phase=((t-first)%period+period)%period;
 const lift=phase<=period/2?phase/(period/2):(period-phase)/(period/2),drop=8-34*lift;
 g.save();g.translate(x,y);g.scale(scale*pop,scale*pop);
 g.save();g.translate(0,14);g.scale(1,1.15);path('M-225-55Q-240-115-164-119Q-112-166-50-137Q5-167 64-139Q141-156 188-110Q247-90 220-36Q240 36 168 46Q101 83 45 64Q-15 103-83 66Q-153 80-199 26Q-257 11-225-55Z','#eee2bd',INK,3);g.restore();
 // Board and meat remain separate objects; the blade traverses their top edge.
 path('M-113-7L107-7 110 19 104 26-110 25-115 18Z','#ad793b',INK,2);
 const bounce=Math.sin(Math.PI*phase/period);
 for(let i=0;i<7;i++){const xx=-86+i*23,dy=-7*bounce*(.6+.4*Math.sin(i*1.1+phase*8)**2);g.save();g.translate(xx,dy);g.rotate(Math.sin(phase/period*Math.PI*2+i)*.11*bounce);path('M-8-24L3-26 10-18 7-6-6-5-10-15Z','#ae6752',INK,1.5);path('M-6-23L5-8',null,'#d38c7b',1);g.restore()}
 g.save();g.translate(0,drop);path('M78-66l26-5 2 13-26 5Z','#72523a',INK,2);path('M78-80l-52 7 2 40 54-10Z','#d5d1b6',INK,2);ellipse(35,-65,3,3,'#726654',null);g.restore();
 const flash=phase>=period*.46&&phase<period*.65;if(flash)label('TAK!',54,-86,22,'#a53032','center','Arial');
 rect(-89,96,16,17,'#eee2bd',INK,2);rect(-113,123,9,10,'#eee2bd',INK,2);
 actionRecords.push({kind:'chop',phase,visible:true,pop,bladeLift:34*lift,bladeBottom:world(g.getTransform(),[28,-33+drop]),meatTop:world(g.getTransform(),[28,-25]),contact:phase<1/30,flash,meatBounce:7*bounce});g.restore();
}

function officeDesk(y=901){rect(462,y+13,258,1280-y,'#8c6745',INK,4);rect(449,y,271,22,'#725036',INK,4);label('Op. Dr.',511,y-15,19,'#ebdfbc')}
function drawRef2(t){
 const shot=project.shots.find(s=>t>=s.start&&t<s.end)||project.shots.at(-1);backdrop(shot.set);
 switch(shot.id){
 case 'proposal':actor('blond',210,1136,.8,state('blond',t,{posture:'kneel',right:'open',rightTarget:[260,-310],rightProp:'ring',rightHand:'relaxed',look:1,smile:.8}));actor('girl',524,1136,.8,state('girl',t,{left:'temple',right:'temple',look:-1,smile:.8}));break;
 case 'family':actor('grandfather',125,1130,.64,state('grandfather',t,{right:'up'}));actor('mother',309,1124,.65,state('mother',t,{right:'hip',smile:.75}));actor('girl',472,1135,.65,state('girl',t));actor('blond',628,1135,.65,state('blond',t));break;
 case 'grandfather':actor('grandfather',327,1234,1.4,state('grandfather',t,{right:'up',rightTarget:[188,-504],rightHand:'fist',look:.7}));break;
 case 'boy':actor('girl',42,1260,1.08,state('girl',t,{look:1}));actor('blond',415,1260,1.26,state('blond',t,{look:-.6,smile:.7}));break;
 case 'terrace_wide':case 'terrace_point':case 'shoulder':{
  actor('girl',-5,1146,.76,state('girl',t,{look:1}));
  actor('blond',194,1150,.83,state('blond',t,{look:1}));
  const u=shot.id==='shoulder'?ease((t-26.55)/.53):0;
  // Stand beside him, then reach. The hand lands on his right shoulder at (273,844).
  const nx=lerp(550,456,u),ny=lerp(1195,1150,u),sc=.8;
  const pose={look:-1,left:shot.id==='terrace_point'?'point':'rest'};
  if(shot.id==='shoulder')pose.step={u,dx:-94/sc,dy:-45/sc};
  if(shot.id==='shoulder')Object.assign(pose,{left:'open',leftTarget:[(273-nx)/sc,((1150+.83*(-460+33))-ny)/sc],leftHand:'relaxed',leftAngle:-Math.PI/2,leftMotion:{from:'rest',start:26.82,end:27.2,control:[-225,-330]}});
  actor('narrator',nx,ny,sc,state('narrator',t,pose));table(558,908,.56);break;
 }
 case 'terrace_close':actor('narrator',385,1416,1.64,state('narrator',t,{left:'point',look:-1}));table(360,904,1);break;
 case 'couple':actor('girl',237,1150,.84,state('girl',t,{look:1,left:'chest',right:'chest',smile:.7}));actor('blond',433,1188,.97,state('blond',t,{look:-1,smile:.7}));break;
 case 'hospital':actor('blond',202,1224,.65,state('blond',t,{look:1}));actor('narrator',407,1224,.65,state('narrator',t,{look:-1}));break;
 case 'consult':actor('blond',48,962,.78,state('blond',t,{look:1}));actor('narrator',220,984,.72,state('narrator',t,{look:1}));actor('doctor',543,1083,.84,state('doctor',t,{right:'up',rightHand:'fist',look:-1,smile:.6}));officeDesk(760);break;
 case 'aside':actor('narrator',365,1416,1.64,state('narrator',t,{look:0}));break;
 case 'joke':actor('narrator',206,1100,.79,state('narrator',t,{right:'point',rightTarget:[280,-370],rightHand:'relaxed',headTilt:.075,look:1}));actor('doctor',543,1100,.84,state('doctor',t,{right:'up',rightHand:'fist',look:-1,smile:.6}));officeDesk();break;
 case 'doctor_close':case 'doctor_reply':actor('doctor',365,1320,1.57,state('doctor',t,{right:'up',rightHand:'fist',look:-1,smile:.8}));rect(0,1026,720,254,'#8c6745',INK,4);rect(0,1010,720,21,'#725036',INK,4);label('Op. Dr.',147,985,27,'#ebdfbc');break;
 case 'friends':actor('blond',138,985,.83,state('blond',t,{right:'raised',look:1,smile:.8}));actor('narrator',365,1002,.72,state('narrator',t,{look:1,smile:.8}));actor('doctor',600,1005,.83,state('doctor',t,{left:'open',leftTarget:[(365+.72*99-600)/.83,(1002+.72*(-465+33)-1005)/.83],leftHand:'relaxed',leftAngle:-1.3,look:-1,smile:.9}));break;
 case 'operation':actor('doctor',665,1018,.72,state('doctor',t,{cap:true}));patient(423,678,.9,state('blond',t,{rotation:-.32,look:-1}));bed();actor('narrator',172,1246,.91,state('narrator',t,{cap:true,right:'temple',look:1}));break;
 case 'bed_close':actor('doctor',825,1055,.81,state('doctor',t,{cap:true}));patient(495,551,1.2,state('blond',t,{rotation:-.4,look:-1,sheetMode:'side'}));actor('narrator',237,1104,1.0,state('narrator',t,{cap:true,look:1}));break;
 case 'thinking':actor('narrator',353,1304,1.35,state('narrator',t,{cap:true,look:1}));break;
 case 'peek':patient(86,695,.85,state('blond',t,{rotation:-.15,look:1}));actor('narrator',402,1223,.76,state('narrator',t,{cap:true,lookY:1,look:1}));actor('doctor',652,1153,.85,state('doctor',t,{cap:true}));bed();break;
 case 'thought':patient(530,590,1.35,state('blond',t,{rotation:-.4,look:-1,sheetMode:'side'}));actor('narrator',200,1285,1.2,state('narrator',t,{cap:true,right:'raised',look:1}));break;
 case 'little_cut':patient(497,550,1.2,state('blond',t,{rotation:-.4,look:-1,sheetMode:'side'}));actor('narrator',237,1104,1,state('narrator',t,{cap:true,right:'chest',look:1}));break;
 case 'misunderstood':patient(350,565,1.45,state('blond',t,{rotation:-.4,look:-1,sheetMode:'side'}));actor('narrator',-30,1240,1.22,state('narrator',t,{cap:true,right:'chest',look:1}));thought(t,435,225,1.3,project.actions?.chop);break;
 case 'panic':actor('doctor',659,1078,.83,state('doctor',t,{cap:true,right:'raised'}));patient(420,698,.97,state('blond',t,{rotation:-.25,wide:1,shock:.95}));bed();actor('narrator',151,1260,.94,state('narrator',t,{cap:true,right:'point',rightTarget:[290,-330],rightHand:'fist',look:1}));break;
 case 'ending':actor('doctor',691,1140,.86,state('doctor',t,{cap:true}));patient(527,697,1.08,state('blond',t,{rotation:-.12,wide:1,look:-.7}));bed();actor('narrator',206,1282,1.08,state('narrator',t,{cap:true,left:'chest',right:'chest',look:1}));break;
 }return shot.id;
}

function sampleKeys(keys,t,fallback){if(!keys?.length)return fallback;if(t<=keys[0].t)return keys[0].value;for(let i=1;i<keys.length;i++)if(t<keys[i].t){const a=keys[i-1],b=keys[i];if(a.ease==='hold')return a.value;return lerp(a.value,b.value,a.ease==='linear'?clamp((t-a.t)/(b.t-a.t)):ease((t-a.t)/(b.t-a.t)))}return keys.at(-1).value}
function drawTimeline(t){const shot=project.shots.find(s=>t>=s.start&&t<s.end)||project.shots.at(-1);g.save();let zoom=sampleKeys(shot.camera?.zoom,t,1),cx=sampleKeys(shot.camera?.x,t,360),cy=sampleKeys(shot.camera?.y,t,640);g.translate(360,640);g.scale(zoom,zoom);g.translate(-cx,-cy);backdrop(shot.set);for(const a of shot.actors||[]){const pose={...a.pose};for(const [key,keys]of Object.entries(a.faceTracks||{}))pose[key]=sampleKeys(keys,t,0);actor(a.id,sampleKeys(a.tracks?.x,t,a.position[0]),sampleKeys(a.tracks?.y,t,a.position[1]),sampleKeys(a.tracks?.scale,t,a.scale||1),state(a.id,t,pose))}for(const p of shot.props||[]){if(p.kind==='table')table(p.x,p.y,p.scale||1);if(p.kind==='basket')basket(p.x,p.y,p.variant||0,t);if(p.kind==='bed')bed();if(p.kind==='car-front')carFront();if(p.kind==='chopping-thought')thought(t,p.x,p.y,p.scale||1,p.action||{})}g.restore();return shot.id}
window.loadProject=async function(data,mouthData){project=data;speech=mouthData||[];canvas.width=data.width||W;canvas.height=data.height||H;window.ready=true;return {shots:data.shots.length,speech_frames:speech.length}};
window.drawFrame=function(frame,encode=true){if(!project)throw Error('Project not loaded');const t=frame/30;g.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);g.clearRect(0,0,W,H);rigRecords=[];mouthRecords=[];actionRecords=[];const shot=project.mode==='scene-timeline'?drawTimeline(t):project.reference===1?drawRef1(t):drawRef2(t);g.save();g.globalCompositeOperation='multiply';g.globalAlpha=.2;g.drawImage(paper,0,0);g.restore();return encode?canvas.toDataURL('image/jpeg',.95).split(',')[1]:null};
window.motionInfo=()=>rigRecords;
window.actionInfo=()=>actionRecords;
window.mouthInfo=()=>mouthRecords;
window.characterProfiles=()=>looks;
window.finishInfo=()=>({profile:profile(),inkCache:inkCache.size,paintCache:paintCache.size,temporalSeed:false});
window.frameInfo=t=>({time:t,shot:project.shots.find(s=>t>=s.start&&t<s.end)?.id,speakers:Object.keys(speech[Math.floor(t*30)]||{})});
window.engineChecks=()=>{const results=[];for(const [id,v]of Object.entries(looks))for(const side of [-1,1])for(const kind of ['rest','up','raised','point','open','plead','cross','chest','temple','hip']){const p=armPose(kind,v,side,0);const solved=solveArm([side*v.shoulder,v.bodyY+33],p.p,v.l1,v.l2,p.bend);results.push({id,side,kind,reach_error:solved.reach_error,upper:Math.hypot(solved.el[0]-side*v.shoulder,solved.el[1]-v.bodyY-33),lower:Math.hypot(solved.wrist[0]-solved.el[0],solved.wrist[1]-solved.el[1])})}return results};
})();
