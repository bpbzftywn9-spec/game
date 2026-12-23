# 裏ストーリー「留置場の二十日」のテスト（2026年12月22日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「手配度がマックス5になった後に警察官を100人倒したら覆面パトカー8台に囲まれて唐突に逮捕されて留置所に行く裏ストーリーを作って。」
#   「裏ストーリーを拒否するなら500円の課金をしなければならないように設定して。」「20日経ってもクリアできなかったらAでいきましょう。」
#   「この設計で作って公開して」（設計：docs/superpowers/specs/2026-12-22-ura-ryuchijo-design.md）
#   python3 tests/ura_check.py [look|kara|trigger|arrest|renkou|skip|jail|box|days|release]   （なしは全部）
# - renkou ：「進む」のあと連行（後ろ手に手錠・芦塚刑事・覆面パトカー3台・「乗れ。」・走り去る）→取調室。途中で閉じても留置場から。見送りでは出ない（12月23日）。
# - look   ：宗七のタンクトップとグレーのスウェット・芦塚刑事の顔（主人公・瀬尾弁護士・宗七と違う）と灰色の背広（12月23日）。
# - kara   ：からくり箱のパズル画面（最短の解き方で10箱とも解ける・動けない動き・最初から・スマホの縦画面に収まり指でなぞって動く）。
# - trigger：★5のあいだ・ミッション外で倒した警官だけ数える。手配0で0。100人で逮捕が始まる（部屋・ロープ・屋上では待つ）。
# - arrest ：覆面パトカー8台が輪になって囲む・芦塚刑事のセリフ・選ぶ画面。車に乗ったままでも降ろされる。
# - skip   ：見送り（¥500・モック決済）・やめると選ぶ画面のまま・支払いができない時・予備・遅れて届いた品・何度押しても1回・選ぶ画面で読み直し。
# - jail   ：留置場へ（芦塚刑事・宗七のセリフ）・出口なし・外へ歩けない・電話とタクシーは使えない・左上の日数・保存と読み込み・古いセーブ。
# - box    ：1日1箱・「次の箱は明日」・駒の位置の保存・次の日の面会室（瀬尾弁護士）。
# - days   ：20日目はそのまま・21日目でやり直し（開けた数は残る）・時計を戻した時・日本時間の日付。
# - release：10箱目で釈放・県庁の前・手配0・SNSの投稿。
import asyncio, json, math, os, subprocess, sys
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

JAILED="(__G.mode==='play'&&!!__G.S.ura&&__G.S.ura.jail&&__G.S.room===__G.ROOMS.jail&&!__G.J.busy)"
async def to_jail(g,via_choice=False):
  await g.E(CALM)
  if via_choice:
    await to_choice(g);await g.E("document.getElementById('bUraGo').click()")
  else:await g.E("(()=>{__G.Ura.busy=true;__G.jailStart();return 1})()")
  return await until(g,JAILED,600)
NODAILY="(()=>{for(let i=0;i<3&&__G.mode==='daily';i++)document.getElementById('bDailyOk').click();return __G.mode})()"
DAYS="((n)=>new Date(Date.parse(__G.jstDay()+'T00:00:00Z')+n*864e5).toISOString().slice(0,10))"
async def cont(g):
  await g.E("document.getElementById('bCont').click()")
  for i in range(300):
    if await g.E("__G.mode!=='title'&&__G.mode!=='loading'"):break
    await g.E('__step(50)');await g.pg.wait_for_timeout(20)
