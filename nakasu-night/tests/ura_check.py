# 裏ストーリー「留置場の二十日」のテスト（2026年12月22日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「手配度がマックス5になった後に警察官を100人倒したら覆面パトカー8台に囲まれて唐突に逮捕されて留置所に行く裏ストーリーを作って。」
#   「裏ストーリーを拒否するなら500円の課金をしなければならないように設定して。」「20日経ってもクリアできなかったらAでいきましょう。」
#   「この設計で作って公開して」（設計：docs/superpowers/specs/2026-12-22-ura-ryuchijo-design.md）
#   python3 tests/ura_check.py [kara|trigger|arrest|skip|jail|box|days|release]   （なしは全部）
# - kara   ：からくり箱のパズル画面（最短の解き方で10箱とも解ける・動けない動き・最初から・スマホの縦画面に収まり指でなぞって動く）。
# - trigger：★5のあいだ・ミッション外で倒した警官だけ数える。手配0で0。100人で逮捕が始まる（部屋・ロープ・屋上では待つ）。
# - arrest ：覆面パトカー8台が輪になって囲む・芦塚刑事のセリフ・選ぶ画面。車に乗ったままでも降ろされる。
# - skip   ：見送り（¥500・モック決済）・やめると選ぶ画面のまま・支払いができない時・予備・遅れて届いた品・何度押しても1回・選ぶ画面で読み直し。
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

ADV="""(()=>{const G=__G,d=G.dlg;if(G.mode==='daily'){document.getElementById('bDailyOk').click();return 2}if(G.mode==='talk'&&d){if(d.typing)G.advance();const l=d.lines[d.i];(window.__lines=window.__lines||[]).push((l[0]||'')+'：'+l[1]);G.advance();return 1}return 0})()"""
async def until(g,js,n=400):
  for i in range(n):
    if await g.E(js):return True
    await g.E(ADV);await g.E('__step(100)');await g.pg.wait_for_timeout(40)
  return False
CALM="(()=>{const G=__G;G.P.inv=1e9;G.P.hp=G.S.maxhp;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;window.__lines=[];return 1})()"
KO="""(([w,mis])=>{const G=__G,P=G.P;G.S.wanted=w;if(mis)G.mission={fake:1};const c=G.spawnActor('cop',P.x+2,P.z+2,{look:'cop',hp:70,dmg:8,speed:4.4,money:0});G.knockOut(c,0);G.knockOut(c,0);G.rm(c);if(mis)G.mission=null;return G.S.uraKO|0})"""
SHOWN="document.getElementById('uraov').style.display==='flex'&&document.getElementById('urab').style.display==='flex'"
async def to_choice(g):
  await g.E(CALM);await g.E("(()=>{const G=__G;G.S.wanted=5;G.S.uraKO=100;G.uraCheck();return 1})()")
  return await until(g,SHOWN)

