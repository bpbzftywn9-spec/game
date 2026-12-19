# ホーム画面への追加のすすめのテスト（2026年12月19日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの依頼「スマホからの新規ユーザーがゲームを始める時にゲームのウェブサイトをホーム画面に追加することをおすすめしてあげて
#   また新しくリンクから開く手間をなくしてあげて欲しい」。設計メモ：docs/superpowers/specs/2026-12-19-home-screen-design.md
# - アイコン・設定ファイル（Android 用。iPhone には渡さない）・電波がないときの画面
# - 案内：スマホのブラウザで初めて「はじめから」を押したときに一度だけ（Android・iPhone・アプリの中のブラウザで出し分け）、
#   タイトル画面の「ホーム画面に追加」、iPhone の紹介コード付きアドレス・引き継ぎコード、出さない場合（パソコン・ホーム画面から・?autostart）
# - SHOTS=1 を付けると、案内の画面のスクリーンショットを tests/ に撮る
# - 本番で確かめるときは BASE=https://nakasu-night.com/ を付ける。決済サーバー（jingi-sunshine.onrender.com）への通信は止める
#   （テストのたびに本番のプレイヤーが増えたり、テスト用の紹介コードが送られたりしないように）
import asyncio, os, sys, json, tempfile, re
from playwright.async_api import async_playwright
BASE=os.environ.get('BASE','http://localhost:8123/web/index.html')
API_RE=re.compile(r'^https?://jingi-sunshine\.onrender\.com/')
async def block_api(ctx):
  if 'localhost' not in BASE:await ctx.route(API_RE,lambda r:r.abort())
