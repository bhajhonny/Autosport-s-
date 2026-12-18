import {THREE,rb,bx,cyl,mat,mesh,sph,BLACK,WHITE,clamp,lerp,ease} from './lib.js';

export function makeAvatar(o={}, style="roblox"){
  if(style==="stickman") return makeStickman(o);
  o=Object.assign({skin:0xf1c49b,hair:'cap',hc:0x2a2230,torso:0x1f3d8f,legs:0x454b5c,tie:0xc0202a,badge:true,robe:null,trim:0xffd23f,glasses:false,shoes:0x24242c,scale:1,stone:false},o);
  const root=new THREE.Group();const A={root};
  const skinM=mat(o.skin,{r:0.75});const torsoM=mat(o.torso,{r:0.6});
  A.legs=[];
  for(const s of[-1,1]){
    const g=new THREE.Group();g.position.set(s*0.4,1.5,0);
    g.add(mesh(rb(0.74,1.3,0.74,0.16),mat(o.legs,{r:0.7}),0,-0.65,0,true));
    g.add(mesh(rb(0.8,0.34,1.0,0.12),mat(o.shoes,{r:0.5}),0,-1.33,0.1,true));
    root.add(g);A.legs.push(g);
  }
  const torso=new THREE.Group();torso.position.y=1.5;root.add(torso);A.torso=torso;
  torso.add(mesh(rb(1.72,1.7,0.92,0.22),torsoM,0,0.85,0,true));
  if(o.tie!=null){
    torso.add(mesh(rb(0.55,1.0,0.05,0.02),mat(0xffffff),0,1.12,0.47));
    torso.add(mesh(rb(0.2,0.85,0.05,0.02),mat(o.tie),0,1.02,0.5));
    if(o.badge)torso.add(mesh(rb(0.34,0.38,0.05,0.04),mat(o.trim,{r:0.35,e:0xffa000,ei:0.3}),0.55,1.28,0.48));
  }
  if(o.robe){
    const rm=mat(o.robe,{r:0.65});
    root.add(mesh(rb(2.05,2.95,1.2,0.38),rm,0,1.62,0,true));
    for(const x of[-0.14,0.14])root.add(mesh(rb(0.08,2.5,0.05,0.02),mat(o.trim,{r:0.4}),x,1.55,0.62));
    A.legs.forEach(l=>l.visible=false);
  }
  A.arms=[];
  for(const s of[-1,1]){
    const g=new THREE.Group();g.position.set(s*1.12,1.55,0);
    g.add(mesh(rb(0.58,1.0,0.58,0.18),o.robe?mat(o.robe):torsoM,0,-0.5,0,true));
    g.add(mesh(rb(0.62,0.1,0.62,0.04),mat(0xffffff),0,-1.0,0));
    g.add(mesh(rb(0.52,0.62,0.52,0.16),skinM,0,-1.3,0,true));
    torso.add(g);A.arms.push(g);
  }
  const head=new THREE.Group();head.position.y=1.7;torso.add(head);A.head=head;
  head.add(mesh(rb(1.24,1.18,1.12,0.44,4),skinM,0,0.6,0,true));
  A.eyes=[];A.brows=[];
  const hairM=mat(o.hc,{r:0.55});
  for(const s of[-1,1]){
    const e=new THREE.Group();e.position.set(s*0.28,0.66,0.56);
    e.add(sph(1,BLACK,0,0,0,0.075,0.14,0.05));e.add(sph(0.03,WHITE,0.02,0.06,0.04));
    head.add(e);A.eyes.push(e);
    const b=mesh(bx(0.27,0.05,0.04),hairM,s*0.28,0.92,0.57,false,false);head.add(b);A.brows.push(b);
    head.add(sph(1,mat(0xf0a09a,{r:0.8,tr:true,op:0.55}),s*0.44,0.42,0.53,0.13,0.08,0.03));
  }
  const mouth=new THREE.Group();mouth.position.set(0,0.3,0.57);head.add(mouth);A.mouth=mouth;
  A.arc=mesh(new THREE.TorusGeometry(0.15,0.028,6,14,Math.PI),BLACK,0,0.04,0,false,false);mouth.add(A.arc);
  A.open=sph(1,mat(0x5a1a24,{r:0.4}),0,-0.02,-0.005,0.13,0.03,0.04);mouth.add(A.open);
  // hair
  const hair=new THREE.Group();head.add(hair);
  if(o.hair==='spiky'||o.hair==='cap'||o.hair==='ponytail'||o.hair==='long'||o.hair==='bun'){
    hair.add(mesh(rb(1.3,0.42,1.2,0.2),hairM,0,1.24,-0.02,true));
    hair.add(mesh(rb(1.3,0.95,0.4,0.2),hairM,0,0.75,-0.5));
  }
  if(o.hair==='spiky'){
    const r=[[0,1.45,0.1,0],[-0.45,1.4,0.2,0.5],[0.45,1.4,0.2,-0.5],[-0.3,1.4,-0.3,0.4],[0.3,1.4,-0.3,-0.4],[0,1.38,-0.45,0],[-0.62,1.2,-0.1,0.9],[0.62,1.2,-0.1,-0.9],[0.1,1.5,0.35,0]];
    for(const [x,y,z,rz] of r){const c=mesh(new THREE.ConeGeometry(0.2,0.75,5),hairM,x,y,z,true);c.rotation.z=rz;c.rotation.x=z*0.6;hair.add(c)}
    hair.add(mesh(rb(1.0,0.12,0.1,0.05),hairM,0,1.06,0.58));
  }
  if(o.hair==='long'){hair.add(mesh(rb(1.35,1.9,0.35,0.2),hairM,0,0.1,-0.58,true));for(const s of[-1,1])hair.add(mesh(rb(0.2,1.0,0.5,0.1),hairM,s*0.62,0.55,-0.1))}
  if(o.hair==='ponytail'){hair.add(mesh(rb(0.32,1.2,0.32,0.14),hairM,0,0.35,-0.78,true));hair.add(mesh(rb(0.42,0.14,0.42,0.05),mat(0xff5a7a),0,0.95,-0.62))}
  if(o.hair==='bun'){hair.add(sph(0.38,hairM,0,1.5,-0.1,1,1,1,true))}
  if(o.hair==='cap'){hair.add(mesh(rb(1.32,0.16,0.18,0.07),hairM,0,1.08,0.52))}
  if(o.hair==='tuft'){hair.add(mesh(rb(1.3,0.42,1.2,0.2),hairM,0,1.1,0,true));hair.add(mesh(rb(0.6,0.3,0.5,0.15),hairM,0.1,1.4,0.25,true))}
  if(o.glasses){for(const s of[-1,1]){const g=new THREE.Mesh(new THREE.TorusGeometry(0.17,0.022,6,16),mat(0x8a7a30,{m:0.6,r:0.3}));g.position.set(s*0.28,0.66,0.58);head.add(g)}head.add(mesh(bx(0.18,0.03,0.03),mat(0x8a7a30),0,0.68,0.58,false,false))}
  // umbrella
  const um=new THREE.Group();um.visible=false;root.add(um);A.um=um;
  um.add(mesh(cyl(0.05,0.05,3.2,6),mat(0x4a3a2a,{r:0.5}),0,1.6,0));
  const can=new THREE.Group();can.position.y=3.0;um.add(can);A.can=can;
  A.canMesh=mesh(new THREE.SphereGeometry(1,20,10,0,Math.PI*2,0,Math.PI/2),mat(o.umb??0xd83a4a,{r:0.55,side:THREE.DoubleSide}),0,0,0,true);can.add(A.canMesh);
  um.position.set(1.5,1.4,0.35);
  root.scale.setScalar(o.scale);
  if(o.stone){root.traverse(m=>{if(m.isMesh)m.material=mat(0x9a9aa2,{r:0.9})})}
  A.baseScale=o.scale;A.mouthOpen=0;
  return A;
}


