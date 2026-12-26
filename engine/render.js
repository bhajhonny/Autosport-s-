// Renders one or more 10-second segments: node render.js 3 | node render.js 0,4,8
//
// Speed (run #27 took 68-88 min/style): the old defaults rendered
// 1080x1920 (viewport 720x1280 at dpr 1.5) at 30 fps through SwiftShader
// and launched a fresh browser per segment. Defaults are now the native
// 720x1280 canvas at 24 fps, JPEG q82 screenshots, 1024px shadow map,
// and one browser/page reused across all segments given on the command
// line (shard jobs pass their whole subset). Every knob is env-tunable:
// RENDER_FPS, RENDER_DPR, SEG_FRAMES, JPEG_QUALITY, SHADOW_SIZE.
const {chromium}=require('playwright');const {spawn}=require('child_process');const fs=require('fs');
const FPS=+(process.env.RENDER_FPS||24),SL=+(process.env.SEG_FRAMES||240);
const DPR=+(process.env.RENDER_DPR||1),JQ=+(process.env.JPEG_QUALITY||82);
const SHADOW=+(process.env.SHADOW_SIZE||1024);
const segs=String(process.argv[2]||'').split(',').map(s=>+s).filter(n=>Number.isInteger(n)&&n>=0);
if(!segs.length){console.error('Usage: node render.js <segment>[,<segment>...]');process.exit(2);}
const N=Math.floor(JSON.parse(fs.readFileSync('story.json')).total*FPS);
const todo=segs.filter(seg=>{
  if(seg*SL>=N){console.error(`Segment ${seg} is beyond the video (${N} frames)`);process.exit(2);}
  const out=`seg${String(seg).padStart(2,'0')}.mp4`;
  if(fs.existsSync(out)){console.log('skip',out);return false;}
  return true;
});
if(!todo.length)process.exit(0);
(async()=>{
 const ARGS=process.env.SOFT?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']:['--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-gpu-rasterization'];
 let b;for(const ch of ['chrome','msedge',undefined]){try{b=await chromium.launch(ch?{channel:ch,args:ARGS}:{args:ARGS});break}catch(e){if(!ch)throw e}}
 try{
  const p=await b.newPage({viewport:{width:720,height:1280},deviceScaleFactor:1});
  p.on('pageerror',e=>console.log('PAGE ERROR',e.message.slice(0,300)));p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,200))});p.on('requestfailed',r=>console.log('REQ FAILED',r.url()));
  const style=process.env.VIDEO_STYLE||'roblox';await p.goto(`http://localhost:8124/index.html?dpr=${DPR}&shadow=${SHADOW}&style=${encodeURIComponent(style)}`);
  await p.waitForFunction('window.ready===true',null,{timeout:900000});
  const cdp=await p.context().newCDPSession(p);
  for(const seg of todo){
    const a=seg*SL,z=Math.min(N,a+SL),out=`seg${String(seg).padStart(2,'0')}.mp4`,t0=Date.now();
    const f=spawn('ffmpeg',['-v','error','-y','-threads','0','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-vf','scale=720:1280,format=yuv420p','-c:v','libx264','-crf','19','-preset','veryfast','-threads','0','-pix_fmt','yuv420p',`tmp_${out}`]);
    let ffErr=null;f.on('error',e=>{ffErr=e});f.stdin.on('error',e=>{ffErr=ffErr||e});
    for(let i=a;i<z;i++){await p.evaluate(t=>window.renderAt(t),i/FPS);const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:JQ,optimizeForSpeed:true});const buf=Buffer.from(data,'base64');if(!f.stdin.write(buf))await new Promise(r=>f.stdin.once('drain',r));}
    f.stdin.end();
    const code=await new Promise(r=>f.on('close',r));
    if(ffErr)throw ffErr;
    if(code!==0)throw new Error(`ffmpeg exited with code ${code} for ${out}`);
    fs.renameSync(`tmp_${out}`,out);
    const dt=(Date.now()-t0)/1000;
    console.log('done',out,`${dt.toFixed(1)}s`,`${((z-a)/dt).toFixed(2)} frames/s`);
  }
 }finally{await b.close();}
})().catch(e=>{console.error('RENDER FAILED',e&&e.message||e);process.exit(1);});
