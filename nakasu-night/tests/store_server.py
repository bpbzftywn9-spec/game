# 組の金庫の本番の流れ（フェーズ4・Web版）を、手元の決済サーバー（テスト決済 PAYMENT_MODE=mock）につないで確かめる。
# 本物のカード・キーは使わない。ゲームのコードは本番（Stripe）と同じ道を通る：別のタブで支払い画面 → 支払い → 権利の受け取り → サーバーの権利（正本）に合わせる。
# nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。決済サーバーはこのテストが一時的なデータベースで立ち上げて、終わったら止める。
import asyncio, os, json, sys, subprocess, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SRV=os.path.join(os.path.dirname(ROOT),'server')
PORT=8799;API=f'http://localhost:{PORT}';GAME='http://localhost:8123/web/index.html'
LIMIT=19000# 今月の上限（テスト用に下げる。本番は¥100,000）
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'subs':{},'savedAt':1})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);}}};"
      "if(location.port!=='8123')return;"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
def api(path,token):
  rq=urllib.request.Request(API+path,headers={'Authorization':'Bearer '+token});return json.loads(urllib.request.urlopen(rq,timeout=10).read())
async def boot(pg):
  for i in range(1500):
    if await pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled&&__G.Net.ready"):break
    await pg.evaluate('window.__step&&__step(50)');await pg.wait_for_timeout(20)
  for i in range(100):# サーバーの権利を読み終わるまで
    if await pg.evaluate("__G.Kinko.on"):break
    await pg.wait_for_timeout(50)
async def play(pg):
  await pg.evaluate("document.getElementById('bCont').click()")
  for i in range(600):
    if await pg.evaluate("__G.mode==='play'"):break
    await pg.evaluate('__step(50)')
  await pg.evaluate("__G.R.render=()=>{}")
  for i in range(220):
    await pg.evaluate('__step(33)')
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()")
  await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P)G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;})()")
async def dialog(pg):
  for i in range(150):
    if await pg.evaluate("document.getElementById('pconf').style.display==='flex'"):return True
    await pg.wait_for_timeout(20)
  return False
async def start(pg,js):# 購入を始めて、確認画面で「購入する」→ 別のタブ（支払い画面）を返す
  await pg.evaluate("(()=>{window.__r=undefined;window.__b=("+js+");Promise.resolve(window.__b).then(v=>window.__r=v);return 1;})()")
  await dialog(pg);await pg.evaluate("(()=>{const c=document.getElementById('pcok');c.checked=true;c.onchange();})()")
  async with pg.context.expect_page() as pi:await pg.click('#bPcBuy')
  tab=await pi.value
  for i in range(100):
    if 'mock-checkout' in tab.url:break
    await pg.wait_for_timeout(50)
  return tab
async def result(pg,sec=20):
  for i in range(sec*10):
    r=await pg.evaluate("window.__r")
    if r is not None:return r
    await pg.wait_for_timeout(100)
  return None
async def pay(tab):
  await tab.click('#pay')
  for i in range(100):
    if '/kinko/done' in tab.url or 'purchase=' in tab.url:break
    await tab.wait_for_timeout(50)
  return tab.url
async def buy(pg,pid):
  tab=await start(pg,f"__G.Kinko.buy('{pid}')");waiting=await pg.evaluate("document.getElementById('kwait').style.display");u=await pay(tab)
  body=await tab.inner_text('body');await tab.close();r=await result(pg);return r,waiting,u,body
