# 広告用のプレイ画面を1コマずつ撮るための道具（仮の時間で進めて、1コマごとに写真を撮る）
import asyncio, os, json, time
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
def jst_day():
  import datetime
  return (datetime.datetime.utcnow()+datetime.timedelta(hours=9)).strftime('%Y-%m-%d')
def save(extra=None):
  d={'v':2,'money':128000,'ch':7,'s2':6,'st':0,'subs':{},'maxhp':200,'dailyDay':jst_day(),'cineDay':jst_day()}
  if extra:d.update(extra)
  return json.dumps(d)
def init(sv,q=2):
  return ("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
    "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
    "try{if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();}localStorage.setItem('nakasu_q','"+str(q)+"');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
    "localStorage.setItem('nakasu_night_v1',"+json.dumps(sv)+");}catch(e){}})();")
# 撮るときに隠すもの（おかえり・お知らせ・目的の案内など）。HUD を全部隠す場合は hud=False
HIDE_BASE="#card,#toast,#feed,#areaname,#visban,#daily,#wp{display:none!important}"
HIDE_HUD="#hud,#mapw,#topbtns,#btns,#stk,#heatname,#ebar,#boss,#vig{display:none!important}"
class Cap:
  def __init__(s,b,vw=405,vh=720,dpr=8/3,hud=False,sv=None,q=2):
    s.b=b;s.vw=vw;s.vh=vh;s.dpr=dpr;s.hud=hud;s.sv=sv or save();s.q=q;s.errs=[]
  async def open(s):
    s.ctx=await s.b.new_context(viewport={'width':s.vw,'height':s.vh},device_scale_factor=s.dpr,is_mobile=True,has_touch=True)
    await s.ctx.add_init_script(init(s.sv,s.q))
    s.pg=await s.ctx.new_page();s.pg.on('pageerror',lambda e:s.errs.append(str(e)))
    await s.pg.goto(URL)
    for i in range(2400):
      if await s.pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await s.pg.evaluate('window.__step&&__step(50)');await s.pg.wait_for_timeout(15)
    await s.pg.evaluate("document.getElementById('bCont').click()")
    for i in range(600):
      if await s.pg.evaluate("__G.mode==='play'"):break
      await s.pg.evaluate('__step(50)')
    await s.pg.add_style_tag(content=HIDE_BASE+('' if s.hud else HIDE_HUD))
    await s.pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;G.Music&&G.Music.stop&&G.Music.stop();return 1})()")
    # 描画の細かさを端末の倍率いっぱいに（ふだんは上限2）
    await s.pg.evaluate("(()=>{const G=__G;G.R.setPixelRatio(%f);const c=G.composer;if(c){c.setPixelRatio(%f);c.setSize(innerWidth,innerHeight);}return 1})()"%(s.dpr,s.dpr))
    return s
  async def E(s,js):return await s.pg.evaluate(js)
  async def run(s,n,ms=1000/30):
    for i in range(n):await s.pg.evaluate('__step(%f)'%ms)
  async def shoot(s,outdir,n,per=None,ms=1000/30,start=0,q=92):
    os.makedirs(outdir,exist_ok=True)
    t0=time.time()
    for i in range(n):
      if per:await s.pg.evaluate(per.replace('$I',str(i)).replace('$N',str(n)))
      await s.pg.evaluate('__step(%f)'%ms)
      await s.pg.screenshot(path=os.path.join(outdir,'f%04d.jpg'%(start+i)),type='jpeg',quality=q)
    return time.time()-t0
  async def close(s):await s.ctx.close()
async def browser(p):
  return await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
# 物語の目印（光の柱・！や？の札）を見えなくする
NOMARK="(()=>{const G=__G;G.refreshMarkers();for(const m of G.markers){for(const o of [m.sp,m.pil]){if(!o||!o.material||o.material.__hid)continue;Object.defineProperty(o.material,'opacity',{get:()=>0,set:()=>{},configurable:true});o.material.transparent=true;o.material.__hid=1;}}return G.markers.length})()"
TPJS="(()=>{const G=__G,P=G.P;if(G.S.room&&G.exitRoom)try{G.exitRoom()}catch(e){};if(P.car)try{G.exitCar()}catch(e){};P.x=%f;P.z=%f;P.y=0;P.vy=0;P._lx=P.x;P._lz=P.z;P.a=%f;G.setYaw(%f);return [P.x,P.z]})()"
# けんかの動き：近い敵の方を向き、離れていれば近づき、近ければ殴る・蹴るを交互に。極がたまったら極
FIGHT="""(k)=>{const G=__G,P=G.P;if(G.mode==='talk')G.advance();if(P.hp<150)P.hp=200;
 const h=G.hostiles().filter(e=>!e.dead&&!e.down);if(!h.length)return 0;let b=h[0],bd=1e9;for(const e of h){const d=Math.hypot(e.x-P.x,e.z-P.z);if(d<bd){bd=d;b=e;}}
 if(G.S.cine||P.act)return 1;P.a=Math.atan2(b.x-P.x,b.z-P.z);
 if(bd>1.9){G.stick.x=0;G.stick.y=0;const v=Math.min(.13,bd-1.6)/bd;P.x+=(b.x-P.x)*v;P.z+=(b.z-P.z)*v;return 2;}
 if(window.__heatOK&&P.heat>=100){G.btnH();return 3;}
 if(k%7===0){(window.__kk=(window.__kk||0)+1)%3===2?G.btnB():G.btnA();}return 4;}"""
