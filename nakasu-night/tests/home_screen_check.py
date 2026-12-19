# ホーム画面への追加のすすめのテスト（2026年12月19日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの依頼「スマホからの新規ユーザーがゲームを始める時にゲームのウェブサイトをホーム画面に追加することをおすすめしてあげて
#   また新しくリンクから開く手間をなくしてあげて欲しい」。設計メモ：docs/superpowers/specs/2026-12-19-home-screen-design.md
# - アイコン・設定ファイル（Android 用。iPhone には渡さない）・電波がないときの画面
# - SHOTS=1 を付けると、案内の画面のスクリーンショットを tests/ に撮る
import asyncio, os, sys, json, tempfile
from playwright.async_api import async_playwright
BASE='http://localhost:8123/web/index.html'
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
  return await b.new_context(**o)
# ゲームを開いて、タイトル画面の「はじめから」が押せるまで待つ（game=False ならページを開くだけ）
async def boot(p,b,dev,url_q='',init_js='',ctx=None,game=True,ua_extra='',vp=None):
  ctx=ctx or await new_ctx(p,b,dev,ua_extra,vp)
  await ctx.add_init_script(QINIT+init_js)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(BASE+url_q)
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

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**launch_args())
    await t_manifest(p,b)
    await t_ios_head(p,b)
    await t_installable(p)
    await b.close()
  ng=[n for n,ok in R if not ok]
  print(f'== {len(R)-len(ng)}/{len(R)} OK',('NG: '+', '.join(ng)) if ng else '',flush=True)
  sys.exit(1 if ng else 0)
asyncio.run(main())
