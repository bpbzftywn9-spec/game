# 組の金庫（課金アイテム）のテスト。すべてテスト用の決済（モック）で行い、本物のカードやキーは使わない。
# nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する（localhost ではモックが使える）。
# 仕様：docs/iap-spec.md の「テストと完了条件」。課金なしの通しプレイは tests/full_playthrough.py。
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'subs':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def boot(pg):
  for i in range(1200):
    if await pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await pg.evaluate('window.__step&&__step(50)');await pg.wait_for_timeout(20)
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
async def confirm(pg,yes=True):
  for i in range(150):
    if await pg.evaluate("document.getElementById('pconf').style.display==='flex'"):break
    await pg.wait_for_timeout(20)
  if yes:await pg.evaluate("(()=>{const c=document.getElementById('pcok');c.checked=true;c.onchange();document.getElementById('bPcBuy').click();})()")
  else:await pg.evaluate("document.getElementById('bPcNo').click()")
  await pg.wait_for_timeout(80)
async def buy(pg,pid):
  await pg.evaluate(f"(()=>{{window.__b=__G.Kinko.buy('{pid}');return 1;}})()");await confirm(pg);return await pg.evaluate("window.__b")
E="__G.Kinko.ent"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL);await boot(pg)
    # 本番への混入防止
    r=await pg.evaluate("[['nakasu-night.com','?store=mock'],['www.nakasu-night.com','?store=mock'],['nakasu-night.pages.dev','?store=mock'],['abc123.nakasu-night.pages.dev','?store=mock'],['abc123.nakasu-night.pages.dev',''],['localhost','']].map(([h,q])=>__G.storeMockAllowed(h,q))")
    check('本番への混入防止（本番のホストでは ?store=mock が効かない）',r==[False,False,False,True,False,True],r)
    check('localhost ではモックが使え、タイトルに組の金庫が出る',await pg.evaluate("__G.Kinko.on&&document.getElementById('bKinko2').style.display==='block'"))
    await play(pg)
    # シノギ倍増
    m0=await pg.evaluate("__G.S.money");await pg.evaluate("__G.reward(1000)");m1=await pg.evaluate("__G.S.money")
    ok=await buy(pg,'shinogi_x2');await pg.evaluate("__G.reward(1000)");m2=await pg.evaluate("__G.S.money")
    check('シノギ倍増：同じ報酬が1倍→2倍',ok and m1-m0==1000 and m2-m1==2000,(m1-m0,m2-m1))
    check('シノギ倍増：所持金の横に×2',await pg.evaluate("document.getElementById('moneyx').style.display==='inline'"))
    await pg.evaluate("(()=>{const G=__G;G.S.money=1000;G.P.hp=0;G.die();document.getElementById('bRevive').click();})()")
    check('シノギ倍増：病院の治療費は変わらない（1割）',await pg.evaluate("__G.S.money")==900,await pg.evaluate("__G.S.money"))
    # タクシー回数券
    await buy(pg,'taxi_1');t1=await pg.evaluate(E+".taxi_tickets")
    d=await pg.evaluate("__G.taxiDests()[1].p");went=await pg.evaluate("__G.taxiGo(__G.taxiDests()[1])");t2=await pg.evaluate(E+".taxi_tickets");pos=await pg.evaluate("[__G.P.x,__G.P.z]")
    check('タクシー回数券（1回）：1枚増えて、1回乗ると0枚',t1==1 and went and t2==0 and abs(pos[0]-d['x'])<.01,(t1,t2))
    await buy(pg,'taxi_10');t3=await pg.evaluate(E+".taxi_tickets")
    await pg.evaluate("__G.S.wanted=1");w=await pg.evaluate("__G.taxiGo(__G.taxiDests()[0])");t4=await pg.evaluate(E+".taxi_tickets");await pg.evaluate("__G.S.wanted=0")
    check('タクシー回数券（10回）：10枚。手配中は呼べず、枚数も減らない',t3==10 and (not w) and t4==10,(t3,w,t4))
    # タクシー乗り放題
    await buy(pg,'taxi_unlimited')
    a=await pg.evaluate("__G.taxiGo(__G.taxiDests()[0])");c=await pg.evaluate("__G.taxiGo(__G.taxiDests()[2])");t5=await pg.evaluate(E+".taxi_tickets")
    check('タクシー乗り放題：何回乗っても回数券が減らない（残りも消えない）',a and c and t5==10,t5)
    # その場で復活（ミッション中）
    await pg.evaluate("(()=>{const G=__G;const m=G.markers.find(m=>m.id==='snatch');G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);})()")
    for i in range(40):
      await pg.evaluate("(()=>{const G=__G;if(G.mode==='talk'){G.advance();G.advance();}})()");await pg.evaluate('__step(33)')
    await pg.evaluate("(()=>{const G=__G;window.__m0=G.mission;window.__h0=G.Kinko.ent.history.length;G.S.money=5000;G.P.hp=0;G.die();})()")
    await pg.evaluate("document.getElementById('bRevivePay').click()");await confirm(pg,False)
    st=await pg.evaluate("[document.getElementById('dead').style.display,document.getElementById('bRevivePay').disabled,__G.Kinko.ent.history.length-window.__h0,__G.mode]")
    check('その場で復活：やめたら何も起きない',st==['flex',False,0,'dead'],st)
    await pg.evaluate("(()=>{const b=document.getElementById('bRevivePay');b.click();b.click();b.click();})()");await confirm(pg,True)
    for i in range(5):await pg.evaluate('__step(33)')
    st=await pg.evaluate("[__G.P.hp===__G.S.maxhp,__G.S.money,__G.mission===window.__m0&&!!window.__m0,__G.mode,__G.Kinko.ent.history.length-window.__h0,__G.P.inv>2]")
    check('その場で復活：その場で体力満タン、所持金とミッションはそのまま、連打しても1回だけ',st==[True,5000,True,'play',1,True],st)
    # 自分のバー
    await pg.evaluate("__G.S.ch=1");r=await pg.evaluate("__G.Kinko.buy('own_bar')")
    check('自分のバー：ぼったくりバーの章の前は買えない',r is False and await pg.evaluate("document.getElementById('pconf').style.display!=='flex'"))
    await pg.evaluate("__G.S.ch=7");ok=await buy(pg,'own_bar')
    await pg.evaluate("(()=>{window.__nm=__G.askBarName();return 1;})()");await pg.evaluate("(()=>{document.getElementById('barnin').value='しね';document.getElementById('bBarnOk').click();})()")
    ng=await pg.evaluate("[document.getElementById('barn').style.display,document.getElementById('barnst').textContent]")
    await pg.evaluate("(()=>{document.getElementById('barnin').value='BAR テスト';document.getElementById('bBarnOk').click();})()");nm=await pg.evaluate("window.__nm")
    sg=await pg.evaluate("(()=>{const e=__G.SIGNGEO['BAR 玄#ff2a2afalse'];return [!!e&&e.mesh.material!==e.s.m,__G.ROOMS.bar.n]})()")
    check('自分のバー：店名のNGワードを弾き、看板と店の名前が変わる',ok and ng[0]=='flex' and ng[1]!='' and nm=='BAR テスト' and sg==[True,'BAR テスト'],(ng,nm,sg))
    await pg.evaluate("__G.kinkoTick()");f0=await pg.evaluate(E+".own_bar.followers")
    await pg.evaluate("__G.Kinko.clockOff+=24*3600e3;__G.kinkoTick()");s1=await pg.evaluate("(()=>{const b=__G.Kinko.ent.own_bar;return [b.followers,Math.round(b.cash),Math.round(__G.barRate(b)*24)]})()")
    await pg.evaluate("__G.Kinko.clockOff+=48*3600e3;__G.kinkoTick()");s2=await pg.evaluate("(()=>{const b=__G.Kinko.ent.own_bar;return [b.followers,Math.round(b.cash),Math.round(__G.barRate(b)*24)]})()")
    check('自分のバー：時計を24時間進めると常連と売上が増える（売上は24時間分で止まる）',s1[0]-f0==120 and s1[1]==s1[2] and s2[0]-s1[0]==120 and s2[1]==s2[2],(f0,s1,s2))
    await pg.evaluate("__G.Kinko.clockOff-=96*3600e3;__G.kinkoTick()");s3=await pg.evaluate("(()=>{const b=__G.Kinko.ent.own_bar;return [b.followers,Math.round(b.cash)]})()")
    check('自分のバー：時計を戻しても増えない',s3==s2[:2],(s2,s3))
    await pg.evaluate("__G.Kinko.clockOff+=96*3600e3");m0=await pg.evaluate("__G.S.money");cash=await pg.evaluate("Math.floor(__G.Kinko.ent.own_bar.cash)");await pg.evaluate("__G.collectBar()");m1=await pg.evaluate("__G.S.money")
    check('自分のバー：レジで売上を回収（シノギ倍増で2倍）',m1-m0==cash*2 and await pg.evaluate(E+".own_bar.cash")<1,(cash,m1-m0))
    # 自分の屋台
    await buy(pg,'own_yatai');await pg.evaluate("(()=>{const G=__G;G.P.x=G.MYYATAI.mx;G.P.z=G.MYYATAI.mz;G.P.hp=10;G.useMyYatai();})()");h1=await pg.evaluate("__G.P.hp===__G.S.maxhp")
    await pg.evaluate("(()=>{const G=__G;const e=G.spawn('ped',G.P.x+3,G.P.z,{look:'thug',hostile:true,hp:50});e.hostile=true;e.cd=1e9;G.P.hp=10;G.useMyYatai();})()");h2=await pg.evaluate("__G.P.hp")
    check('自分の屋台：何度でも全回復。近くに敵がいるときは回復しない',h1 and h2==10 and await pg.evaluate("!!__G.MYYATAI.y"),(h1,h2))
    await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&a.hostile)G.rm(a);})()")
    # 権利の保存：セーブを消して読み込み直しても残る
    await pg.evaluate("localStorage.removeItem('nakasu_night_v1')");await pg.reload();await boot(pg)
    r=await pg.evaluate("(()=>{const e=__G.Kinko.ent;return [e.shinogi_x2,e.taxi_unlimited,e.taxi_tickets,!!(e.own_bar&&e.own_bar.opened),e.own_yatai,e.own_bar&&e.own_bar.name]})()")
    check('権利の保存：セーブを消しても、読み込み直しても残る',r==[True,True,10,True,True,'BAR テスト'],r)
    # 購入を復元
    await pg.evaluate("localStorage.removeItem('nakasu_entitlements_v1')");await pg.reload();await boot(pg)
    e0=await pg.evaluate("[__G.Kinko.has('shinogi_x2'),__G.Kinko.has('own_bar')]");n=await pg.evaluate("__G.Kinko.restore()")
    r=await pg.evaluate("[__G.Kinko.has('shinogi_x2'),__G.Kinko.has('taxi_unlimited'),__G.Kinko.has('own_bar'),__G.Kinko.has('own_yatai'),__G.Kinko.ent.taxi_tickets]")
    check('購入を復元：買い切りの4つが戻る（回数券は戻らない）',e0==[False,False] and n==4 and r==[True,True,True,True,0],(e0,n,r))
    check('ページのエラーなし',not errs,errs[:3])
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
