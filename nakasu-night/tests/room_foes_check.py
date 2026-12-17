# 部屋の中のけんかで、敵が壁の外に出ないことのテスト（2026年12月18日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの報告「ストーリーの過程で敵が残り1人に表示されてるのに敵が目に見える場所に出て来ない」（第九部 第四章「蔵の中の偽物」）。
# 原因：敵を出す場所（ring）が、部屋の中でも「壁のすぐ近くか」しか見ておらず、中心から5〜9mの円の上で、
#       部屋（蔵は16m×14m）の壁の外の場所も選んでいた。壁の外の敵は中に入れず、見えないので、倒せずに章が進まなかった。
# - 物語で使う9つの部屋（倉庫・関係者通路・ライブハウス・蔵・工場・タワー・リング・事務所・屋上）で、
#   実際の章と同じ場所・人数で敵を出す場所を何回も選び、すべて部屋の中（壁から0.5m以上内側）で、家具や壁に重ならず、
#   入口の主人公まで家具にさえぎられずに歩ける（敵は家具をよけて回り込まないので、机の裏に出ると引っかかって出て来ない）
# - 第九部 第四章（蔵）を3回、第三部 第四章（事務所・6人）と第五部 第四章（事務所・手下とボス）を1回ずつ始めて、
#   出てきた敵が全員部屋の中にいる。主人公が動かずに待つと、敵が近くまで来る（見える所で戦える）
import asyncio, os, json, time
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SHOTS=os.environ.get('SHOTS','')
def save(st):return json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':st,'subs':{},'maxhp':200})
def init(st):
  return ("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
          "localStorage.setItem('nakasu_night_v1',"+json.dumps(save(st))+");}}catch(e){}})();")
START_CH='''(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='st');if(!m||!m.on)return null;
G.P.x=m.p.x;G.P.z=m.p.z;G.P.y=0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;G.useMarker(m);return [G.S.st,G.stTitle(G.stPart(),G.stCh())]})()'''
# 会話・選択を進めて、けんかが始まる（S.fl ができる）まで待つ。外の目的地へは主人公を動かすが、部屋の中では動かさない
TO_FIGHT='''(()=>{const G=__G;if(G.S.fl)return 'fight';if(G.mode==='cut'){document.getElementById('cutskip').click();return 'cut';}
if(G.mode==='talk'){G.advance();G.advance();return 'talk';}if(G.mode==='daily'){document.getElementById('bDailyOk').click();return 'daily';}
if(G.mode==='choice'&&G.CHO){document.querySelectorAll('#chl button')[G.CHO.ok].click();return 'choice';}
if(G.mode==='timing'&&G.TMG){G.TMG.force();return 'timing';}
if(G.mode==='play'&&G.S.goal&&!G.S.room&&!G.S.goal.target){const g=G.S.goal;G.P.x=g.x;G.P.z=g.z;G.P.y=g.y||0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;return 'goal';}return G.mode;})()'''
FOES='''(()=>{const G=__G,R=G.S.room;if(!R||!G.S.fl)return null;const L=G.S.fl.filter(e=>!e.dead);
return {room:R.st,w:R.w,d:R.d,p:[G.P.x-R.cx,G.P.z-R.cz],foes:L.map(e=>[+(e.x-R.cx).toFixed(2),+(e.z-R.cz).toFixed(2),+Math.hypot(e.x-G.P.x,e.z-G.P.z).toFixed(2)])}})()'''
# 実際の章で使っている、部屋の中の敵の出し方（部屋、中心からのずれ、人数）。st は物語の章の通し番号
SPOTS=[('den',2,1,6),('den',0,2,5),('den',0,3,4),('den',0,4,4),('wh',0,0,6),('wh',0,6,6),('wh',0,2,8),('wh',0,4,4),('ug',0,-3,3),
       ('live',0,-2,4),('ring',0,2.5,4),('kura',0,0,4),('fac',0,0,4),('tower',0,0,4),('roof',0,4,4)]