// Lightweight stick-figure rig. It intentionally preserves the same rig contract
// as the blocky avatar so existing animation poses and lip-sync work unchanged.
function makeStickman(o={}){
  const root=new THREE.Group();
  const skinM=mat(o.skin??0xf1c49b,{r:0.72});
  const lineM=mat(o.torso??0x252a36,{r:0.65});
  const headM=mat(o.skin??0xf1c49b,{r:0.72});
  const A={root,legs:[],arms:[],eyes:[],brows:[]};
  const limb=(r1,r2,len,m)=>mesh(cyl(r1,r2,len,8),m,0,-len/2,0,true);
  const torso=new THREE.Group();torso.position.y=2.65;root.add(torso);A.torso=torso;
  torso.add(mesh(cyl(0.14,0.19,1.45,10),lineM,0,0.7,0,true));
  // Simple bright shirt panel gives each stick character a readable identity.
  torso.add(mesh(rb(0.72,0.65,0.25,0.22),mat(o.torso??0x2f6fa8,{r:0.8}),0,0.86,0.02,true));
  for(const side of [-1,1]){
    const leg=new THREE.Group();leg.position.set(side*0.12,1.5,0);leg.add(limb(0.085,0.105,1.25,lineM));
    leg.add(sph(1,mat(o.shoes??0x24242c),0,-1.25,0.12,0.15,0.09,0.24));
    root.add(leg);A.legs.push(leg);
    const arm=new THREE.Group();arm.position.set(side*0.42,1.18,0);arm.add(limb(0.075,0.09,1.05,lineM));
    arm.add(sph(0.12,skinM,0,-1.08,0));torso.add(arm);A.arms.push(arm);
  }
  const head=new THREE.Group();head.position.set(0,1.72,0);torso.add(head);A.head=head;
  head.add(sph(0.55,headM,0,0.55,0,1,1,0.9,true));
  for(const side of [-1,1]){
    const eye=new THREE.Group();eye.position.set(side*0.18,0.62,0.47);
    eye.add(sph(0.045,BLACK,0,0,0,1,1.25,0.5));head.add(eye);A.eyes.push(eye);
    head.add(mesh(bx(0.13,0.035,0.025),lineM,side*0.18,0.78,0.48));
    A.brows.push(head.children[head.children.length-1]);
  }
  const mouth=new THREE.Group();mouth.position.set(0,0.28,0.49);head.add(mouth);A.mouth=mouth;
  A.arc=mesh(new THREE.TorusGeometry(0.11,0.018,5,12,Math.PI),lineM,0,0.03,0,false,false);mouth.add(A.arc);
  A.open=sph(1,mat(0x5a1a24,{r:0.4}),0,-0.02,-0.005,0.08,0.02,0.025);mouth.add(A.open);
  const um=new THREE.Group();um.visible=false;root.add(um);A.um=um;
  um.add(mesh(cyl(0.04,0.04,2.6,6),mat(0x4a3a2a),0,1.3,0));
  const can=new THREE.Group();can.position.y=2.4;um.add(can);A.can=can;
  A.canMesh=mesh(new THREE.SphereGeometry(1,16,8,0,Math.PI*2,0,Math.PI/2),mat(o.umb??0xd83a4a,{r:0.55,side:THREE.DoubleSide}),0,0,0,true);can.add(A.canMesh);
  root.scale.setScalar(o.scale??1);A.baseScale=o.scale??1;A.mouthOpen=0;
  return A;
}

