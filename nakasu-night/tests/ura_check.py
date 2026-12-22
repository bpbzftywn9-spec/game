# 裏ストーリー「留置場の二十日」のテスト（2026年12月22日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「手配度がマックス5になった後に警察官を100人倒したら覆面パトカー8台に囲まれて唐突に逮捕されて留置所に行く裏ストーリーを作って。」
#   「裏ストーリーを拒否するなら500円の課金をしなければならないように設定して。」「20日経ってもクリアできなかったらAでいきましょう。」
#   「この設計で作って公開して」（設計：docs/superpowers/specs/2026-12-22-ura-ryuchijo-design.md）
#   python3 tests/ura_check.py [kara|trigger|arrest|skip|jail|box|days|release]   （なしは全部）
# - kara   ：からくり箱のパズル画面（最短の解き方で10箱とも解ける・動けない動き・最初から・スマホの縦画面に収まり指でなぞって動く）。
import asyncio, json, os, subprocess, sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE);sys.path.insert(0,os.path.join(HERE,'..','tools'))
import car_look_check as T
from karakuri_gen import moves as kmoves, pieces as kpieces, SH as KSH
from playwright.async_api import async_playwright
T.Game.E=lambda s,js,arg=None:s.pg.evaluate(js) if arg is None else s.pg.evaluate(js,arg)  # 引数を渡せるように
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:400],flush=True)
REPLAY=None
def replay():
  global REPLAY
  if REPLAY is None:
    REPLAY=json.loads(subprocess.check_output([sys.executable,os.path.join(HERE,'karakuri_check.py'),'--replay']))
  return REPLAY

