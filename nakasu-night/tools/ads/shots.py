# 広告用のプレイ画面の撮影（1コマずつ）。引数：出力の親フォルダ dpr ショット名...
import asyncio,sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cap import *
TP=TPJS
ROOF_B="G.BLD.filter(b=>b.x0<=7&&b.x1>=7&&b.z0<=-14&&b.z1>=-14).sort((a,b)=>b.h-a.h)[0]"
CAMF="window.__cam={p:__G.V3(%s),t:__G.V3(%s)};"
SPAWN5="""(()=>{const G=__G,P=G.P;for(let i=0;i<5;i++){const a=%f+(i-2)*.55;const r=4.2+(i%%2)*1.3;
  const e=G.spawn('thug',P.x+Math.sin(a)*r,P.z+Math.cos(a)*r,{look:'thug',hostile:true,m:true,hp:34,dmg:3,speed:3.2,name:'半グレ'});e.hp=e.maxhp=12;e.guard=0;}
  P.heat=40;P.hp=200;G.S.maxhp=200;window.__fight=%s;window.__heatOK=false;return 1})()"""
# n 人を前の半円に出す（第十部〜第十三部の広告用。look は 'blue'（第十一部の青い服）・'suit'・'thug'）
SPAWNN="""(()=>{const G=__G,P=G.P,n=%d,looks=%s;for(let i=0;i<n;i++){const a=%f+(i-(n-1)/2)*%f;const r=4.2+(i%%2)*1.3;
  const e=G.spawn('thug',P.x+Math.sin(a)*r,P.z+Math.cos(a)*r,{look:looks[i%%looks.length],hostile:true,m:true,hp:34,dmg:3,speed:3.2,name:'%s'});e.hp=e.maxhp=12;e.guard=0;}
  P.heat=40;P.hp=200;G.S.maxhp=200;window.__fight=%s;window.__heatOK=false;return 1})()"""