export const EXPR={
  neutral:{ba:0,mc:0.15,mo:0,ex:1,ey:1,bh:0},
  smile:{ba:0,mc:1,mo:0,ex:1,ey:1,bh:0.01},
  grin:{ba:0,mc:1,mo:0.5,ex:1.05,ey:0.8,bh:0.02},
  nervous:{ba:-0.4,mc:0.35,mo:0.1,ex:0.95,ey:1.2,bh:0.04},
  worry:{ba:-0.55,mc:-0.7,mo:0.05,ex:1.1,ey:1.25,bh:0.05},
  sad:{ba:-0.65,mc:-0.9,mo:0,ex:1,ey:0.78,bh:0.01},
  shock:{ba:-0.35,mc:0,mo:0.9,ex:1.3,ey:1.55,bh:0.1},
  smug:{ba:0.35,mc:0.8,mo:0,ex:1,ey:0.6,bh:0.01},
  angry:{ba:0.75,mc:-0.5,mo:0.1,ex:1,ey:0.8,bh:-0.02},
  determined:{ba:0.45,mc:0.1,mo:0,ex:1,ey:0.85,bh:-0.01},
  stiff:{ba:-0.15,mc:0.55,mo:0.05,ex:1,ey:1,bh:0.02},
  deadpan:{ba:0.05,mc:0,mo:0,ex:1,ey:0.7,bh:0},
  soft:{ba:-0.35,mc:0.6,mo:0,ex:1,ey:0.95,bh:0.02},
  stare:{ba:0,mc:-0.05,mo:0,ex:1.1,ey:1.2,bh:0.02},
};

