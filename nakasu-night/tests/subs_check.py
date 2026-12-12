# サブストーリーのテスト（2026年12月1日に足した8本）と、居酒屋・コンビニの店内。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# 各サブストーリーを水色の「？」から始め、会話・選択・タイミング・敵・目的地・逃げる車を自動で進めて、最後まで終わる（S.subs に記録され、印が消える）ことを確かめる。
import asyncio, os, json, sys, time
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'story_3_15.py'),encoding='utf-8').read().replace('asyncio.run(main())','')
ns={'__file__':os.path.join(HERE,'story_3_15.py')};exec(compile(src,'st','exec'),ns)
JS=ns['JS'];URL=ns['URL']
SAVE=json.dumps({'v':2,'money':100000,'ch':3,'subs':{},'maxhp':200})
INIT=("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
      "localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
NEW=['maigo','yatai2','busker','wallet','bike','aori','sagi','minato']
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':420,'height':820});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    E=pg.evaluate
    await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
    await pg.click('#bCont')
    for i in range(200):
      if await E("__G.mode==='play'||__G.mode==='daily'"):break
      await pg.wait_for_timeout(100)
    await E("__G.R.render=()=>{}")
    st=await E("(()=>{const G=__G;G.refreshMarkers();return G.markers.filter(m=>m.k==='sub').map(m=>[m.id,m.on,G.walkable(m.p.x,m.p.z)])})()")
    ids=[x[0] for x in st]
    check('新しいサブストーリーの「？」が8つ出て、どれも歩ける場所にある',all(k in ids for k in NEW) and all(x[1] and x[2] for x in st if x[0] in NEW),st)
    for sid in NEW:
      for i in range(60):
        s=await E(JS)
        if s=='idle' and await E("!__G.mission"):break
        await pg.wait_for_timeout(100)
      await E(f"(()=>{{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='{sid}');G.P.x=m.p.x;G.P.z=m.p.z;G.P.y=0;G.useMarker(m);return 1}})()")
      t0=time.time();title=await E("__G.S.mt||''")
      while time.time()-t0<150:
        await E(JS)
        if await E(f"!!__G.S.subs['{sid}']&&!__G.mission"):break
        await pg.wait_for_timeout(110)
      done=await E(f"!!__G.S.subs['{sid}']");on=await E(f"(()=>{{__G.refreshMarkers();return __G.markers.find(m=>m.id==='{sid}').on}})()")
      check(f'サブストーリー「{title.replace("サブストーリー　","")}」が最後まで進み、「？」が消える',done and not on,'%.0fs'%(time.time()-t0))
    # コンビニ：外の印で入り、レジで買い、出る
    r=await E("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='conv'&&m.on);G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);return m.label})()")
    await pg.wait_for_timeout(1300)
    inr=await E("__G.S.room===__G.ROOMS.conv")
    await E("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='cv_buy'&&m.on);G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);return 1})()")
    m0=await E("__G.S.money");await E("(()=>{const b=[...document.querySelectorAll('#shopitems button')][0];b&&b.click();return 1})()");m1=await E("__G.S.money")
    await E("(()=>{document.getElementById('bShopClose').click();return 1})()")
    await E("(()=>{const G=__G;const m=G.markers.find(m=>m.id==='cv_exit'&&m.on);G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);return 1})()");await pg.wait_for_timeout(1300)
    for i in range(20):
      if await E("__G.mode")=='daily':await E("(()=>{document.getElementById('bDailyOk').click();return 1})()")
      await pg.wait_for_timeout(50)
    out=await E("[__G.S.room,__G.walkable(__G.P.x,__G.P.z),__G.mode]")
    check('ヨカマートに入り、レジで買って、出る（出た所は店の前）',r=='入る' and inr and m1<m0 and out[0] is None and out[1] and out[2]=='play',(r,inr,m0-m1,out))
    # 居酒屋：客が席に座っている
    await E("(()=>{__G.enterVenue('izakaya');return 1})()");await pg.wait_for_timeout(1300)
    g=await E("(()=>{const G=__G;const gs=G.actors.filter(a=>a.guest);return [gs.length,gs.filter(a=>a.seat).length,gs.every(a=>!G.BLD.some(b=>a.x>b.x0+.05&&a.x<b.x1-.05&&a.z>b.z0+.05&&a.z<b.z1-.05&&b.h>1.2))]})()")
    check('居酒屋 ほたる：客はみんな席に座っている（壁や棚の中にいない）',g[0]>=5 and g[1]==g[0] and g[2],g)
    check('ページのエラーなし',not errs,errs[:3])
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