F='('+FIGHT+')'
SHOTS={
 # --- 第十部〜第十三部の広告（2026年12月20日）---
 # 天神の広場で、青い服の8人に囲まれる（HUD あり）
 'fightblue':dict(n=120,hud=True,setup=[TP%(-150,-22,3.1416,3.1416),'RUN40',SPAWNN%(8,'["blue"]',3.1416,.5,'怒羅炎門',F)],
   per="(()=>{const G=__G,P=G.P,i=$I;if(i===120){P.heat=100;window.__heatOK=true;}if(i===165)window.__heatOK=false;return __fight(i)})()"),
 # 同じ広場で、映画のように（HUD なし・カメラを少し回す・極）
 'fightblue2':dict(n=110,hud=False,setup=[TP%(-150,-22,3.1416,3.1416),'RUN40',SPAWNN%(8,'["blue"]',3.1416,.5,'怒羅炎門',F)],
   per="(()=>{const G=__G,P=G.P,i=$I;G.setYaw(3.1416-.3+.5*i/110);if(i===45){P.heat=100;window.__heatOK=true;}if(i===95)window.__heatOK=false;return __fight(i)})()"),
 # 中洲のネオンの通りで、スーツと半グレの5人（HUD あり）
 'fightsuit':dict(n=100,hud=True,setup=[TP%(30,-40,0,0),'RUN40',SPAWNN%(5,'["suit","thug"]',0,.55,'手下',F)],
   per="(()=>{const G=__G,P=G.P,i=$I;if(i===50){P.heat=100;window.__heatOK=true;}if(i===90)window.__heatOK=false;return __fight(i)})()"),
 # 港の道を車で走る（夜・雨）
 'carport':dict(n=75,hud=False,setup=[TP%(250,-451,1.5708,1.5708),'RUN20',"(()=>{const G=__G;const c=G.spawnCar(252,-451,1.5708,'car',{parked:true});G.enterCar(c);return 1})()",'RUN10'],
   per="(()=>{const G=__G;G.stick.x=0;G.stick.y=1;return 1})()"),
 # 大名の雨の路地を歩く（カメラを少し回す）
 'rainwalk':dict(n=75,hud=False,setup=[TP%(-300,-60,1.5708,1.5708),'RUN40'],
   per="(()=>{const G=__G;G.stick.x=0;G.stick.y=.6;G.setYaw(1.5708+.25-.35*$I/75);return 1})()"),
 # 大名の路地で、スーツの5人（HUD あり）
 'fightrain':dict(n=80,hud=True,setup=[TP%(-300,-60,1.5708,1.5708),'RUN40',SPAWNN%(5,'["suit"]',1.5708,.55,'スーツの男',F)],
   per="(()=>{const G=__G,P=G.P,i=$I;if(i===40){P.heat=100;window.__heatOK=true;}if(i===75)window.__heatOK=false;return __fight(i)})()"),
 # --- ここから前回（2026年12月18日）の広告 ---
 # 1. 橋の上から「ようこそ中洲へ」の門へ歩く（低いカメラ・固定）
 'gate':dict(n=96,hud=False,setup=[TP%(-30,2.2,1.5708,1.5708),'RUN30'],
   per="(()=>{const G=__G;G.stick.x=0;G.stick.y=.8;G.setYaw(1.5708+.35-.25*$I/96);return 1})()"),
 # 2. 屋台の通り（ふつうのカメラで歩く）
 'yatai':dict(n=84,hud=False,setup=[TP%(-3.4,14,0,0),'RUN30'],per="(()=>{const G=__G;G.stick.x=0;G.stick.y=.75;G.setYaw(.18*Math.sin($I/84*Math.PI));return 1})()"),
 # 3. けんか（HUD あり）：ネオンの通りで5人
 'fighthud':dict(n=270,hud=True,setup=[TP%(30,-40,0,0),'RUN40',SPAWN5%(0,'('+FIGHT+')')],
   per="(()=>{const G=__G,P=G.P,i=$I;if(i===105){P.heat=100;window.__heatOK=true;}if(i===150)window.__heatOK=false;return __fight(i)})()"),
 # 3b. けんか（HUD あり）：横からのカメラ
 'fighthud2':dict(n=150,hud=True,setup=[TP%(30,-30,0,1.1),'RUN40',SPAWN5%(0,'('+FIGHT+')')],
   per="(()=>{const G=__G,P=G.P,i=$I;G.setYaw(1.1+.25*i/150);if(i===55){P.heat=100;window.__heatOK=true;}if(i===100)window.__heatOK=false;return __fight(i)})()"),
 # 4. けんか（HUD なし）：映画のように
 'fight':dict(n=150,hud=False,setup=[TP%(30,-40,0,0),'RUN40',SPAWN5%(0,'('+FIGHT+')')],
   per="(()=>{const G=__G,P=G.P,i=$I;if(i===40){P.heat=100;window.__heatOK=true;}if(i===85)window.__heatOK=false;return __fight(i)})()"),
 # 5. 天神の広場（雨・傘の人）
 'tenjin':dict(n=75,hud=False,setup=[TP%(-150,24,3.1416,3.1416),'RUN40'],per="(()=>{const G=__G;G.stick.x=0;G.stick.y=.7;return 1})()"),
 # 6. 屋上から街を見る（カメラを回す）
 'roof':dict(n=75,hud=False,setup=[TP%(-4,-14,-1.5708,-1.5708),'RUN30',
   "(()=>{const G=__G,P=G.P,b="+ROOF_B+";G.S.tools.rope=3;P.x=b.x0+.55;P.z=(b.z0+b.z1)/2;P.y=b.h;P.vy=0;P._lx=P.x;P._lz=P.z;P.a=-Math.PI/2;G.setYaw(-Math.PI/2);window.__B=b;return 1})()",'RUN6'],
   per="(()=>{const G=__G,P=G.P,k=$I/75;window.__cam={p:G.V3(P.x+2.4-.5*k,P.y+1.75,P.z+1.6-1.2*k),t:G.V3(P.x-26,P.y-13,P.z-6+6*k)};return 1})()"),
 # 7. ロープで壁を降りる（外からのカメラ）
 'rope':dict(n=96,hud=False,setup=[TP%(-4,-14,-1.5708,-1.5708),'RUN30',
   "(()=>{const G=__G,P=G.P,b="+ROOF_B+";G.S.tools.rope=3;P.x=b.x0+.55;P.z=(b.z0+b.z1)/2;P.y=b.h;P.vy=0;P._lx=P.x;P._lz=P.z;P.a=-Math.PI/2;G.setYaw(-Math.PI/2);return 1})()",'RUN6',
   "(()=>{const G=__G;const e=G.ropeEdge();if(e)G.startRope(e);return !!e})()",'RUN10'],
   per="(()=>{const G=__G,P=G.P;const y=Math.max(2,P.y);window.__cam={p:G.V3(P.x-3.0,y+.9,P.z+2.2),t:G.V3(P.x+.3,y-.6,P.z)};return 1})()"),
 # 8. 車でネオンの通りを走る
 'car':dict(n=90,hud=False,setup=[TP%(30,-50,0,0),'RUN20',"(()=>{const G=__G;const c=G.spawnCar(30,-48,0,'car',{parked:true});G.enterCar(c);return 1})()",'RUN10'],
   per="(()=>{const G=__G;G.stick.x=0;G.stick.y=1;return 1})()"),
 # 9. 大濠公園の池（カメラをゆっくり回す）
 'ohori':dict(n=75,hud=False,setup=[TP%(-571,-4,-1.5708,-1.5708),'RUN50'],per="(()=>{const G=__G;G.stick.x=0;G.stick.y=0;G.setYaw(-Math.PI/2-.45+.9*$I/75);return 1})()"),
 # 10. 天神地下街
 'chika':dict(n=75,hud=False,setup=["__G.enterChika(__G.CHIKA_EXITS[0])",'RUN60'],per="(()=>{const G=__G;G.stick.x=0;G.stick.y=.7;return 1})()"),
}
async def shoot(b,root,dpr,name):
  s=SHOTS[name];c=await Cap(b,dpr=dpr,hud=s['hud']).open()
  await c.pg.add_style_tag(content="#obj{display:none!important}")
  await c.E(NOMARK)
  for js in s['setup']:
    if js.startswith('RUN'):await c.run(int(js[3:]))
    else:await c.E(js)
  dt=await c.shoot(os.path.join(root,name),s['n'],per=s['per'])
  info=await c.E("[__G.P.x.toFixed(1),__G.P.y.toFixed(1),__G.P.z.toFixed(1),__G.hostiles().filter(e=>!e.dead&&!e.down).length,__G.mode]")
  print(name,'frames',s['n'],'sec',round(dt,1),info,'errs',c.errs[:2],flush=True)
  await c.close()
async def main():
  root,dpr,names=sys.argv[1],float(sys.argv[2]),sys.argv[3:]
  async with async_playwright() as p:
    b=await browser(p)
    for n in names:await shoot(b,root,dpr,n)
    await b.close()
asyncio.run(main())
