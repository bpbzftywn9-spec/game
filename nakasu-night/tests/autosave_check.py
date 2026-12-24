# 自動セーブのテスト（2026年12月24日、オーナーの依頼「1と4を直して」の①）
# バグ探しで見つけた不具合：街のけんかで手に入れたお金がセーブされず、ブラウザを閉じる・落ちる・読み込み直すと消えていた。
# 使い方：web の親フォルダ（nakasu-night/）で python3 -m http.server 8123 を動かしてから
#   CHROME=/path/to/chromium python3 tests/autosave_check.py
# 確かめること
# - 街のけんかで敵を倒して手に入れたお金は、数秒のうちに自動でセーブされ、読み込み直しても残る
# - アプリを裏に回した時（visibilitychange で hidden）と、ページを閉じる時（pagehide）にセーブされる
# - タイトル画面ではセーブしない（前のセーブを上書きしない）
# - ストーリーの章の途中・倒れている間はセーブしない（章の終わり・病院でセーブされる。これまでと同じ）
# - 料金ページとゲームのタブにアイコンが出る（④。link rel="icon" があり、その絵が読める）
import asyncio, os, json, sys
from playwright.async_api import async_playwright
BASE=os.environ.get('BASE','http://localhost:8123/web/')
URL=BASE+'index.html'
SAVE=json.dumps({'v':2,'money':3000,'ch':7,'s2':6,'st':0,'subs':{},'tools':{}})
PRE=("(()=>{try{if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');"
     "localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_a2hs','1');"
     "localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
SAVED="(JSON.parse(localStorage.getItem('nakasu_night_v1')||'{}').money)"
HIDE=("(()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});"
      "document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;delete document.visibilityState;})()")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:300],flush=True)
async def launch(p):
  b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
  ctx=await b.new_context(viewport={'width':390,'height':780});await ctx.add_init_script(PRE)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  return b,pg,errs
async def title(pg):
  await pg.goto(URL,wait_until='domcontentloaded')
  await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
async def play(pg):
  await pg.click('#bCont')
  await pg.wait_for_function("__G.mode==='play'||__G.mode==='daily'",timeout=30000)
  for i in range(40):# ログインボーナスが出たら受け取る
    if await pg.evaluate("__G.mode==='daily'"):await pg.click('#bDailyOk');break
    await pg.wait_for_timeout(250)
  await pg.wait_for_function("__G.mode==='play'",timeout=20000)
