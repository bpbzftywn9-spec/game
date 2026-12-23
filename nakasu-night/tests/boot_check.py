# 読み込み画面のテスト（2026年12月24日、オーナーの依頼「読み込みが止まったときの案内：3D非対応でもエラーが出ず、待ち続けることになります。進捗%、非対応の表示、「軽量で起動」ボタンが欲しい」）
# 使い方：web の親フォルダ（nakasu-night/）で python3 -m http.server 8123 を動かしてから
#   CHROME=/path/to/chromium python3 tests/boot_check.py [pct|nogl|stall|resume]
# - pct   ：読み込み中に「◯◯%」が出て、数字は戻らず、人物モデルの段階（70%以上）まで進む。タイトルが出たら案内は消える
# - nogl  ：3D表示（WebGL）が使えない端末では、すぐに「3D表示（WebGL）」の案内と「軽量で起動」「読み込み直す」が出る
# - stall ：人物モデルの読み込みが止まると「止まっている」案内と％・ボタンが出る。「軽量で起動」で画質が軽量になって読み込み直し、タイトルまで進む
# - resume：止まって案内が出ても、読み込みが進み出したら案内は消えてタイトルが出る
# - softerr：読み込み中に関係のないエラーが1つ出て案内が出ても、進み出したら案内は消えてタイトルが出る
# - fatal ：起動の途中で本体が止まるエラーは「問題が起きました」の案内とボタンが出て、消えない
# - nogl1 ：起動前の確かめだけ 3D表示が作れず、本体では作れた時は、タイトルが出たら案内を消す
import asyncio, os, re, sys
from playwright.async_api import async_playwright
URL=os.environ.get('URL','http://localhost:8123/web/index.html')
PRE=("(()=>{try{if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');"
     "localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_a2hs','1');}}catch(e){}})();")