async def reload(g):
  await g.pg.reload(wait_until='domcontentloaded')
  for i in range(1500):
    if await g.E("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await g.E('window.__step&&__step(50)');await g.pg.wait_for_timeout(20)
  await cont(g)
async def solve_box(g,i,upto=None):
  mv=replay()[i]['moves'][:upto]
  return await g.E("""((mv)=>{const K=__G.Kara;let bad=-1;for(let n=0;n<mv.length;n++){const [x,y,dx,dy,c]=mv[n];if(!K.tryMove(x,y,dx,dy,c)){bad=n;break;}}return bad})""",mv)
BOX="(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='j_box'));return G.mode})()"

async def t_jail(p):
  g=await T.Game(p,w=390,h=700).open()
  ok=await to_jail(g,True)
  r=await g.E("""(()=>{const G=__G,U=G.S.ura||{};return {jail:U.jail,room:G.S.room===G.ROOMS.jail,start:U.start===G.jstDay(),w:G.S.wanted,lines:window.__lines.slice()}})()""")
  check('「裏ストーリーへ進む」で留置場へ（留置中・留置場の部屋・始まりの日が今日・手配0）',ok and r['jail'] and r['room'] and r['start'] and r['w']==0,r)
  check('取調室で芦塚刑事「二十日のうちに、起訴するかどうかが決まる。」','芦塚刑事：二十日のうちに、起訴するかどうかが決まる。' in r['lines'],r['lines'])
  check('宗七「若いの、暇なら箱でも開けてみんね。十個ぜんぶ開けたら、中のもんは全部やる。」「一日一個。わしが毎晩、次の箱を棚に置いとく。」','宗七：若いの、暇なら箱でも開けてみんね。十個ぜんぶ開けたら、中のもんは全部やる。' in r['lines'] and '宗七：一日一個。わしが毎晩、次の箱を棚に置いとく。' in r['lines'],r['lines'])
  await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'ura_jail.png'))
  r=await g.E("""(()=>{const G=__G,on=G.markers.filter(m=>m.on);return {ids:on.map(m=>m.id),exit:on.some(m=>m.k==='exit')}})()""")
  check('留置室に出口の印がなく、宗七と棚のからくり箱の印がある',not r['exit'] and 'j_sou' in r['ids'] and 'j_box' in r['ids'],r)
  # 4つの向きへ歩いても、留置室（約6×5m）の外へ出られない
  far=0
  for yaw in [0,1.5708,3.1416,-1.5708]:
    await g.E(f"(()=>{{const G=__G,R=G.ROOMS.jail;G.P.x=R.cx;G.P.z=R.cz;camYaw={yaw};return 1}})()")
    await g.pg.keyboard.down('KeyW')
    for i in range(12):await g.E('__step(250)')
    await g.pg.keyboard.up('KeyW')
    far=max(far,await g.E("(()=>{const G=__G,R=G.ROOMS.jail;return Math.max(Math.abs(G.P.x-R.cx)/3.2,Math.abs(G.P.z-R.cz)/2.7)})()"))
  check('鉄格子と壁で、留置室の外へは歩けない',far<1,far)
  await g.E("(()=>{const G=__G,R=G.ROOMS.jail;G.P.x=R.cx;G.P.z=R.cz;return 1})()")
  # 電話・ポーズ・左上
  await g.E(NODAILY)
  await g.E("(()=>{const G=__G;G.Kinko.mock=true;G.S.eq.car='car_x';G.S.eq.bike='bike_x';document.getElementById('bPhone').click();return 1})()")
  r=await g.E("[__G.mode,document.getElementById('toast').textContent,document.getElementById('phone').style.display]")
  check('電話を押すと「電話は預けている」で、電話は開かない',r[0]=='play' and '電話は預けている' in r[1] and r[2]!='flex',r)
  await g.E("document.getElementById('bPause').click()")
  r=await g.E("['bTaxi','bMyCar','bMyBike','bSave','bKinko'].map(k=>document.getElementById(k).style.display)")
  check('ポーズでタクシー・マイカー・バイクが出ない（保存と組の金庫は出る）',r[:3]==['none']*3 and r[3]!='none' and r[4]=='block',r)
  await g.E("document.getElementById('bResume').click()")
  r=await g.E("(async()=>{const G=__G,t=await G.taxiGo({n:'中洲',x:0,z:0});return [t,document.getElementById('toast').textContent,G.S.room===G.ROOMS.jail]})()")
  check('タクシーでは出られない',r[0] is False and r[2],r)
  await g.E("(()=>{const G=__G;G.S.eq.car=null;G.S.eq.bike=null;return 1})()")
  await g.E('__step(100)')
  r=await g.E("document.getElementById('objt').textContent+' / '+document.getElementById('objx').textContent")
  check('左上に「勾留 1日目／20日　からくり箱 0／10」','勾留 1日目／20日　からくり箱 0／10' in r,r)
  # 保存して読み直すと留置場から
  await g.E("__G.save()");await reload(g);ok=await until(g,JAILED,300)
  r=await g.E("[__G.S.ura.start===__G.jstDay(),__G.S.ura.opened,document.getElementById('objt').textContent]")
  check('保存して「つづきから」で読み込むと、留置場から始まる',ok and r[0] and r[1]==0,r)
  # 古いセーブ（ura なし）は留置されない
  await g.E("(()=>{const d=JSON.parse(localStorage.getItem('nakasu_night_v1'));delete d.ura;localStorage.setItem('nakasu_night_v1',JSON.stringify(d));return 1})()")
  await reload(g);await g.E('__step(100)')
  r=await g.E("[!!(__G.S.ura&&__G.S.ura.jail),__G.S.room?__G.S.room.n:null]")
  check('古いセーブ（ura なし）は留置されず、街から始まる',r==[False,None],r)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_box(p):
  g=await T.Game(p,w=390,h=844).open()
  await to_jail(g)
  m=await g.E(BOX)
  r=await g.E("[__G.Kara.i,__G.mode]")
  check('1日目に1箱目を開けられる',r==[0,'kara'],[m,r])
  await g.E("window.__lines=[]");bad=await solve_box(g,0)
  ok=await until(g,"__G.mode==='play'&&__G.S.ura.opened===1&&!__G.J.busy",300)
  r=await g.E("(()=>{const U=__G.S.ura;return {o:U.opened,last:U.last===__G.jstDay(),b:U.board,mv:U.moves,lines:window.__lines.slice()}})()")
  check('解くと開けた数1・最後に開けた日が今日、真壁のメモの会話が出る',bad<0 and ok and r['o']==1 and r['last'] and any('真壁' in l for l in r['lines']),r)
  await g.E("document.getElementById('toast').textContent=''")
  m=await g.E(BOX)
  r=await g.E("[__G.mode,document.getElementById('toast').textContent,(__G.markers.find(m=>m.id==='j_box')||{}).label]")
  check('同じ日にもう1箱は開けられず「次の箱は明日」（印も「明日」）',r[0]=='play' and '次の箱は明日' in r[1] and r[2]=='明日',r)
  await g.E(f"(()=>{{__G.S.ura.last={DAYS}(-1);__G.S.ura.seen=__G.S.ura.last;return 1}})()")
  m=await g.E(BOX)
  r=await g.E("[__G.Kara.i,__G.mode]")
  check('最後に開けた日を前の日にすると、2箱目を開けられる',r==[1,'kara'],r)
  await solve_box(g,1,3)
  b=await g.E("[__G.Kara.b,__G.Kara.moves]")
  await g.E("document.getElementById('bKaraClose').click()")
  await g.E("__G.save()");await reload(g);await until(g,JAILED,300)
  r=await g.E("[__G.S.ura.board,__G.S.ura.moves]")
  await g.E(BOX);r2=await g.E("[__G.Kara.b,__G.Kara.moves,__G.mode]")
  check('途中で閉じて保存・読み込みしても、駒の位置と手数が残る',r==b and r2[:2]==b and r2[2]=='kara',[b,r,r2])
  await g.E("__G.Kara.close()")
  # 次の日の最初：面会室で瀬尾弁護士にメモを渡す（1回だけ）
  await g.E(f"(()=>{{const U=__G.S.ura;U.seen={DAYS}(-1);U.hand=0;window.__lines=[];__G.jailTick();return 1}})()")
  ok=await until(g,"__G.mode==='play'&&!__G.J.busy",300)
  r=await g.E("[__G.S.ura.hand,__G.S.ura.seen===__G.jstDay(),window.__lines.slice()]")
  check('次の日の最初に、点呼と面会室の場面（瀬尾弁護士）が出て、渡したメモの数が増える',ok and r[0]==1 and r[1] and any(l.startswith('瀬尾弁護士：') for l in r[2]) and any(l.startswith('看守：') for l in r[2]),r)
  await g.E("(()=>{window.__lines=[];__G.jailTick();return 1})()");await g.E('__step(200)')
  r=await g.E("[__G.mode,window.__lines.length,__G.S.ura.hand]")
  check('同じ日にはもう出ない',r==['play',0,1],r)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_days(p):
  g=await T.Game(p,w=390,h=700).open()
  await to_jail(g)
  await g.E(f"(()=>{{const U=__G.S.ura;U.start={DAYS}(-19);U.seen='';U.opened=3;U.hand=3;window.__lines=[];__G.jailTick();return 1}})()")
  await until(g,"__G.mode==='play'&&!__G.J.busy",300)
  r=await g.E(f"[__G.S.ura.round,__G.S.ura.start==={DAYS}(-19),__G.jailDay(),window.__lines.slice()]")
  check('20日目はやり直さない',r[0]==1 and r[1] and r[2]==20 and not any('あと二十日' in l for l in r[3]),r)
  await g.E(f"(()=>{{const U=__G.S.ura;U.start={DAYS}(-20);U.seen='';window.__lines=[];__G.jailTick();return 1}})()")
  await until(g,"__G.mode==='play'&&!__G.J.busy",300)
  r=await g.E("(()=>{const U=__G.S.ura;return {round:U.round,start:U.start===__G.jstDay(),opened:U.opened,day:__G.jailDay(),lines:window.__lines.slice()}})()")
  check('21日目になると、芦塚刑事「別の件でも話を聞くことになった。……あと二十日だ。」で今日が新しい1日目（2回目）、開けた箱の数は残る',r['round']==2 and r['start'] and r['opened']==3 and r['day']==1 and '芦塚刑事：別の件でも話を聞くことになった。……あと二十日だ。' in r['lines'],r)
  r=await g.E(f"(()=>{{const U=__G.S.ura;U.start={DAYS}(1);return __G.jailDay()}})()")
  check('端末の日付を戻しても（始まりが明日）、1日目より前にならない',r==1,r)
  r=await g.E("(()=>{const U=__G.S.ura;U.start=new Date(Date.now()+9*3600e3-24*3600e3).toISOString().slice(0,10);return __G.jailDay()})()")
  check('jst_day：日本時間で24時間前の日付を始まりにすると2日目',r==2,r)
  await g.E("__G.S.ura.start=__G.jstDay()");await g.E('__step(100)')
  r=await g.E("document.getElementById('objt').textContent")
  check('左上も「勾留 1日目／20日　からくり箱 3／10」','勾留 1日目／20日　からくり箱 3／10' in r,r)
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