async def main():
  db=os.path.join(tempfile.mkdtemp(),'e2e.db')
  env=dict(os.environ,PAYMENT_MODE='mock',PORT=str(PORT),DB_PATH=db,PUBLIC_URL=API,NAKASU_URL=GAME,NAKASU_MONTHLY_LIMIT_JPY=str(LIMIT))
  srv=subprocess.Popen(['node','--disable-warning=ExperimentalWarning','server.js'],cwd=SRV,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
    for i in range(100):
      try:urllib.request.urlopen(API+'/api/health',timeout=1);break
      except Exception:time.sleep(.1)
    async with async_playwright() as p:
      b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
      ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(GAME+'?api='+API);await boot(pg)
      st=await pg.evaluate("[__G.Kinko.mock,__G.Kinko.live,__G.Pay.mode,document.getElementById('bKinko2').style.display]")
      check('決済サーバーにつなぐと、テスト用の決済（モック）は使わず本番の流れになる',st==[False,True,'srvtest','block'],st)
      tok=await pg.evaluate("__G.Net.token")
      await play(pg)
      # シノギ倍増：別のタブで支払い → このタブに反映
      r,w,u,body=await buy(pg,'shinogi_x2')
      k=api('/api/kinko',tok);m0=await pg.evaluate("__G.S.money");await pg.evaluate("__G.addMoney(1000,'mission')");m1=await pg.evaluate("__G.S.money")
      check('シノギ倍増：別のタブで支払うと、待つ画面が出て、終わるとこのタブに反映（サーバーにも記録）',r is True and w=='flex' and '/kinko/done' in u and '購入が完了' in body and k['shinogi_x2'] and m1-m0==2000 and await pg.evaluate("document.getElementById('kwait').style.display")=='none',(r,w,u,k))
      # タクシー回数券（10回）：枚数と期限はサーバーが決める。使うとサーバーで1枚減る
      r,w,u,body=await buy(pg,'taxi_10')
      t0=await pg.evaluate("[__G.Kinko.ent.taxi_tickets,__G.Kinko.ent.taxi_exp]")
      went=await pg.evaluate("__G.taxiGo(__G.taxiDests()[1])");k=api('/api/kinko',tok);t1=await pg.evaluate("__G.Kinko.ent.taxi_tickets")
      days=round((t0[1]/1000-time.time())/86400) if t0[1] else None
      check('タクシー回数券（10回）：10枚・期限は6か月後。1回乗るとサーバーで9枚',r is True and t0[0]==10 and days==180 and went is True and k['taxi_tickets']==9 and t1==9,(t0,days,went,k['taxi_tickets'],t1))
      # 自分のバー：2店
      r1,*_=await buy(pg,'own_bar');r2,*_=await buy(pg,'own_bar');k=api('/api/kinko',tok)
      st=await pg.evaluate("[__G.Kinko.ent.bars.length,__G.BAR_SPOTS[1].sign.material!==__G.BAR_SPOTS[2].sign.material]")
      check('自分のバー：2店目まで開く（サーバーの店の数と同じ）',r1 is True and r2 is True and k['bars']==2 and st==[2,True],(k['bars'],st))
      # 支払わずに待つのをやめる → 何も増えない
      tab=await start(pg,"__G.Kinko.buy('taxi_1')");await pg.click('#bKwaitNo');r=await result(pg);await tab.close()
      k=api('/api/kinko',tok)
      check('支払わずに「待つのをやめる」と、何も増えない',r is False and k['taxi_tickets']==9 and await pg.evaluate("[__G.mode,__G.Kinko.ent.taxi_tickets]")==['play',9],(r,k['taxi_tickets']))
      # その場で復活：待つのをやめてから別のタブで支払った分は、このタブに戻ったときに受け取り、次に倒れたときにも使える
      await pg.evaluate("(()=>{const G=__G;G.P.hp=0;G.die();})()")
      tab=await start(pg,"(document.getElementById('bRevivePay').click(),new Promise(()=>{}))")
      await pg.click('#bKwaitNo');await pay(tab);await tab.close()
      await pg.evaluate("window.dispatchEvent(new Event('focus'))");await pg.wait_for_timeout(1500)
      st=await pg.evaluate("[__G.mode,__G.Kinko.ent.revive_spare,document.getElementById('bRevivePay').textContent,document.getElementById('bRevivePay').disabled]")
      await pg.evaluate("document.getElementById('bRevivePay').click()")
      for i in range(5):await pg.evaluate('__step(33)')
      st2=await pg.evaluate("[__G.mode,__G.P.hp===__G.S.maxhp,__G.Kinko.ent.revive_spare,document.getElementById('pconf').style.display!=='flex']")
      check('その場で復活：待つのをやめてから支払った分も受け取り、確認なしで使える',st[0]=='dead' and st[1]==1 and '購入済み' in st[2] and not st[3] and st2==['play',True,0,True],(st,st2))
      # 今月の上限（テストでは¥19,000）を超える購入は、支払い画面へ進まない（開いたタブも閉じる）
      tab=await start(pg,"__G.Kinko.buy('own_yatai')");r=await result(pg);await pg.wait_for_timeout(300)
      k=api('/api/kinko',tok);toast=await pg.evaluate("document.getElementById('toast')?document.getElementById('toast').textContent:''")
      check('今月の購入上限を超えると、支払い画面へ進まず、開いたタブも閉じる',r is False and tab.is_closed() and k['yatai']==0 and '上限' in toast,(r,tab.is_closed(),toast))
      # 別のタブが開けないブラウザ：ページごと支払い画面へ移り、支払うとゲームに戻って受け取る
      await pg.evaluate("window.open=()=>null")
      await pg.evaluate("(()=>{window.__b=__G.Kinko.buy('taxi_1');return 1;})()");await dialog(pg)
      await pg.evaluate("(()=>{const c=document.getElementById('pcok');c.checked=true;c.onchange();})()")
      async with pg.expect_navigation(url=lambda u:'mock-checkout' in u,timeout=15000):await pg.click('#bPcBuy')
      await pg.click('#pay');await pg.wait_for_url(lambda u:u.startswith(GAME),timeout=15000)
      ret=pg.url;await boot(pg);await play(pg);await pg.evaluate("__G.Net.pullGrants()");await pg.wait_for_timeout(500)
      k=api('/api/kinko',tok);t=await pg.evaluate("__G.Kinko.ent.taxi_tickets")
      check('別のタブが開けないときは、ページごと支払い画面へ。支払うとゲームに戻り、受け取れる',('purchase=success' in ret) and k['taxi_tickets']==10 and t==10,(ret,k['taxi_tickets'],t))
      # この端末の控えを消しても、サーバーの記録（正本）から戻る
      await pg.evaluate("localStorage.removeItem('nakasu_entitlements_v1')");await pg.reload();await boot(pg)
      e=await pg.evaluate("(()=>{const e=__G.Kinko.ent;return [e.shinogi_x2,e.taxi_tickets,e.bars.length,e.yatai]})()")
      check('この端末の記録を消しても、サーバーの記録から戻る',e==[True,10,2,0],e)
      # ---- 2026年12月12日：プレミアムショップも別のタブで支払う・スターターパック・中洲パス（別のプレイヤーで確かめる）----
      ctx2=await b.new_context(viewport={'width':390,'height':844});await ctx2.add_init_script(INIT)
      p2=await ctx2.new_page();p2.on('pageerror',lambda e:errs.append(str(e)))
      await p2.goto(GAME+'?api='+API);await boot(p2);tok2=await p2.evaluate("__G.Net.token")
      await p2.evaluate("localStorage.setItem('nakasu_starter_offer','1')");await play(p2)
      tab=await start(p2,"__G.Pay.buy('a_sun')");nx=await p2.evaluate("document.getElementById('pcnext').textContent");w=await p2.evaluate("document.getElementById('kwait').style.display")
      u=await pay(tab);await tab.close();r=await result(p2)
      st=await p2.evaluate("[__G.S.own.a_sun,__G.S.eq.acc.includes('a_sun'),document.getElementById('kwait').style.display,__G.mode]")
      check('プレミアムショップ：別のタブで支払い、このタブで受け取る（Apple Pay・Google Pay の案内つき）',r=='done' and w=='flex' and '/kinko/done' in u and 'Apple Pay' in nx and st==[1,True,'none','play'],(r,w,u,st))
      r,w,u,body=await buy(p2,'starter');k=api('/api/kinko',tok2)
      st=await p2.evaluate("[__G.Kinko.ent.starter,__G.Kinko.ent.taxi_tickets,__G.Kinko.ent.revive_spare,__G.S.own.o_leather,__G.S.eq.outfit]")
      check('スターターパック：支払うと、革ジャン・回数券1枚・その場で復活1回分（サーバーにも記録）',r is True and k['starter'] and k['taxi_tickets']==1 and st==[True,1,1,1,'o_leather'],(r,k.get('starter'),st))
      rq=urllib.request.Request(API+'/api/checkout',data=json.dumps({'product':'starter','consent':True,'tab':True}).encode(),headers={'Authorization':'Bearer '+tok2,'Content-Type':'application/json'})
      try:urllib.request.urlopen(rq,timeout=10);code=200
      except urllib.error.HTTPError as e:code=e.code
      r2=await p2.evaluate("__G.Kinko.buy('starter')")
      check('スターターパック：2回目はサーバーでも断る',code==409 and r2 is False,(code,r2))
      r,w,u,body=await buy(p2,'nakasu_pass');k=api('/api/kinko',tok2)
      mk=await p2.evaluate("__G.jstMonth()");st=await p2.evaluate(f"[__G.passOn(),__G.S.own[__G.passWearId('{mk}')],__G.Ads.noAds(),__G.Daily.pm()]")
      days=round((k['pass_until']/1000-time.time())/86400) if k.get('pass_until') else None
      check('中洲パス：支払うと、すぐ特典（サーバーの記録は30日後まで有効）',r is True and k['pass_active'] and days==30 and k['pass_months']==[mk] and st==[True,1,True,2],(r,k,st))
      await p2.evaluate("(()=>{__G.openPass();window.__c=__G.passCancel(true);return 1})()")
      for i in range(50):
        if await p2.evaluate("__G.mode==='choice'"):break
        await p2.wait_for_timeout(20)
      await p2.evaluate("document.querySelector('#chl button').click()");await p2.wait_for_timeout(800);k=api('/api/kinko',tok2)
      st=await p2.evaluate("[__G.passOn(),__G.Kinko.ent.pass_cancel,document.getElementById('passst').textContent]")
      check('中洲パス：ゲームから解約できる（次の更新日まで使える。サーバーにも記録）',k['pass_cancel'] and k['pass_active'] and st[0] is True and st[1] is True and '解約済み' in st[2],(k,st))
      await p2.evaluate("(()=>{window.__c=__G.passCancel(false);return 1})()");await p2.wait_for_timeout(800);k=api('/api/kinko',tok2)
      check('中洲パス：解約をやめられる',k['pass_cancel'] is False and await p2.evaluate("__G.Kinko.ent.pass_cancel") is False,k)
      await p2.evaluate("document.getElementById('bShopClose').click()");await ctx2.close()
      check('ページのエラーなし',not errs,errs[:3])
      await b.close()
  finally:
    srv.terminate()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
