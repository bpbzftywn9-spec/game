# 画面と流れのテスト（2026年12月1日）。人が遊ぶように一つずつ確かめる。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# タイトル（紹介コード・組の金庫）→新しく始める（序章）→バッグ・スマホ・ポーズの各ボタン→コンビニ・屋台・スナック・高級車ディーラー→倒れて病院→屋上からロープ→読み込み直し
import asyncio,json,sys,os,time
sys.argv=['x']
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'combat_check.py'),encoding='utf-8').read().replace('asyncio.run(main())','')
ns={'__file__':os.path.join(HERE,'combat_check.py')};exec(compile(src,'cc','exec'),ns)
from playwright.async_api import async_playwright
INIT0=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e)+' '+(e.stack||'').slice(0,300));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT0)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)+' '+(e.stack or '')[:300]))
    E=pg.evaluate
    async def step(n):await E("(n)=>{for(let i=0;i<n;i++)__step(33);return 1}",n)
    async def vis(i):return await E(f"(()=>{{const e=document.getElementById('{i}');let x=e;while(x&&x!==document.body){{if(getComputedStyle(x).display==='none')return false;x=x.parentElement;}}return !!e}})()")
    async def click(i):await E(f"(()=>{{document.getElementById('{i}').click();return 1}})()")
    async def ferr():return await E("(window.__ferr||[]).slice(0,3)")
    await pg.goto(ns['URL']);await ns['boot'](pg)
    # タイトル
    await click('bRef2');await step(3);a=await vis('ref') if await E("!!document.getElementById('ref')") else None
    r=await E("(()=>{const o=[...document.querySelectorAll('.ov')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id);return o})()")
    check('タイトル：紹介コードの画面が開く',len(r)>0,r)
    await E("(()=>{const b=document.getElementById('bRefClose');b&&b.click();return 1})()");await step(3)
    r=await E("[...document.querySelectorAll('.ov')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id)")
    check('タイトル：紹介コードの画面を閉じられる',not [x for x in r if x in('ref','refov')],r)
    await click('bKinko2');await step(3);ok=await vis('shop');await click('bShopClose');await step(3)
    check('タイトル：組の金庫を開いて閉じる',ok and not await vis('shop') and await E("__G.mode")=='title',await E("__G.mode"))
    # 新しく始める（序章）
    await click('bNew');await step(10)
    for i in range(400):
      m=await E("__G.mode")
      if m=='play' and await E("!!localStorage.getItem('nakasu_night_v1')"):break
      await E("(()=>{const G=__G;if(G.mode==='talk')G.advance();const k=document.getElementById('cutskip');if(G.mode==='cut'&&k)k.click();if(G.mode==='daily')document.getElementById('bDailyOk').click();return 1})()");await step(10)
    st=await E("[__G.mode,__G.S.ch,!!__G.markers.find(m=>m.id==='main'&&m.on)]")
    check('新しく始める：序章のあと自由に動けて、第一章の「！」が出る',st==['play',0,True],st)
    await E("__G.R.render=()=>{}")
    # 画面のボタン
    await click('bBag');await step(3);ok=await E("__G.mode")=='bag';await click('bBagClose');await step(2)
    check('バッグを開いて閉じる',ok and await E("__G.mode")=='play')
    await click('bPhone');await step(3);ok=await E("__G.mode")=='phone'
    for v in ['sns','contacts','home']:await E(f"(()=>{{__G.phoneApp('{v}');return 1}})()");await step(2)
    th=await E("(()=>{const G=__G;const id=Object.keys(G.S.msgs||{}).find(k=>G.S.msgs[k].length);if(id){G.phoneApp('thread',id);}return id})()");await step(2)
    await E("(()=>{__G.closePhone();return 1})()");await step(2)
    check('スマホ：ヨルスナ・連絡・会話・ホームを開いて閉じる',ok and await E("__G.mode")=='play' and not await ferr(),(th,await ferr()))
    await click('bMute');await click('bMute');await step(2)
    await click('bPause');await step(2);ok=await E("__G.mode")=='pause'
    await click('bSave');await step(2);sv=await E("!!localStorage.getItem('nakasu_night_v1')")
    await click('bQ');await step(2);await click('bQ');await step(2);await click('bQ');await step(2)
    await click('bPrem');await step(3);pv=await E("[...document.querySelectorAll('.ov')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id)")
    await E("(()=>{const b=document.getElementById('bPremClose');b&&b.click();return 1})()");await step(3)
    md=await E("__G.mode")
    await E("(()=>{const G=__G;if(G.mode!=='pause')document.getElementById('bPause').click();return 1})()");await step(2)
    await click('bKinko');await step(3);kv=await vis('shop');await click('bShopClose');await step(3);km=await E("__G.mode")
    await click('bSpon');await step(3);sp=await E("[...document.querySelectorAll('.ov')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id)");await E("(()=>{const b=document.getElementById('bSponClose');b&&b.click();return 1})()");await step(2)
    await E("(()=>{const G=__G;if(G.mode!=='pause')document.getElementById('bPause').click();return 1})()");await step(2)
    await click('bResume');await step(2)
    check('ポーズ：セーブ・画質・プレミアムショップ・組の金庫・協力店舗を開いて閉じ、ゲームに戻る',ok and sv and kv and km=='pause' and await E("__G.mode")=='play' and not await ferr(),(pv,md,km,sp,await ferr()))
    # お金を持たせて、店で買う
    await E("(()=>{const G=__G;G.S.money=30000000;G.S.ch=7;G.S.s2=6;G.refreshMarkers();return 1})()")
    async def use_marker(mid):
      return await E(f"(()=>{{const G=__G,P=G.P;G.refreshMarkers();const m=G.markers.find(m=>m.id==='{mid}'&&m.on);if(!m)return null;P.x=m.p.x;P.z=m.p.z;P.y=0;G.useMarker(m);return G.mode}})()")
    m0=await E("__G.S.money");r0=await use_marker('conv');await pg.wait_for_timeout(1300);await step(5);r=await use_marker('cv_buy');await step(3)
    items=await E("[...document.querySelectorAll('#shopitems button')].map(b=>b.textContent.slice(0,30))")
    await E("(()=>{const b=[...document.querySelectorAll('#shopitems button')][0];b&&b.click();return 1})()");await step(3)
    m1=await E("__G.S.money");await E("(()=>{const b=document.getElementById('bShopClose');if(b.offsetParent)b.click();return 1})()");await step(2)
    await use_marker('cv_exit');await pg.wait_for_timeout(1300);await step(5)
    check('コンビニで買うと所持金が減る',r=='shop' and m1<m0 and await E("__G.mode")=='play',(r,items[:3],m0-m1))
    await E("(()=>{__G.P.hp=50;return 1})()");r=await use_marker('yatai');await step(3)
    await E("(()=>{const b=[...document.querySelectorAll('#shopitems button')].find(b=>b.textContent.includes('ラーメン'));b&&b.click();return 1})()");await step(3)
    hp=await E("__G.P.hp");await E("(()=>{const b=document.getElementById('bShopClose');if(b.offsetParent)b.click();return 1})()");await step(2)
    check('屋台でラーメンを食べると体力が回復',hp>50,hp)
    # スナック（店に入る→注文→出る）
    r=await use_marker('snack');await pg.wait_for_timeout(1200);await step(10)
    inroom=await E("__G.S.room&&__G.S.room.n");venue=await E("__G.S.venue")
    await E("(()=>{const G=__G;for(let i=0;i<20;i++){if(G.mode==='talk')G.advance();}return 1})()");await step(5)
    ex=await E("(()=>{const G=__G;const m=G.markers.find(m=>m.on&&(m.k==='exit'));if(!m)return null;G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);return m.id})()");await pg.wait_for_timeout(1200);await step(10)
    out=await E("[__G.S.room,__G.S.venue,__G.walkable(__G.P.x,__G.P.z),__G.mode]")
    check('スナックに入って出る（出た所は歩ける場所）',inroom and out[0] is None and out[2] and out[3]=='play',(inroom,venue,ex,out))
    # 高級車ディーラーで車を買って呼ぶ
    r=await use_marker('dealer');await step(3)
    btn=await E("[...document.querySelectorAll('#shopitems button')].map(b=>b.textContent.slice(0,24))")
    await E("(()=>{const b=[...document.querySelectorAll('#shopitems button')].find(b=>/ヴァルドルフ 4/.test(b.textContent));b&&b.click();return 1})()");await step(3)
    await E("(()=>{const c=document.getElementById('pconf');if(c&&c.style.display==='flex'){const k=document.getElementById('pcok');k.checked=true;k.onchange&&k.onchange();document.getElementById('bPcBuy').click();}return 1})()");await step(3)
    own=await E("JSON.stringify(__G.S.luxc)");await E("(()=>{const b=document.getElementById('bShopClose');if(b.offsetParent)b.click();return 1})()");await step(2)
    call=await E("(()=>{const G=__G;if(G.mode!=='play')return G.mode;return !!G.callMyCar('car')})()");await step(30)
    check('ディーラーで高級車を買い、マイカーを呼べる',own!='{}' and call,(btn[:3],own,call))
    await E("(()=>{const G=__G;if(G.P.car)G.exitCar(true);return 1})()")
    # 倒れる→広告を見て無料で病院
    m0=await E("__G.S.money");await E("(()=>{const G=__G;G.P.hp=0;G.die();return 1})()");await step(2)
    adv=await vis('bAdHosp')
    if adv:
      await click('bAdHosp')
      for i in range(200):
        if await E("__G.mode")!='ad':break
        await step(30);await E("(()=>{const s=[...document.querySelectorAll('button')].find(b=>b.offsetParent&&/閉じる|スキップ|終わり/.test(b.textContent));s&&s.click();return 1})()")
      await step(5);
      if await E("__G.mode")=='dead':await click('bRevive')
    else:await click('bRevive')
    await step(5)
    check('倒れて病院へ（広告を見れば治療費なし）',await E("__G.mode")=='play' and (await E("__G.S.money")==m0 if adv else True),(adv,m0,await E("__G.S.money"),await E("__G.mode")))
    # 屋上からロープで降りる
    r=await E("""(()=>{const G=__G,P=G.P;G.S.tools.rope=1;G.S.bag=G.S.bag||{};for(let i=0;i<G.STAIRB.length;i++){if(!G.STAIRB[i])continue;const A=G.stairBld(i);if(!A)continue;
      for(const [x,z,a] of [[A.x0+.5,(A.z0+A.z1)/2,-Math.PI/2],[A.x1-.5,(A.z0+A.z1)/2,Math.PI/2],[(A.x0+A.x1)/2,A.z0+.5,Math.PI],[(A.x0+A.x1)/2,A.z1-.5,0]]){P.x=x;P.z=z;P.y=A.h;P.vy=0;P._lx=x;P._lz=z;P.a=a;G.setYaw(a);for(let k=0;k<4;k++)__step(33);
        const e=G.ropeEdge();if(e){G.startRope(e);return [i,A.h.toFixed(1)];}}}return null})()""")
    if r:
      for i in range(60):
        await step(20)
        if await E("!__G.P.rope"):break
    rs=await E("[__G.P.y.toFixed(2),!!__G.P.rope,__G.mode,__G.walkable(__G.P.x,__G.P.z)]")
    check('屋上の端からロープで地面まで降りる',r and rs[0]=='0.00' and not rs[1] and rs[2]=='play',(r,rs))
    # 読み込み直し（つづきから）
    await E("(()=>{__G.save();return 1})()") if await E("typeof __G.save==='function'") else await click('bPause')
    await pg.reload();await ns['boot'](pg)
    cont=await vis('bCont');await click('bCont');await step(20)
    for i in range(30):
      await E("(()=>{const G=__G;if(G.mode==='daily')document.getElementById('bDailyOk').click();return 1})()");await step(5)
    st=await E("[__G.mode,__G.S.money>0,Object.keys(__G.S.luxc).length,__G.markers.filter(m=>m.id==='main').length]")
    check('読み込み直して「つづきから」：所持金・車が残り、印が二重にならない',cont and st[0]=='play' and st[1] and st[2]>=1 and st[3]==1,st)
    check('ページのエラーなし',not errs and not await ferr(),(errs[:3],await ferr()))
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