async def main():
  async with async_playwright() as p:
    b,pg,errs=await launch(p)
    await title(pg)
    # タイトル画面：アプリを閉じても、前のセーブ（3,000円）を上書きしない
    await pg.evaluate("__G.S.money=1");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))");await pg.evaluate(HIDE)
    check('タイトル画面ではセーブしない（前のセーブを上書きしない）',await pg.evaluate(SAVED)==3000,[await pg.evaluate("__G.mode"),await pg.evaluate(SAVED)])
    await pg.evaluate("__G.S.money=3000")
    await play(pg)
    # 街のけんか：敵を倒して手に入れたお金は、数秒のうちにセーブされる
    m0=await pg.evaluate("__G.S.money")
    await pg.evaluate("(()=>{const G=__G,P=G.P;const e=G.spawn('yakuza',P.x,P.z+1.5,{look:'yakuza',hp:30,hostile:true,money:1000});G.knockOut(e,0);})()")
    m1=await pg.evaluate("__G.S.money")
    await pg.wait_for_timeout(5000)
    s1=await pg.evaluate(SAVED)
    check('街のけんかで手に入れたお金は、数秒のうちに自動でセーブされる',m1>m0 and s1==m1,[m0,m1,s1])
    # 続けて何人倒しても、セーブは数秒に1回まで（2.5秒ごとにまとめる。前の予定が残らないよう少し待ってから）
    await pg.wait_for_timeout(3000)
    ts=await pg.evaluate("""(async()=>{const G=__G,P=G.P;const t0=performance.now(),ts=[];const ls=localStorage.setItem.bind(localStorage);localStorage.setItem=(k,v)=>{if(k==='nakasu_night_v1')ts.push(performance.now()-t0);ls(k,v);};
      for(let i=0;i<5;i++){const e=G.spawn('yakuza',P.x+i*.3,P.z+1.5,{look:'yakuza',hp:30,hostile:true,money:500});G.knockOut(e,0);await new Promise(r=>setTimeout(r,200));}
      await new Promise(r=>setTimeout(r,5000));localStorage.setItem=ls;return ts;})()""")
    gaps=[b-a for a,b in zip(ts,ts[1:])]
    check('5人続けて倒しても、セーブは数秒に1回まで（5回はしない・間は2.4秒以上）',1<=len(ts)<5 and all(g>=2400 for g in gaps),[round(t) for t in ts])
    # アプリを裏に回した時・ページを閉じる時にセーブされる
    await pg.evaluate("__G.S.money=77777");await pg.evaluate(HIDE)
    check('アプリを裏に回すとセーブされる（visibilitychange）',await pg.evaluate(SAVED)==77777,await pg.evaluate(SAVED))
    await pg.evaluate("__G.S.money=88888");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('ページを閉じる時にセーブされる（pagehide）',await pg.evaluate(SAVED)==88888,await pg.evaluate(SAVED))
    # ほかのタブなどで新しくセーブされていたら、自動セーブでは上書きしない（古いタブを閉じても、新しい進み具合が消えない）
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('nakasu_night_v1'));d.money=424242;d.savedAt=Date.now()+1;localStorage.setItem('nakasu_night_v1',JSON.stringify(d));})()")
    await pg.evaluate("__G.S.money=1");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))");await pg.evaluate(HIDE)
    await pg.evaluate("(()=>{const G=__G,P=G.P;const e=G.spawn('yakuza',P.x,P.z+1.5,{look:'yakuza',hp:30,hostile:true,money:1000});G.knockOut(e,0);})()");await pg.wait_for_timeout(4000)
    check('ほかのタブで新しくセーブされていたら、閉じる時・お金を手に入れた時に上書きしない',await pg.evaluate(SAVED)==424242,await pg.evaluate(SAVED))
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(500);await pg.click('#bSave');await pg.click('#bResume')
    m=await pg.evaluate("__G.S.money")
    check('ポーズの「セーブ」は今までどおり上書きする',await pg.evaluate(SAVED)==m,[m,await pg.evaluate(SAVED)])
    await pg.evaluate("__G.S.money=88888");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('自分でセーブしたあとは、また自動セーブされる',await pg.evaluate(SAVED)==88888,await pg.evaluate(SAVED))
    # 倒れている間はセーブしない（病院でセーブされる）
    sd=await pg.evaluate(SAVED)
    await pg.evaluate("__G.die()");await pg.evaluate("__G.S.money=99999");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))");await pg.evaluate(HIDE)
    check('倒れている間はセーブしない',await pg.evaluate(SAVED)==sd,[await pg.evaluate("__G.mode"),sd,await pg.evaluate(SAVED)])
    await pg.click('#bRevive');await pg.wait_for_function("__G.mode==='play'",timeout=20000)
    hosp=await pg.evaluate(SAVED)
    check('病院で目を覚ますと、治療費を引いた額がセーブされる（これまでと同じ）',hosp==int(99999*.9),hosp)
    # ストーリーの章の途中はセーブしない（章の終わりにセーブされる）
    r=await pg.evaluate("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.on&&m.id==='st');if(!m)return null;G.P.x=m.p.x;G.P.z=m.p.z;G.P._lx=G.P.x;G.P._lz=G.P.z;G.useMarker(m);return m.id})()")
    await pg.wait_for_timeout(1500)
    before=await pg.evaluate(SAVED)
    await pg.evaluate("__G.S.money=55555");await pg.evaluate("window.dispatchEvent(new Event('pagehide'))");await pg.evaluate(HIDE)
    await pg.evaluate("(()=>{const G=__G,P=G.P;const e=G.spawn('yakuza',P.x,P.z+1.5,{look:'yakuza',hp:30,hostile:true,money:1000});G.knockOut(e,0);})()");await pg.wait_for_timeout(4000)
    check('ストーリーの章の途中はセーブしない',r is not None and await pg.evaluate("!!__G.mission") and await pg.evaluate(SAVED)==before,[r,await pg.evaluate("!!__G.mission"),before,await pg.evaluate(SAVED)])
    # 読み込み直すと、セーブしたお金で始まる
    await pg.evaluate("__G.S.money=12345")
    await pg.reload(wait_until='domcontentloaded');await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
    await play(pg)
    check('読み込み直すと、最後にセーブしたお金で始まる',await pg.evaluate("__G.S.money")==before,[await pg.evaluate("__G.S.money"),before])
    check('ページのエラーなし',not errs,errs)
    await b.close()
    # ④ タブのアイコン
    b,pg,errs=await launch(p)
    bad=[]
    pg.on('console',lambda m:bad.append(m.text) if m.type=='error' and '404' in m.text else None)
    for page in ['index.html','about.html']:
      await pg.goto(BASE+page,wait_until='domcontentloaded')
      href=await pg.evaluate("(()=>{const l=document.querySelector('link[rel~=\"icon\"]');return l?l.href:null})()")
      ok=False
      if href:
        r=await pg.request.get(href);ok=r.ok and (r.headers.get('content-type','').startswith('image/'))
      check(f'{page}：タブのアイコンがあり、絵が読める',href and ok,href)
    await pg.wait_for_timeout(1500)
    check('ページを開いても「見つからない（404）」が出ない（/favicon.ico を探しに行かない）',not bad,bad)
    await b.close()
  ok=sum(1 for _,c in R if c);print(f'{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