async def t_trigger(p):
  g=await T.Game(p,w=390,h=700).open();await g.E(CALM)
  r=[await g.E(KO,[4,False]),await g.E(KO,[5,False]),await g.E(KO,[5,True])]
  check('★4で倒しても数えず、★5で倒すと1人（同じ警官を2回倒しても1人）、ミッション中は数えない',r==[0,1,1],r)
  await g.E("(()=>{const G=__G;G.S.wanted=0;G.uraCheck();return 1})()")
  check('手配が0になると数が0に戻る',await g.E("(__G.S.uraKO|0)===0"),await g.E("__G.S.uraKO"))
  await g.E("(()=>{__G.S.uraKO=98;return 1})()");n=await g.E(KO,[5,False])
  for i in range(20):await g.E("(()=>{__G.S.wanted=5;if(__G.mode==='daily')document.getElementById('bDailyOk').click();__step(100);return 1})()")
  check('99人ではまだ逮捕されない',n==99 and await g.E("!__G.Ura.busy"),[n,await g.E("__G.Ura.busy")])
  n=await g.E(KO,[5,False])
  r=[]
  for k in ['G.S.room=G.ROOMS.conv','G.P.rope={}','G.P.y=9','G.P.downT=2']:
    r.append(await g.E("(()=>{const G=__G,s=[G.S.room,G.P.rope,G.P.y,G.P.downT];G.S.wanted=5;%s;G.uraCheck();const b=G.Ura.busy;G.S.room=s[0];G.P.rope=s[1];G.P.y=s[2];G.P.downT=s[3];return b})()"%k))
  check('100人でも部屋の中・ロープ中・屋上・倒れている時は始まらない',n==100 and r==[False]*4,[n,r])
  ok=False
  for i in range(25):
    await g.E("(()=>{__G.S.wanted=5;if(__G.mode==='daily')document.getElementById('bDailyOk').click();__step(100);return 1})()")
    if await g.E("__G.Ura.busy"):ok=True;break
  check('外の道に出ていれば、毎秒の見回りで逮捕が始まる',ok,await g.E("[__G.S.uraKO,__G.mode]"))
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_arrest(p):
  g=await T.Game(p,w=390,h=700).open()
  await g.E(CALM);await g.E("(()=>{const G=__G;G.S.wanted=5;G.S.uraKO=100;G.uraCheck();return 1})()")
  await until(g,"__G.mode==='talk'")
  ring=await g.E("""(()=>{const G=__G,P=G.P,C=G.URA_CARS;return {n:C.length,d:C.map(c=>Math.round(Math.hypot(c.x-P.x,c.z-P.z)*10)/10),ne:C.every(c=>c.noEnter&&c.fukumen&&c.light&&c.g.children.includes(c.light.L)),ask:G.actors.some(a=>a.name==='芦塚刑事')}})()""")
  await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'ura_arrest_talk.png'))
  ok=await until(g,SHOWN)
  r=await g.E("""(()=>{const G=__G,P=G.P,C=G.URA_CARS;return {n:C.length,d:C.map(c=>Math.round(Math.hypot(c.x-P.x,c.z-P.z)*10)/10),ne:C.every(c=>c.noEnter&&c.fukumen&&c.light),
    cops:G.actors.filter(a=>a.type==='cop'&&!a.npc).length,pol:G.cars.filter(c=>c.police).length,lines:window.__lines,mode:G.mode,ask:G.actors.some(a=>a.name==='芦塚刑事')}})()""")
  check('選ぶ画面まで進む',ok,r)
  check('覆面パトカー8台が主人公から8〜16mの輪で囲み（乗れない・屋根に赤い回転灯）、芦塚刑事が目の前に立つ',ring['n']==8 and all(8<=d<=16 for d in ring['d']) and ring['ne'] and ring['ask'],ring)
  check('暗転のあと（選ぶ画面）では、覆面パトカーと芦塚刑事は片づいている',r['n']==0 and not r['ask'],r)
  check('追ってきた警官とパトカーは消える',r['cops']==0 and r['pol']==0,r)
  L=' / '.join(r['lines'])
  check('芦塚刑事「黒田……警官百人は、やりすぎだ。」「公務執行妨害の現行犯で逮捕する。」',('芦塚刑事：黒田……警官百人は、やりすぎだ。' in L) and ('芦塚刑事：公務執行妨害の現行犯で逮捕する。' in L),L)
  t=await g.E("[document.getElementById('bUraGo').textContent,document.getElementById('bUraSkip').textContent]")
  check('選ぶ画面のボタン「裏ストーリーへ進む（留置場へ）」「今回は見送る（¥500）」',t==['裏ストーリーへ進む（留置場へ）','今回は見送る（¥500）'],t)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()
  # from_car
  g=await T.Game(p,w=390,h=700).open();await g.E(CALM)
  r=await g.E("""(()=>{const G=__G,P=G.P;let best=null,bd=1e9;for(const c of G.cars){if(c.bike||c.bus||c.police||c.noEnter||c.dead)continue;const d=Math.hypot(c.x-P.x,c.z-P.z);if(d<bd){bd=d;best=c;}}
    P.x=best.x+2;P.z=best.z;G.enterCar(best);return !!P.car})()""")
  ok=await to_choice(g)
  check('from_car：車に乗ったまま100人目でも、車から降ろされて選ぶ画面まで進む',r and ok and await g.E("!__G.P.car"),[r,ok,await g.E("!!__G.P.car")])
  await g.close()