SHOTS=os.environ.get('SHOTS','')
CHROME=os.environ.get('CHROME')
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
QINIT="(()=>{try{localStorage.setItem('nakasu_q','0');}catch(e){}})();"
def launch_args():
  return dict(**({'executable_path':CHROME} if CHROME else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
async def new_ctx(p,b,dev,ua_extra='',vp=None):
  o=dict(p.devices[dev]) if dev else {'viewport':{'width':900,'height':560}}
  if ua_extra:o['user_agent']=o.get('user_agent','')+ua_extra
  if vp:o['viewport']=vp
  ctx=await b.new_context(**o);await block_api(ctx)
  return ctx
# ゲームを開いて、タイトル画面の「はじめから」が押せるまで待つ（game=False ならページを開くだけ）
async def boot(p,b,dev,url_q='',init_js='',ctx=None,game=True,ua_extra='',vp=None):
  ctx=ctx or await new_ctx(p,b,dev,ua_extra,vp)
  await ctx.add_init_script(QINIT+init_js)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(BASE+url_q,wait_until='domcontentloaded',timeout=120000)
  if game:await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=300000)
  return ctx,pg,errs
async def sw_ready(pg):
  # sw.js が動き出すまで待つ（登録がなければ 20 秒であきらめる）
  return await pg.evaluate("Promise.race([navigator.serviceWorker.ready.then(r=>!!r.active),new Promise(r=>setTimeout(()=>r(false),20000))]).catch(()=>false)")

async def t_manifest(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7',game=False)
  await pg.wait_for_load_state('load')
  href=await pg.evaluate("(()=>{const l=document.querySelector('link[rel=manifest]');return l?l.href:null})()")
  m=None
  if href:
    m=await pg.evaluate("u=>fetch(u).then(r=>r.json()).catch(e=>null)",href)
  ic=(m or {}).get('icons',[])
  sz=lambda s,pur=None:any(i.get('sizes')==s and (pur is None or pur in (i.get('purpose') or '').split()) for i in ic)
  check('設定ファイル（Android）',bool(m) and m.get('name')=='仁義 中洲ナイト' and m.get('short_name')=='中洲ナイト' and m.get('display')=='fullscreen'
        and m.get('background_color')=='#07081a' and sz('192x192') and sz('512x512') and sz('512x512','maskable'),json.dumps(m,ensure_ascii=False)[:300] if m else href)
  urls=[(i['src'],int(i['sizes'].split('x')[0])) for i in ic]
  ati=await pg.evaluate("(()=>{const l=document.querySelector('link[rel=apple-touch-icon]');return l?l.href:null})()")
  if ati:urls.append((ati,180))
  got=[]
  for u,n in urls:
    w=await pg.evaluate("""([u,base])=>new Promise(r=>{const i=new Image();i.onload=()=>r(i.naturalWidth+'x'+i.naturalHeight);i.onerror=()=>r('err');i.src=new URL(u,base).href})""",[u,href or BASE])
    got.append((u.split('/')[-1],n,w))
  check('アイコンの絵の大きさ',len(got)>=4 and all(w==f'{n}x{n}' for _,n,w in got),got)
  check('ページのエラーなし（Android の読み込み）',not errs,errs[:2])
  await ctx.close()

async def t_ios_head(p,b):
  ctx,pg,errs=await boot(p,b,'iPhone 13',game=False)
  await pg.wait_for_load_state('load')
  r=await pg.evaluate("""(()=>({man:!!document.querySelector('link[rel=manifest]'),ati:!!document.querySelector('link[rel=apple-touch-icon]'),
    cap:!!document.querySelector('meta[name=apple-mobile-web-app-capable][content=yes]'),
    title:(document.querySelector('meta[name=apple-mobile-web-app-title]')||{}).content||null,ios:window.__IS_IOS}))()""")
  check('iPhone には設定ファイルを渡さない',not r['man'] and r['ati'] and r['cap'] and r['title']=='中洲ナイト' and r['ios'] is True,r)
  await ctx.close()

async def t_installable(p):
  d=tempfile.mkdtemp(prefix='a2hs_')
  ctx=await p.chromium.launch_persistent_context(d,viewport={'width':900,'height':560},**launch_args())
  await block_api(ctx)
  await ctx.add_init_script(QINIT)
  pg=ctx.pages[0] if ctx.pages else await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(BASE);await pg.wait_for_load_state('load')
  act=await sw_ready(pg)
  cdp=await ctx.new_cdp_session(pg)
  er=None
  for i in range(20):
    er=(await cdp.send('Page.getInstallabilityErrors')).get('installabilityErrors')
    if not er:break
    await pg.wait_for_timeout(500)
  check('Chrome の追加の条件',act and er==[],{'sw':act,'errors':er})
  # 電波なし：sw.js がページを受け持ってから、電波を切って開き直す
  await pg.reload();await pg.wait_for_load_state('load')
  ctl=await pg.evaluate("!!(navigator.serviceWorker&&navigator.serviceWorker.controller)")
  await ctx.set_offline(True)
  try:await pg.reload(timeout=30000)
  except Exception as e:print('  reload offline:',str(e)[:120])
  txt=''
  for i in range(10):
    try:
      await pg.wait_for_load_state('domcontentloaded');txt=await pg.evaluate("document.body?document.body.innerText:''");break
    except Exception as e:await pg.wait_for_timeout(500)
  await ctx.set_offline(False)
  await pg.reload();await pg.wait_for_load_state('domcontentloaded')
  back=await pg.evaluate("!!document.getElementById('bNew')")
  check('電波なし',ctl and '電波がつながっていません' in txt and back,{'controlled':ctl,'text':txt[:60],'back':back})
  await ctx.close()

# ---- 案内（Task 2）----
VIS="(s)=>{const e=document.querySelector(s);if(!e)return false;const c=getComputedStyle(e);return c.display!=='none'&&c.visibility!=='hidden'&&e.getBoundingClientRect().width>0}"
async def vis(pg,sel):return await pg.evaluate(VIS,sel)
async def kind(pg):return await pg.evaluate("(()=>{const e=document.getElementById('a2hs');return e?e.dataset.kind||null:null})()")
async def wait_g(pg):await pg.wait_for_function("!!window.__G&&!!window.__G.A2HS",timeout=120000)
# ゲームが始まったか（「はじめから」のあとは最初の動画 'cut' か、すぐ 'play'）。始まっていれば 'play' を返す
async def mode_after(pg,want='play',n=60):
  for i in range(n):
    m=await pg.evaluate("__G.mode")
    if m in ('play','cut','talk'):return 'play'
    await pg.wait_for_timeout(100)
  return await pg.evaluate("__G.mode")
async def shot(pg,name):
  if SHOTS:await pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'home_screen_'+name+'.png'))
STANDALONE="(()=>{const mm=window.matchMedia.bind(window);window.matchMedia=q=>/display-mode:\\s*(standalone|fullscreen)/.test(q)?{matches:true,media:q,onchange:null,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){},dispatchEvent(){return false}}:mm(q);})();"
BIP="(()=>{const e=new Event('beforeinstallprompt');e.prompt=()=>{window.__prompted=1;return Promise.resolve()};e.userChoice=Promise.resolve({outcome:'accepted',platform:'web'});window.dispatchEvent(e);return 1})()"
NOLS="(()=>{try{Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('denied','SecurityError')}});}catch(e){}})();"
SAVE="(()=>{try{localStorage.setItem('nakasu_night_v1',JSON.stringify({v:2,money:5000,ch:2,subs:{},savedAt:Date.now()}));}catch(e){}})();"

