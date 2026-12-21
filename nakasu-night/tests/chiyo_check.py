# 千代エリア・車の買取り屋・手配中の地下街とカジノのテスト（2026年12月22日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの依頼「警察に追われている時でも天神地下街とカジノには入れるようにゲームを修正してください。
#   実際の地理に基づいて、千代エリアを追加して車の買取り屋さんを設置してください。」
#   「②で作って、五回に一回は窃盗の疑いで警察に追われる設定にして」
#   python3 tests/chiyo_check.py [wanted|area|kai]   （なしは全部）
# - wanted：手配中でも地下街の入口とカジノに入れる。中にいると手配度が下がる。ほかの店（コンビニなど）は入れないまま。
# - area  ：千代エリア（石堂川・橋・道・歩ける所・目印・地図・地区のまとめ）。
# - kai   ：車の買取り屋（値段・売れない車・自分の高級車・課金の車・査定のボタン・5回に1回の窃盗の疑い・セーブ）。
import asyncio, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import car_look_check as T
from playwright.async_api import async_playwright
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:400],flush=True)

async def leave(g):
  await g.E("(async()=>{const G=__G;if(G.S.room){G.S.shopIn=null;await G.exitRoom();}})()")
  for i in range(30):
    if await g.E("!__G.S.room"):break
    await g.step(3)

