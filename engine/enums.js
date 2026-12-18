// Canonical LLM-script enums for the renderer: normalisation, aliases and
// safe fallbacks. Mirrors pipeline/enums.py (the write-time sanitiser);
// applied again here at consumption time so a hand-edited or stale
// script.json can never crash renderAt with an invented enum value.
// Rule for every enum: strip, lower-case, fold spaces/hyphens to "_", map
// obvious aliases, otherwise fall back to a sensible default.
export const normKey=v=>typeof v==='string'?v.trim().toLowerCase().replace(/[\s-]+/g,'_').replace(/^_+|_+$/g,''):'';
const norm=(v,allowed,aliases,def)=>{const k=normKey(v);
  if(Object.prototype.hasOwnProperty.call(allowed,k))return allowed[k];
  if(Object.prototype.hasOwnProperty.call(aliases,k))return aliases[k];
  return def};
const setOf=(...xs)=>Object.fromEntries(xs.map(x=>[x,x]));

export const STYLES=setOf('roblox','cartoon','stickman');
export const STYLE_ALIASES={blocky:'roblox',voxel:'roblox',anime:'cartoon',animated:'cartoon',animation:'cartoon','2d':'cartoon',stick:'stickman',stick_man:'stickman',stick_figure:'stickman',stickfigures:'stickman'};
export const normStyle=(v,def='roblox')=>norm(v,STYLES,STYLE_ALIASES,def);

export const SETS=setOf('square','class','bed','street','tower','forest','rooftop','beach');
export const SET_ALIASES={plaza:'square',town:'square',town_square:'square',village:'square',market:'square',park:'forest',classroom:'class',school:'class',lecture:'class',bedroom:'bed',room:'bed',home:'bed',house:'bed',living_room:'bed',kitchen:'bed',road:'street',rainy_street:'street',alley:'street',city:'street',clock_tower:'tower',castle:'tower',woods:'forest',garden:'forest',jungle:'forest',roof:'rooftop',terrace:'rooftop',balcony:'rooftop',sea:'beach',ocean:'beach',shore:'beach',coast:'beach',lake:'beach',pond:'forest'};
export const normSet=(v,def='square')=>norm(v,SETS,SET_ALIASES,def);

export const MOODS=setOf('day','dusk','night','rainnight','storm','stormdusk','class');
export const MOOD_ALIASES={morning:'day',afternoon:'day',sunny:'day',daytime:'day',evening:'dusk',sunset:'dusk',golden_hour:'dusk',midnight:'night',nighttime:'night',dark:'night',rain:'rainnight',rainy:'rainnight',rainy_night:'rainnight',wet:'rainnight',stormy:'storm',thunderstorm:'storm',storm_dusk:'stormdusk',classroom:'class',indoor:'class',indoors:'class'};
// Unknown mood -> null so the caller can use the set's default mood.
export const normMood=(v,def=null)=>norm(v,MOODS,MOOD_ALIASES,def);

export const CAMS=Object.fromEntries(['wide','high','side','cuA','cuB','pushA','pushB','medA','medB','lowA','lowB','sideA','sideB','up','orbit','dutch','overA','overB','trackA','trackB'].map(c=>[c.toLowerCase(),c]));
export const CAM_ALIASES={wide_shot:'wide',establishing:'wide',long:'wide',overhead:'high',top:'high',aerial:'high',birds_eye:'high',profile:'side',closeup_a:'cuA',close_up_a:'cuA',cu_a:'cuA',closeup_b:'cuB',close_up_b:'cuB',cu_b:'cuB',closeup:'cuA',close_up:'cuA',push_in_a:'pushA',push_a:'pushA',push_in_b:'pushB',push_b:'pushB',push_in:'pushA',medium_a:'medA',med_a:'medA',medium_b:'medB',med_b:'medB',medium:'medA',low_angle_a:'lowA',low_a:'lowA',low_angle_b:'lowB',low_b:'lowB',low_angle:'lowA',side_a:'sideA',side_b:'sideB',looking_up:'up',low:'up',orbiting:'orbit',rotate:'orbit',circle:'orbit',dutch_angle:'dutch',tilted:'dutch',over_shoulder_a:'overA',over_a:'overA',ots_a:'overA',over_shoulder_b:'overB',over_b:'overB',ots_b:'overB',tracking_a:'trackA',track_a:'trackA',tracking_b:'trackB',track_b:'trackB',tracking:'trackA',follow_a:'trackA',follow_b:'trackB',follow:'trackA'};
export const normCam=(v,def='wide')=>norm(v,CAMS,CAM_ALIASES,def);

export const POSES=setOf('idle','talk','walk','sit','sit_talk','shrug','point','up','arms_out','cover','cross','wipe','wave','hold','palm','think','lie','bedsit','run');
export const POSE_ALIASES={standing:'idle',stand:'idle',neutral:'idle',talking:'talk',speaking:'talk',speak:'talk',walking:'walk',stroll:'walk',sitting:'sit',seated:'sit',sit_down:'sit',sitting_talk:'sit_talk',sit_talking:'sit_talk',shrugging:'shrug',pointing:'point',arms_up:'up',hands_up:'up',celebrate:'up',celebrating:'up',cheer:'up',jump:'up',jumping:'up',dance:'up',dancing:'up',arms_outstretched:'arms_out',spread_arms:'arms_out',t_pose:'arms_out',covering_face:'cover',hide:'cover',hiding:'cover',facepalm:'cover',arms_crossed:'cross',crossed_arms:'cross',crossed:'cross',wiping_tears:'wipe',cry:'wipe',crying:'wipe',waving:'wave',hello:'wave',holding:'hold',carry:'hold',carrying:'hold',palm_up:'palm',stop:'palm',halt:'palm',thinking:'think',ponder:'think',lying:'lie',lying_down:'lie',sleep:'lie',sleeping:'lie',asleep:'lie',bed:'lie',bed_sit:'bedsit',sitting_in_bed:'bedsit',running:'run',jog:'run',jogging:'run',sprint:'run',chase:'run'};
export const normPose=(v,def='idle')=>norm(v,POSES,POSE_ALIASES,def);

