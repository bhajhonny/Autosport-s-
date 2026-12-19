import {THREE,rb,bx,cyl,mat,mesh,sph,clamp,ease,backOut,lerp,mulberry} from './lib.js';
import {makeAvatar,applyAvatar} from './avatar.js';
import {buildSets} from './sets.js';
import {addSets} from './sets2.js';
import {makeFx} from './fx.js';
import {SPEC as SPEC0} from './beats.js';
import {buildSpec} from './gen.js';
import {normMood,normProp,normSet,normStyle} from './enums.js';

const Q=new URLSearchParams(location.search);const DPR=parseFloat(Q.get('dpr')||'1');
const STYLE=normStyle(Q.get('style'));document.documentElement.dataset.style=STYLE;
const W=720,H=1280,FPS=30;
const ST=await (await fetch('/story.json')).json();const BEATS=ST.beats;const SPEC=ST.script?buildSpec(ST.script):SPEC0;
const CH=(ST.script&&ST.script.characters)||{};const hx=v=>{if(typeof v==='number'&&Number.isFinite(v))return v;if(typeof v!=='string')return undefined;const h=v.trim().replace(/^#/,'');return/^[0-9a-fA-F]{3}$|^[0-9a-fA-F]{6}$/.test(h)?parseInt(h.length===3?h.split('').map(c=>c+c).join(''):h,16):undefined};const AV=(o,d)=>{const a=makeAvatar(Object.assign({},d,Object.fromEntries(Object.entries(o&&typeof o==='object'?o:{}).map(([k,v])=>[k,['hc','torso','tie','legs','skin','trim','robe','shoes','umb'].includes(k)&&v!=null?hx(v):v]).filter(([,v])=>v!==undefined))),STYLE);if(STYLE==='cartoon'){a.head.scale.set(1.18,1.18,1.12);a.eyes.forEach(e=>e.scale.multiplyScalar(1.22));a.baseScale*=1.02;}return a};
if(SPEC.length!==BEATS.length)console.log('SPEC LENGTH MISMATCH',SPEC.length,BEATS.length);

const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(DPR);renderer.setSize(W,H);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
document.getElementById('wrap').prepend(renderer.domElement);
const scene=new THREE.Scene();scene.fog=new THREE.Fog(0xcfeeff,60,220);
const camera=new THREE.PerspectiveCamera(50,W/H,0.1,500);

const S=buildSets(scene,STYLE);addSets(S,scene);const fxUpdate=makeFx(scene);
// Reusable story-prop library: models are built once and toggled per beat.
function makeStoryProp(kind){
  const g=new THREE.Group(),M=(c,r=0.7)=>mat(c,{r});
  if(kind==='phone'){g.add(mesh(rb(0.58,1.05,0.12,0.08),M(0x20232b),0,0,0));g.add(mesh(rb(0.47,0.78,0.025,0.03),M(0x68b9e8),0,0.08,0.075));g.add(sph(0.035,M(0xffffff),0,-0.43,0.09));}
  if(kind==='book'){g.add(mesh(rb(0.95,0.16,0.72,0.08),M(0x9b3b55),0,0,0));g.add(mesh(bx(0.82,0.025,0.64),M(0xfff1d5),0,0.095,0));}
  if(kind==='teddy'){g.add(sph(0.38,M(0x9a6848),0,0,0));g.add(sph(0.25,M(0xb9855f),0,0.28,0.03));for(const x of[-0.18,0.18])g.add(sph(0.13,M(0xb9855f),x,0.48,0));}
  if(kind==='bag'){g.add(mesh(rb(0.85,0.95,0.42,0.18),M(0xd34c42),0,0,0));g.add(mesh(rb(0.55,0.32,0.08,0.05),M(0xf1c34a),0,-0.1,0.24));}
  if(kind==='flower'){g.add(mesh(cyl(0.035,0.035,0.85,6),M(0x328b54),0,-0.22,0));for(let i=0;i<6;i++){const a=i*Math.PI/3;g.add(sph(0.16,M(0xf05b9a),Math.cos(a)*0.19,0.28,Math.sin(a)*0.19))}g.add(sph(0.12,M(0xffd34d),0,0.28,0));}
  if(kind==='gift'){g.add(mesh(rb(0.82,0.72,0.72,0.08),M(0x3d8fd0),0,0,0));g.add(mesh(bx(0.15,0.78,0.76),M(0xffd34d),0,0,0.01));g.add(mesh(bx(0.84,0.13,0.76),M(0xffd34d),0,0,0));}
  if(kind==='balloon'){g.add(sph(0.38,M(0xf05c69),0,0.18,0,0.85,1.1,0.85));g.add(mesh(cyl(0.012,0.008,0.9,5),M(0xeeeeee),0,-0.42,0));}
  if(kind==='umbrella'){g.add(mesh(cyl(0.035,0.035,1.35,6),M(0x6b4c32),0,-0.2,0));g.add(mesh(new THREE.SphereGeometry(0.72,16,8,0,Math.PI*2,0,Math.PI/2),M(0x3c82d8),0,0.45,0,true));}
  if(kind==='coin'){g.add(mesh(cyl(0.36,0.36,0.12,24),M(0xffc928),0,0,0));g.add(mesh(cyl(0.2,0.2,0.13,20),M(0xffe98a),0,0,0));}
  g.userData.kind=kind;return g;
}
const PROP_KINDS=['phone','book','teddy','bag','flower','gift','balloon','umbrella','coin'];
const PROP_POOL=Object.fromEntries(PROP_KINDS.map(k=>[k,makeStoryProp(k)]));Object.values(PROP_POOL).forEach(g=>{g.visible=false;scene.add(g)});
// ---------- named actors ----------
const ACT={
  kai:AV(CH.A,{hair:'spiky',hc:0x14121c,torso:0x1f3d8f,tie:0xc0202a}),
  mom:AV(CH.B,{hair:'long',hc:0x6a4026,torso:0x3f8f5a,tie:null,legs:0x5a4a3a}),
  teacher:makeAvatar({hair:'bun',hc:0xc4c8d0,robe:0x5a2d82,trim:0xffd23f,glasses:true,tie:null,skin:0xf4d0b0},STYLE),
  liar:makeAvatar({hair:'tuft',hc:0xb8441a,torso:0xa83030,tie:null,legs:0x3a3a4a,umb:0x2f6fd8,scale:1.08},STYLE),
  honest:makeAvatar({hair:'ponytail',hc:0x4a2a1a,torso:0x2f8fa0,tie:null,legs:0x5a4a3a,umb:0xe0a020,scale:1.04,skin:0xd8a078},STYLE),
};
const ids=Object.keys(ACT);ids.forEach((k,i)=>{ACT[k].seed=i+1;ACT[k].root.visible=false;scene.add(ACT[k].root)});

// ---------- clouds (pooled) ----------
const cloudM=new THREE.MeshStandardMaterial({color:0xffffff,roughness:1,emissive:0xffffff,emissiveIntensity:0.35});
const cloudPool=[];
for(let i=0;i<24;i++){const g=new THREE.Group();for(const [x,y,z,r] of[[-0.9,0,0,0.75],[0,0.35,0,0.95],[0.9,0,0,0.75],[0.3,-0.1,0.5,0.7],[-0.4,-0.05,-0.5,0.7]])g.add(sph(r,cloudM,x,y,z,1,0.8,1));g.visible=false;scene.add(g);cloudPool.push(g)}
const darkM=new THREE.MeshStandardMaterial({color:0x2c313c,roughness:1});
const stormM=new THREE.MeshStandardMaterial({color:0x6a7288,roughness:1,emissive:0x39425a,emissiveIntensity:0.8});
const headL=new THREE.PointLight(0xffffff,0,34,1.2);scene.add(headL);
// ---------- rain ----------
const dropG=new THREE.BoxGeometry(0.035,1.0,0.035);
const dropM=new THREE.MeshBasicMaterial({color:0xcfe6ff,transparent:true,opacity:0.55});
const NRAIN=2400,rainI=new THREE.InstancedMesh(dropG,dropM,NRAIN);rainI.frustumCulled=false;scene.add(rainI);
const NLR=700,lrain=new THREE.InstancedMesh(dropG,new THREE.MeshBasicMaterial({color:0xdcecff,transparent:true,opacity:0.8}),NLR);lrain.frustumCulled=false;scene.add(lrain);
const rr=mulberry(5);const RH=[];for(let i=0;i<NRAIN;i++)RH.push([rr(),rr(),rr()]);
const D=new THREE.Object3D(),ZERO=new THREE.Matrix4().makeScale(0,0,0);
// ---------- lights / sky ----------
const hemi=new THREE.HemisphereLight(0xffffff,0x888888,1);scene.add(hemi);
const dir=new THREE.DirectionalLight(0xffffff,2);dir.castShadow=true;const SHADOW=Math.min(2048,Math.max(256,parseInt(Q.get('shadow')||'1024',10)||1024));dir.shadow.mapSize.set(SHADOW,SHADOW);dir.shadow.bias=-0.0006;dir.shadow.normalBias=0.05;
Object.assign(dir.shadow.camera,{left:-30,right:30,top:30,bottom:-30,near:1,far:140});scene.add(dir,dir.target);
const skyMat=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{top:{value:new THREE.Color()},bot:{value:new THREE.Color()}},
  vertexShader:'varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:'uniform vec3 top;uniform vec3 bot;varying vec3 vP;void main(){float h=clamp(normalize(vP).y*1.5+0.1,0.,1.);gl_FragColor=vec4(mix(bot,top,pow(h,0.7)),1.);}'});
const sky=new THREE.Mesh(new THREE.SphereGeometry(400,24,16),skyMat);scene.add(sky);
const C=h=>new THREE.Color(h);
const MOOD={
 day:{top:0x4fb7ff,bot:0xcfeeff,fog:[0xcfeeff,70,240],dir:[0xfff2d6,2.5,[-22,34,20]],hemi:[0xbfe3ff,0x7a8a5a,1.35],exp:1.25,sun:true},
 class:{top:0x4fb7ff,bot:0xcfeeff,fog:[0xf0e4cc,80,300],dir:[0xfff0d0,1.7,[-22,20,4]],hemi:[0xfff4e0,0x8a6a4a,1.25],exp:1.3,off:[0,0,0]},
 night:{top:0x1a2a6a,bot:0x3a50a0,fog:[0x1d2a5a,80,300],dir:[0x9fb6ff,1.0,[-16,18,6]],hemi:[0x7a8ad0,0x4a3a50,2.0],exp:1.4,head:40},
 rainnight:{top:0x2a4258,bot:0x4a6a80,fog:[0x28404c,8,75],dir:[0x9fb8ff,0.9,[-10,30,10]],hemi:[0x6a8aa8,0x2a3038,1.3],exp:1.35,head:24},
 dusk:{top:0x4a2f8f,bot:0xff9a6b,fog:[0xe58a7a,60,260],dir:[0xffb27a,2.0,[-34,14,24]],hemi:[0xffc89a,0x4a3a5a,1.0],exp:1.25},
 storm:{top:0x5a6a88,bot:0x8090a8,fog:[0x434d5c,22,150],dir:[0xb0bcdc,1.4,[-20,34,10]],hemi:[0x8a98b0,0x3a3e48,1.6],exp:1.35,head:32},
 stormdusk:{top:0x5a4a8a,bot:0xc07a8a,fog:[0x6a4a5a,25,160],dir:[0xffb27a,1.5,[-34,14,24]],hemi:[0xb89aaa,0x4a3a4a,1.5],exp:1.35,head:30},
};
// ---------- overlays ----------
const capEl=document.getElementById('cap'),flashEl=document.getElementById('flash'),fadeEl=document.getElementById('fade');
const ACC={RAIN:'#6ec8ff',RAINS:'#6ec8ff',RAINED:'#6ec8ff',CLOUD:'#6ec8ff',CLOUDS:'#6ec8ff',DROP:'#6ec8ff',STORM:'#6ec8ff',SKY:'#6ec8ff',UMBRELLA:'#ffd84a',UMBRELLAS:'#ffd84a',WET:'#6ec8ff',THREAD:'#7ff0ff',
 LIE:'#ff5a5a',LIES:'#ff5a5a',LIED:'#ff5a5a',LIARS:'#ff5a5a',LIAR:'#ff5a5a',FREAK:'#ff9a4a',ME:'#ffd84a',KAI:'#ffd84a',MOM:'#ff8ac8',DRY:'#7ff0ff',TRUE:'#9dff6a',NORMAL:'#9dff6a',PANCAKES:'#ffb04a',FINE:'#9dff6a',NIGHT:'#b89aff',NOTHING:'#7ff0ff',EXPLODED:'#ffb04a'};
function caption(t,b){
  const ws=b.words;let cur=-1;for(let i=0;i<ws.length;i++){if(ws[i].t0<=t+0.02)cur=i;else break}
  if(cur<0){capEl.style.opacity=0;return}
  const w=ws[cur];if(!w.w){capEl.style.opacity=0;return}
  if(t>b.vt0+b.vdur+0.2){capEl.style.opacity=0;return}
  const age=t-w.t0;capEl.style.opacity=1;capEl.textContent=w.w;
  capEl.style.fontSize=Math.min(104,560/(0.72*Math.max(3,w.w.length)))+'px';
  capEl.style.color=ACC[w.w]||'#fff';
  capEl.style.transform=`scale(${1+0.3*Math.exp(-Math.max(0,age)*16)})`;
}
// ---------- helpers ----------
const tmpV=new THREE.Vector3(),headV=new THREE.Vector3();
const L2W=(set,x,y,z)=>new THREE.Vector3(x+set.x,y,z);
function actorWorld(set,st){return L2W(set,st.p[0],st.y||0,st.p[1])}
let lastSet=null;
const SETMOOD={square:'day',class:'class',bed:'night',street:'rainnight',tower:'dusk',forest:'day',rooftop:'night',beach:'day'};

window.renderAt=function(t){
  let bi=BEATS.findIndex(b=>t>=b.t0&&t<b.t1);if(bi<0)bi=t<BEATS[0].t0?0:BEATS.length-1;
  const b=BEATS[bi],sp=SPEC[bi],u=clamp((t-b.t0)/(b.t1-b.t0)),tb=t-b.t0;
  if(!S[sp.set])sp.set=normSet(sp.set);const set=S[sp.set]||S.square;for(const k in S)S[k].g.visible=(k===sp.set);
  const env=ST.env[Math.min(ST.env.length-1,Math.round(t*FPS))]||0;
  // ---- actors (resolve local states)
  const A={};
  for(const id of ids){
    const a=ACT[id],st=sp.act&&sp.act[id];
    if(!st){a.root.visible=false;continue}
    a.root.visible=true;
    let p=st.p.slice();if(st.to){const w=ease(u);p=[lerp(st.p[0],st.to[0],w),lerp(st.p[1],st.to[1],w)]}
    const cur=Object.assign({},st,{p});A[id]=cur;
    const wp=actorWorld(set,cur);a.root.position.set(wp.x,0,wp.z);
    let um=null;if(st.um){const [f,to,at]=st.um;um=lerp(f,to,ease((tb-(at||0))/0.22))}
    applyAvatar(a,Object.assign({},cur,{um,speak:sp.speak===id,seed:a.seed}),t,env,u,tb+a.seed);
    a.root.position.y+=0; // y handled in applyAvatar rootY
    if(cur.y)a.root.position.y=cur.y+(a.root.position.y-0);
  }
  // ---- story prop staging
  Object.values(PROP_POOL).forEach(g=>g.visible=false);
  const propKind=sp.prop?normProp(sp.prop.kind):null;
  if(propKind&&PROP_POOL[propKind]){
    const who=sp.prop.who==='B'||sp.prop.who==='mom'?'mom':'kai',actor=ACT[who]||ACT.kai,model=PROP_POOL[propKind];
    model.visible=true;model.position.set(actor.root.position.x+(sp.prop.x??1.05),actor.root.position.y+(sp.prop.y??1.35)+0.08*Math.sin(tb*3),actor.root.position.z+(sp.prop.z??0.2));
    model.rotation.set(0,sp.prop.rotation??0.35,0);model.scale.setScalar(sp.prop.scale??(STYLE==='stickman'?0.82:0.72));
  }
  // ---- extras
  const showCrowd=sp.crowd!==false;
  set.extras.forEach((e,i)=>{
    let vis=true;if(set.name==='tower')vis=!!sp.crowd;if(set.name==='square')vis=sp.extras!==false;if(set.name==='class')vis=true;
    if(Array.isArray(sp.hideExtras)&&sp.hideExtras.includes(i))vis=false;
    e.root.visible=vis;if(!vis)return;
    let um=null;if(sp.cu&&(e.umb!==false)){const [f,to,at]=sp.cu;um=lerp(f,to,ease((tb-(at||0)-i*0.04)/0.22))}
    const sit=e.seated;
    const st={pose:sit?'sit':(um!==null&&um>0.5?'hold':'idle'),e:sit?(sp.stuE||'neutral'):(sp.xe||'neutral'),ry:e.ry+(sp.xry||0),y:sit?0.08:0,um,hy:sit?(sp.stuHy||0):0,hx:0,seed:i+3};
    if(sp.xlook&&!sit){const wx=e.home[0],wz=e.home[1];st.hy=0}
    applyAvatar(e,st,t,env,u,tb+i*0.37);
    e.root.position.set(e.home[0],e.seated?0.08:0,e.home[1]);
    if(!sit&&sp.xwalk)e.root.position.z+=Math.sin(t*0.6+i)*0.0;
  });
  // ---- clouds over heads
  let nc=0,nlr=0;cloudPool.forEach(c=>c.visible=false);
  const clouds=[];
  for(const c of (sp.cl||[])){
    const list=[];
    if(c.on==='extras'){set.extras.forEach((e,i)=>{if(e.root.visible&&!e.seated&&(!c.only||c.only.includes(i)))list.push([e.root,e.root.position.y])})}
    else if(c.on==='students'){set.extras.forEach((e,i)=>{if(e.root.visible&&e.seated&&(!c.only||c.only.includes(i)))list.push([e.root,0])})}
    else{const on={a:'kai',b:'mom',A:'kai',B:'mom'}[c.on]||c.on;if(ACT[on]&&A[on])list.push([ACT[on].root,0])}
    for(const [root,_] of list){
      const amt=backOut((tb-(c.at||0))/0.28)*(c.a??1);if(amt<=0.01||nc>=cloudPool.length)continue;
      const g=cloudPool[nc++];g.visible=true;
      const head=root.children.length?root:root;root.updateMatrixWorld(true);
      const av=Object.values(ACT).find(x=>x.root===root)||set.extras.find(x=>x.root===root);
      av.head.getWorldPosition(headV);
      const sc=(c.sz||1)*amt*(av.baseScale||1);
      g.position.set(headV.x+(c.ox||0),headV.y+(c.oy??2.3)*(av.baseScale||1)+0.2*Math.sin(t*2+nc),headV.z+(c.oz||0));g.scale.setScalar(sc);
      const dk=c.dark??0;g.children.forEach(m=>m.material=dk>0.5?darkM:cloudM);
      if(c.rain!==false&&amt>0.5&&nlr<NLR-30){
        const top=g.position.y-0.6*sc,floor=(root.position.y)+((c.fl)??1.0);const Ln=Math.max(2,top-floor);
        for(let k=0;k<30;k++){const h1=((k*0.6180339+nc*0.37)%1),h2=((k*0.754877+nc*0.11)%1),h3=((k*0.569840+nc*0.71)%1);
          const yy=top-((t*9+h3*Ln)%Ln);D.position.set(g.position.x+(h1-0.5)*1.9*sc,yy,g.position.z+(h2-0.5)*1.9*sc);D.scale.set(1,0.8,1);D.rotation.set(0,0,0);D.updateMatrix();lrain.setMatrixAt(nlr++,D.matrix)}
      }
    }
  }
  for(let i=nlr;i<NLR;i++)lrain.setMatrixAt(i,ZERO);lrain.instanceMatrix.needsUpdate=true;
  // ---- camera
  const cams=Array.isArray(sp.cams)?sp.cams:[sp.cams];const ci=Math.min(cams.length-1,Math.floor(u*cams.length));const cu=clamp(u*cams.length-ci);
  let cs=typeof cams[ci]==='function'?cams[ci](A):cams[ci];
  const dl=cs.dolly??0.08;
  const p=[cs.p[0]+(cs.l[0]-cs.p[0])*dl*cu,cs.p[1]+(cs.l[1]-cs.p[1])*dl*cu,cs.p[2]+(cs.l[2]-cs.p[2])*dl*cu];
  const l=cs.l.slice();
  if(cs.orbit){const a=cs.orbit*ease(cu),dx=cs.p[0]-cs.l[0],dz=cs.p[2]-cs.l[2];p[0]=cs.l[0]+dx*Math.cos(a)-dz*Math.sin(a);p[2]=cs.l[2]+dx*Math.sin(a)+dz*Math.cos(a)}
  if(cs.p2){for(let k=0;k<3;k++){p[k]=lerp(cs.p[k],cs.p2[k],ease(cu));if(cs.l2)l[k]=lerp(cs.l[k],cs.l2[k],ease(cu))}}
  camera.position.set(p[0]+set.x+(sp.shake?Math.sin(t*47)*sp.shake:0),p[1]+(sp.shake?Math.sin(t*53)*sp.shake:0),p[2]);
  camera.lookAt(l[0]+set.x,l[1],l[2]);camera.rotation.z=(cs.roll||0)+0.006*Math.sin(t*2.7);
  camera.fov=(cs.fov||48)*(cs.fov2?1:1);if(cs.fov2)camera.fov=lerp(cs.fov,cs.fov2,ease(cu));camera.updateProjectionMatrix();
  fxUpdate(tb,sp,A,set,camera,actorWorld);
  // ---- mood
  const md=MOOD[normMood(sp.mood)]||MOOD[SETMOOD[sp.set]]||MOOD.day;
  const fl=(sp.flash||[]).reduce((m,o)=>Math.max(m,tb>=o?Math.exp(-(tb-o)/0.1):0),0);
  skyMat.uniforms.top.value.set(md.top);skyMat.uniforms.bot.value.set(md.bot);scene.fog.color.set(md.fog[0]);scene.fog.near=md.fog[1];scene.fog.far=md.fog[2];
  dir.color.set(md.dir[0]);dir.intensity=md.dir[1]+fl*2.5;
  dir.target.position.set(set.x,0,sp.set==='square'?-4:-2);dir.position.set(set.x+md.dir[2][0],md.dir[2][1],md.dir[2][2]-2);
  const ext=sp.set==='class'||sp.set==='bed'?16:34;Object.assign(dir.shadow.camera,{left:-ext,right:ext,top:ext,bottom:-ext});dir.shadow.camera.updateProjectionMatrix();
  hemi.color.set(md.hemi[0]);hemi.groundColor.set(md.hemi[1]);hemi.intensity=md.hemi[2]+fl*1.2;
  renderer.toneMappingExposure=md.exp*(STYLE==='cartoon'?1.12:STYLE==='stickman'?1.04:1);
  if(STYLE==='cartoon'){scene.fog.density=0;renderer.toneMapping=THREE.ACESFilmicToneMapping;}
  else scene.fog.density=0;sky.position.copy(camera.position);headL.position.copy(camera.position);headL.intensity=(md.head||0);
  if(set.sun){set.sun.visible=!!md.sun}
  if(set.clouds&&sp.set==='square'){set.clouds.forEach(c=>{c.visible=true;c.position.x=c.userData.x0+4*Math.sin(t*0.1)})}
  if(set.win){set.win.forEach(w=>w.material.color.set(md===MOOD.class?0xcfeaff:0x333)); }
  // ---- tower storm clouds + threads
  if(sp.set==='tower'){
    const sc=sp.skyc??0;const kai=A.kai;const kw=kai?actorWorld(set,kai):new THREE.Vector3(set.x,0,0);
    const vort=sp.vortex??0;
    set.clouds.forEach((c,i)=>{
      const show=(i/set.clouds.length)<sc;c.visible=show;if(!show)return;
      const d=c.userData;const ang=d.a+t*(0.12+0.15*vort);const r=lerp(d.r,d.r*0.55,vort);
      c.position.set(set.x+Math.cos(ang)*r,lerp(d.h,d.h*0.8,vort),Math.sin(ang)*r-4);
      c.children.forEach(m=>m.material=sp.cdark?stormM:cloudM);
      if(sp.turn){c.lookAt(kw.x,kw.y+4,kw.z);}else c.rotation.set(0,0,0);
    });
    const th=sp.thrRamp?lerp(sp.thrRamp[0],sp.thrRamp[1],ease(u)):(sp.threads??0);
    set.threads.forEach((m,i)=>{
      const c=set.clouds[i];const amt=clamp(th*1.7-i*0.035);const vis=th>0&&c.visible&&amt>0.01;m.visible=vis;
      for(let k=0;k<3;k++)set.beads[i*3+k].visible=vis;if(!vis)return;
      const from=new THREE.Vector3(c.position.x,c.position.y-1.5,c.position.z);const to=new THREE.Vector3(kw.x,kw.y+3.2,kw.z);
      const v=tmpV.copy(to).sub(from);const Ln=v.length();v.normalize();
      const end=from.clone().add(v.clone().multiplyScalar(-1)); // unused
      const segLen=Ln*amt;m.scale.set(1+0.4*Math.sin(t*6+i),segLen,1+0.4*Math.sin(t*6+i));
      m.position.copy(to).addScaledVector(v,-segLen/2).add(new THREE.Vector3(0,0,0));
      // thread grows from Kai upward: place so that one end is at Kai
      m.position.copy(to).addScaledVector(v,-1*0).addScaledVector(v,-segLen/2);
      m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),v.clone().multiplyScalar(-1));
      for(let k=0;k<3;k++){const f=((t*0.7+k/3+i*0.17)%1);set.beads[i*3+k].position.copy(to).addScaledVector(v,-segLen*f)}
    });
    // chest glow
    if(!set.chest){set.chest=sph(1,new THREE.MeshBasicMaterial({color:0x9ff4ff,transparent:true,opacity:0.85,fog:false}));scene.add(set.chest)}
    set.chest.visible=!!kai&&(sp.glow??0)>0;if(kai){set.chest.position.set(kw.x,kw.y+2.9,kw.z+0.5*Math.cos(kai.ry||0)*0);set.chest.scale.setScalar(0.35+0.15*Math.sin(t*5)+(sp.glow||0)*0.5)}
  }
  // ---- global rain
  const ri=sp.rain??0;const kdry=A.kai&&sp.dry!==false?actorWorld(set,A.kai):null;
  const cnt=Math.floor(NRAIN*ri);const BW=40,BH=34;
  for(let i=0;i<NRAIN;i++){
    if(i>=cnt){rainI.setMatrixAt(i,ZERO);continue}
    const h=RH[i];const x=camera.position.x+(h[0]-0.5)*BW+camera.getWorldDirection(tmpV).x*14;
    const z=camera.position.z+(h[2]-0.5)*BW+tmpV.z*14;let y=(((h[1]*BH-t*24)%BH)+BH)%BH;
    if(kdry&&Math.hypot(x-kdry.x,z-kdry.z)<2.3){rainI.setMatrixAt(i,ZERO);continue}
    D.position.set(x,y,z);D.rotation.set(0,0,0.1);D.scale.set(1,1,1);D.updateMatrix();rainI.setMatrixAt(i,D.matrix);
  }
  rainI.instanceMatrix.needsUpdate=true;
  // ---- render + overlays
  renderer.render(scene,camera);
  caption(t,b);
  flashEl.style.opacity=Math.min(0.9,fl*0.7);
  const endT=ST.total;fadeEl.style.opacity=clamp(Math.max((t-(endT-1.3))/0.9,1-t/0.25));
};
window.ready=true;
