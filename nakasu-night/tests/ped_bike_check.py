# 車道の歩行者・第十一部 第三章・暴走バイクのテスト（2026年12月21日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「車道に人が歩く数を今の10分の1の量に減らしてください。第11部の3章のストーリーをもっと難しくして。
#   暴走するバイクをもっと派手な動きにして。バイクの排気音も響かせるようにして。」
#   python3 tests/ped_bike_check.py [ped|ch3|bike|snd]   （なしは全部）
# - ped ：通行人のうち車道（ROADS の四角）の上にいる割合が 0.05 以下（直す前は 0.15〜0.22）。歩く人の数は今まで通り。
# - ch3 ：第十一部 第三章の敵が体力156・パンチ14（倍率込み）、3人が同時に詰めて殴りかかる、白バイ隊員 村上の手助けは半分。
# - bike：第十一部 第二章の暴走バイクが蛇行・急加速・ウイリー・傾き・止まった車のすり抜け。止めたら普通に止まる。
# - snd ：暴走バイクの排気音。近い2台だけ・速さで高さ・空ぶかし・こだま・消音や遠い時や止めた時は鳴らない。
import asyncio, os, json, sys, re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import car_look_check as T
from playwright.async_api import async_playwright
SRC=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','web','index.html'),encoding='utf-8').read()
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:400],flush=True)
def roads_js():
  """ソースの ROADS の式をそのまま window.__RD に入れる（作りに頼らず、車道の上かどうかを数えるため）"""
  m=re.search(r'const ROADS=(\[.*?\]);',SRC,re.S)
  b=re.search(r'const XMIN=[^;]*;',SRC).group(0)  # 世界の端はソースから読む（2026年12月22日に東を千代まで広げた）
  return '(()=>{'+b+'window.__RD='+m.group(1)+';return __RD.length})()'
def game(p,st=None,**kw):
  """st を指定すると、第三部以降のその章の手前のセーブ（第二部クリア済み）で開く"""
  if st is None:T.INIT=T.INIT0
  else:
    sv=json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':st,'subs':{},'maxhp':200,'tools':{}})
    T.INIT=T.INIT0.replace(json.dumps(T.SAVE),json.dumps(sv))
  return T.Game(p,**kw)
T.INIT0=T.INIT
NEXT='''(()=>{const G=__G;
if(G.mode==='talk'){G.advance();return 'talk';}
if(G.mode==='daily'){document.getElementById('bDailyOk').click();return 'daily';}
if(G.mode==='cut'){document.getElementById('cutskip').click();return 'cut';}
if(G.mode==='choice'&&G.CHO){document.querySelectorAll('#chl button')[G.CHO.ok].click();return 'choice';}
return G.mode;})()'''
async def story(g,until,sec=60):
  """黄色い「！」で章を始め、会話・動画を進めて until（JS の式）が真になるまで待つ"""
  r=await g.E("(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='st');if(!m||!m.on)return null;G.P.x=m.p.x;G.P.z=m.p.z;G.P.y=0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;G.useMarker(m);return [G.S.st,G.stTitle(G.stPart(),G.stCh())]})()")
  if not r:return None
  for i in range(int(sec*10)):
    await g.E(NEXT)
    if await g.E("__G.mode==='play'&&!!("+until+")"):return r
    await g.E('__step(50)')
  return None