export const EXPR_ALIASES={
  happy:'grin',joy:'grin',joyful:'grin',excited:'grin',laughing:'grin',laugh:'grin',cheerful:'smile',
  pleased:'smile',content:'smile',glad:'smile',proud:'smug',confident:'smug',
  scared:'shock',afraid:'nervous',fear:'nervous',fearful:'nervous',surprised:'shock',surprise:'shock',
  amazed:'shock',astonished:'shock',confused:'worry',anxious:'nervous',stressed:'worry',
  furious:'angry',mad:'angry',annoyed:'angry',crying:'sad',cry:'sad',upset:'sad',depressed:'sad',
  tired:'deadpan',bored:'deadpan',serious:'determined',focused:'determined',calm:'soft',
  blank:'neutral',normal:'neutral',default:'neutral',thinking:'stare',curious:'stare',
};

// LLM-written scripts sometimes invent expression names (e.g. "happy") that are
// not in EXPR; resolving must never return undefined or renderAt crashes the
// whole segment reading E.ex. Unknown/missing -> neutral.
export function resolveExpr(name){
  const key=String(name??'').trim().toLowerCase();
  return EXPR[key]||EXPR[EXPR_ALIASES[key]]||EXPR.neutral;
}

// pose: returns joint targets. ph = seconds of animation, lr = left/right
export function applyAvatar(A,st,t,env,uBeat,ph){
  st=st||{};
  const P=st.pose||'idle';const sw=Math.sin(ph*2.0);
  let aR=[0.08,0.1],aL=[0.08,0.1],lR=0,lL=0,lean=0,bob=0,sit=false,ry=st.ry||0,rx=0,rootY=st.y||0;
  const s7=Math.sin(ph*8.5);
  switch(P){
    case 'idle':bob=0.03*sw;break;
    case 'talk':aR=[-0.55*(0.5+0.5*Math.sin(ph*3.3)),0.45];aL=[-0.2*(0.5+0.5*Math.sin(ph*2.7+1)),0.2];bob=0.02*sw;break;
    case 'walk':lR=s7*0.75;lL=-s7*0.75;aR=[-s7*0.55,0.1];aL=[s7*0.55,0.1];bob=Math.abs(Math.cos(ph*8.5))*0.12;break;
    case 'sit':sit=true;lR=-1.57;lL=-1.57;aR=[-0.35,0.12];aL=[-0.35,0.12];bob=0.02*sw;break;
    case 'sit_talk':sit=true;lR=-1.57;lL=-1.57;aR=[-0.9,0.1];aL=[-0.5,0.1];break;
    case 'shrug':aR=[-0.2,0.85];aL=[-0.2,0.85];lean=0;break;
    case 'point':aR=[-1.5,0.1];break;
    case 'up':aR=[-2.9,0.15];aL=[-2.9,0.15];break;
    case 'arms_out':aR=[0,1.5];aL=[0,1.5];break;
    case 'cover':aR=[-2.3,-0.25];aL=[-2.3,-0.25];break;
    case 'cross':aR=[-1.1,-0.7];aL=[-1.1,-0.7];break;
    case 'wipe':aR=[-2.1+0.25*Math.sin(ph*13),-0.3];aL=[0.1,0.1];break;
    case 'wave':aR=[0,2.5+0.35*Math.sin(ph*10)];break;
    case 'hold':aR=[-0.4,0.9];aL=[0.05,0.1];bob=0.02*sw;break;
    case 'palm':aR=[-1.35,0.25];aL=[0.1,0.1];break;
    case 'think':aR=[-2.0,-0.1];aL=[-0.3,0.15];break;
    case 'lie':rx=-Math.PI/2;aR=[0,0.15];aL=[0,0.15];break;
    case 'bedsit':sit=true;lR=-1.57;lL=-1.57;aR=[-0.5,0.15];aL=[-0.5,0.15];break;
    case 'run':lR=Math.sin(ph*13)*1.0;lL=-lR;aR=[-lR*0.9,0.1];aL=[lR*0.9,0.1];bob=Math.abs(Math.cos(ph*13))*0.2;break;
  }
  if(st.arms){if(st.arms.R)aR=st.arms.R;if(st.arms.L)aL=st.arms.L}
  if(A.arms?.[1])A.arms[1].rotation.set(aR[0]||0,0,aR[1]||0);if(A.arms?.[0])A.arms[0].rotation.set(aL[0]||0,0,-(aL[1]||0));
  if(A.legs?.[1])A.legs[1].rotation.x=lR;if(A.legs?.[0])A.legs[0].rotation.x=lL;
  if(sit)rootY+=0.08;
  A.root.position.y=rootY+bob;A.root.rotation.set(rx,ry,0);
  A.root.scale.setScalar(A.baseScale*(st.sc||1));
  A.torso.rotation.x=lean+(st.lean||0);
  A.head.rotation.set(st.hx||0,st.hy||0,st.hz||0);
  const E=resolveExpr(st.e);
  // blink
  const bl=((t*1.0+(st.seed||0)*0.37)%3.1)>3.0?0.08:1;
  (A.eyes||[]).forEach(e=>e.scale.set(E.ex,Math.max(0.06,E.ey*bl*(st.eo??1)),1));
  (A.brows||[]).forEach((b,i)=>{b.rotation.z=i?E.ba:-E.ba;b.position.y=0.92+E.bh+(E.ba<0?0.03:0)});
  const mo=Math.max(E.mo,st.speak?env*0.95:0,st.mo||0);
  const mc=E.mc;
  A.arc.scale.set(1,Math.max(0.001,Math.abs(mc)),1);A.arc.rotation.z=mc>0?Math.PI:0;A.arc.position.y=mc>0?0.05:-0.02;A.arc.visible=mo<0.5||Math.abs(mc)>0.05;
  A.open.scale.set(0.13*(1+0.4*mo),0.012+0.15*mo,0.04);A.open.visible=mo>0.04;
  // umbrella
  if(st.um!==undefined&&st.um!==null){
    A.um.visible=true;const o=st.um; // 0 closed .. 1 open
    A.can.scale.set(lerp(0.13,1.9,o),lerp(1.5,1.0,o),lerp(0.13,1.9,o));
    A.can.position.y=lerp(1.6,3.0,o)+(1-o)*0.0;
    A.um.rotation.z=lerp(2.2,0,o);A.um.position.set(lerp(1.3,1.45,o),lerp(1.2,1.4,o),0.35);
    if(o<0.5&&P!=='hold'){}
  }else A.um.visible=false;
}