async def t_pc(p,b):
  ctx,pg,errs=await boot(p,b,None)
  btn=await vis(pg,'#bA2hs')
  await pg.click('#bNew');m=await mode_after(pg)
  check('パソコン：案内を出さずに始まる',m=='play' and not await vis(pg,'#a2hs') and not btn,{'mode':m,'title_btn':btn})
  check('ページのエラーなし（パソコン）',not errs,errs[:2]);await ctx.close()

async def t_android(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7')
  btn=await vis(pg,'#bA2hs')
  await pg.click('#bNew');await pg.wait_for_timeout(150)
  await pg.evaluate("document.getElementById('bNew').click()")  # 2回押し
  k=await kind(pg);shown=await vis(pg,'#a2hs');m0=await pg.evaluate("__G.mode")
  await shot(pg,'android_steps')
  check('Android：初めての「はじめから」で案内（手順）',shown and k=='android-steps' and btn and m0=='title',{'kind':k,'title_btn':btn,'mode':m0})
  await pg.click('#a2hsGo');m=await mode_after(pg)
  st=await pg.evaluate("__G.A2HS.started")
  check('Android：「このまま始める」で始まる',m=='play' and not await vis(pg,'#a2hs'),{'mode':m})
  check('2回押しても二重に始まらない',st==1,{'started':st})
  pg2=await ctx.new_page();errs2=[];pg2.on('pageerror',lambda e:errs2.append(str(e)))
  await pg.close();await pg2.goto(BASE)
  await pg2.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=300000)
  await pg2.click('#bNew');m=await mode_after(pg2)
  check('Android：2回目は出ない',m=='play' and not await vis(pg2,'#a2hs'),{'mode':m})
  check('ページのエラーなし（Android）',not errs and not errs2,(errs+errs2)[:2]);await ctx.close()