async def t_kara(p):
  RP=replay()
  g=await T.Game(p,w=390,h=844).open()
  K=await g.E("__G.KARA")
  for k in RP:
    i=k['i']
    r=await g.E("""(async([i,mv])=>{const G=__G,Kr=G.Kara;window.__solved=[];Kr.onSolve=j=>__solved.push(j);Kr.onChange=null;Kr.open(i);
      const m0=G.mode;let bad=-1;for(let n=0;n<mv.length;n++){const [x,y,dx,dy,c]=mv[n];if(!Kr.tryMove(x,y,dx,dy,c)){bad=n;break;}}
      return {bad,moves:Kr.moves,m0,solved0:__solved.length}})""",[i,k['moves']])
    await g.step(5,300)
    sv=await g.E("window.__solved")
    check(f'{i+1}箱目：最短の解き方（{K[i]["min"]}手）で解けて、解けた知らせが1回だけ来る',r['bad']<0 and r['moves']==K[i]['min'] and sv==[i] and r['solved0']==0 and r['m0']=='kara',[r,sv])
    await g.E("__G.Kara.close()")
  check('閉じると遊ぶ画面に戻る',await g.E("__G.mode==='play'&&document.getElementById('karaov').style.display==='none'"),await g.E("__G.mode"))
  # 動けない動き
  b0=K[0]['b'];w,h=K[0]['w'],K[0]['h']
  legal={(x,y,dx,dy,n) for x,y,dx,dy,n,_ in kmoves(w,h,b0)}
  blocked=None;wall=None
  for c,x,y in kpieces(w,h,b0):
    pw,ph=KSH[c]
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
      nx,ny=x+dx,y+dy
      inb=nx>=0 and ny>=0 and nx+pw<=w and ny+ph<=h
      if inb and (x,y,dx,dy,1) not in legal and blocked is None:blocked=(x,y,dx,dy,1)
      if not inb and wall is None:wall=(x,y,dx,dy,1)
  r=await g.E("""(([a,b])=>{const Kr=__G.Kara;Kr.open(0);const b0=Kr.b;const r1=Kr.tryMove(...a),r2=Kr.tryMove(...b),r3=Kr.tryMove(0,0,0,0,1),r4=Kr.tryMove(a[0],a[1],a[2],a[3],0);
    return {r:[r1,r2,r3,r4],same:Kr.b===b0,moves:Kr.moves}})""",[list(blocked),list(wall)])
  check('ほかの駒にぶつかる動き・枠の外への動き・向きのない動き・0マスの動きは動かず、盤も手数も変わらない',r['r']==[False]*4 and r['same'] and r['moves']==0,[blocked,wall,r])
  # 駒のどのマスを持っても動く（鍵の右下・縦の下・横の右のマスを持って動かす）
  bd='Kk..'+'kkV.'+'..v.'+'Bb..'+'....'
  r=await g.E("""((b)=>{const G=__G;return [G.karaMove(b,4,5,1,1,0,1,1),G.karaMove(b,4,5,2,2,0,1,2),G.karaMove(b,4,5,1,3,1,0,2),G.karaMove(b,4,5,3,4,0,-1,1)]})""",bd)
  exp=['....'+'KkV.'+'kkv.'+'Bb..'+'....','Kk..'+'kk..'+'....'+'BbV.'+'..v.','Kk..'+'kkV.'+'..v.'+'..Bb'+'....',None]
  check('駒のどのマスを持っても動き（鍵の右下・縦の下・横の右）、空きのマスは動かない',r==exp,[r,exp])
  # 最初から
  mv=RP[3]['moves'][:5]
  r=await g.E("""((mv)=>{const G=__G,Kr=G.Kara;Kr.open(3);for(const m of mv)Kr.tryMove(...m);const mid=[Kr.b,Kr.moves];document.getElementById('bKaraReset').click();
    return {mid,b:Kr.b,moves:Kr.moves,orig:G.KARA[3].b,m:document.getElementById('karam').textContent}})""",mv)
  check('「最初から」で盤が始めの並びに戻り、手数が0になる',r['mid'][1]==5 and r['b']==r['orig'] and r['moves']==0 and '0' in r['m'],r)
  # 開く時に盤と手数を渡すと、その続きから
  r=await g.E("""((mv)=>{const G=__G,Kr=G.Kara;Kr.open(3);for(const m of mv)Kr.tryMove(...m);const b=Kr.b;Kr.close();Kr.open(3,b,5);return [Kr.b===b,Kr.moves,G.karaSolved(G.KARA[0].b,4,5)]})""",mv)
  check('盤と手数を渡して開くと続きから（karaSolved は解けていない盤で false）',r==[True,5,False],r)
  await g.E("__G.Kara.close()")
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()
  # スマホの縦画面
  g=await T.Game(p,touch=True,w=390,h=844).open()
  r=await g.E("""(()=>{const Kr=__G.Kara;Kr.open(0);const c=document.getElementById('karac').getBoundingClientRect(),o=document.getElementById('bKaraClose').getBoundingClientRect();
    return {x:c.left,y:c.top,w:c.width,h:c.height,cell:Kr.cellPx,ob:o.bottom,ir:innerWidth,ib:innerHeight}})()""")
  check('fits_phone：390×844 で盤とボタンが画面に収まり、1マスが56px以上',r['x']>=0 and r['x']+r['w']<=r['ir'] and r['y']>=0 and r['ob']<=r['ib'] and r['cell']>=56,r)
  mv=RP[0]['moves'][0]
  exp=await g.E("((mv)=>__G.karaMove(__G.Kara.b,4,5,...mv))",mv)
  cdp=await g.ctx.new_cdp_session(g.pg)
  x,y,dx,dy,n=mv;cell=r['cell']
  # 盤の左上は枠の太さ（0.3マス）の内側
  sx=r['x']+cell*.3+(x+.5)*cell;sy=r['y']+cell*.3+(y+.5)*cell
  await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':sx,'y':sy}]})
  for k in range(1,9):
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':sx+dx*n*cell*k/8,'y':sy+dy*n*cell*k/8}]})
  await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  await g.step(3)
  r2=await g.E("[__G.Kara.b,__G.Kara.moves]")
  check('指でなぞると、なぞった向きにその分だけ1手動く',r2==[exp,1],[r2,exp,mv])
  check('ページのエラーなし（スマホ）',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

SECS={'kara':t_kara}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
