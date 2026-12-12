# 天神の百貨店の中のテスト（2026年12月11日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「百貨店の内装をもっと充実させて欲しい。」で、天神の百貨店だけ専用の部屋（ROOMS.dept）にした。
# - 天神の百貨店に入ると百貨店の部屋、ほかの2つの商業施設はこれまでどおりのモールの部屋
# - 売り場の印（9つ）と出口が出て、どれも近づいて使える（メニューが開いて閉じられる）。刀剣は第二部で開店するまで出ない
# - 買い物客は歩き回り、化粧品カウンターや柱・ツリーの中に入らない。店の人は動かない
# - 主人公は化粧品カウンターや柱を通り抜けられない
# - 出口から外へ出られる。もう一度入っても人が増え続けない
# - 中で重くならない（描く回数と三角形の数）
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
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
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    # --- 1. 3つの商業施設の入口：天神の百貨店だけ百貨店の部屋
    styles=[]
    for i in range(await E("__G.MALLDOORS.length")):
      await E("(i=>{const G=__G,d=G.MALLDOORS[i];G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})(%d)"%i);await step(40,40)
      styles.append(await E("(i=>[__G.MALLDOORS[i].nm,__G.S.room&&__G.S.room.style])(%d)"%i))
      await E("__G.exitRoom()");await step(30,40)
    dept=[s for s in styles if s[1]=='dept'];mall=[s for s in styles if s[1]=='mall']
    canal=[s for s in styles if s[1]=='canal']  # 運河沿いのモールは2026年12月12日から5階建ての部屋（canal_check.py）
    check('天神の百貨店は百貨店の部屋、運河沿いのモールは5階建て、ほかの商業施設はモールの部屋のまま',len(dept)==1 and dept[0][0]=='天神の百貨店' and len(canal)==1 and canal[0][0]=='運河沿いのショッピングモール' and len(mall)==len(styles)-2,styles)
    async def enter():
      await E("(()=>{const G=__G,d=G.MALLDOORS.find(d=>d.nm==='天神の百貨店');G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})()");await step(40,40)
    await enter()
    # --- 2. 印
    mk=await E("__G.markers.filter(m=>m.on).map(m=>[m.id,m.label])")
    ids=[m[0] for m in mk]
    katana=await E("__G.katanaOpen()")
    want=8+(1 if katana else 0)
    check('売り場の印と出口が出る（ほかの場所の印は出ない）',sum(1 for i in ids if i.startswith('db_'))==want and 'gx_dept' in ids and len(ids)==want+1,(katana,mk))
    # --- 3. 印まで歩いて行けて、メニューが開いて閉じられる
    res=[]
    for mid,lab in mk:
      if mid=='gx_dept':continue
      r=await E("""(id=>{const G=__G,P=G.P,r=G.S.room,m=G.markers.find(m=>m.id===id);
        P.x=r.cx;P.z=r.cz-r.d/2+1.6;P._lx=P.x;P._lz=P.z;
        /* 印のまわりで主人公が立てる場所があるか（カウンターや壁の中ではない） */
        let ok=0;for(let k=0;k<16&&!ok;k++){const a=k/16*Math.PI*2,x=m.p.x+Math.sin(a)*1.4,z=m.p.z+Math.cos(a)*1.4;
          if(!G.BLD.some(b=>x>b.x0-.42&&x<b.x1+.42&&z>b.z0-.42&&z<b.z1+.42)&&Math.abs(x-r.cx)<r.w/2-.5&&Math.abs(z-r.cz)<r.d/2-.5)ok=1;}
        G.useMarker(m);return [ok,G.mode]})('%s')"""%mid)
      await step(3)
      shop=await E("__G.mode")
      await E("(()=>{const b=document.getElementById('bShopClose');if(b&&b.offsetParent)b.click();const p=document.getElementById('bPremClose');if(__G.mode!=='play'&&p&&p.offsetParent)p.click();return 1})()");await step(3)
      res.append((lab,r[0],shop,await E("__G.mode")))
    check('どの売り場の印にも近づける（カウンターや壁に埋まっていない）',all(x[1] for x in res),res)
    check('どの売り場もメニューが開いて閉じられる',all(x[2]!='play' and x[3]=='play' for x in res),res)
    # --- 4. 買い物客は歩き、店の人は動かない。どちらもカウンターや柱の中に入らない
    st=await E("""(()=>{const G=__G,r=G.S.room,P=G.P;P.x=r.cx;P.z=r.cz-r.d/2+1.6;P._lx=P.x;P._lz=P.z;
      const inR=a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2;
      const sh=G.actors.filter(a=>a.type==='ped'&&inR(a)&&!a.npc),np=G.actors.filter(a=>a.npc&&inR(a));
      const s0=sh.map(a=>[a.x,a.z]),n0=np.map(a=>[a.x,a.z]);let inside=0,out=0,far=sh.map(()=>0);
      const blds=G.BLD.filter(b=>b.x0>r.cx-r.w/2-1&&b.x1<r.cx+r.w/2+1&&b.z0>r.cz-r.d/2-1&&b.z1<r.cz+r.d/2+1);
      for(let k=0;k<600;k++){__step(33);sh.forEach((a,i)=>{far[i]=Math.max(far[i],Math.hypot(a.x-s0[i][0],a.z-s0[i][1]));
        if(blds.some(b=>a.x>b.x0+.05&&a.x<b.x1-.05&&a.z>b.z0+.05&&a.z<b.z1-.05))inside++;if(!inR(a)||Math.abs(a.x-r.cx)>r.w/2-.3||Math.abs(a.z-r.cz)>r.d/2-.3)out++;});}
      return {n:sh.length,staff:np.length,moved:far.filter(f=>f>3).length,inside,out,staffMove:+Math.max(0,...np.map((a,i)=>Math.hypot(a.x-n0[i][0],a.z-n0[i][1]))).toFixed(3),blds:blds.length}})()""")
    check('買い物客が6人以上いて、ほとんどが歩き回る（20秒で3m以上）',st['n']>=6 and st['moved']>=st['n']-2,st)
    check('買い物客がカウンター・柱・ツリーの中や壁の外に入らない',st['inside']==0 and st['out']==0,st)
    check('店の人（ビューティーアドバイザー・案内係）がいて動かない',st['staff']>=5 and st['staffMove']<.05,st)
    # --- 5. 主人公は化粧品カウンターを通り抜けられない
    r=await E("""(()=>{const G=__G,P=G.P,r=G.S.room;P.x=r.cx-7.5;P.z=r.cz-11;P._lx=P.x;P._lz=P.z;P.a=0;G.setYaw(0);G.stick.x=0;G.stick.y=1;
      for(let k=0;k<120;k++)__step(33);G.stick.y=0;__step(33);
      const b=G.BLD.find(b=>P.x>b.x0-1&&P.x<b.x1+1&&b.z0>r.cz-9&&b.z0<r.cz-5);return [+(P.z-r.cz).toFixed(2),b?+(b.z0-r.cz).toFixed(2):null]})()""")
    check('主人公は化粧品カウンターの手前で止まる',r[1] is not None and r[0]<r[1],r)
    # --- 6. 重さ（中で1回描く）
    rnd=await E("""(()=>{const G=__G,r=G.S.room,P=G.P;P.x=r.cx;P.z=r.cz-r.d/2+1.6;P.a=0;G.setYaw(0);const I=G.R.info;I.autoReset=false;__step(33);__step(33);I.reset();__step(33);const o={calls:I.render.calls,tris:I.render.triangles};I.autoReset=true;return o})()""")
    check('中で重くならない（描く回数400回以下・三角形90万以下。街は標準画質で約380万）',rnd['calls']<=400 and rnd['tris']<=900000,rnd)
    # --- 7. 出口から出る。もう一度入っても人が増えない
    n1=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2).length})()")
    await E("(()=>{const G=__G,m=G.markers.find(m=>m.id==='gx_dept');G.useMarker(m);return 1})()");await step(40,40)
    out=await E("[__G.S.room,__G.mode,Math.hypot(__G.P.x-__G.MALLDOORS.find(d=>d.nm==='天神の百貨店').x,__G.P.z-__G.MALLDOORS.find(d=>d.nm==='天神の百貨店').z)]")
    check('出口から外へ出る（入った入口の前に戻る）',out[0] is None and out[1]=='play' and out[2]<8,out)
    await enter();await step(10)
    n2=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2).length})()")
    await E("__G.exitRoom()");await step(30,40)
    await enter();await step(10)
    n3=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2).length})()")
    check('もう一度入っても中の人が増え続けない',n3<=n1+1 and n2<=n1+1,(n1,n2,n3))
    fe=await E("window.__ferr||[]")
    check('ページのエラーなし',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
