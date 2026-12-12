# 人どうしの当たりとガードレールのテスト（2026年12月11日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# - 主人公が通行人の体を通り抜けない（オーナーの指摘「通行人に主人公がすり抜けるように見える」）。立っている人・歩いてくる人・座っている人や店の人（動かない）
# - 通行人どうしも重ならない。けんかでは敵の攻撃がこれまでどおり当たる
# - 道路沿いのガードレールを車が通り抜けない（オーナーの指摘「ガードレールを警察の車がすり抜ける」）。走ってくる車・主人公の車・追ってくるパトカー
# - パトカーは歩道にいる主人公には道路の上まで来て止まり、警官を降ろす。ふつうの車（決まった道を走る）はガードレールに当たらない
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
X0,Z0=-3,52  # 中洲の屋台通りの北（広い歩道）
CLEAR="""(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P)G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL)
    for i in range(1200):
      if await pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await pg.evaluate('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await pg.evaluate("document.getElementById('bCont').click()")
    for i in range(600):
      if await pg.evaluate("__G.mode==='play'"):break
      await pg.evaluate('__step(50)')
    await pg.evaluate("__G.R.render=()=>{}")
    for i in range(220):
      await pg.evaluate('__step(33)')
      if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()")
    # 通行人の数をテストの間だけ止める
    await pg.evaluate("(()=>{window.__mp=__G.managePop;return 1})()")
    await pg.evaluate(CLEAR)
    # --- 1. 主人公が立っている通行人に向かって歩く
    r=await pg.evaluate("""([x,z])=>{const G=__G,P=G.P;P.x=x;P.z=z;P.y=0;P._lx=x;P._lz=z;P.a=0;G.setYaw(0);P.hp=9999;G.S.maxhp=9999;
      const e=G.spawn('ped',x,z+2.2,{look:'salary'});e.stand=true;e.a=Math.PI;G.stick.x=0;G.stick.y=1;let m=9;const ex=e.x,ez=e.z;
      for(let k=0;k<75;k++){__step(33);m=Math.min(m,Math.hypot(P.x-e.x,P.z-e.z));}G.stick.y=0;__step(33);return [+m.toFixed(3),+Math.hypot(e.x-ex,e.z-ez).toFixed(2),+(P.z-z).toFixed(2)]}""",[X0,Z0])
    check('主人公が立っている人にぶつかっても体の中に入らない（いちばん近くて0.5m以上）',r[0]>=.5,r)
    check('ぶつかられた人は横へよける（0.3m以上動くが、前へ押されて行かない：3m以内）',.3<=r[1]<=3,r)
    await pg.evaluate(CLEAR)
    # --- 2. 店や話の相手（npc）は動かない。主人公の方が止まる
    r=await pg.evaluate("""([x,z])=>{const G=__G,P=G.P;P.x=x;P.z=z;P._lx=x;P._lz=z;P.a=0;G.setYaw(0);
      const e=G.spawn('ped',x,z+2.2,{look:'salary',npc:true});const ex=e.x,ez=e.z;G.stick.y=1;let m=9;
      for(let k=0;k<60;k++){__step(33);m=Math.min(m,Math.hypot(P.x-e.x,P.z-e.z));}G.stick.y=0;__step(33);return [+m.toFixed(3),+Math.hypot(e.x-ex,e.z-ez).toFixed(3)]}""",[X0,Z0])
    check('店や話の相手は動かず、主人公が手前で止まる',r[0]>=.5 and r[1]<.01,r)
    await pg.evaluate(CLEAR)
    # --- 3. 歩いてくる通行人は、立っている主人公をよけて通る
    r=await pg.evaluate("""([x,z])=>{const G=__G,P=G.P;P.x=x;P.z=z;P._lx=x;P._lz=z;G.stick.y=0;
      const e=G.spawn('ped',x+.05,z+8,{look:'ol'});e.tgt={x:x,z:z-14};e.t=99;let m=9;
      for(let k=0;k<330;k++){__step(33);m=Math.min(m,Math.hypot(P.x-e.x,P.z-e.z));}return [+m.toFixed(3),+(e.z-z).toFixed(2),+Math.hypot(P.x-x,P.z-z).toFixed(2)]}""",[X0,Z0])
    check('歩いてくる人は主人公をよけて向こう側へ通り抜ける（体に入らない）',r[0]>=.5 and r[1]<-3,r)
    await pg.evaluate(CLEAR)
    # --- 4. 通行人どうし：正面から歩いてきても重ならない
    r=await pg.evaluate("""([x,z])=>{const G=__G,P=G.P;P.x=x+12;P.z=z;P._lx=P.x;P._lz=P.z;
      const a=G.spawn('ped',x,z+6,{look:'salary'}),b=G.spawn('ped',x+.1,z-6,{look:'ol'});a.tgt={x:x,z:z-12};b.tgt={x:x,z:z+12};a.t=b.t=99;let m=9;
      for(let k=0;k<250;k++){__step(33);m=Math.min(m,Math.hypot(a.x-b.x,a.z-b.z));}return [+m.toFixed(3),+(a.z-z).toFixed(1),+(b.z-z).toFixed(1)]}""",[X0,Z0])
    check('通行人どうしも重ならない（0.45m以上）',r[0]>=.45,r)
    await pg.evaluate(CLEAR)
    # --- 5. けんか：敵の攻撃はこれまでどおり当たる
    r=await pg.evaluate("""([x,z])=>{const G=__G,P=G.P;P.x=x;P.z=z;P._lx=x;P._lz=z;P.hp=9999;G.S.maxhp=9999;P.inv=0;
      const a=G.spawn('thug',x+3,z,{look:'thug',hostile:true,hp:500,dmg:10}),b=G.spawn('thug',x-3,z,{look:'thug',hostile:true,hp:500,dmg:10});let m=9;
      for(let k=0;k<300;k++){__step(33);for(const e of [a,b])m=Math.min(m,Math.hypot(P.x-e.x,P.z-e.z));}return [9999-P.hp,+m.toFixed(2)]}""",[X0,Z0])
    check('けんかの相手は体に入らず、攻撃は当たる（体力が減る）',r[0]>0 and r[1]>=.55,r)
    await pg.evaluate(CLEAR)
    # --- 6. ガードレール
    info=await pg.evaluate("""(()=>{const G=__G;const hz=G.RAILS.filter(r=>r.z0===r.z1&&r.x1-r.x0>30);return [G.RAILS.length,hz.length,G.cars.filter(c=>G.railHit(c)).map(c=>[c.kind,+c.x.toFixed(1),+c.z.toFixed(1)])]})()""")
    check('道路沿いのガードレールが当たりの一覧に入っている',info[0]>100 and info[1]>20,info[:2])
    check('止まっている車・走っている車で、ガードレールに重なっているものはない',len(info[2])==0,info[2][:5])
    # 国体道路の北側のガードレール（中洲のあたり）を選ぶ
    rail=await pg.evaluate("""(()=>{const G=__G;const c=G.RAILS.filter(r=>{if(r.z0!==r.z1||r.x1-r.x0<24)return false;const mx=(r.x0+r.x1)/2,a=G.roadPt(mx,r.z0+3,0),b=G.roadPt(mx,r.z0-3,0);return a&&a.d<.01&&b&&b.d>1.5&&!G.isWater(mx,r.z0-3);}).sort((a,b)=>Math.hypot((a.x0+a.x1)/2,a.z0)-Math.hypot((b.x0+b.x1)/2,b.z0))[0];return c?[c.x0,c.x1,c.z0]:null})()""")
    check('道路の北側の歩道ぞいに、長いガードレールがある',rail is not None,rail)
    if rail:
      mx=(rail[0]+rail[1])/2;rz=rail[2]
      # 走ってくる車（運転手なし・惰性）・主人公の車をガードレールへ向けて走らせる。道路は rz より南（z が大きい側）
      for nm,drv,kind in [('惰性で走る車','none','car'),('主人公の車','player','car'),('主人公のバイク','player','moto')]:
        r=await pg.evaluate("""([mx,rz,drv,kind])=>{const G=__G,P=G.P;const c=G.spawnCar(mx,rz+6,Math.PI,kind,{parked:true});
          if(drv==='player'){P.x=mx;P.z=rz+8;G.enterCar(c);G.stick.x=0;G.stick.y=1;}else c.v=14;let zmin=99;const H=G.carHalf(c);
          for(let k=0;k<90;k++){if(drv!=='player'&&k<3)c.v=14;__step(33);zmin=Math.min(zmin,c.z-H.z-rz);}
          G.stick.y=0;if(P.car)G.exitCar();__step(33);G.removeCar(c);return [+zmin.toFixed(2)]}""",[mx,rz,drv,kind])
        check(f'{nm}はガードレールを通り抜けない（車の前の端がガードレールの手前で止まる）',r[0]>-.15,r)
      await pg.evaluate(CLEAR)
      # 追ってくるパトカー：主人公はガードレールの外の歩道。パトカーは道路の上で止まり、警官が降りてくる
      r=await pg.evaluate("""([mx,rz])=>{const G=__G,P=G.P;P.x=mx+4;P.z=rz-2.5;P._lx=P.x;P._lz=P.z;P.y=0;P.hp=9999;G.S.maxhp=9999;
        const c=G.spawnCar(mx-30,rz+4.5,Math.PI/2,'police');G.S.wanted=2;const H=G.carHalf(c);let worst=9,cross=0;
        for(let k=0;k<300;k++){__step(33);G.S.wanted=Math.max(G.S.wanted,2);if(c.dead)break;const h=G.railHit(c);if(h)worst=Math.min(worst,-h.o);if(c.z<rz)cross=1;}
        const cops=G.actors.filter(a=>a.type==='cop'&&a.chase).length;return [cross,+(worst===9?0:worst).toFixed(3),cops,+c.x.toFixed(1),+c.z.toFixed(1),+Math.hypot(c.x-P.x,c.z-P.z).toFixed(1)]}""",[mx,rz])
      check('追ってくるパトカーはガードレールを越えず、道路の上で止まる',r[0]==0 and r[1]>-.15,r)
      check('止まったパトカーから警官が降りて追ってくる',r[2]>=1,r)
      await pg.evaluate("(()=>{const G=__G;for(const c of G.cars.slice())if(c.police)G.removeCar(c);G.S.wanted=0;return 1})()")
      await pg.evaluate(CLEAR)
    # --- 7. ふつうの車は決まった道を走るので、ガードレールにほぼ当たらない（街を60秒走らせる）
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;P.x=30;P.z=0;P._lx=30;P._lz=0;G.managePop=window.__mp;G.S.nextEnc=1e9;const t0=G.S.t;
      for(let k=0;k<1800;k++)__step(33);const n=G.cars.filter(c=>c.driver==='npc'&&!c.police).length;const hit=G.cars.filter(c=>c.driver==='npc'&&!c.police&&c.railT>t0).length;return [n,hit]})()""")
    check('街を走るふつうの車は、ガードレールにほとんど当たらない（1分で2台以下）',r[1]<=2,r)
    ferr=await pg.evaluate("window.__ferr||[]")
    check('エラーなし',not errs and not ferr,(errs[:3],ferr[:3]))
    await b.close()
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK')
  sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