async def t_wanted(p):
  g=await T.Game(p,w=390,h=700).open()
  # 地下街の入口（扉の種類 chika）
  r=await g.E("""(async()=>{const G=__G;const d=G.SHOPDOORS.find(d=>d.cat==='chika');G.P.x=d.x;G.P.z=d.z;G.S.wanted=3;await G.enterShopDoor(d);return [d.nm,G.S.room&&G.S.room.n,G.S.wanted]})()""")
  await g.step(5)
  check('手配中（★3）でも天神地下街の入口から入れる',await g.E("__G.S.room===__G.ROOMS.chika"),r)
  await g.step(650,100)  # 1コマ0.1秒（ゲームの上限）×650＝65秒
  check('地下街の中にいると手配度が下がって0になる（60秒）',await g.E("__G.S.wanted===0"),await g.E("__G.S.wanted"))
  await leave(g)
  # カジノ
  r=await g.E("(async()=>{const G=__G;G.S.wanted=3;await G.enterCasino();return [G.S.room&&G.S.room.n,G.S.wanted]})()")
  await g.step(5)
  check('手配中（★3）でもカジノに入れる',await g.E("__G.S.room===__G.ROOMS.casino"),r)
  await leave(g)
  # ほかの店の扉は入れないまま
  r=await g.E("""(async()=>{const G=__G;const d=G.SHOPDOORS.find(d=>d.cat!=='chika');G.S.wanted=2;await G.enterShopDoor(d);return [d.nm,d.cat,G.S.room&&G.S.room.n]})()""")
  await g.step(5)
  check('手配中はほかの店（地下街以外の扉）には入れないまま',await g.E("!__G.S.room"),r)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_area(p):
  g=await T.Game(p,w=390,h=700).open()
  ok=await g.E("!!__G.CHIYO&&!!__G.CHIYO_LM")
  check('千代の定数（CHIYO・CHIYO_LM）がある',ok)
  if not ok:
    await g.close();return
  a=await g.E("""(()=>{const G=__G;const n=(x,z)=>{const a=G.areaOf(x,z);return a&&a.n};return {a1:n(470,-160),a2:n(560,-400),a3:n(300,-160),r:n(411,-160)}})()""")
  check('千代の陸は「千代エリア」（国道3号の西・東公園のあたり）',a['a1']=='千代エリア' and a['a2']=='千代エリア',a)
  check('石堂川の西（博多側の x 300）は今まで通り千代ではない',a['a3']!='千代エリア',a)
  check('石堂川の上ではエリア名が「石堂川」',a['r']=='石堂川',a)
  w=await g.E("""(()=>{const G=__G;return {river:G.isWater(411,-160),b1:G.isWater(411,-100),b2:G.isWater(411,-230),b3:G.isWater(411,-451),
    land:G.walkable(521,-60),south:G.walkable(500,50),east:G.walkable(650,-200),sea:G.isWater(560,-480)}})()""")
  check('石堂川は水、明治通り・昭和通り・那の津通りの橋は渡れる',w['river'] and not w['b1'] and not w['b2'] and not w['b3'],w)
  check('千代の中は歩ける・千代の南（z>−30）と東の外は歩けない・北は海',w['land'] and not w['south'] and not w['east'] and w['sea'],w)
  r=await g.E("""(()=>{const G=__G;const R=G.ROADS;const f=n=>R.find(r=>r.n===n);return {kokutai:f('国体道路').x1,meiji:f('明治通り').x1,showa:f('昭和通り').x1,nanotsu:f('那の津通り').x1,r3:(f('国道3号')||{}).x0,z300:R.find(r=>r.z0===294&&r.x0===84).x1}})()""")
  check('明治通り・昭和通りは千代の東の端（640）まで、那の津通りは国道3号（528）まで',r['meiji']==640 and r['showa']==640 and r['nanotsu']==528,r)
  check('国体道路と z300 の道は今まで通り x 400 まで、国道3号がある（x 514）',r['kokutai']==400 and r['z300']==400 and r['r3']==514,r)
  lm=await g.E("""(()=>{const G=__G,L=G.CHIYO_LM,C=G.CHIYO;const o={};for(const k in L){const q=L[k];o[k]=[q.x>=C.x0&&q.x<=C.x1&&q.z>=C.z0&&q.z<=C.z1,!!G.inBld(q.x,q.z,.5)];}return o})()""")
  check('目印5つ（県庁・東公園・崇福寺・地下鉄 千代県庁口・千鳥橋）が千代にある',set(lm)>={'kencho','park','sofuku','sub','chidori'} and all(v[0] for v in lm.values()),lm)
  check('県庁・崇福寺・地下鉄の入口は建物（当たり判定）',lm.get('kencho',[0,0])[1] and lm.get('sofuku',[0,0])[1] and lm.get('sub',[0,0])[1],lm)
  fl=await g.E("__G.fmLandmarks().map(l=>l[1]).join('|')")
  check('全体マップの目印に「千代屋」「福岡県庁」「崇福寺」',all(k in fl for k in ['千代屋','福岡県庁','崇福寺']),fl[-120:])
  t=await g.E("__G.geoTile(500,-200)")
  check('千代の形は東の地区「@E」にまとまる',t=='@E',t)
  await g.E("(()=>{const G=__G;G.P.x=470;G.P.z=-160;G.P.y=0;G.P._lx=G.P.x;G.P._lz=G.P.z;})()")
  await g.step(40)
  hud=await g.E("[document.getElementById('arealb').textContent,document.querySelector('#areaname .a').textContent,document.querySelector('#areaname .e').textContent]")
  check('千代に立つと地名「千代」とエリア名「千代エリア／CHIYO」が出る',hud[0]=='千代' and hud[1]=='千代エリア' and hud[2]=='CHIYO',hud)
  g2=await T.Game(p,w=390,h=700).open(play=False)  # 遊び始めると形の手元の写しを捨てるので、始める前に調べる
  w=await g2.E("(()=>{const o=[];for(const m of __G.REGALL.E||[]){const g=m.geometry;g.computeBoundingBox();if(g.boundingBox.min.x<399)o.push([Math.round(g.boundingBox.min.x),Math.round(g.boundingBox.max.x)]);}return o})()")
  sg=await g2.E("(()=>{let span=0,eE=0,e=0;const E=new Set(__G.REGALL.E||[]);for(const k in __G.SIGNGEO){const m=__G.SIGNGEO[k].mesh;if(!m)continue;const g=m.geometry;g.computeBoundingBox();const b=g.boundingBox;if(b.min.x<399&&b.max.x>=400)span++;if(b.min.x>=399){e++;if(E.has(m))eE++;}}return {span,e,eE}})()")
  await g2.close()
  check('千代の地区「@E」の形は石堂川より東だけ（博多側の道や地面が混ざると、中洲で消えてしまう）',w==[],w)
  # 同じ文字の看板を1つにまとめる時、千代の看板は別にまとめる（まとめると範囲が千代まで広がり、天神・中洲で画面の外の看板まで描いてしまう）
  check('看板は千代と石堂川より西で別にまとめ、千代の看板は遠い時に描かない',sg['span']==0 and sg['e']>0 and sg['eE']==sg['e'],sg)
  # 千代の形は、見えない所（カメラの届く330mより遠い）では描かない。天神・中洲で描く回数を増やさない
  v=await g.E("(()=>{const G=__G,A=G.REGALL&&G.REGALL.E;if(!A)return null;const on=()=>A.filter(m=>m.visible).length;const r={n:A.length,chiyo:on()};"
    "for(const [k,x,z] of [['tenjin',-110,-20],['nakasu',30,0],['nakasu_ne',68,-100]]){G.P.x=x;G.P.z=z;G.P._lx=x;G.P._lz=z;G.setYaw(Math.PI/2);for(let i=0;i<5;i++)__step(33);r[k]=on();}"
    "G.P.x=300;G.P.z=-160;G.P._lx=300;G.P._lz=-160;for(let i=0;i<5;i++)__step(33);r.gofuku=on();return r})()")
  check('千代の形は千代と呉服町では描き、天神・中洲（330mより遠い）では描かない',v and v['n']>5 and v['chiyo']==v['n'] and v['gofuku']==v['n'] and v['tenjin']==0 and v['nakasu']==0 and v['nakasu_ne']==0,v)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_kai(p):
  # 車の買取り屋「くるま買取 千代屋」：値段・売れない車・自分の高級車・査定の枠のボタン・5回に1回の手配・セーブ
  g=await T.Game(p,w=390,h=700).open()
  ok=await g.E("!!(__G.KAI&&__G.kaiQuote&&__G.kaiSell&&__G.openKaitori&&__G.inKaiBay)")
  check('買取り屋の関数（KAI・kaiQuote・kaiSell・openKaitori・inKaiBay）がある',ok)
  if not ok:
    await g.close();return
  q=await g.E("""(()=>{const G=__G,S=G.S;S.wanted=0;const mk=(k,hp)=>{const c=G.spawnCar(560,-170,0,k,{parked:true});if(hp!=null)c.hp=hp;return c;};
    const q=c=>{const r=G.kaiQuote(c);G.removeCar(c);return r;};const r={car:q(mk('car')).yen,car75:q(mk('car',75)).yen,car0:q(mk('car',0)).yen,taxi:q(mk('taxi')).yen,van:q(mk('van')).yen,moto:q(mk('moto')).yen,scooter:q(mk('scooter')).yen};
    const pc=q(mk('police')),bs=q(mk('bus'));r.police=[pc.ok,pc.why];r.bus=[bs.ok,bs.why];S.wanted=2;const w=q(mk('car'));S.wanted=0;r.wanted=[w.ok,w.why];return r})()""")
  check('値段：乗用車 50,000・hp75 で 37,500・hp0 で 25,000・タクシー 40,000・バン 40,000・バイク 30,000・スクーター 10,000',
    q['car']==50000 and q['car75']==37500 and q['car0']==25000 and q['taxi']==40000 and q['van']==40000 and q['moto']==30000 and q['scooter']==10000,q)
  check('パトカー・バスは売れない（「パトカーは買えん！」「バスは引き取れん」）',q['police']==[False,'パトカーは買えん！'] and q['bus']==[False,'バスは引き取れん'],q)
  check('手配中は売れない（「追われとる客とは取引せん」）',q['wanted']==[False,'追われとる客とは取引せん'],q)
  r=await g.E("""(()=>{const G=__G,S=G.S;S.wanted=0;S.kai={n:2,hit:4};S.luxc.l_saloon=1;S.eq.car='l_saloon';const c=G.callMyCar('car');const q=G.kaiQuote(c);const m0=S.money;const s=G.kaiSell(c);
    return {yen:q.yen,own:q.own,sold:!!s,dm:S.money-m0,lux:S.luxc.l_saloon||0,eq:S.eq.car||null,inCars:G.cars.includes(c),n:S.kai.n,wanted:S.wanted}})()""")
  check('自分の高級車（サルーン 700万）は 420万（6割）で売れる',r['yen']==4200000 and r['own'] and r['sold'] and r['dm']==4200000,r)
  check('売った高級車はマイカーから外れ、持ち物からも消え、街からも消える（呼んでも来ない）',r['lux']==0 and r['eq'] is None and not r['inCars'],r)
  check('高級車を売っても5回の数は変わらず、手配もされない',r['n']==2 and r['wanted']==0,r)
  r=await g.E("""(()=>{const G=__G,S=G.S;const id=Object.keys(G.PREM).find(k=>G.PREM[k].cat==='car');if(!id)return null;S.own[id]=1;S.eq.car=id;const c=G.callMyCar('car');const q=G.kaiQuote(c);
    G.removeCar(c);S.eq.car=null;delete S.own[id];return [id,q.ok,q.why]})()""")
  check('課金の車は売れない（「組の金庫の車は売れない」）',r and r[1] is False and r[2]=='組の金庫の車は売れない',r)
  r=await g.E("""(()=>{const G=__G,S=G.S,P=G.P,K=G.KAI.bay;S.wanted=0;const c=G.spawnCar((K.x0+K.x1)/2,(K.z0+K.z1)/2,0,'car',{parked:true});P.x=c.x+3;P.z=c.z;G.enterCar(c);S.wanted=0;c.v=0;
    G.updCtx();const a=[G.inKaiBay(c),G.ctxLabel];c.v=5;G.updCtx();a.push(G.ctxLabel);c.v=0;G.updCtx();
    G.openKaitori(c);const sh=document.getElementById('shop');const txt=sh.textContent;a.push(sh.style.display,G.mode,/売る/.test(txt)&&/37,500|50,000/.test(txt.replace(/￥/g,'¥')),txt.slice(0,160));
    const bt=[...document.querySelectorAll('#shopitems button')].find(b=>/やめる/.test(b.textContent));if(bt)bt.click();a.push(sh.style.display,G.mode,P.car===c);
    c.x=521;c.z=-300;G.updCtx();a.push(G.inKaiBay(c),G.ctxLabel);G.exitCar(true);G.removeCar(c);return a})()""")
  check('査定の枠に止まると、ボタンが「降りる」から「査定」に変わる（走っている時は「降りる」）',r[0] and r[1]=='査定' and r[2]=='降りる',r)
  check('「査定」で値段と「売る」が出て、「やめる」で閉じて車に乗ったまま',r[3]=='flex' and r[4]=='shop' and r[5] and r[7]=='none' and r[8]=='play' and r[9],r)
  check('枠の外ではボタンは「降りる」',r[10] is False and r[11]=='降りる',r)
  r=await g.E("""(()=>{const G=__G,S=G.S,K=G.KAI.bay;S.kai={n:0,hit:Math.floor(Math.random()*5)};const h=[],w=[];let toast='';
    for(let i=0;i<10;i++){S.wanted=0;const c=G.spawnCar((K.x0+K.x1)/2,(K.z0+K.z1)/2,0,'car',{parked:true});const r=G.kaiSell(c);h.push(!!(r&&r.police));w.push(S.wanted);if(r&&r.police)toast=document.getElementById('toast').textContent;if(G.cars.includes(c))h.push('残った');}
    S.wanted=0;for(const a of G.actors.slice())if(a.type==='cop')G.rm(a);return {h,w,toast,first:h.slice(0,5).filter(x=>x===true).length,second:h.slice(5,10).filter(x=>x===true).length,kai:S.kai}})()""")
  check('街の車を10回売ると、窃盗の疑いで手配されるのはちょうど2回（5回の組ごとに1回）',r['first']==1 and r['second']==1 and len(r['h'])==10,r)
  check('当たった時は手配度★2以上・「窃盗の疑いで警察に追われている！」',all(w>=2 for x,w in zip(r['h'],r['w']) if x is True) and '窃盗の疑い' in r['toast'],r)
  await g.E("(()=>{__G.S.kai={n:3,hit:4};__G.save();return 1})()")
  await g.pg.reload(wait_until='domcontentloaded')
  for i in range(1500):
    if await g.E("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await g.E('window.__step&&__step(50)');await g.pg.wait_for_timeout(20)
  await g.play()
  k=await g.E("__G.S.kai")
  check('セーブして読み直しても5回の数が続く（n・hit が同じ）',k=={'n':3,'hit':4},k)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

SECS={'wanted':t_wanted,'area':t_area,'kai':t_kai}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