export const EXPRESSIONS=setOf('neutral','smile','grin','nervous','worry','sad','shock','smug','angry','determined','stiff','deadpan','soft','stare');
export const EXPR_ALIASES={happy:'grin',joy:'grin',joyful:'grin',excited:'grin',laughing:'grin',laugh:'grin',cheerful:'smile',pleased:'smile',content:'smile',glad:'smile',proud:'smug',confident:'smug',scared:'shock',afraid:'nervous',fear:'nervous',fearful:'nervous',surprised:'shock',surprise:'shock',amazed:'shock',astonished:'shock',confused:'worry',anxious:'nervous',stressed:'worry',furious:'angry',mad:'angry',annoyed:'angry',crying:'sad',cry:'sad',upset:'sad',depressed:'sad',tired:'deadpan',bored:'deadpan',serious:'determined',focused:'determined',calm:'soft',blank:'neutral',normal:'neutral',default:'neutral',thinking:'stare',curious:'stare',in_love:'soft',love:'soft',embarrassed:'nervous',shy:'nervous',sleepy:'deadpan',sick:'sad'};
export const normExpr=(v,def='neutral')=>norm(v,EXPRESSIONS,EXPR_ALIASES,def);

// Character reference as used in script JSON ("A"/"B"/"extras"/"students").
export const CHARACTERS={a:'A',b:'B',extras:'extras',all:'extras',crowd:'extras',students:'students'};
export const CHARACTER_ALIASES={narrator:'A',hero:'A',kai:'A',me:'A',protagonist:'A',mom:'B',mother:'B',friend:'B',partner:'B',second:'B',everyone:'extras',classmates:'students'};
export const normCharacter=(v,def=null)=>norm(v,CHARACTERS,CHARACTER_ALIASES,def);

export const TELL_KINDS=setOf('rain','rainbow','hearts','stars','notes','bubbles','coins','marbles','sparkles','leaves','snow');
export const TELL_ALIASES={rain_cloud:'rain',cloud:'rain',drizzle:'rain',heart:'hearts',love:'hearts',star:'stars',note:'notes',music_notes:'notes',music:'notes',bubble:'bubbles',coin:'coins',money:'coins',marble:'marbles',sparkle:'sparkles',glitter:'sparkles',confetti:'sparkles',fireflies:'sparkles',magic:'sparkles',petal:'leaves',petals:'leaves',flower_petals:'leaves',leaf:'leaves',snowflake:'snow',snowflakes:'snow'};
export const normTellKind=(v,def='sparkles')=>norm(v,TELL_KINDS,TELL_ALIASES,def);

export const AMBIENT_KINDS=setOf('snow','leaves','sparkles','bubbles');
// Only kinds fx.js can fill a scene with; anything else -> null (drop).
export const normAmbient=(v,def=null)=>{const k=normTellKind(v,null);return k&&AMBIENT_KINDS[k]?k:def};

export const PROPS=setOf('phone','teddy','book','bag','flower','gift','balloon','umbrella','coin');
export const PROP_ALIASES={mobile:'phone',smartphone:'phone',cellphone:'phone',teddy_bear:'teddy',toy:'teddy',doll:'teddy',books:'book',notebook:'book',school_bag:'bag',backpack:'bag',handbag:'bag',flowers:'flower',rose:'flower',present:'gift',gift_box:'gift',balloons:'balloon',coins:'coin',money:'coin'};
export const normProp=(v,def=null)=>norm(v,PROPS,PROP_ALIASES,def);

export const HAIR=setOf('spiky','cap','ponytail','long','bun','tuft');
export const HAIR_ALIASES={spiky_hair:'spiky',hat:'cap',pony_tail:'ponytail',pigtails:'ponytail',pigtail:'ponytail',long_hair:'long',straight:'long',wavy:'long',curly:'tuft',short:'tuft',bald:'tuft',none:'tuft',mohawk:'spiky',bob:'tuft'};
export const normHair=(v,def='cap')=>norm(v,HAIR,HAIR_ALIASES,def);

// fx beat field: only "finale" or a whitelisted override dict. A raw LLM
// dict must never be Object.assign-ed onto the spec unchecked: keys like
// set/act/cams/mood would replace engine structures with invented values.
const FX_NUMERIC=new Set(['skyc','rain','threads','glow','shake','vortex']);
const FX_BOOL=new Set(['cdark','crowd','turn','dry','xlook','xwalk']);
export function normFx(v){
  if(typeof v==='string')return['finale','final','climax'].includes(normKey(v))?'finale':null;
  if(v&&typeof v==='object'&&!Array.isArray(v)){
    const out={};
    for(const[k,val]of Object.entries(v)){
      if(FX_NUMERIC.has(k)&&typeof val==='number'&&Number.isFinite(val))out[k]=val;
      else if(FX_BOOL.has(k)&&typeof val==='boolean')out[k]=val;
    }
    return Object.keys(out).length?out:null;
  }
  return null;
}
