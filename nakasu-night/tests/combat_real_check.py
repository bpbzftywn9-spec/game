# 戦闘の動きと「倒れた人が追ってくる」不具合のテスト（2026年12月12日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「もっと戦闘シーンにリアリティを持たせる動きをしてください。たまに敵との戦いで倒れた人がそのまま追っかけてくるバグを修正して」
# - 倒れている人（通行人・警官）が倒れたまま敵に変わっても、寝たまま動かない。時間がたつと起き上がってから向かってくる
# - 倒した敵は、よろけてから崩れる（0.3秒）。地面で長く滑らない。倒したあとは何度当てても賞金は1回だけで、車でもう一度はねられない
# - 体力の少ない敵は強い一撃で尻もちをつき、その間は動かず、起き上がってからまた戦う
# - 敵は打ったあと半歩さがる・間合いの手前では歩いて詰める・順番待ちの敵は止まったり動いたりする
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'subs':{}})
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
    # 広い通りで、まわりの人を消してから試す
    SETUP="""(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P)G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;G.P.x=-150;G.P.z=0;G.P.a=0;G.P.hp=G.S.maxhp;G.P.inv=999;return 1})()"""
    STEP="(n=>{for(let i=0;i<n;i++)__step(33);})"
    await E(SETUP)
    # 1. 倒れた通行人がそのまま敵になる（警官を車ではねて手配度が上がったときと同じ形）
    r=await E("""(()=>{const G=__G,P=G.P;const e=G.spawn('ped',P.x,P.z+6,{look:'salary',hp:40});e.down=true;e.getUp=3;e.hostile=true;e.speed=3.9;
      const x0=e.x,z0=e.z,o={};(%s)(30);o.d1=+Math.hypot(e.x-x0,e.z-z0).toFixed(3);o.down1=e.down;o.mv1=e.mv;
      (%s)(90);o.down2=e.down;(%s)(45);o.d2=+Math.hypot(e.x-x0,e.z-z0).toFixed(2);o.closer=+(G.dist(e,P)).toFixed(2);G.rm(e);return o})()"""%(STEP,STEP,STEP))
    check('倒れた通行人が倒れたまま敵に変わっても、寝たまま追ってこない（1秒で動いた距離 0）・3秒ほどで起きて向かってくる',r['d1']<0.05 and r['down1'] and r['mv1']==0 and not r['down2'] and r['d2']>0.5,r)
    r=await E("""(()=>{const G=__G,P=G.P;const e=G.spawn('cop',P.x+5,P.z,{look:'cop',hp:70,speed:4.4});e.down=true;e.getUp=0;e.hostile=true;e.chase=true;
      const x0=e.x,z0=e.z,o={};(%s)(20);o.d1=+Math.hypot(e.x-x0,e.z-z0).toFixed(3);o.down1=e.down;(%s)(60);o.down2=e.down;G.rm(e);return o})()"""%(STEP,STEP))
    check('起き上がりの時間がない「倒れた敵」も、倒れたまま動かず、少したつと起き上がる',r['d1']<0.05 and r['down1'] and not r['down2'],r)
    # 2. 倒すとよろけてから崩れる・滑らない・賞金は1回・もう当たらない
    r=await E("""(()=>{const G=__G,P=G.P;const e=G.spawn('yakuza',P.x,P.z+1.5,{look:'yakuza',hp:30,hostile:true,money:1000});const m0=G.S.money,x0=e.x,z0=e.z;
      G.hurtActor(e,999,0,9,true,'body');const o={dead:e.dead,down0:e.down};(%s)(5);o.down5=e.down;(%s)(10);o.down15=e.down;(%s)(60);
      o.slide=+Math.hypot(e.x-x0,e.z-z0).toFixed(2);o.money=G.S.money-m0;G.hurtActor(e,999,0,9,true,'body');o.money2=G.S.money-m0;o.hostiles=G.hostiles().includes(e);return o})()"""%(STEP,STEP,STEP))
    check('倒した敵は、すぐ倒れず0.3秒よろけてから崩れる',r['dead'] and not r['down0'] and not r['down5'] and r['down15'],r)
    check('倒れた体は地面で長く滑らない（1.3m 以内）・賞金は1回だけ・倒したあとは敵に数えない',r['slide']<1.3 and r['money']>0 and r['money2']==r['money'] and not r['hostiles'],r)
    # 3. 体力が少ない敵は強い一撃で尻もち→起き上がる
    r=await E("""(()=>{const G=__G,P=G.P;const e=G.spawn('yakuza',P.x,P.z+1.6,{look:'yakuza',hp:100,hostile:true});e.hp=25;const rnd=Math.random;Math.random=()=>0;
      G.hurtActor(e,5,0,9,true,'body');Math.random=rnd;const o={down:e.down,dead:e.dead,downT:e.downT};const x0=e.x,z0=e.z;(%s)(10);const x1=e.x,z1=e.z;(%s)(20);
      o.still=+Math.hypot(e.x-x1,e.z-z1).toFixed(3);o.mid=e.down;(%s)(40);o.up=!e.down;G.rm(e);return o})()"""%(STEP,STEP,STEP))
    check('体力が3割を切った敵は、強い一撃で尻もちをつき、その間は動かず、1.2秒ほどで起き上がる',r['down'] and not r['dead'] and r['still']<0.05 and r['mid'] and r['up'],r)
    # 4. 敵の足さばき
    r=await E("""(()=>{const G=__G,P=G.P;P.inv=999;const e=G.spawn('yakuza',P.x,P.z+1.4,{look:'yakuza',hp:100,hostile:true});e.cd=0;e.a=Math.PI;
      let rec=false,back=false;const d0=G.dist(e,P);for(let i=0;i<120&&!rec;i++){__step(33);if(e.rec>0)rec=true;}const d1=G.dist(e,P);for(let i=0;i<8;i++)__step(33);back=G.dist(e,P)>=d1-.01;
      G.rm(e);
      const f=G.spawn('yakuza',P.x,P.z+4.2,{look:'yakuza',hp:100,hostile:true,speed:3.9});f.cd=9;__step(33);__step(33);const near=f.mv;G.rm(f);
      const g=G.spawn('yakuza',P.x,P.z+14,{look:'yakuza',hp:100,hostile:true,speed:3.9});__step(33);__step(33);const far=g.mv;G.rm(g);
      return {rec,back,near:+near.toFixed(2),far:+far.toFixed(2)}})()""")
    check('敵は打ったあと構え直して半歩さがる',r['rec'] and r['back'],r)
    check('間合いの手前（5m 以内）では歩いて詰め、遠くからは走ってくる',r['near']<3 and r['far']>3.5,r)
    r=await E("""(()=>{const G=__G,P=G.P;const L=[];for(let i=0;i<6;i++)L.push(G.spawn('yakuza',P.x+Math.sin(i)*3.8,P.z+Math.cos(i)*3.8,{look:'yakuza',hp:100,hostile:true}));
      for(const e of L)e.cd=99;const w=L.slice(4);let mov=0,stop=0;for(let i=0;i<150;i++){__step(33);for(const e of w){if(e.mv>0)mov++;else stop++;}}for(const e of L)G.rm(e);return {mov,stop}})()""")
    check('順番待ちの敵は、すり足で回る時間と止まって様子を見る時間がある',r['mov']>30 and r['stop']>30,r)
    fe=await E("window.__ferr||[]")
    check('ページのエラーなし',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