async def t_skip(p):
  g=await T.Game(p,w=390,h=700).open()
  await to_choice(g)
  m0=await g.E("__G.S.money")
  await g.E("document.getElementById('bUraSkip').click()")
  await T_confirm(g,False);await g.step(3)
  check('確認画面で「やめる」を押すと、選ぶ画面のまま',await g.E(SHOWN),await g.E("__G.mode"))
  await g.E("(()=>{__G.Kinko.mock=false;document.getElementById('bUraSkip').click();return 1})()");await g.pg.wait_for_timeout(200)
  t=await g.E("[document.getElementById('toast').textContent,document.getElementById('pconf').style.display]")
  check('支払いができない時は「今は支払いができません。少し待ってからもう一度お試しください」で、選ぶ画面のまま',t[0]=='今は支払いができません。少し待ってからもう一度お試しください' and t[1]!='flex' and await g.E(SHOWN),t)
  await g.E("(()=>{const G=__G;G.Kinko.mock=true;window.__h0=G.Kinko.ent.history.length;window.__pc=0;const o=document.getElementById('pconf');new MutationObserver(()=>{if(o.style.display==='flex')window.__pc++;}).observe(o,{attributes:true});const b=document.getElementById('bUraSkip');b.click();b.click();b.click();return 1})()")
  await T_confirm(g,True)
  ok=await until(g,"!document.getElementById('uraov').style.display.includes('flex')&&__G.mode==='play'",150)
  r=await g.E("""(()=>{const G=__G;return {pc:window.__pc,h:G.Kinko.ent.history.length-window.__h0,last:G.Kinko.ent.history.slice(-1)[0].id,w:G.S.wanted,ko:G.S.uraKO|0,cars:G.URA_CARS.length,fuk:G.cars.filter(c=>c.fukumen).length,jail:!!(G.S.ura&&G.S.ura.jail),toast:document.getElementById('toast').textContent,ask:G.actors.some(a=>a.name==='芦塚刑事'),m:G.S.money}})()""")
  check('double_tap：見送るを3回押しても、確認画面も購入も1回だけ',r['pc']==1 and r['h']==1 and r['last']=='ura_skip',r)
  check('モックの¥500で見送ると、手配0・数0・覆面パトカーと芦塚刑事が消え、留置されず「裏ストーリーを見送った」',ok and r['w']==0 and r['ko']==0 and r['cars']==0 and r['fuk']==0 and not r['jail'] and r['toast']=='裏ストーリーを見送った' and not r['ask'] and r['m']==m0,r)
  # 遅れて届いた品は予備に
  n=await g.E("(()=>{const G=__G;G.Kinko.waitOrder='o_wait';G.uraGrant('o_wait');const a=G.Kinko.ent.ura_spare|0;G.Kinko.waitOrder=null;G.uraGrant('o_late');return [a,G.Kinko.ent.ura_spare|0]})()")
  check('待っている注文の品は予備にせず、遅れて届いた品（ura_skip）は予備が1つ増える',n==[0,1],n)
  await to_choice(g)
  t=await g.E("document.getElementById('bUraSkip').textContent")
  await g.E("(()=>{window.__pc=0;window.__h0=__G.Kinko.ent.history.length;document.getElementById('bUraSkip').click();return 1})()")
  ok=await until(g,"__G.mode==='play'&&!__G.URA_CARS.length",150)
  r=await g.E("[window.__pc,__G.Kinko.ent.history.length-window.__h0,__G.Kinko.ent.ura_spare|0,__G.S.wanted]")
  check('予備があればボタンが「今回は見送る（予備を使う）」で、購入の画面なしで見送れて予備が0になる',t=='今回は見送る（予備を使う）' and ok and r==[0,0,0,0],[t,ok,r])
  # 選ぶ画面に予備が届いたら、その場で見送る
  await to_choice(g)
  await g.E("(()=>{__G.uraGrant('o_late2');return 1})()")
  ok=await until(g,"__G.mode==='play'&&!__G.URA_CARS.length",150)
  check('選ぶ画面のあいだに遅れて届いたら、その場で見送る（予備は残らない）',ok and await g.E("(__G.Kinko.ent.ura_spare|0)===0&&__G.S.wanted===0"),await g.E("[__G.Kinko.ent.ura_spare,__G.mode]"))
  # 選ぶ画面で読み直す
  await to_choice(g)
  m0=await g.E("__G.S.money");await g.E("__G.save()")
  await g.pg.reload(wait_until='domcontentloaded')
  for i in range(1500):
    if await g.E("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await g.E('window.__step&&__step(50)');await g.pg.wait_for_timeout(20)
  await g.play()
  r=await g.E("[!!(__G.S.ura&&__G.S.ura.jail),__G.S.room?__G.S.room.n:null,__G.S.money,__G.URA_CARS.length,__G.mode]")
  check('reload_on_choice：選ぶ画面で読み直すと、留置されず、お金も減らず、街から始まる',r==[False,None,m0,0,'play'],[r,m0])
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def T_confirm(g,yes):
  for i in range(150):
    if await g.E("document.getElementById('pconf').style.display==='flex'"):break
    await g.pg.wait_for_timeout(20)
  if yes:await g.E("(()=>{const c=document.getElementById('pcok');c.checked=true;c.onchange();document.getElementById('bPcBuy').click();return 1})()")
  else:await g.E("document.getElementById('bPcNo').click()")
  await g.pg.wait_for_timeout(120)

SECS={'kara':t_kara,'trigger':t_trigger,'arrest':t_arrest,'skip':t_skip}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