UNIT='''(spots)=>{const G=__G,P=G.P,bad=[],blk=[];let n=0,fb=0;const keep=G.S.room,px=P.x,pz=P.z;
const cross=(x,z,R)=>{const l=Math.hypot(P.x-x,P.z-z),k=Math.ceil(l/.25);for(let j=1;j<k;j++){const t=j/k,b=G.inBld(x+(P.x-x)*t,z+(P.z-z)*t,.2);if(b&&Math.abs(b.x0-R.cx)<R.w&&Math.abs(b.z0-R.cz)<R.d)return true;}return false;};
for(const [k,dx,dz,cnt] of spots){const R=G.ROOMS[k];G.S.room=R;P.x=R.cx;P.z=R.cz-R.d/2+1.6;/* 部屋に入ったときの主人公の場所（入口） */
  for(let t=0;t<60;t++)for(const q of G.ring({x:R.cx+dx,z:R.cz+dz},cnt,5,9,G.roomFoeOK())){n++;
    const ix=Math.abs(q.x-R.cx),iz=Math.abs(q.z-R.cz);if(Math.hypot(q.x-R.cx-dx,q.z-R.cz-dz)<1.5)fb++;
    if(ix>R.w/2-.5||iz>R.d/2-.5||G.inBld(q.x,q.z,0))bad.push([k,+(q.x-R.cx).toFixed(2),+(q.z-R.cz).toFixed(2)]);
    else if(cross(q.x,q.z,R)||Math.hypot(P.x-q.x,P.z-q.z)<2.4)blk.push([k,+(q.x-R.cx).toFixed(2),+(q.z-R.cz).toFixed(2)]);}}
G.S.room=keep;P.x=px;P.z=pz;return {n,fallback:fb,bad:bad.slice(0,8),nbad:bad.length,blk:blk.slice(0,8),nblk:blk.length};}'''
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def boot(b,st,vw=900,vh=560):
  ctx=await b.new_context(viewport={'width':vw,'height':vh})
  await ctx.add_init_script(init(st))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
  await pg.click('#bCont')
  for i in range(300):
    if await pg.evaluate("__G.mode==='play'||__G.mode==='daily'"):break
    await pg.wait_for_timeout(100)
  for i in range(90):
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()");break
    await pg.wait_for_timeout(100)
  await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
  return ctx,pg,errs
def inside(r,m=.3):
  return [f for f in r['foes'] if abs(f[0])>r['w']/2-m or abs(f[1])>r['d']/2-m]
async def to_fight(pg):
  r=await pg.evaluate(START_CH);print('  start',r,flush=True)
  for i in range(600):
    if await pg.evaluate(TO_FIGHT)=='fight':return r
    await pg.wait_for_timeout(100)
  return None
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    # 1. 物語の9つの部屋で、敵を出す場所を何回も選ぶ
    ctx,pg,errs=await boot(b,33)
    u=await pg.evaluate(UNIT,[list(s) for s in SPOTS])
    check('物語の9つの部屋で、敵を出す場所がすべて部屋の中（壁から0.5m以上内側、家具や壁に重ならない）',u['nbad']==0,u)
    check('敵を出す場所から入口の主人公まで、家具にさえぎられずにまっすぐ歩ける（主人公のすぐ横には出ない）',u['nblk']==0,u)
    check('ほとんどの敵は、決めた場所の近く（1.5m以内）に固まらずに散らばる（固まるのは2%未満）',u['fallback']<u['n']*.02,u)
    # 2. 第九部 第四章（蔵）を3回
    for run in range(3):
      if run:
        await ctx.close();ctx,pg,errs=await boot(b,33)
      r=await to_fight(pg)
      f=await pg.evaluate(FOES)
      check('第九部 第四章（蔵）%d回目：白狐の盗人4人が全員、蔵の中に出る（主人公のすぐ横ではない）'%(run+1),r and r[0]==33 and f and f['room']=='kura' and len(f['foes'])==4 and not inside(f) and all(x[2]>1.8 for x in f["foes"]),f)
      if run==0:
        await pg.wait_for_timeout(6000)
        f2=await pg.evaluate(FOES)
        check('第九部 第四章（蔵）：主人公が動かずに待つと、敵が全員、蔵の中で近くまで来る（6m以内）',f2 and not inside(f2) and all(x[2]<6 for x in f2['foes']),f2)
        if SHOTS:await pg.screenshot(path=os.path.join(SHOTS,'room_foes_kura_900.png'))
    check('ページのエラーなし（蔵）',not errs,errs[:3])
    await ctx.close()
    # 3. 事務所（第三部 第四章・6人／第五部 第四章・手下）
    for st,label,n in [(3,'第三部 第四章（事務所）',6),(13,'第五部 第四章（事務所）',5)]:
      ctx,pg,errs=await boot(b,st,390,780)
      r=await to_fight(pg)
      f=await pg.evaluate(FOES)
      check(label+'：敵%d人が全員、事務所の中に出る'%n,r and r[0]==st and f and f['room']=='den' and len(f['foes'])==n and not inside(f),f)
      if SHOTS and st==3:
        await pg.wait_for_timeout(3000);await pg.screenshot(path=os.path.join(SHOTS,'room_foes_den_390.png'))
      check('ページのエラーなし（'+label+'）',not errs,errs[:3])
      await ctx.close()
    await b.close()
  ng=[n for n,ok in R if not ok];print('\n%d/%d OK'%(len(R)-len(ng),len(R)))
  if ng:print('NG:',ng);raise SystemExit(1)
asyncio.run(main())
