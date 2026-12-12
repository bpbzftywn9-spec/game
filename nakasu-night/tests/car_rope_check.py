# 車の当たりとロープ（使い捨て）のテスト（2026年12月8日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# - 止まっている車（中洲の川沿いのタクシー待ち）を、主人公がすり抜けない（オーナーの動画：タクシーの中を歩けていた）
# - 追ってくる警官が車の中に入らず、車を回り込んで主人公のそばまで来る
# - 通行人が車の中に入らない。走っている車にはねられる処理はそのまま（通行人・主人公）
# - 車の種類ごとの車体の大きさ（carHalf）が、見た目に近い大きさで測れている
# - ロープは使い捨て：買うと1本ずつ増え（10本まで）、1回降りると1本減り、0本になると「ロープで降りる」が出ない。古いセーブの rope=1 は1本
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{'rope':1}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
# 人が車体の中に入り込んだ深さ（いちばん深いもの。0なら入っていない）
INSIDE="""(a)=>{let w=0;for(const c of __G.cars){if(c===__G.P.car&&a===__G.P)continue;const H=__G.carHalf(c),dx=a.x-c.x,dz=a.z-c.z,f=Math.abs(dx*Math.sin(c.a)+dz*Math.cos(c.a)),l=Math.abs(dx*Math.cos(c.a)-dz*Math.sin(c.a));
  if(f<H.z&&l<H.x&&(a.y||0)<H.y)w=Math.max(w,Math.min(H.z-f,H.x-l));}return w;}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL)
    for i in range(1200):
      if await pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await pg.evaluate('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await pg.evaluate("(()=>{window.__inside="+INSIDE+";return 1})()")
    await pg.evaluate("document.getElementById('bCont').click()")
    for i in range(600):
      if await pg.evaluate("__G.mode==='play'"):break
      await pg.evaluate('__step(50)')
    await pg.evaluate("__G.R.render=()=>{}")
    for i in range(220):
      await pg.evaluate('__step(33)')
      if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()")
    check('古いセーブの「ロープ（何度でも）」は1本として読み込む',await pg.evaluate("__G.ropeN()")==1,await pg.evaluate("__G.S.tools"))
    # 敵の強さ（2026年12月8日：体力と攻撃をそれぞれ1割増し）。警官は変えない
    st=await pg.evaluate("""(()=>{const G=__G,P=G.P;const a=G.spawn('thug',P.x+30,P.z+30,{look:'thug',hostile:true,hp:100,dmg:10});const b=G.spawn('thug',P.x+32,P.z+30,{look:'thug',hostile:true,hp:100,dmg:10,boss:true});
      const c=G.spawn('cop',P.x+34,P.z+30,{look:'cop',hostile:true,hp:70,dmg:8});const out=[a.maxhp,a.dmg,b.maxhp,c.maxhp,c.dmg];for(const e of [a,b,c])G.rm(e);return out})()""")
    check('敵は体力×1.87・攻撃×1.43（前の1.7・1.3の1割増し）、ボスの体力×1.65、警官はそのまま',st==[187,14,165,70,8],st)
    # 車の種類ごとの大きさ
    dims=await pg.evaluate("""(()=>{const G=__G,out={};const kinds=['car','taxi','police','bus','van','sports','vip','kei','suv','classic','ev','limo','dekotora','scooter','moto'];
      for(const k of kinds){try{const c=G.spawnCar(G.P.x+400,G.P.z+400,0,k,{parked:true});const h=G.carHalf(c);out[k]=[+(h.x*2).toFixed(2),+(h.z*2).toFixed(2),+h.y.toFixed(2)];G.removeCar(c);}catch(e){out[k]=String(e);}}return out})()""")
    print('  車体の大きさ（幅・長さ・高さ m）',dims)
    four=[k for k in dims if k not in ('scooter','moto','bus','dekotora')]
    check('普通の車の車体（ミラー・屋根の灯りを含む）：幅1.6〜2.5m・長さ3.2〜7m・高さ1.1〜2.3m',all(isinstance(dims[k],list) and 1.6<=dims[k][0]<=2.5 and 3.2<=dims[k][1]<=7 and 1.1<=dims[k][2]<=2.3 for k in four),{k:dims[k] for k in four})
    check('バスは長さ9m以上、バイクは幅0.9m以下',dims['bus'][1]>=9 and all(dims[k][0]<=.9 for k in ('scooter','moto')),(dims['bus'],dims['scooter'],dims['moto']))
    # 中洲の川沿いのタクシー待ち（オーナーの動画の場所）：横から・前から歩いてぶつかる
    await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    taxis=await pg.evaluate("__G.cars.filter(c=>c.kind==='taxi'&&c.keep&&Math.abs(c.x+1.7)<.3).map(c=>[c.x,c.z,c.a])")
    check('川沿いのタクシー待ちに4台並んでいる',len(taxis)==4,taxis)
    worst=[]
    for name,(ox,oz,yaw) in {'横から（東→西）':(3.5,-20.5,-1.5708),'横から（西→東）':(-5.2,-20.5,1.5708),'前から（北→南）':(-1.7,-8.5,3.1416),'後ろから（南→北）':(-1.7,-39.5,0)}.items():
      r=await pg.evaluate("""([ox,oz,yaw])=>{const G=__G,P=G.P;P.x=ox;P.z=oz;P.y=0;P.vy=0;P._lx=ox;P._lz=oz;P.a=yaw;G.setYaw(yaw);G.stick.x=0;G.stick.y=1;let w=0;const sx=P.x,sz=P.z;
        for(let k=0;k<90;k++){__step(33);w=Math.max(w,__inside(P));}G.stick.y=0;__step(33);return [+w.toFixed(3),+Math.hypot(P.x-sx,P.z-sz).toFixed(2),G.isWater(P.x,P.z)]}""",[ox,oz,yaw])
      worst.append((name,r))
    print('  主人公がタクシーに向かって3秒歩く（入り込んだ深さm・動いた距離m・水の上）',worst)
    check('主人公が止まっているタクシーをすり抜けない（4方向とも車体に入り込まない）',all(r[0]<=.02 and not r[2] for n,r in worst),worst)
    check('横から歩くと車体の手前で止まる（車をまたいで向こうへ行かない）',all(r[1]<5 for n,r in worst[:2]),worst[:2])
    # 追ってくる警官：タクシーの列の向こう側から
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;G.stick.y=0;P.x=-5.2;P.z=-20.5;P.y=0;P._lx=P.x;P._lz=P.z;P.hp=9999;G.S.maxhp=9999;
      const c=G.spawn('cop',2.6,-20.5,{look:'cop',hp:70,dmg:0,speed:4.4,money:0});c.hostile=true;c.chase=true;let w=0,near=99;G.S.wanted=2;
      for(let k=0;k<300;k++){G.S.wanted=2;G.S.lostT=0;__step(33);P.x=-5.2;P.z=-20.5;P.hp=9999;w=Math.max(w,__inside(c));near=Math.min(near,Math.hypot(c.x-P.x,c.z-P.z));}
      const out=[+w.toFixed(3),+near.toFixed(2),[+c.x.toFixed(1),+c.z.toFixed(1)]];G.rm(c);G.S.wanted=0;for(const a of G.actors.slice())if(a!==P&&(a.hostile||a.type==='cop'))G.rm(a);for(const q of G.cars.slice())if(q.police)G.removeCar(q);return out})()""")
    check('追ってくる警官がタクシーの中に入らず、回り込んで主人公のそばまで来る',r[0]<=.02 and r[1]<2.5,r)
    # 通行人：タクシーに向かって歩かせる
    r=await pg.evaluate("""(()=>{const G=__G;const out=[];for(const [x,z] of [[3,-20.5],[-1.7,-9],[2.5,-27]]){const a=G.spawn('ped',x,z,{look:'salary'});a.tgt={x:-6,z:z-1.5};a.t=99;let w=0;
      for(let k=0;k<200;k++){__step(33);w=Math.max(w,__inside(a));}out.push(+w.toFixed(3));G.rm(a);}return out})()""")
    check('通行人がタクシーの中に入らない',max(r)<=.02,r)
    # 走っている車は、今まで通り人をはねる
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;P.x=-60;P.z=-98;P.y=0;P._lx=P.x;P._lz=P.z;const x=-60,z=-114;let road=true;for(let t=0;t<=16;t+=.5)if(!G.walkable(x,z+t)||G.isWater(x,z+t))road=false;
      const a=G.spawn('ped',x,z+5,{look:'salary'});a.stand=true;const c=G.spawnCar(x,z,0,'car',{parked:true});c.v=12;c.driver='npc';c.path=null;
      for(let k=0;k<40;k++){c.v=12;__step(33);if(a.down)break;}const ped=!!a.down&&road;G.rm(a);G.removeCar(c);
      P.hp=200;G.S.maxhp=200;P.downT=0;P.inv=0;P.x=-60;P.z=-100;P._lx=P.x;P._lz=P.z;const c2=G.spawnCar(P.x,P.z-7,0,'taxi',{parked:true});c2.driver='npc';c2.path=null;const h0=P.hp;let hit=false;
      for(let k=0;k<40;k++){c2.v=12;__step(33);if(P.downT>0||P.hp<h0){hit=true;break;}}const w=__inside(P);G.removeCar(c2);for(let k=0;k<40;k++)__step(33);return [ped,hit,+w.toFixed(3)]})()""")
    check('走っている車は、今まで通り通行人と主人公をはねる',r[0] and r[1],r)
    # 止まっている車に乗れる・降りられる（当たりができても乗り降りに困らない）
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;const c=G.cars.find(c=>c.kind==='taxi'&&c.keep&&Math.abs(c.z+20.5)<.3);P.x=c.x+3.2;P.z=c.z;P.y=0;P._lx=P.x;P._lz=P.z;P.a=-1.5708;G.setYaw(-1.5708);G.stick.y=1;
      for(let k=0;k<45;k++)__step(33);G.stick.y=0;__step(33);G.updCtx&&G.updCtx();const lab=G.ctxLabel;const d=Math.hypot(c.x-P.x,c.z-P.z);G.enterCar(c);const inn=P.car===c;for(let k=0;k<5;k++)__step(33);G.exitCar();for(let k=0;k<5;k++)__step(33);
      return [lab,+d.toFixed(2),inn,!P.car,+__inside(P).toFixed(3)]})()""")
    # 主人公が乗って止まっている車にも、警官は入り込まない
    r2=await pg.evaluate("""(()=>{const G=__G,P=G.P;const c=G.cars.find(c=>c.kind==='taxi'&&c.keep&&Math.abs(c.z+27)<.3);P.x=c.x+1.6;P.z=c.z;P._lx=P.x;P._lz=P.z;G.enterCar(c);c.v=0;
      const k=G.spawn('cop',c.x+6,c.z+.3,{look:'cop',hp:70,dmg:0,speed:4.4,money:0});k.hostile=true;k.chase=true;let w=0;
      for(let i=0;i<150;i++){G.S.wanted=2;G.S.lostT=0;c.v=0;__step(33);w=Math.max(w,__inside(k));}G.rm(k);G.exitCar();G.S.wanted=0;for(const a of G.actors.slice())if(a!==P&&(a.hostile||a.type==='cop'))G.rm(a);for(const q of G.cars.slice())if(q.police)G.removeCar(q);for(let i=0;i<5;i++)__step(33);
      return [+w.toFixed(3),!P.car]})()""")
    check('主人公が乗っている車にも、警官は入り込まない',r2[0]<=.02 and r2[1],r2)
    check('止まっている車のそばで「乗る」が出て、乗り降りできる',r[0] in ('乗る','奪う') and r[2] and r[3] and r[4]<=.02,r)
    # ロープ：使い捨て
    r=await pg.evaluate("""(()=>{const G=__G;G.exitRoom&&G.S.room&&G.exitRoom();G.openShop('conv');const btn=[...document.querySelectorAll('#shopitems button')].find(b=>b.textContent.includes('ロープ'));const m0=G.S.money;
      btn.click();btn.click();const n2=G.ropeN();const txt=btn.textContent;for(let i=0;i<60;i++)btn.click();const n50=G.ropeN();const spent=m0-G.S.money;
      const bb=[...document.querySelectorAll('#shopitems button')].find(b=>b.textContent.includes('包帯'));for(let i=0;i<55;i++)bb.click();const band=G.S.bag['包帯'];document.getElementById('bShopClose').click();
      G.openBag();const bag=document.getElementById('bagitems').textContent;G.closeBag();return [n2,n50,spent,txt,bag.includes('ロープ　×50'),band,bag.includes('包帯　×50')]})()""")
    check('ロープは使い捨て：買うたびに1本増え、50本まで（51本目からは買えない）',r[0]==3 and r[1]==50 and r[2]==49*3000 and '使い捨て' in r[3] and '50本まで' in r[3] and r[4],r)
    check('バッグの回復の道具は1種類50個まで（包帯を55回買っても50個）',r[5]==50 and r[6],r[5:])
    await pg.evaluate("(()=>{const G=__G;G.S.tools.rope=2;return 1})()")
    DOWN="""(()=>{const G=__G,P=G.P;for(let i=0;i<G.STAIRB.length;i++){if(!G.STAIRB[i])continue;const A=G.stairBld(i);if(!A)continue;
      for(const [x,z,a] of [[A.x0+.5,(A.z0+A.z1)/2,-Math.PI/2],[A.x1-.5,(A.z0+A.z1)/2,Math.PI/2],[(A.x0+A.x1)/2,A.z0+.5,Math.PI],[(A.x0+A.x1)/2,A.z1-.5,0]]){P.x=x;P.z=z;P.y=A.h;P.vy=0;P._lx=x;P._lz=z;P.a=a;G.setYaw(a);for(let k=0;k<4;k++)__step(33);
        const e=G.ropeEdge();if(e){G.startRope(e);return [i,A.h.toFixed(1),x,z,a];}}}return null})()"""
    check('店とバッグを閉じると遊ぶ画面に戻る',await pg.evaluate("__G.mode")=='play',await pg.evaluate("__G.mode"))
    got=[]
    for n in range(2):
      r=await pg.evaluate(DOWN)
      after=await pg.evaluate("__G.ropeN()")
      for i in range(400):
        await pg.evaluate('__step(33)')
        if await pg.evaluate("!__G.P.rope"):break
      got.append((r is not None,after,await pg.evaluate("+__G.P.y.toFixed(2)")))
    sv=await pg.evaluate("(()=>{__G.save&&__G.save();return (JSON.parse(localStorage.getItem('nakasu_night_v1')).tools||{}).rope||0})()")
    r3=await pg.evaluate("""(()=>{const G=__G,P=G.P;for(let i=0;i<G.STAIRB.length;i++){if(!G.STAIRB[i])continue;const A=G.stairBld(i);if(!A)continue;P.x=A.x0+.5;P.z=(A.z0+A.z1)/2;P.y=A.h;P.vy=0;P._lx=P.x;P._lz=P.z;P.a=-Math.PI/2;for(let k=0;k<4;k++)__step(33);return G.ropeEdge()===null;}return null})()""")
    check('ロープは1回降りると1本減り（2本→1本→0本）、地面に着く。セーブにも残りの本数が入る',got[0][0] and got[0][1]==1 and got[1][0] and got[1][1]==0 and got[0][2]==0 and got[1][2]==0 and sv==0,(got,sv,await pg.evaluate("__G.mode")))
    check('ロープが0本になると、屋上の端でも「ロープで降りる」が出ない',r3 is True,r3)
    check('ページのエラーなし',not errs and not await pg.evaluate("(window.__ferr||[]).length"),(errs[:3],await pg.evaluate("(window.__ferr||[]).slice(0,3)")))
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
