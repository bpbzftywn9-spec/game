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

SECS={'wanted':t_wanted}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