async def t_ped(p):
  g=await game(p,w=260,h=460).open()
  await g.E(roads_js())
  tot=on=0
  for k in range(40):
    await g.step(30,50)
    n,o=await g.E("(()=>{const G=__G;const R=window.__RD;let n=0,o=0;for(const a of G.actors){if(a===G.P||a.type!=='ped'||a.down||a.dead)continue;n++;if(R.some(r=>a.x>r.x0&&a.x<r.x1&&a.z>r.z0&&a.z<r.z1))o++;}return [n,o]})()")
    tot+=n;on+=o
  share=on/max(1,tot)
  check('車道の上を歩く人は 5% 以下（直す前は 15〜22%）',share<=.05,'share %.3f（%d/%d）'%(share,on,tot))
  check('歩く人の数は今まで通り（1回の観測で平均50人以上）',tot/40>=50,'平均 %.1f 人'%(tot/40))
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_ch3(p):
  g=await game(p,st=42,w=390,h=700).open()
  r=await story(g,"__G.hostiles().filter(a=>a.name==='怒羅炎門').length>=8")
  check('第十一部 第三章「ひとりずつ止める」が始まり、敵が8人出る',r and r[0]==42,r)
  if not r:await g.close();return
  st=await g.E("(()=>{const G=__G;const h=G.hostiles().filter(a=>a.name==='怒羅炎門');const u=f=>[...new Set(h.map(f))];return {n:h.length,hp:u(a=>a.maxhp),dmg:u(a=>a.dmg),sl:u(a=>a.slots),want:[Math.round(156*G.FOE.hp),Math.round(14*G.FOE.dmg)]}})()")
  check('敵は体力156・パンチ14（いつもの強さの倍率をかけて %s）、同時に詰める人数は3'%st['want'],st['n']==8 and st['hp']==[st['want'][0]] and st['dmg']==[st['want'][1]] and st['sl']==[3],st)
  # 主人公は動かずに立っている（体力は毎フレーム戻す）。間合いに入っている敵の数を数える
  c=await g.E("""(()=>{const G=__G,P=G.P;let f3=0,mx=0,N=180;for(let i=0;i<N;i++){__step(33);if(G.mode==='daily')document.getElementById('bDailyOk').click();P.hp=G.S.maxhp;
    const n=G.hostiles().filter(a=>Math.hypot(a.x-P.x,a.z-P.z)<a.reach+.25).length;if(n>=3)f3++;mx=Math.max(mx,n);}return {f3:f3/N,mx}})()""")
  check('3人が同時に間合いに入って殴りかかる（6秒のうち2割以上の時間）',c['f3']>=.2 and c['mx']>=3,c)
  a=await g.E("""(()=>{const G=__G,P=G.P,A=G.ALLY[0];if(!A)return null;let pv=0,ts=[];for(let i=0;i<450;i++){__step(33);if(G.mode==='daily')document.getElementById('bDailyOk').click();P.hp=G.S.maxhp;
    if(A.atkT>pv+.1)ts.push(G.S.t);pv=A.atkT;if(!G.hostiles().length)break;}const d=ts.slice(1).map((t,i)=>t-ts[i]);return {n:ts.length,avg:d.length?d.reduce((s,x)=>s+x,0)/d.length:0,name:A.name}})()""")
  check('白バイ隊員 村上の手助けは半分（攻撃の間隔が平均2秒以上）',a and a['name']=='白バイ隊員 村上' and a['n']>=3 and a['avg']>=2.0,a)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

