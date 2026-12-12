# 全体マップのテスト（2026年12月12日、オーナーの指示「右上のマップをタップしたら街全体のマップが表示されてどこに何があるのかわかるようにゲームを修正して」）。
# nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。SHOTS=フォルダ でスクリーンショットを残す。
# - 右上のミニマップをタップすると全体マップが開き、ゲームが止まる。✕・Esc・M で閉じて遊べる状態に戻る
# - 自分の場所が真ん中。エリア名・カジノなどの名所が載る。ドラッグで動き、ボタン・ホイールで拡大縮小（範囲内に収まる）
# - 店やカジノの中から開くと、入口の場所に自分が出る。縦長の画面でも開ける。ページのエラーなし
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SHOTS=os.environ.get('SHOTS','')
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':900,'height':560});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    E=pg.evaluate
    async def step(n,ms=33):
      for i in range(n):await E('__step(%d)'%ms)
    async def shot(name):
      if SHOTS:
        os.makedirs(SHOTS,exist_ok=True);await pg.screenshot(path=os.path.join(SHOTS,name))
    await pg.goto(URL)
    for i in range(1200):
      if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await E("document.getElementById('bCont').click()")
    for i in range(600):
      if await E("__G.mode==='play'"):break
      await E('__step(50)')
    for i in range(200):
      await E('__step(33)')
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;G.P.x=30;G.P.z=-20;return 1})()")
    await step(10)
    bx=await pg.locator('#map').bounding_box()
    await pg.mouse.click(bx['x']+bx['width']/2,bx['y']+bx['height']/2);await step(2)
    r=await E("[__G.mode,__G.FM.open,document.getElementById('fmap').style.display,Math.round(__G.FM.cx),Math.round(__G.FM.cz)]")
    check('右上のミニマップをタップすると全体マップが開き、ゲームが止まる・自分の場所が真ん中',r==['shop',True,'flex',30,-20],r)
    a=await E("__G.fmAreas().map(a=>a.n)")
    check('エリア名がそろう（天神・中洲・博多など）',all(n in a for n in ['天神','中洲','博多','大濠公園','薬院']),a)
    l=await E("__G.fmLandmarks().map(x=>x[1])")
    check('名所・施設が載る（カジノ・病院・百貨店など）',all(n in l for n in ['カジノ LUNA','中央病院','天神の百貨店','BAR YAHMAN','車の店']),len(l))
    t=await E("__G.Casino!==undefined")
    await shot('fullmap.png')
    # ズーム・ドラッグ
    k0=await E("__G.FM.k");await E("document.getElementById('fmIn').click()");k1=await E("__G.FM.k")
    for i in range(20):await E("document.getElementById('fmOut').click()")
    k2=await E("__G.FM.k")
    check('＋で拡大・−で縮小（縮めすぎない）',k1>k0 and abs(k2-0.35)<1e-6,(k0,k1,k2))
    await shot('fullmap_all.png')
    await E("document.getElementById('fmMe').click()")
    c0=await E("[__G.FM.cx,__G.FM.cz]")
    await pg.mouse.move(450,300);await pg.mouse.down();await pg.mouse.move(350,250,steps=5);await pg.mouse.up()
    c1=await E("[__G.FM.cx,__G.FM.cz]")
    check('ドラッグで地図が動く',c1[0]>c0[0]+50 and c1[1]>c0[1]+30,(c0,c1))
    await pg.mouse.move(450,280);await pg.mouse.wheel(0,-300);await step(1)
    k3=await E("__G.FM.k")
    check('ホイールで拡大できる',k3>k2,(k2,k3))
    for _ in range(12):await E("document.getElementById('fmIn').click()")
    await E("document.getElementById('fmMe').click()");await shot('fullmap_zoom.png')
    await E("document.getElementById('fmx').click()")
    r=await E("[__G.mode,__G.FM.open,document.getElementById('fmap').style.display]")
    check('✕で閉じると遊べる状態に戻る',r==['play',False,'none'],r)
    await pg.keyboard.press('KeyM');r1=await E("__G.FM.open");await pg.keyboard.press('Escape');r2=await E("[__G.FM.open,__G.mode]")
    check('PC では M で開き Esc で閉じる',r1 and r2==[False,'play'],(r1,r2))
    # カジノの中から
    await E("(async()=>{const G=__G;await G.enterCasino();return 1})()");await step(40,40)
    await E("__G.openFullMap()");r=await E("[__G.FM.open,Math.round(__G.FM.cx),Math.round(__G.FM.cz),Math.round(__G.CASINO_DOOR.x),Math.round(__G.CASINO_DOOR.z)]")
    check('カジノの中から開くと、入口の場所に自分が出る',r[0] and r[1]==r[3] and r[2]==r[4],r)
    await shot('fullmap_inroom.png')
    await E("__G.closeFullMap()")
    check('閉じるとカジノの中に戻る',await E("[__G.mode,!!__G.S.room]")==['play',True])
    # 縦長
    await pg.set_viewport_size({'width':390,'height':780});await step(3)
    await E("__G.openFullMap()");r=await E("(()=>{const c=document.getElementById('fmc'),x=document.getElementById('fmx').getBoundingClientRect();return [c.clientWidth,c.clientHeight,x.right<=390&&x.top>=0]})()")
    await shot('fullmap_portrait.png')
    check('縦長（390×780）の画面でも全面に開き、閉じるボタンが見える',r==[390,780,True],r)
    await E("__G.closeFullMap()")
    fe=await E("window.__ferr||[]")
    check('ページのエラーなし',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