async def t_release(p):
  g=await T.Game(p,w=390,h=700).open()
  await to_jail(g)
  await g.E("(()=>{const U=__G.S.ura;U.opened=9;U.hand=9;U.last='';U.board=null;U.moves=0;__G.S.wanted=0;window.__lines=[];__G.TL.length=0;return 1})()")
  await g.E(BOX);i=await g.E("__G.Kara.i")
  bad=await solve_box(g,9)
  ok=await until(g,"__G.mode==='play'&&!__G.S.ura.jail&&!__G.S.room&&!__G.J.busy",600)
  r=await g.E("""(()=>{const G=__G,P=G.P,k=G.CHIYO_LM.kencho;return {i:%d,d:Math.round(Math.hypot(P.x-k.x,P.z-k.z)),walk:G.walkable(P.x,P.z),w:G.S.wanted,room:G.S.room,posts:G.TL.filter(t=>t.txt.includes('博多臨港署から、あの男が出てきたらしい')).length,lines:window.__lines.slice(),opened:G.S.ura.opened,sou:G.actors.some(a=>a.name==='宗七')}})()"""%i)
  check('10箱目を解くと「処分保留で釈放だ。」のあとで釈放（留置されず部屋の外）',i==9 and bad<0 and ok and any(l.endswith('処分保留で釈放だ。') for l in r['lines']) and any(l.endswith('宗七さんのメモで、真壁を挙げられる。') for l in r['lines']),r)
  check('福岡県庁の前（40m以内の歩ける所）に出て、手配0、SNSの投稿1つ、宗七はいない',r['d']<=40 and r['walk'] and r['w']==0 and r['posts']==1 and not r['sou'],r)
  await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'ura_release.png'))
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()
  # 10箱目を解いた直後（釈放の前）にゲームを閉じた時：開き直すと、閉じ込められたままにならず釈放まで進む
  g=await T.Game(p,w=390,h=700).open()
  await to_jail(g)
  await g.E("(()=>{const G=__G,U=G.S.ura,t=G.jstDay();Object.assign(U,{opened:10,hand:10,last:t,seen:t,board:null,moves:0});G.save();window.__lines=[];return 1})()")
  await reload(g)
  ok=await until(g,"__G.mode==='play'&&!!__G.S.ura&&!__G.S.ura.jail&&!__G.S.room&&!__G.J.busy",600)
  r=await g.E("({jail:__G.S.ura.jail,room:__G.S.room&&__G.S.room.n,lines:(window.__lines||[]).slice()})")
  check('10箱を開けたあと釈放の前に閉じても、開き直すと「処分保留で釈放だ。」まで進んで外に出る',ok and not r['jail'] and r['room'] is None and any(l.endswith('処分保留で釈放だ。') for l in r['lines']),{'ok':ok,'jail':r['jail'],'room':r['room'],'lines':r['lines'][-3:]})
  check('ページのエラーなし（開き直し）',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

# look：宗七はタンクトップとグレーのスウェット、芦塚刑事は主人公と見分けられる顔と灰色の背広（2026年12月23日、オーナーの依頼「留置所にいるおじさんをタンクトップとグレーのスウェットパンツの格好にして。」「相手の刑事の顔を主人公と被らないように変更して。」）
SAMPLE="""((lk)=>{const G=__G,g=G.makeRigged(lk),m=g.userData.rig.model;let top=null,bot=null;m.traverse(o=>{if(o.name==='Wolf3D_Outfit_Top')top=o;if(o.name==='Wolf3D_Outfit_Bottom')bot=o;});
  const px=(mesh,want)=>{const im=mesh.material.map.image,c=im.getContext?im:(()=>{const c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d').drawImage(im,0,0);return c})();
    const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,Gm=mesh.geometry,P=Gm.attributes.position,U=Gm.attributes.uv,SI=Gm.attributes.skinIndex,SW=Gm.attributes.skinWeight,bn=mesh.skeleton.bones.map(b=>b.name);
    const ga=(A,i,j)=>A.isInterleavedBufferAttribute?A.data.array[i*A.data.stride+A.offset+j]:A.array[i*A.itemSize+j],AR=A=>A.isInterleavedBufferAttribute?A.data.array:A.array;const nu=v=>AR(U) instanceof Uint16Array?v/65535:AR(U) instanceof Uint8Array?v/255:v,np=v=>AR(P) instanceof Int16Array?v/32767:v;let s=[0,0,0],n=0;
    const ok=i=>{let k=0;for(let j=1;j<4;j++)if(ga(SW,i,j)>ga(SW,i,k))k=j;return want(bn[ga(SI,i,k)],np(ga(P,i,0)),np(ga(P,i,1)),np(ga(P,i,2)));},IX=Gm.index?AR(Gm.index):null,NT=IX?IX.length/3:P.count/3;
    for(let t=0;t<NT;t++){const v=[0,1,2].map(q=>IX?IX[t*3+q]:t*3+q);if(!v.every(ok))continue;/* 三角のまん中の色（三角の境目は隣の色がにじむので見ない） */
      const x=Math.min(c.width-1,Math.floor(v.reduce((a,i)=>a+nu(ga(U,i,0)),0)/3*c.width)),y=Math.min(c.height-1,Math.floor(v.reduce((a,i)=>a+nu(ga(U,i,1)),0)/3*c.height)),o=(y*c.width+x)*4;s[0]+=d[o];s[1]+=d[o+1];s[2]+=d[o+2];n++;}
    return n?s.map(v=>Math.round(v/n)):null;};
  const r={arm:px(top,b=>/ForeArm$/.test(b)),chest:px(top,(b,x,y,z)=>b==='Spine1'&&z>.1&&Math.abs(x)<.15),pants:px(bot,()=>true)};G.rigRelease&&G.rigRelease(g);return r})"""
async def t_look(p):
  g=await T.Game(p,w=390,h=700).open()
  for i in range(300):
    if await g.E("!!(__G.RIG&&__G.RIG.ok)"):break
    await g.pg.wait_for_timeout(50)
  sou=await g.E(SAMPLE,'soushichi');suit=await g.E(SAMPLE,'suit');sou2=await g.E(SAMPLE,'soushichi')
  sk=[170,120,92]
  check('宗七の袖（腕）は肌の色（むき出しの腕に見える）',sou['arm'] and all(abs(a-b)<=40 for a,b in zip(sou['arm'],sk)),sou)
  check('宗七の胸のまん中は白いタンクトップ（R・G・B すべて200以上）',sou['chest'] and min(sou['chest'])>=200,sou)
  pa=sou['pants'];check('宗七のズボンは明るいグレー（色みがなく、120〜175）',pa and max(pa)-min(pa)<=14 and 120<=sum(pa)/3<=175,pa)
  check('背広の人の袖は肌の色にならない（服の絵の取り違えなし）・宗七は何度作っても同じ',suit['arm'] and not all(abs(a-b)<=40 for a,b in zip(suit['arm'],sk)) and sou2==sou,[suit,sou2])
  f=await g.E("""(()=>{const G=__G,F=G.faceFor('keiji'),H=G.FACE_PLAYER,L=G.faceFor('lawyer'),S=G.faceFor('soushichi'),j=G.rigLook('keiji').pal.j;return {id:F.id,hair:F.hair,hc:F.hc,gl:!!F.gl,beard:F.beard||null,
    ph:H.hair,phc:H.hc,law:L.id,sou:S.id,j:[j>>16&255,j>>8&255,j&255]}})()""")
  gray=lambda c:((c>>16&255)+(c>>8&255)+(c&255))/3
  check('芦塚刑事は専用の顔：短い髪・白髪まじり（主人公の黒いリーゼントと違う）・眼鏡もひげもなし',f['id']=='ashi' and f['hair']=='short' and f['hair']!=f['ph'] and gray(f['hc'])>=70 and gray(f['phc'])<40 and not f['gl'] and f['beard'] is None,f)
  check('芦塚刑事の顔は瀬尾弁護士・宗七とも違う',f['id'] not in (f['law'],f['sou']),f)
  check('芦塚刑事の背広は明るい灰色（各色 0x70 以上で色みが少ない）',min(f['j'])>=0x70 and max(f['j'])-min(f['j'])<=24,f['j'])
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

# renkou：「裏ストーリーへ進む」のあと、取調室の前に連行の場面（2026年12月23日、オーナーの依頼「連行されるシーンも追加して」）
RK="""(()=>{const G=__G,P=G.P,U=G.Ura,r=U.rk,a=U.ashi,sv=JSON.parse(localStorage.getItem('nakasu_night_v1')||'{}');return {ph:r?r.ph:null,cuff:!!P.cuff,car:!!P.car,vis:P.g.visible,
  n:G.URA_CARS.length,lit:G.URA_CARS.every(c=>c.light),d:a?Math.round(Math.hypot(a.x-P.x,a.z-P.z)*100)/100:null,hold:!!(a&&a.hold===P),saved:!!(sv.ura&&sv.ura.jail),
  cx:r&&r.car?r.car.x:null,cz:r&&r.car?r.car.z:null,room:G.S.room?G.S.room.n:null,spot:!!U.spot,hud:getComputedStyle(document.getElementById('btns')).display!=='none'}})()"""
async def step_until(g,js,n=300,adv=True):
  for i in range(n):
    r=await g.E(js)
    if r:return r
    if adv:await g.E(ADV)
    await g.E('__step(100)');await g.pg.wait_for_timeout(30)
  return None
async def t_renkou(p):
  g=await T.Game(p,w=390,h=700).open()
  await to_choice(g);await g.E("(()=>{window.__lines=[];document.getElementById('bUraGo').click();return 1})()")
  ok=await step_until(g,"__G.Ura.rk&&__G.Ura.rk.ph==='walk'",120,False)
  for i in range(8):await g.E('__step(100)')
  r=await g.E(RK)
  await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'ura_renkou_walk.png'))
  check('「進む」のあと、街で連行の場面が始まる（留置の記録は先に保存済み）',ok and r['saved'] and r['room'] is None,r)
  check('主人公は後ろ手に手錠で、車に乗らず歩く。芦塚刑事が横（2m以内）で腕をつかむ',r['cuff'] and not r['car'] and r['d'] is not None and r['d']<2 and r['hold'],r)
  check('覆面パトカー3台が道に並び、屋根に赤い回転灯',r['n']==3 and r['lit'],r)
  check('場面のあいだはボタンと地図を隠す',not r['hud'],r)
  ok=await step_until(g,"__G.Ura.rk&&__G.Ura.rk.ph==='drive'",200)
  r0=await g.E(RK)
  mv=0;r1=r0
  for i in range(160):
    q=await g.E("[__G.Ura.rk&&__G.Ura.rk.ph==='drive'?__G.Ura.rk.mv:null,"+RK+"]")
    if q[0] is None:break
    mv=max(mv,q[0]);r1=q[1]
    if i==30:await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'ura_renkou_drive.png'))
    await g.E('__step(100)')
  L=await g.E("window.__lines.slice()")
  check('芦塚刑事「乗れ。」のあと、主人公を乗せた覆面パトカーが走り去る（10m以上）',ok and '芦塚刑事：乗れ。' in L and not r1['vis'] and r1['ph']=='drive' and mv>=10,[r0,r1,mv,L[-3:]])
  ok=await until(g,JAILED,600)
  r=await g.E(RK);L=await g.E("window.__lines.slice()")
  check('連行のあとは今までどおり取調室→留置室（手錠なし・見える・覆面パトカーなし・ボタンが戻る）',ok and r['hud'] and not r['cuff'] and r['vis'] and r['n']==0 and r['ph'] is None and not r['spot'] and '芦塚刑事：ここは博多臨港署だ。しばらく、ここで寝起きしてもらう。' in L,[r,L[-6:]])
  check('ページのエラーなし',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()
  # 連行の途中で閉じて開き直すと、留置場から
  g=await T.Game(p,w=390,h=700).open()
  await to_choice(g);await g.E("document.getElementById('bUraGo').click()")
  await step_until(g,"__G.Ura.rk&&__G.Ura.rk.ph==='walk'",120,False)
  await reload(g);ok=await until(g,JAILED,400)
  r=await g.E(RK)
  check('連行の途中で閉じて開き直すと、留置場から始まる（手錠なし）',ok and r['room'] is not None and not r['cuff'] and r['n']==0,r)
  await g.close()
  # 見送り（予備）では連行が出ない
  g=await T.Game(p,w=390,h=700).open()
  await to_choice(g)
  await g.E("(()=>{const G=__G;window.__lines=[];window.__rk=0;G.Kinko.ent.ura_spare=1;G.Kinko.save();document.getElementById('bUraSkip').click();return 1})()")
  for i in range(40):
    if await g.E("__G.Ura.rk?(window.__rk=1):0"):break
    await g.E(ADV);await g.E('__step(100)')
  r=await g.E(RK);L=await g.E("window.__lines.slice()")
  check('見送りを選ぶと連行は出ず、街に戻る',not await g.E('window.__rk') and '芦塚刑事：乗れ。' not in L and r['room'] is None and not r['cuff'] and r['n']==0 and not r['spot'] and await g.E("__G.mode==='play'"),[r,L])
  check('ページのエラーなし（見送り）',not g.errs and not await g.E('window.__ferr||0'),g.errs[:3])
  await g.close()

SECS={'look':t_look,'kara':t_kara,'trigger':t_trigger,'arrest':t_arrest,'renkou':t_renkou,'skip':t_skip,'jail':t_jail,'box':t_box,'days':t_days,'release':t_release}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('==',k,flush=True);await SECS[k](p)
  ok=sum(1 for _,c in R if c);print(f'\n{ok}/{len(R)} OK');sys.exit(0 if ok==len(R) else 1)
asyncio.run(main())