BIKES="__G.cars.filter(c=>c.target&&c.kind==='moto'&&c.driver==='npc')"
SEG="const p=c.path,Bp=p[c.idx],A=p[(c.idx-1+p.length)%p.length];let fx=Bp[0]-A[0],fz=Bp[1]-A[1];const L=Math.hypot(fx,fz)||1;fx/=L;fz/=L;const lat=(c.x-A[0])*fz-(c.z-A[1])*fx,t=(c.x-A[0])*fx+(c.z-A[1])*fz;"
async def t_bike(p):
  g=await game(p,st=41,w=390,h=700).open()
  r=await story(g,BIKES+".length>=5")
  check('第十一部 第二章「天神〜博多の暴走」が始まり、暴走バイクが5台出る',r and r[0]==41,r)
  if not r:await g.close();return
  # 20秒見る：同じ道の上（角の近くは除く）で左右に1.5m以上切り返した回数・速さ・前輪上げ（rotation.x）・傾き（rotation.z）
  m=await g.E("""(()=>{const G=__G,P=G.P;const B=%s;const st=B.map(()=>({ix:-1,mx:0,mn:0,dir:0,sw:0,v:0,rx:0,rz:0,wl:0}));
    for(let i=0;i<600;i++){__step(33);if(G.mode==='daily')document.getElementById('bDailyOk').click();P.hp=G.S.maxhp;
      B.forEach((c,k)=>{const s=st[k];if(c.driver!=='npc')return;%s
        if(s.ix!==c.idx){s.ix=c.idx;s.mx=s.mn=lat;s.dir=0;}else if(t>12&&t<L-12){if(lat>s.mx)s.mx=lat;if(lat<s.mn)s.mn=lat;
          if(s.dir>=0&&lat<s.mx-1.5){if(s.dir===1)s.sw++;s.dir=-1;s.mn=lat;}else if(s.dir<=0&&lat>s.mn+1.5){if(s.dir===-1)s.sw++;s.dir=1;s.mx=lat;}}
        s.v=Math.max(s.v,c.v);s.rx=Math.min(s.rx,c.g.rotation.x);s.rz=Math.max(s.rz,Math.abs(c.g.rotation.z));if(c.g.rotation.x<-.3&&Math.abs(c.g.rotation.z)>.45)s.wl++;});}
    return st.map(s=>({sw:s.sw,v:+s.v.toFixed(1),rx:+s.rx.toFixed(2),rz:+s.rz.toFixed(2),wl:s.wl}))})()"""%(BIKES,SEG))
  check('車線をまたいで大きく蛇行する（同じ道の上で左右に1.5m以上の切り返し3回以上が3台以上）',sum(1 for s in m if s['sw']>=3)>=3,m)
  check('急加速する（速さ20超）',max(s['v'] for s in m)>20,[s['v'] for s in m])
  check('ウイリーする（前輪を上げる rotation.x < -0.2）',min(s['rx'] for s in m)<-.2,[s['rx'] for s in m])
  check('曲がるときに大きく傾く（|rotation.z| > 0.25）',max(s['rz'] for s in m)>.25,[s['rz'] for s in m])
  check('深く傾いている時はウイリーしない',sum(s['wl'] for s in m)==0,[s['wl'] for s in m])
  # 道の途中（角から遠い所）で1台の正面12mに止まった車を置く → 止まらず、車体を重ねずに横からすり抜けて追い越す
  o=await g.E("""(()=>{const G=__G,P=G.P;const B=%s;let c=null;
    for(let k=0;k<600&&!c;k++){__step(33);P.hp=G.S.maxhp;for(const b of B){const c0=b;{const c=c0;%s if(t>15&&t+40<L&&c.v>10){window.__ob={c,fx,fz};break;}}}if(window.__ob)c=window.__ob.c;}
    if(!c)return null;const {fx,fz}=window.__ob;const pk=G.spawnCar(c.x+Math.sin(c.a)*12,c.z+Math.cos(c.a)*12,Math.atan2(fx,fz),'sedan',{parked:true});pk.keep=true;/* 主人公から190m より遠い車は消されるので残す */const H=G.carHalf(pk);let mn=1e9,clr=1e9;
    for(let i=0;i<90;i++){__step(33);P.hp=G.S.maxhp;mn=Math.min(mn,c.v);const dx=c.x-pk.x,dz=c.z-pk.z,f=dx*Math.sin(pk.a)+dz*Math.cos(pk.a),l=Math.abs(dx*Math.cos(pk.a)-dz*Math.sin(pk.a));if(Math.abs(f)<H.z+.6)clr=Math.min(clr,l-H.x);}
    const past=(c.x-pk.x)*fx+(c.z-pk.z)*fz;G.removeCar(pk);delete window.__ob;return {mn:+mn.toFixed(1),past:+past.toFixed(1),clr:+clr.toFixed(2)}})()"""%(BIKES,SEG))
  check('前の止まった車の後ろで止まらず、車体を重ねずに横からすり抜けて追い越す（最低速度8以上）',o and o['mn']>=8 and o['past']>2 and o['clr']>.3,o)
  # 主人公の乗り物は今まで通り：前にいたら横へ逃げずに減速する（横から当てて止める遊びを残す）
  q=await g.E("""(()=>{const G=__G,P=G.P;const B=%s;let c=null;
    for(let k=0;k<600&&!c;k++){__step(33);P.hp=G.S.maxhp;for(const b of B){const c0=b;{const c=c0;%s if(t>15&&t+40<L&&c.v>10&&c.whOn<=0){window.__ob={c,fx,fz,lat};break;}}}if(window.__ob)c=window.__ob.c;}
    if(!c)return null;const {fx,fz,lat}=window.__ob;const mc=G.spawnCar(c.x+Math.sin(c.a)*12,c.z+Math.cos(c.a)*12,Math.atan2(fx,fz),'moto',{parked:true});mc.keep=true;G.enterCar(mc);
    let mn=1e9;for(let i=0;i<90;i++){__step(33);P.hp=G.S.maxhp;mc.v=0;mn=Math.min(mn,c.v);}
    const past=(c.x-mc.x)*fx+(c.z-mc.z)*fz;const inCar=P.car===mc;G.exitCar&&G.exitCar();G.removeCar(mc);delete window.__ob;return {mn:+mn.toFixed(1),past:+past.toFixed(1),inCar}})()"""%(BIKES,SEG))
  check('主人公のバイクが前にいると、横へ逃げずに減速する（今まで通り）',q and q['inCar'] and q['mn']<4 and q['past']<0,q)
  # 1台を止める（体力0）→ 止まって、傾き・前輪上げも戻る
  s=await g.E("""(()=>{const G=__G,P=G.P;const c=%s[0];if(!c)return null;c.hp=0;for(let i=0;i<60;i++){__step(33);P.hp=G.S.maxhp;}
    return {drv:c.driver,v:+c.v.toFixed(2),rx:c.g.rotation.x,rz:c.g.rotation.z,y:c.g.position.y}})()"""%BIKES)
  check('止めたバイクは止まり、傾きと前輪上げが戻る',s and s['drv'] is None and abs(s['v'])<.5 and s['rx']==0 and s['rz']==0 and s['y']==0,s)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_snd(p):
  g=await game(p,st=41,w=390,h=700).open()
  r=await story(g,BIKES+".length>=5")
  check('第十一部 第二章が始まる（音のテスト）',r and r[0]==41,r)
  if not r:await g.close();return
  await g.E("document.getElementById('bMute').click();document.getElementById('bMute').click();")
  SND="(()=>{const G=__G,S=G.BSND;return S?{n:S.v.filter(v=>v.tg>0).length,v:S.v.map(v=>({tg:+v.tg.toFixed(3),tf:+v.tf.toFixed(1),car:G.cars.indexOf(v.car)})),echo:S.echo?{delay:S.echo.delay,fb:S.echo.fb}:null}:null})()"
  NEAR="""(()=>{const G=__G,P=G.P;const B=%s;const c=B[0];P.x=c.x+Math.cos(c.a)*5;P.z=c.z-Math.sin(c.a)*5;P._lx=P.x;P._lz=P.z;
    B.slice(1).forEach((b,k)=>{b.x=c.x-Math.sin(c.a)*(4+k*3);b.z=c.z-Math.cos(c.a)*(4+k*3);b.a=c.a;});for(let i=0;i<15;i++){__step(33);P.hp=G.S.maxhp;}
    const d=B.map(b=>Math.hypot(b.x-P.x,b.z-P.z));return {near:G.cars.indexOf(B[d.indexOf(Math.min(...d))]),d:d.map(x=>+x.toFixed(1))}})()"""%BIKES
  q=await g.E(NEAR);sd=await g.E(SND)
  check('近くに5台いても鳴らすのは2台まで、いちばん近いバイクの音は大きい',sd and sd['n']<=2 and any(v['car']==q['near'] and v['tg']>.05 for v in sd['v']),(q,sd))
  check('ビルに反響するこだま（ディレイ 0.15〜0.3秒・はね返り 0.3〜0.45）',sd and sd['echo'] and .15<=sd['echo']['delay']<=.3 and .3<=sd['echo']['fb']<=.45,sd and sd['echo'])
  # 1台に横から5mでついて走り、速さと音の高さを集める（空ぶかしも数える）
  f=await g.E("""(()=>{const G=__G,P=G.P,S=G.BSND;const c=%s[0];const xs=[];let rev=0;for(let i=0;i<300;i++){P.x=c.x+Math.cos(c.a)*5;P.z=c.z-Math.sin(c.a)*5;P._lx=P.x;P._lz=P.z;__step(33);P.hp=G.S.maxhp;
      const v=S.v.find(v=>v.car===c);if(v&&v.tg>0){xs.push([c.v,v.tf]);if(v.rev>0)rev++;}}
    xs.sort((a,b)=>a[0]-b[0]);const k=Math.floor(xs.length/3);const m=a=>a.reduce((s,x)=>s+x[1],0)/Math.max(1,a.length);
    return {n:xs.length,lo:+m(xs.slice(0,k)).toFixed(1),hi:+m(xs.slice(-k)).toFixed(1),vlo:xs.length?xs[0][0]:0,vhi:xs.length?xs[xs.length-1][0]:0,rev}})()"""%BIKES)
  check('速いほど排気音が高い',f['n']>100 and f['hi']>f['lo']+8,f)
  check('ときどき空ぶかし（音が一瞬高くなる）',f['rev']>0,f)
  await g.E("document.getElementById('bMute').click();for(let i=0;i<10;i++)__step(33)")
  sd=await g.E(SND);check('消音にすると鳴らない',sd and all(v['tg']==0 for v in sd['v']),sd)
  await g.E("document.getElementById('bMute').click();for(let i=0;i<10;i++)__step(33)")
  await g.E("(()=>{const G=__G,P=G.P;const B=%s;const c=B[0];P.x=c.x+Math.cos(c.a)*5;P.z=c.z-Math.sin(c.a)*5;P._lx=P.x;P._lz=P.z;c.hp=0;for(let i=0;i<20;i++){__step(33);P.hp=G.S.maxhp;}return 1})()"%BIKES)
  sd=await g.E("(()=>{const G=__G;const c=G.cars.find(c=>c.kind==='moto'&&c.hp<=0&&c.driver===null&&c.npcRider==null&&!c.dead);if(!c)return null;return G.BSND.v.some(v=>v.car&&v.car===c&&v.tg>0)})()")
  check('止めたバイクは鳴らない',sd is False,sd)
  await g.E("(()=>{const G=__G,P=G.P;P.x+=150;P._lx=P.x;for(let i=0;i<15;i++){__step(33);P.hp=G.S.maxhp;}return 1})()")
  sd=await g.E(SND);check('150m 離れると聞こえない',sd and all(v['tg']==0 for v in sd['v']),sd)
  await g.E("(()=>{const G=__G,P=G.P;P.x-=150;P._lx=P.x;for(const c of %s)G.removeCar(c);for(let i=0;i<15;i++){__step(33);P.hp=G.S.maxhp;}return 1})()"%BIKES)
  sd=await g.E(SND);check('バイクがいなくなると鳴らない',sd and all(v['tg']==0 for v in sd['v']),sd)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def main():
  want=sys.argv[1:] or ['ped','ch3','bike','snd']
  async with async_playwright() as p:
    for name in want:
      print('==',name,flush=True);await globals()['t_'+name](p)
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
if __name__=="__main__":asyncio.run(main())
