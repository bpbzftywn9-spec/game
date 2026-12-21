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
  # 千代の形は、見えない所（カメラの届く330mより遠い）では描かない。天神・中洲で描く回数を増やさない
  v=await g.E("(()=>{const G=__G,A=G.REGALL&&G.REGALL.E;if(!A)return null;const on=()=>A.filter(m=>m.visible).length;const r={n:A.length,chiyo:on()};"
    "for(const [k,x,z] of [['tenjin',-110,-20],['nakasu',30,0],['nakasu_ne',68,-100]]){G.P.x=x;G.P.z=z;G.P._lx=x;G.P._lz=z;G.setYaw(Math.PI/2);for(let i=0;i<5;i++)__step(33);r[k]=on();}"
    "G.P.x=300;G.P.z=-160;G.P._lx=300;G.P._lz=-160;for(let i=0;i<5;i++)__step(33);r.gofuku=on();return r})()")
  check('千代の形は千代と呉服町では描き、天神・中洲（330mより遠い）では描かない',v and v['n']>5 and v['chiyo']==v['n'] and v['gofuku']==v['n'] and v['tenjin']==0 and v['nakasu']==0 and v['nakasu_ne']==0,v)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

SECS={'wanted':t_wanted,'area':t_area}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