async def t_android_bip(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7')
  await pg.evaluate(BIP);await pg.click('#bNew');k=await kind(pg)
  await shot(pg,'android_prompt')
  await pg.click('#a2hsAdd');m=await mode_after(pg)
  pr=await pg.evaluate("window.__prompted||0")
  check('Android：合図が来ていればボタン一つ',k=='android-prompt' and pr==1 and m=='play',{'kind':k,'prompted':pr,'mode':m})
  check('ページのエラーなし（Android の合図）',not errs,errs[:2]);await ctx.close()

async def t_ios(p,b):
  ctx,pg,errs=await boot(p,b,'iPhone 13','?ref=TESTREF')
  s0=await pg.evaluate("location.search")
  await pg.click('#bNew');k=await kind(pg);s1=await pg.evaluate("location.search")
  txt=await pg.evaluate("document.getElementById('a2hs').innerText")
  await shot(pg,'ios')
  await pg.click('#a2hsGo');m=await mode_after(pg);s2=await pg.evaluate("location.search")
  check('iPhone：手順と紹介コード付きのアドレス',k=='ios' and 'ref=TESTREF' in s1 and 'ref=' not in s2 and 'ref=' not in s0 and 'ホーム画面に追加' in txt and m=='play',
        {'kind':k,'before':s0,'open':s1,'after':s2,'mode':m})
  check('ページのエラーなし（iPhone）',not errs,errs[:2]);await ctx.close()

async def t_ios_progress(p,b):
  ctx,pg,errs=await boot(p,b,'iPhone 13',init_js=SAVE,game=False);await wait_g(pg)
  await pg.evaluate("__G.Net.me={transferCode:'ABCD-EFGH-IJKL'}")
  await pg.click('#bA2hs');code=await pg.evaluate("(document.getElementById('a2hsCode')||{}).innerText||''")
  go=await pg.evaluate("document.getElementById('a2hsGo').innerText")
  await shot(pg,'ios_progress')
  check('iPhone：途中まで遊んだ人には引き継ぎコード','ABCD-EFGH-IJKL' in code and '閉じる' in go,{'code':code,'go':go})
  await pg.click('#a2hsGo')
  check('タイトル画面のボタンから開いて閉じられる',not await vis(pg,'#a2hs'))
  await ctx.close()

async def t_standalone(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7',init_js=STANDALONE)
  btn=await vis(pg,'#bA2hs');await pg.click('#bNew');m=await mode_after(pg)
  check('ホーム画面から開いたとき：出さない',not btn and m=='play' and not await vis(pg,'#a2hs'),{'title_btn':btn,'mode':m})
  await ctx.close()

async def t_autostart(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7','?autostart=1',game=False)
  await pg.wait_for_function("!!window.__G&&window.__G.mode!=='title'&&window.__G.mode!=='loading'",timeout=300000)
  m=await pg.evaluate("__G.mode")
  check('?autostart：出さない',m!='title' and not await vis(pg,'#a2hs'),{'mode':m})
  await ctx.close()

async def t_inapp(p,b,dev,ua,q,name,want,href_has,text_has=()):
  ctx,pg,errs=await boot(p,b,dev,q,game=False,ua_extra=ua);await wait_g(pg)
  await pg.click('#bA2hs');k=await kind(pg)
  href=await pg.evaluate("(()=>{const a=document.getElementById('a2hsOpen');return a&&getComputedStyle(a).display!=='none'?a.href:''})()")
  await shot(pg,want)
  txt=await pg.evaluate("document.getElementById('a2hs').innerText")
  ok=k==want and all(h in href for h in href_has) and all(t in txt for t in text_has)
  check(name,ok,{'kind':k,'href':href[:200],'text':[t for t in text_has if t not in txt]})
  await ctx.close()

async def t_small_nols(p,b):
  ctx,pg,errs=await boot(p,b,'Pixel 7',init_js=NOLS,vp={'width':320,'height':568})
  await pg.click('#bNew');shown=await vis(pg,'#a2hs')
  await pg.evaluate("document.getElementById('a2hsGo').scrollIntoView({block:'nearest'})")
  inview=await pg.evaluate("(()=>{const r=document.getElementById('a2hsGo').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth})()")
  wide=await pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
  await shot(pg,'small')
  await pg.click('#a2hsGo');m=await mode_after(pg)
  check('小さい画面',shown and inview and wide,{'shown':shown,'inview':inview,'nowide':wide})
  check('localStorage が使えない',shown and m=='play' and not errs,{'mode':m,'errs':errs[:2]})
  await ctx.close()

ONLY=os.environ.get('ONLY','')  # 例：ONLY=t_inapp で一部だけ流す
async def safe(name,coro,b=None):
  if ONLY and name not in ONLY.split(','):coro.close();return
  try:await coro
  except Exception as e:
    check(name+'（例外）',False,str(e).split('\n')[0][:200])
    if b:
      for c in list(b.contexts):
        try:await c.close()
        except Exception:pass

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**launch_args())
    await safe('t_manifest',t_manifest(p,b),b)
    await safe('t_ios_head',t_ios_head(p,b),b)
    await safe('t_installable',t_installable(p))
    await safe('t_pc',t_pc(p,b),b)
    await safe('t_android',t_android(p,b),b)
    await safe('t_android_bip',t_android_bip(p,b),b)
    await safe('t_ios',t_ios(p,b),b)
    await safe('t_ios_progress',t_ios_progress(p,b),b)
    await safe('t_standalone',t_standalone(p,b),b)
    await safe('t_autostart',t_autostart(p,b),b)
    await safe('t_inapp',t_inapp(p,b,'iPhone 13',' Barcelona 289.0.0.18.111','','スレッズの中（iPhone）','inapp-ios',[]),b)
    await safe('t_inapp',t_inapp(p,b,'iPhone 13',' Line/14.20.0','?ref=TESTREF','LINE の中','inapp-line',['openExternalBrowser=1','ref=TESTREF'],['うまく開かないときは']),b)
    await safe('t_inapp',t_inapp(p,b,'Pixel 7',' Instagram 300.0.0.0','?ref=TESTREF','Instagram の中（Android）','inapp-android',['intent://','package=com.android.chrome','S.browser_fallback_url=','ref%3DTESTREF'],['うまく開かないときは']),b)
    await safe('t_small_nols',t_small_nols(p,b),b)
    await b.close()
  ng=[n for n,ok in R if not ok]
  print(f'== {len(R)-len(ng)}/{len(R)} OK',('NG: '+', '.join(ng)) if ng else '',flush=True)
  sys.exit(1 if ng else 0)
asyncio.run(main())
