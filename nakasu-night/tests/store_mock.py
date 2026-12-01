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
    sg=await pg.evaluate("(()=>{const e=__G.SIGNGEO['BAR 玄#ff2a2afalse'];return [!!e&&e.mesh.material!==e.s.m,__G.barName(0)]})()")
    check('自分のバー：店名のNGワードを弾き、看板と店の名前が変わる',ok and ng[0]=='flex' and ng[1]!='' and nm=='BAR テスト' and sg==[True,'BAR テスト'],(ng,nm,sg))
    B="__G.Kinko.ent.bars[0]"
    await pg.evaluate("__G.kinkoTick()");f0=await pg.evaluate(B+".followers")
    await pg.evaluate("__G.Kinko.clockOff+=24*3600e3;__G.kinkoTick()");s1=await pg.evaluate("(()=>{const b=__G.Kinko.ent.bars[0];return [b.followers,Math.round(b.cash),Math.round(__G.barRate(b)*24)]})()")
    await pg.evaluate("__G.Kinko.clockOff+=48*3600e3;__G.kinkoTick()");s2=await pg.evaluate("(()=>{const b=__G.Kinko.ent.bars[0];return [b.followers,Math.round(b.cash),Math.round(__G.barRate(b)*24)]})()")
    check('自分のバー：時計を24時間進めると常連と売上が増える（売上は24時間分で止まる）',s1[0]-f0==120 and s1[1]==s1[2] and s2[0]-s1[0]==120 and s2[1]==s2[2],(f0,s1,s2))
    await pg.evaluate("__G.Kinko.clockOff-=96*3600e3;__G.kinkoTick()");s3=await pg.evaluate("(()=>{const b=__G.Kinko.ent.bars[0];return [b.followers,Math.round(b.cash)]})()")
    check('自分のバー：時計を戻しても増えない',s3==s2[:2],(s2,s3))
    await pg.evaluate("__G.Kinko.clockOff+=96*3600e3");m0=await pg.evaluate("__G.S.money");cash=await pg.evaluate("Math.floor("+B+".cash)");await pg.evaluate("__G.collectBar(0)");m1=await pg.evaluate("__G.S.money")
    check('自分のバー：レジで売上を回収（シノギ倍増で2倍）',m1-m0==cash*2 and await pg.evaluate(B+".cash")<1,(cash,m1-m0))
    # 2店目から：中洲の空き店舗（国体道路ぞい・明治通りぞい）。最大5店
    await pg.evaluate("__G.cleanupMission()")
    mk=await pg.evaluate("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='mybar1');return [m.on,m.label,G.BAR_SPOTS[1].sign.material===G.BAR_SPOTS[2].sign.material]})()")
    check('自分のバー：次の空き店舗（国体道路ぞい）に印が出る。テナント募集の看板',mk==[True,'空き店舗',True],mk)
    for k in range(4):await buy(pg,'own_bar')
    r=await pg.evaluate("__G.Kinko.buy('own_bar')");dlg=await pg.evaluate("document.getElementById('pconf').style.display")
    st=await pg.evaluate("(()=>{const G=__G;G.refreshMarkers();return [G.Kinko.ent.bars.length,G.BAR_SPOTS.slice(1).every(s=>s.sign.material!==G.BAR_SPOTS[1].sign.material||s===G.BAR_SPOTS[1]),[0,1,2,3,4].every(i=>G.markers.find(m=>m.id==='mybar'+i).label==='入る'),G.taxiDests().filter(d=>d.n.startsWith('自分のバー')).length]})()")
    check('自分のバー：5店まで開ける（6店目は確認画面も出ない）。看板・印・タクシーの行き先が5店ぶん',r is False and dlg!='flex' and st[0]==5 and st[2] and st[3]==5,(r,dlg,st))
    await pg.evaluate("(()=>{window.__e=__G.enterMyBar(3);return 1})()");await pg.wait_for_timeout(1100)
    await pg.evaluate("__G.refreshMarkers()")
    rin=await pg.evaluate("[__G.S.room===__G.ROOMS.bar,__G.ROOMS.bar.n,__G.markers.find(m=>m.id==='mybar_reg').on]")
    await pg.evaluate("(()=>{window.__e=__G.exitMyBar();return 1})()");await pg.wait_for_timeout(1100)
    out=await pg.evaluate("(()=>{const G=__G,s=G.BAR_SPOTS[3];return [G.S.room,Math.round(G.P.x),Math.round(G.P.z),Math.round(s.m.x),Math.round(s.m.z)]})()")
    check('自分のバー：4店目に入ると店の名前、出ると4店目の前（明治通りぞい）',rin[0] and rin[1]=='BAR 鉄二 4号店' and rin[2] and out[0] is None and abs(out[1]-out[3])<=2 and abs(out[2]-out[4])<=2,(rin,out))
    # 自分の屋台：1軒目は屋台通りの端、2軒目からは天神側。最大7軒
    await buy(pg,'own_yatai');await pg.evaluate("(()=>{const G=__G;G.P.x=G.YATAI_SPOTS[0].mx;G.P.z=G.YATAI_SPOTS[0].mz;G.P.hp=10;G.useMyYatai();})()");h1=await pg.evaluate("__G.P.hp===__G.S.maxhp")
    await pg.evaluate("(()=>{const G=__G;const e=G.spawn('ped',G.P.x+3,G.P.z,{look:'thug',hostile:true,hp:50});e.hostile=true;e.cd=1e9;G.P.hp=10;G.useMyYatai();})()");h2=await pg.evaluate("__G.P.hp")
    check('自分の屋台：何度でも全回復。近くに敵がいるときは回復しない',h1 and h2==10 and await pg.evaluate("!!__G.MYYATAI.st[0]&&!__G.MYYATAI.empty.visible"),(h1,h2))
    await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&a.hostile)G.rm(a);})()")
    for k in range(6):await buy(pg,'own_yatai')
    r=await pg.evaluate("__G.Kinko.buy('own_yatai')")
    st=await pg.evaluate("(()=>{const G=__G;G.refreshMarkers();return [G.Kinko.ent.yatai,G.MYYATAI.st.filter(y=>y&&y.g.visible).length,G.MYYATAI.st.slice(1).every(y=>Math.abs(y.g.rotation.y-Math.PI)<1e-6&&y.x<-30),G.YATAI_SPOTS.every(s=>G.walkable(s.mx,s.mz)&&!G.isWater(s.mx,s.mz)),[0,1,2,3,4,5,6].every(i=>G.markers.find(m=>m.id==='myyatai'+i).on)]})()")
    check('自分の屋台：7軒まで（8軒目は買えない）。2軒目からは天神側の川ぞいで、客は川と反対側',r is False and st==[7,7,True,True,True],(r,st))
    # 権利の保存：セーブを消して読み込み直しても残る
    await pg.evaluate("localStorage.removeItem('nakasu_night_v1')");await pg.reload();await boot(pg)
    r=await pg.evaluate("(()=>{const e=__G.Kinko.ent;return [e.shinogi_x2,e.taxi_unlimited,e.taxi_tickets,e.bars.length,e.yatai,e.bars[0].name]})()")
    check('権利の保存：セーブを消しても、読み込み直しても残る',r==[True,True,10,5,7,'BAR テスト'],r)
    # 回数券の期限：購入から6か月（期限の早い券から使う）
    await pg.evaluate("__G.Kinko.clockOff=100*864e5");await buy(pg,'taxi_10')
    t=await pg.evaluate("(()=>{const K=__G.Kinko;const a=K.count('taxi');K.ent.taxi_unlimited=false;K.consume('taxi');const b=K.ent.taxi_batches.map(x=>x.n);K.clockOff=181*864e5;const c=K.count('taxi');K.ent.taxi_unlimited=true;K.save();return [a,b,c]})()")
    check('タクシー回数券：期限は購入から6か月。早く切れる券から使い、期限が来た券は消える',t==[20,[9,10],10],t)
    # 前に買った「その場で復活」で使っていない分
    await pg.evaluate("localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+")");await pg.reload();await boot(pg);await play(pg)
    await pg.evaluate("(()=>{const G=__G;G.Kinko.ent.revive_spare=1;G.Kinko.save();window.__h0=G.Kinko.ent.history.length;G.P.hp=0;G.die();})()")
    lbl=await pg.evaluate("document.getElementById('bRevivePay').textContent")
    await pg.evaluate("document.getElementById('bRevivePay').click()")
    for i in range(5):await pg.evaluate('__step(33)')
    st=await pg.evaluate("[document.getElementById('pconf').style.display!=='flex',__G.mode,__G.P.hp===__G.S.maxhp,__G.Kinko.ent.revive_spare,__G.Kinko.ent.history.length-window.__h0]")
    check('その場で復活：前に買って使っていない分は、確認なしでその場で使える',('購入済み' in lbl) and st==[True,'play',True,0,0],(lbl,st))
    # 購入を復元（買い切り2つ＋バー5店＋屋台7軒。回数券は戻らない）
    await pg.evaluate("localStorage.removeItem('nakasu_entitlements_v1')");await pg.reload();await boot(pg)
    e0=await pg.evaluate("[__G.Kinko.has('shinogi_x2'),__G.Kinko.has('own_bar')]");n=await pg.evaluate("__G.Kinko.restore()")
    r=await pg.evaluate("[__G.Kinko.has('shinogi_x2'),__G.Kinko.has('taxi_unlimited'),__G.Kinko.ent.bars.length,__G.Kinko.ent.yatai,__G.Kinko.ent.taxi_tickets]")
    check('購入を復元：買い切り2つと、バー5店・屋台7軒が戻る（回数券は戻らない）',e0==[False,False] and n==14 and r==[True,True,5,7,0],(e0,n,r))
    # 前の形（1店だけ）からの引き継ぎ
    await pg.evaluate("localStorage.setItem('nakasu_entitlements_v1',JSON.stringify({shinogi_x2:true,taxi_unlimited:false,taxi_tickets:3,own_bar:{opened:true,name:'旧店',openedAt:1,followers:42,cash:10,lastTick:1,fAcc:0},own_yatai:true,history:[]}))")
    await pg.reload();await boot(pg)
    r=await pg.evaluate("(()=>{const e=__G.Kinko.ent;return [e.bars.length,e.bars[0].name,e.bars[0].followers,e.yatai,e.taxi_tickets,'own_bar' in e,'own_yatai' in e]})()")
    check('前の形（バー1店・屋台1軒）の権利をそのまま引き継ぐ',r==[1,'旧店',42,1,3,False,False],r)
    check('ページのエラーなし',not errs,errs[:3])
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
