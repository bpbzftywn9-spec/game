# 天神地下街のテスト（2026年12月12日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「天神地下街の入り口から天神地下街の中に入れるようにしてください。地下街も実際の地理に基づいて設計して内装も実際の天神地下街に限りなく近い見た目を意識して作って。」
# - 渡辺通りの両側の入口（西1〜西12・東1〜東12・南・天神駅 西口）から入れる。入った出口のそばの地下に立つ
# - 入口の箱がビルや前からある物と重ならない。入口の前と出た所がビルの中にならない
# - 北の1番街から南の12番街まで歩いて通れる。店の正面・真ん中の店の列・出口の階段・改札の先には入れない
# - 出口の印（近くの分だけ見える）から、その出口の地上へ出る
# - 売り場の印（6店）が使える。歩く人は通りだけを歩き、遠くへ行ったら近くへ出しなおされる
# - からくり時計が30分ごとに動く。中で重くならない。出ると霧が元に戻る。入りなおしても人が増え続けない
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
HELP=r"""(()=>{const G=__G;
  window.__norender=on=>{const R=G.R;if(on){if(!R.__r){R.__r=R.render;R.render=()=>{};}}else if(R.__r){R.render=R.__r;R.__r=null;}};
  window.__walk=(x,z,maxT)=>{const P=G.P,r=G.S.room;G.setYaw(0);let t=0;const tx=r.cx+x,tz=r.cz+z;while(t<(maxT||10)){const dx=tx-P.x,dz=tz-P.z,d=Math.hypot(dx,dz);if(d<.2)break;G.stick.x=-dx/d;G.stick.y=dz/d;__step(33);t+=.033;}
    G.stick.x=0;G.stick.y=0;__step(33);return +Math.hypot(tx-P.x,tz-P.z).toFixed(2);};
  window.__path=(pts,maxT)=>{let d=0;for(const [x,z] of pts)d=__walk(x,z,maxT||12);return d;};
  window.__pos=()=>{const P=G.P,r=G.S.room;return r?[+(P.x-r.cx).toFixed(2),+(P.z-r.cz).toFixed(2)]:[+P.x.toFixed(2),+P.z.toFixed(2)];};
  window.__put=(x,z)=>{const P=G.P,r=G.S.room;P.x=r.cx+x;P.z=r.cz+z;P._lx=P.x;P._lz=P.z;__step(33);};
  return 1})()"""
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
      if n>=30:await pg.wait_for_timeout(900);await E('__step(33)')  # 入る・出るときの暗転は本当の時間で 0.76 秒
    await pg.goto(URL,wait_until='domcontentloaded')
    for i in range(1200):
      if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await E("document.getElementById('bCont').click()")
    for i in range(600):
      if await E("__G.mode==='play'"):break
      await E('__step(50)')
    await E(HELP)
    await E("__norender(1)")
    for i in range(200):
      await E('__step(33)')
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    fog0=await E("[__G.scene?__G.scene.fog.density:null]")
    # --- 1. 街の入口
    r=await E("""(()=>{const G=__G,B=G.BLD,E=G.CHIKA_EXITS,ds=G.SHOPDOORS.filter(d=>d.cat==='chika');
      const boxes=E.filter(e=>e.nw&&!e.inWall).map(e=>B.find(b=>Math.abs((b.x0+b.x1)/2-e.wx)<.01&&Math.abs((b.z0+b.z1)/2-e.wz)<.01&&b.h===2.85));
      const ov=boxes.map((q,i)=>q?B.filter(b=>b!==q&&b.x1>q.x0&&b.x0<q.x1&&b.z1>q.z0&&b.z0<q.z1).length:-1);
      const bad=E.filter(e=>G.inBld(e.door.x,e.door.z,.3)).map(e=>e.nm);
      const road=E.filter(e=>e.side!==0&&!(e.door.x<-118||e.door.x>-102)).map(e=>e.nm);
      return {n:E.length,doors:ds.length,boxes:boxes.filter(Boolean).length,ov:ov.filter(v=>v!==0),bad,road,inWall:E.filter(e=>e.inWall).map(e=>e.nm)}})()""")
    check('出口は24（西1〜12・東1〜12の地上の口、南、天神駅 西口）で、どれにも街の入口がある',r['n']==24 and r['doors']==24,r)
    check('新しい入口の箱がビルなどと重ならない。入口の前がビルの中でも車道でもない',not r['ov'] and not r['bad'] and not r['road'],r)
    # --- 2. 入口から入る（いくつかの入口で）
    res=[]
    for nm in ['西3','東3','西1','東12','南','天神駅 西口','西7']:
      await E("(nm=>{const G=__G,d=G.SHOPDOORS.find(d=>d.cat==='chika'&&d.ex.nm===nm);G.P.x=d.x+Math.sin(d.ry)*.4;G.P.z=d.z+Math.cos(d.ry)*.4;G.P.a=d.ry+Math.PI;G.P._lx=G.P.x;G.P._lz=G.P.z;__step(33);G.enterShopDoor(d);return 1})(%s)"%json.dumps(nm));await step(40,40)
      st=await E("(nm=>{const G=__G,r=G.S.room,e=G.CHIKA_EXITS.find(e=>e.nm===nm);return [nm,r&&r.style,__pos(),[e.ix,e.iz2],G.mode,+(G.scene?G.scene.fog.density:0).toFixed(3)]})(%s)"%json.dumps(nm))
      res.append(st)
      await E("__G.exitRoom()");await step(30,40)
    check('入口から入ると天神地下街の中の、その出口のそばに立つ',all(x[1]=='chika' and abs(x[2][0]-x[3][0])<.6 and abs(x[2][1]-x[3][1])<.6 and x[4]=='play' for x in res),res)
    check('地下街の中は霧が濃く、出ると元に戻る',all(x[5]==0.026 for x in res) and await E("__G.scene?+__G.scene.fog.density.toFixed(4):null")==round(fog0[0],4) if fog0[0] else True,(res[0][5],fog0))
    async def enter(nm):
      await E("(nm=>{const G=__G,d=G.SHOPDOORS.find(d=>d.cat==='chika'&&d.ex.nm===nm);G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})(%s)"%json.dumps(nm));await step(40,40)
    await enter('西1')
    # --- 3. 北の端から南の端まで歩く（西の通り・東の通り）
    r=await E("""(()=>{const out=[];__put(-5.6,-137);out.push(__walk(-5.6,100,70));out.push(__pos());__put(5.6,98);out.push(__walk(5.6,-138,70));out.push(__pos());return out})()""")
    check('西の通りを1番街から12番街まで、東の通りを12番街から1番街まで歩いて通れる',r[0]<.5 and r[2]<.5,r)
    # --- 4. 通り抜けられない所
    r=await E("""(()=>{const o={};__put(-5.6,-50);__walk(-13,-50,4);o.westShop=__pos();__put(-5.6,-50);__walk(2,-50,4);o.center=__pos();
      __put(5.6,-50);__walk(13,-50,4);o.eastShop=__pos();__put(-5.6,-86);__walk(-13,-86,4);o.stair=__pos();
      __put(-6,-100);__walk(-21,-100,6);o.gate=__pos();__put(6,94);__walk(21,94,6);o.gateS=__pos();__put(0,-140);__walk(0,-150,3);o.north=__pos();__put(0,101);__walk(0,110,3);o.south=__pos();
      __put(-16.6,-102.8);__walk(-16.6,-110,4);o.concourse=__pos();return o})()""")
    ok=r['westShop'][0]>-8.45 and r['center'][0]<-2.9 and r['eastShop'][0]<8.45 and r['stair'][0]>-8.85 and r['gate'][0]>-19.3 and r['gateS'][0]<19.3 and r['north'][1]>-142.1 and r['south'][1]<104.1 and r['concourse'][1]>-104.35
    check('店の正面・真ん中の店の列・出口の階段・改札の先・端の壁・西口の階段の先へは入れない',ok,r)
    # --- 5. 出口の印
    r=await E("""(()=>{const G=__G,ms=G.markers.filter(m=>m.chika);__put(-5.6,-50);__step(33);__step(33);
      const on=ms.filter(m=>m.on).length,vis=ms.filter(m=>m.sp.visible).map(m=>m.chika.nm),far=ms.filter(m=>m.sp.visible&&Math.abs(m.p.z-G.P.z)>46).length;return {n:ms.length,on,vis,far}})()""")
    check('出口の印が24あり、近くの分だけ見える',r['n']==24 and r['on']==24 and 3<=len(r['vis'])<=14 and r['far']==0,r)
    out=await E("""(()=>{const G=__G,m=G.markers.find(m=>m.chika&&m.chika.nm==='東7');__put(m.p.x-G.S.room.cx-1,m.p.z-G.S.room.cz);const P=G.P;
      const near=Math.hypot(m.p.x-P.x,m.p.z-P.z);G.useMarker(m);return +near.toFixed(2)})()""")
    await step(30,40)
    st=await E("(()=>{const G=__G,e=G.CHIKA_EXITS.find(e=>e.nm==='東7');return [G.S.room,G.mode,+G.P.x.toFixed(2),+G.P.z.toFixed(2),+Math.hypot(G.P.x-e.out.x,G.P.z-e.out.z).toFixed(2)]})()")
    check('出口の印（東7）から、東7の地上へ出る',out<2.6 and st[0] is None and st[1]=='play' and st[4]<1.0,(out,st))
    # --- 6. 売り場の印
    await enter('西3')
    res=await E("""(()=>{const G=__G,out=[];for(const m of G.markers.filter(m=>m.chb)){const r=G.S.room;__put(m.p.x-r.cx,m.p.z-r.cz);__step(33);
        const near=G.markers.filter(k=>k.on&&k.sp.visible&&Math.hypot(k.p.x-G.P.x,k.p.z-G.P.z)<2.6).map(k=>k.id);
        G.useMarker(m);const md=G.mode;const bc=document.getElementById('bShopClose');if(bc&&bc.offsetParent)bc.click();const pc=document.getElementById('bPremClose');if(G.mode!=='play'&&pc&&pc.offsetParent)pc.click();__step(33);
        out.push([m.chb.nm,m.chb.cat,near.includes(m.id),md,G.mode]);}return out})()""")
    check('売り場の印（6店）に近づけて、メニューが開いて閉じられる',len(res)==6 and all(x[2] and x[3]!='play' and x[4]=='play' for x in res),res)
    # --- 7. 歩く人
    r=await E("""(()=>{const G=__G,r=G.S.room;__put(-5.6,-40);const sh=r.shop,s0=sh.map(a=>[a.x,a.z]);let bad=[];const far=sh.map(()=>0);
      const inCol=a=>{for(const b of r.cols)if(a.x>b.x0+.05&&a.x<b.x1-.05&&a.z>b.z0+.05&&a.z<b.z1-.05)return b;return null;};
      for(let k=0;k<600;k++){__step(33);sh.forEach((a,i)=>{far[i]=Math.max(far[i],Math.hypot(a.x-s0[i][0],a.z-s0[i][1]));const x=a.x-r.cx,z=a.z-r.cz;if(inCol(a)||Math.abs(x)>8.8||z<-142||z>104)bad.push([+x.toFixed(1),+z.toFixed(1)]);});}
      const nearBefore=sh.filter(a=>Math.abs(a.z-G.P.z)<52).length;__put(5.6,60);for(let k=0;k<70;k++)__step(33);const nearAfter=sh.filter(a=>Math.abs(a.z-G.P.z)<52).length;
      return {n:sh.length,staff:r.staff.length,moved:far.filter(f=>f>3).length,nbad:bad.length,bad:bad.slice(0,5),nearBefore,nearAfter}})()""")
    check('歩く人が10人以上いて、ほとんどが歩き回る（20秒で3m以上）',r['n']>=10 and r['moved']>=r['n']-3 and r['staff']>=6,r)
    check('歩く人は通りだけを歩き、店の中や壁の中に入らない',r['nbad']==0,r)
    check('主人公が遠くへ行くと、歩く人がその近くへ出しなおされる',r['nearAfter']>=r['n']-2,r)
    # --- 8. からくり時計
    r=await E("""(()=>{const G=__G,r=G.S.room,c=r.clock;__put(-4,-108);G.S.clock=20*60+5;c.slot=Math.floor(G.S.clock/30)+1;for(let k=0;k<60;k++)__step(33);
      const d=c.doors.map(d=>+Math.abs(d.position.x).toFixed(2));const o=[+c.show.toFixed(1),c.stage.visible,d,+c.stage.position.y.toFixed(2)];for(let k=0;k<300;k++)__step(33);o.push(c.show<=0,c.stage.visible);return o})()""")
    check('からくり時計：30分ごとに扉が開いて人形の舞台がおり、終わるとしまう',5<r[0]<8.5 and r[1] and min(r[2])>.8 and r[3]<2.8 and r[4] and not r[5],r)
    # --- 9. 重さ
    await E("__norender(0)")
    rnd=await E("""(()=>{const G=__G,r=G.S.room,P=G.P,o=[];for(const [x,z,a] of [[-5.6,-60,0],[-4,-112,0],[5.6,70,0],[-7,-86,Math.PI/2]]){P.x=r.cx+x;P.z=r.cz+z;P.a=a;P._lx=P.x;P._lz=P.z;G.setYaw(a);
      const I=G.R.info;I.autoReset=false;__step(33);__step(33);I.reset();__step(33);o.push({calls:I.render.calls,tris:I.render.triangles});I.autoReset=true;}return o})()""")
    check('中で重くならない（描く回数400回以下・三角形90万以下）',all(x['calls']<=400 and x['tris']<=900000 for x in rnd),rnd)
    await E("__norender(1)")
    # --- 10. 入りなおしても人が増え続けない
    CNT="(()=>{const r=__G.ROOMS.chika;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<40&&Math.abs(a.z-r.cz)<160).length})()"
    n1=await E(CNT)
    await E("__G.exitRoom()");await step(30,40)
    await enter('東3');n2=await E(CNT)
    await E("__G.exitRoom()");await step(30,40)
    await enter('南');n3=await E(CNT)
    check('もう一度入っても中の人が増え続けない',n3<=n2+2 and n2<=n1+3,(n1,n2,n3))
    await E("__G.exitRoom()");await step(30,40)
    st=await E("[__G.S.room,__G.mode]")
    fe=await E("window.__ferr||[]")
    check('出たあとふつうに遊べる・ページのエラーなし',st[0] is None and st[1]=='play' and not errs and not fe,(st,errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
