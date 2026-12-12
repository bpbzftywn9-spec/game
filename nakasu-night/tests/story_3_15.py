# 第三部〜第十五部（全13部・65章）の自動通しテスト。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# 第二部クリアのセーブ（ch=7, s2=6）から始め、黄色い「！」（st）で章を始めて、会話・選択・タイミング・敵・目的地を自動で進める。
# 環境変数 START・END で、途中の章だけ試せる（例：START=45 END=50 → 第十二部）。
import asyncio, os, json, sys, time
from playwright.async_api import async_playwright
START=int(os.environ.get('START','0'));END=int(os.environ.get('END','65'))
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':START,'subs':{},'maxhp':200})
INIT=("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');"
      "localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
JS='''(()=>{const G=__G;
if(G.mode==='ending'){const t=document.querySelector('#ending h2').textContent;document.getElementById('bEndOk').click();return 'ending:'+t;}
if(G.mode==='talk'){G.advance();G.advance();return 'talk';}
if(G.mode==='daily'){document.getElementById('bDailyOk').click();return 'daily';}
if(G.mode==='choice'&&G.CHO){document.querySelectorAll('#chl button')[G.CHO.ok].click();return 'choice';}
if(G.mode==='timing'&&G.TMG){G.TMG.force();return 'timing';}
if(G.mode==='confirm'){document.getElementById('bPcNo').click();return 'confirm-no';}
if(G.mode!=='play')return G.mode;
if(G.P.hp<80)G.P.hp=G.S.maxhp;
const h=G.hostiles();if(h.length){const e=h[0];G.P.x=e.x+1.2;G.P.z=e.z;G.P.heat=100;G.knockOut(e,0);return 'ko '+e.name;}
if(G.S.wanted>0){G.S.wanted=0;return 'unwant';}
if(G.S.goal&&G.S.goal.target){G.S.goal.hp=0;return 'ram';}
if(G.S.goal){const g=G.S.goal;G.P.x=g.x;G.P.z=g.z;G.P.y=g.y||0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;return 'goal';}
return 'idle';})()'''
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':420,'height':820});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
    await pg.click('#bCont')
    for i in range(200):
      if await pg.evaluate("__G.mode==='play'||__G.mode==='daily'"):break
      await pg.wait_for_timeout(100)
    await pg.evaluate("__G.R.render=()=>{}")
    m0=await pg.evaluate("__G.S.money");sepia=set();fails=[];trial=set()
    for n in range(START,END):
      for i in range(60):# 前の章の会話・カードが終わるまで
        st=await pg.evaluate(JS)
        if st in ('idle',) and await pg.evaluate("!__G.mission"):break
        await pg.wait_for_timeout(120)
      r=await pg.evaluate("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='st');if(!m||!m.on)return null;G.P.x=m.p.x;G.P.z=m.p.z;G.P.y=0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;G.useMarker(m);return [G.S.st,G.stTitle(G.stPart(),G.stCh())]})()")
      if not r:fails.append((n,'印なし'));print('NG no marker',n,flush=True);break
      t0=time.time();last=''
      while time.time()-t0<240:
        st=await pg.evaluate(JS);last=st
        if await pg.evaluate("!!(__G.mission&&__G.mission.sepia)") and 'sepia' in await pg.evaluate("document.querySelector('canvas').style.filter||''"):sepia.add(n)
        if st.startswith('ending'):print('  ',st,flush=True)
        if n==17 and await pg.evaluate("__G.cars.some(c=>c.trial&&c.kind==='sports')"):trial.add('car')
        if n==17 and await pg.evaluate("document.getElementById('chq').textContent.includes('博多レッド')&&__G.mode==='choice'"):trial.add('offer')
        if await pg.evaluate("__G.S.st")>n and await pg.evaluate("!__G.mission"):break
        await pg.wait_for_timeout(110)
      done=await pg.evaluate("__G.S.st")>n
      print(('OK ' if done else 'NG ')+r[1],'%.0fs'%(time.time()-t0),'' if done else last,flush=True)
      if not done:fails.append((n,r[1],last));break
    check('全部の章が最後まで進む（%d〜%d）'%(START,END-1),not fails and await pg.evaluate("__G.S.st")==END,fails)
    if START<=65-15 and END>=65-10:check('第十四部（五年前）の回想はセピア色',all(n in sepia for n in range(55,59)),sorted(sepia))
    if END==65:
      for i in range(40):
        await pg.evaluate(JS);await pg.wait_for_timeout(100)
      st=await pg.evaluate("[__G.S.st,__G.mode,__G.markers.find(m=>m.id==='st').on,document.querySelector('canvas').style.filter||'']")
      check('第十五部クリア：エンディングのあと自由行動に戻り、黄色い「！」は出ない',st[0]==65 and st[1]=='play' and st[2] is False and st[3]=='',st)
    if START<=17<END:
      for i in range(40):
        await pg.evaluate(JS)
        if 'offer' in trial:break
        if await pg.evaluate("__G.mode==='choice'&&document.getElementById('chq').textContent.includes('博多レッド')"):trial.add('offer')
        await pg.wait_for_timeout(100)
      st=await pg.evaluate("[__G.S.trialC,!!__G.S.own.c_sports,__G.cars.some(c=>c.trial)]")
      check('試乗（第六部 第三章）：博多レッドを借りて走り、章のあとに1回だけ「手に入れる？」。買わなければ車は返す',trial=={'car','offer'} and st==[1,False,False],(sorted(trial),st))
    m1=await pg.evaluate("__G.S.money");check('章ごとに報酬が入る',m1>m0,(m0,m1))
    await pg.evaluate("__G.save()" if await pg.evaluate("typeof __G.save==='function'") else "1")
    sv=await pg.evaluate("JSON.parse(localStorage.getItem('nakasu_night_v1')).st")
    check('進み具合（st）がセーブされる',sv==END,sv)
    check('ページのエラーなし',not errs,errs[:3])
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