# 止まる・進み出すの見張りを確かめる時は、裏で街を描く処理を止める（このテストの機械はソフトで描くので1コマに数秒かかり、本体が忙しい＝進んでいると見なされて見張りの時計がぶれる）
NODRAW="window.__bootStallMs=1500;window.requestAnimationFrame=()=>0;"
NOGL=("(()=>{const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){if(/webgl/i.test(k))return null;return g.call(this,k,...a);};})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:300],flush=True)
class Page:
  def __init__(s,p,init=''):s.p,s.init=p,init;s.errs=[]
  async def open(s,route=None):
    s.b=await s.p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    s.ctx=await s.b.new_context(viewport={'width':390,'height':780});await s.ctx.add_init_script(PRE+s.init)
    s.pg=await s.ctx.new_page();s.pg.on('pageerror',lambda e:s.errs.append(str(e)))
    if route:await s.pg.route('**/models/man_q.glb',route)
    await s.pg.goto(URL,wait_until='domcontentloaded');return s
  def E(s,js):return s.pg.evaluate(js)
  async def help(s):
    return await s.E("(()=>{const h=document.getElementById('boothelp');if(!h||getComputedStyle(h).display==='none')return null;const b=id=>{const e=document.getElementById(id);return !!e&&getComputedStyle(e).display!=='none'};return {t:h.textContent,lite:b('bBootLite'),re:b('bBootRe')}})()")
  async def title(s):return await s.E("!!window.__G&&!document.getElementById('bNew').disabled")
  async def close(s):await s.b.close()
def pcts(t):return [int(x) for x in re.findall(r'(\d+)\s*%',t or '')]

async def t_pct(p):
  async def slow(r):await asyncio.sleep(2.5);await r.continue_()
  g=await Page(p).open(slow);seen=[];txt=[]
  for i in range(900):
    t=await g.E("(()=>{const e=document.getElementById('loading');return e&&getComputedStyle(e).display!=='none'?e.textContent:''})()")
    if t:txt.append(t);seen+=pcts(t)
    if await g.title():break
    await g.pg.wait_for_timeout(100)
  ok=await g.title();h=await g.help()
  check('読み込み中に「◯◯%」が出る',bool(seen),txt[-3:])
  check('％は戻らない（0〜100）',seen==sorted(seen) and all(0<=x<=100 for x in seen),seen[:40])
  check('人物モデルの段階（70%以上）まで％が進んでからタイトル',ok and max(seen or [0])>=70,(max(seen or [0]),txt[-1:] if txt else ''))
  check('タイトルが出たら止まった時の案内は出ていない',ok and h is None,h)
  check('ページのエラーなし',not g.errs,g.errs[:3])
  await g.close()

async def t_nogl(p):
  g=await Page(p,NOGL).open();h=None
  for i in range(50):
    h=await g.help()
    if h:break
    await g.pg.wait_for_timeout(100)
  check('3D表示（WebGL）が使えないと、5秒以内に案内が出る',h is not None and '3D表示' in h['t'] and 'WebGL' in h['t'],h)
  check('案内に「軽量で起動」と「読み込み直す」のボタン',h is not None and h['lite'] and h['re'],h)
  check('「はじめから」は押せないまま・進まない％は消す',await g.E("document.getElementById('bNew').disabled&&getComputedStyle(document.getElementById('loading')).display==='none'"))
  await g.close()

async def t_stall(p):
  hold={'on':True}
  async def rt(r):
    if hold['on']:
      return  # 返事をしない（読み込みが止まる）
    await r.continue_()
  g=await Page(p,NODRAW).open(rt);h=None
  for i in range(150):
    h=await g.help()
    if h:break
    await g.pg.wait_for_timeout(100)
  check('人物モデルの読み込みが止まると「止まっている」案内が出る（％つき）',h is not None and '止まって' in h['t'] and bool(pcts(h['t'])),h)
  check('案内に「軽量で起動」と「読み込み直す」',h is not None and h['lite'] and h['re'],h)
  hold['on']=False
  if await g.E("!!document.getElementById('bBootLite')"):
    async with g.pg.expect_navigation(timeout=15000):
      await g.E("document.getElementById('bBootLite').click()")
  for i in range(900):
    if await g.title():break
    await g.pg.wait_for_timeout(100)
  q=await g.E("localStorage.getItem('nakasu_q')");bq=await g.E("(document.getElementById('bQ')||{}).textContent||''")
  check('「軽量で起動」で画質が軽量になって読み込み直し、タイトルまで進む',await g.title() and q=='0' and '軽量' in bq,(q,bq))
  check('ページのエラーなし（止まった時）',not g.errs,g.errs[:3])
  await g.close()

async def t_resume(p):
  async def slow(r):await asyncio.sleep(6);await r.continue_()
  g=await Page(p,NODRAW).open(slow);saw=False
  for i in range(900):
    if await g.help():saw=True
    if await g.title():break
    await g.pg.wait_for_timeout(100)
  ok=await g.title();h=await g.help()
  check('止まって案内が出ても、進み出したら案内は消えてタイトルが出る',saw and ok and h is None,(saw,ok,h))
  await g.close()

async def t_softerr(p):
  async def slow(r):await asyncio.sleep(8);await r.continue_()
  # 案内の見張りが動き出したあとに、ゲームと関係のないエラーを1つ出す（止まっている時間の案内より先に、エラーの案内が出るよう待ち時間はふだんの15秒）
  g=await Page(p,"window.requestAnimationFrame=()=>0;document.addEventListener('DOMContentLoaded',()=>setTimeout(()=>{throw new Error('ext-script')},0));").open(slow);saw=None;mid=None
  for i in range(900):
    h=await g.help()
    if h and not saw:
      saw=h['t'][:40]
      mid=await g.E("(()=>{BOOT.set(null);const h=document.getElementById('boothelp');return getComputedStyle(h).display})()")  # 読み込みが進んだ印
    if await g.title():break
    await g.pg.wait_for_timeout(100)
  ok=await g.title();h=await g.help()
  check('関係のないエラーの案内は、読み込みが進んだらすぐ消える（タイトルの前でも）',saw and '問題' in saw and mid=='none',(saw,mid))
  check('そのままタイトルが出て、案内は出ていない',ok and h is None,(ok,h))
  await g.close()

async def t_nogl1(p):
  # 起動前の確かめだけ 3D表示が作れず、本体では作れた時（まれな端末）：タイトルまで進んだら案内は消す
  g=await Page(p,"(()=>{const g=HTMLCanvasElement.prototype.getContext;let n=0;HTMLCanvasElement.prototype.getContext=function(k,...a){if(/webgl/i.test(k)&&n<3){n++;return null;}return g.call(this,k,...a);};})();").open();saw=None
  for i in range(900):
    h=await g.help()
    if h and not saw:saw=h['t'][:20]
    if await g.title():break
    await g.pg.wait_for_timeout(100)
  ok=await g.title();h=await g.help()
  check('起動前の確かめだけ失敗しても、タイトルが出たら非対応の案内は消える',saw and ok and h is None,(saw,ok,h))
  await g.close()

async def t_fatal(p):
  # 「街を組み立て中」になった時に 3D の部品を壊して、組み立ての途中で本体が止まるようにする
  BREAK=("document.addEventListener('DOMContentLoaded',()=>{const t=document.getElementById('loadtx');new MutationObserver(()=>{"
         "if(t.textContent.indexOf('街を組み立て')>=0&&window.THREE&&!window.__broke){window.__broke=1;THREE.Mesh=function(){throw new Error('boom')};}})"
         ".observe(t,{childList:true,characterData:true,subtree:true});});")
  g=await Page(p,BREAK).open();h=None
  for i in range(150):
    h=await g.help()
    if h:break
    await g.pg.wait_for_timeout(100)
  await g.pg.wait_for_timeout(2000);await g.E("BOOT.set(null)");h2=await g.help()  # 止まったあとは、何かが進んでも案内は消さない
  check('起動の途中で止まると「問題が起きました」の案内とボタン（消えない）',h is not None and '問題が起きました' in h['t'] and h['lite'] and h['re'] and h2 is not None and 'boom' in h2['t'],h2)
  check('「はじめから」は押せないまま（止まった時）',await g.E("document.getElementById('bNew').disabled"))
  await g.close()

SECS={'pct':t_pct,'nogl':t_nogl,'nogl1':t_nogl1,'stall':t_stall,'resume':t_resume,'softerr':t_softerr,'fatal':t_fatal}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
