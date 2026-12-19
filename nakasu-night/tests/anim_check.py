# 第四部〜第十三部の「章の始めの動画」のテスト（2026年12月11日、第七部・第八部は12月16日、第九部・第十部は12月17日、第十一部〜第十三部は12月20日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「第4部以降にもアニメーションを挿入したい」「一旦第六部まで作って」で、第四部〜第六部の15章の始めに5秒の動画を入れた。
# 「ストーリーの続きのアニメーションを二部分作って」で、第七部・第八部の10章にも入れた（合わせて25章）。
# 「第9部と10部のストーリーに挿入するアニメーションを生成した上で公開までしてください」で、第九部・第十部の10章にも入れた（合わせて35章）。
# 「第11部〜13部までのアニメーションを作ってゲームに挿入して」で、第十一部〜第十三部の15章にも入れた（合わせて50章）。
# - 50本の動画ファイル（web/cut/p{部}c{章}.mp4）がそろっていて、読み込める
# - 黄色い「！」で章を始めると動画が流れ、見出し（第四部…）が動画の上に出る。最後まで流れると章の会話へ進む
# - 「スキップ」で動画を飛ばせて、章の会話へ進む。動画が出た直後（次の描画の前）にスキップしても、動画の画面が残らない（2026年12月18日）
# - 動画が読み込めないときは止まらずに、これまでどおり章へ進む
# - 動画がない部（第三部・第十四部）はこれまでどおり（動画は流れない）
# - 縦長の画面では動画の全体を見せる（横の人物が切れないように。第一部の動画はこれまでどおり画面いっぱい）
# - 画面のサイズ（900×560・390×780）で見え方を写真に撮る（SHOTS に保存先を入れたときだけ）
# 動画は本当の時間で流れるので、ほかのテストのような仮の時間（__step）は使わない。
import asyncio, os, json, time
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SHOTS=os.environ.get('SHOTS','')
def save(st):return json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':st,'subs':{},'maxhp':200})
def init(st):
  return ("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
          "localStorage.setItem('nakasu_night_v1',"+json.dumps(save(st))+");}}catch(e){}})();")
DRIVE='''(()=>{const G=__G;
if(G.mode==='talk'){G.advance();G.advance();return 'talk';}
if(G.mode==='daily'){document.getElementById('bDailyOk').click();return 'daily';}
if(G.mode==='choice'&&G.CHO){document.querySelectorAll('#chl button')[G.CHO.ok].click();return 'choice';}
if(G.mode==='timing'&&G.TMG){G.TMG.force();return 'timing';}
if(G.mode==='confirm'){document.getElementById('bPcNo').click();return 'confirm-no';}
if(G.mode!=='play')return G.mode;
if(G.P.hp<80)G.P.hp=G.S.maxhp;
const h=G.hostiles();if(h.length){const e=h[0];G.P.x=e.x+1.2;G.P.z=e.z;G.P.heat=100;G.knockOut(e,0);return 'ko';}
if(G.S.wanted>0){G.S.wanted=0;return 'unwant';}
if(G.S.goal&&G.S.goal.target){G.S.goal.hp=0;return 'ram';}
if(G.S.goal){const g=G.S.goal;G.P.x=g.x;G.P.z=g.z;G.P.y=g.y||0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;return 'goal';}
return 'idle';})()'''
START_CH='''(()=>{const G=__G;G.refreshMarkers();const m=G.markers.find(m=>m.id==='st');if(!m||!m.on)return null;
G.P.x=m.p.x;G.P.z=m.p.z;G.P.y=0;G.P.vy=0;G.P._lx=G.P.x;G.P._lz=G.P.z;G.useMarker(m);return [G.S.st,G.stTitle(G.stPart(),G.stCh())]})()'''
VSTATE='''(()=>{const v=document.querySelector('#cut video');const cd=document.getElementById('card');
return {mode:__G.mode,goal:!!__G.S.goal,src:v?v.getAttribute('src'):null,fit:v?getComputedStyle(v).objectFit:null,t:v?v.currentTime:-1,paused:v?v.paused:null,cardOn:cd.style.display==='block',cardZ:cd.style.zIndex,cardT:cd.textContent,
 skip:document.getElementById('cutskip').style.display,cutOn:document.getElementById('cut').classList.contains('on')}})()'''
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def boot(b,st,vw,vh,mobile=False):
  ctx=await b.new_context(viewport={'width':vw,'height':vh},**({'is_mobile':True,'has_touch':True} if mobile else {}))
  await ctx.add_init_script(init(st))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
  await pg.click('#bCont')
  for i in range(300):
    if await pg.evaluate("__G.mode==='play'||__G.mode==='daily'"):break
    await pg.wait_for_timeout(100)
  for i in range(90):# 遊べる状態になって5秒で出るログインボーナスを先に受け取っておく（章の途中で出ないように）
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()");break
    await pg.wait_for_timeout(100)
  await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
  # 3Dの絵は描かない（ソフトウェア描画だとゲームの時間がゆっくり進み、車で追う章が終わらないため。動画は3Dの絵の上に出るので写真には関係ない）
  await pg.evaluate("__G.R.render=()=>{}")
  return ctx,pg,errs
async def wait_mode(pg,pred,sec):
  t0=time.time()
  while time.time()-t0<sec:
    s=await pg.evaluate(VSTATE)
    if pred(s):return s,time.time()-t0
    await pg.wait_for_timeout(60)
  return await pg.evaluate(VSTATE),None
async def finish_chapter(pg,n,sec=300):
  t0=time.time()
  while time.time()-t0<sec:
    await pg.evaluate(DRIVE)
    if await pg.evaluate("__G.S.st")>n and await pg.evaluate("!__G.mission"):return True
    await pg.wait_for_timeout(110)
  return False
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    # 第四部 第一章（st=5）から
    ctx,pg,errs=await boot(b,5,900,560)
    keys=await pg.evaluate("Object.keys(__G.CUTS).filter(k=>/^p\\d+c\\d$/.test(k)).sort()")
    want=sorted('p%dc%d'%(pp,c) for pp in range(4,14) for c in range(1,6))
    check('第四部〜第十三部の50章に動画がある',keys==want,keys)
    files=await pg.evaluate('''Promise.all(Object.keys(__G.CUTS).filter(k=>/^p\\d+c\\d$/.test(k)).map(k=>fetch(__G.CUTS[k]).then(r=>r.blob().then(b=>[k,r.status,b.type,b.size]))))''')
    check('50本の動画ファイルが読み込める（mp4・500KB以上）',len(files)==50 and all(f[1]==200 and 'mp4' in f[2] and f[3]>500000 for f in files),[(f[0],f[3]) for f in files])
    check('動画がない部（第三部・第十四部）は動画なし',await pg.evaluate("!__G.CUTS.p3c1&&!__G.CUTS.p14c1&&!__G.CUTS.p13c6"))
    # 1. 章を始めると動画が流れ、見出しが上に出る
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第四部 第一章を始めると動画（p4c1）が流れる',dt is not None and s['src'].endswith('p4c1.mp4') and not s['paused'],s)
    check('見出し「第四部」が動画の上に出る',s['cardOn'] and s['cardZ']=='16' and '第四部' in s['cardT'],s)
    check('スキップの印が出る',s['skip']=='block',s['skip'])
    check('横長の画面では動画を画面いっぱいに出す（cover）',s['fit']=='cover',s['fit'])
    if SHOTS:
      await pg.wait_for_timeout(500);await pg.screenshot(path=os.path.join(SHOTS,'anim_p4c1_900.png'))
    s,dt=await wait_mode(pg,lambda s:s['mode']!='cut',9)
    check('動画が最後まで流れると、動画が終わる（5秒ほど）',dt is not None,s)
    check('動画が終わると見出しの重なり順が元に戻る',s['cardZ']=='',s['cardZ'])
    s,dt=await wait_mode(pg,lambda s:s['mode']=='talk',8)
    check('動画のあと章の会話へ進む',dt is not None,s['mode'])
    check('第四部 第一章が最後まで進む',await finish_chapter(pg,5))
    # 2. スキップ
    await pg.wait_for_timeout(300)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.3,10)
    check('第四部 第二章の動画（p4c2）が流れる',dt is not None and s['src'].endswith('p4c2.mp4'),s)
    await pg.click('#cutskip')
    s,dt=await wait_mode(pg,lambda s:s['mode']!='cut',2)
    check('スキップで動画がすぐ終わる',dt is not None and dt<1,dt)
    await pg.wait_for_timeout(700)
    s=await pg.evaluate(VSTATE)
    check('スキップのあと動画が消える',s['src'] is None and not s['cutOn'],s)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='talk',8)
    check('スキップのあと章の会話へ進む',dt is not None,s['mode'])
    check('第四部 第二章が最後まで進む',await finish_chapter(pg,6))
    # 3. 動画が読み込めないとき
    await pg.wait_for_timeout(300)
    await pg.evaluate("__G.CUTS.p4c3='cut/none_p4c3.mp4'")
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    seen=[]
    s,dt=await wait_mode(pg,lambda s:(seen.append(s['mode']) or True) and (s['mode']=='talk' or s['goal']),8)
    # 第四部 第三章は会話ではなく「倉庫の裏へ」の目的地から始まる
    check('動画が読み込めなくても止まらずに章へ進む（動画の画面は出ない）',dt is not None and dt<4 and 'cut' not in seen and s['src'] is None,(dt,s['mode'],s['goal']))
    check('読み込めないときも見出しの重なり順が元に戻る',s['cardZ']=='',s['cardZ'])
    check('第四部 第三章が最後まで進む',await finish_chapter(pg,7))
    await pg.evaluate("__G.CUTS.p4c3='cut/p4c3.mp4'")
    check('ページのエラーなし（900×560）',not errs,errs[:3])
    await ctx.close()
    # 4. スマホの画面（390×780）。第五部 第一章（st=10）
    ctx,pg,errs=await boot(b,10,390,780,True)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('スマホの画面でも第五部 第一章の動画（p5c1）が流れ、見出しが出る',dt is not None and s['src'].endswith('p5c1.mp4') and s['cardOn'] and '第五部' in s['cardT'],s)
    check('縦長の画面では動画の全体を見せる（contain。横の人物が切れない）',s['fit']=='contain',s['fit'])
    if SHOTS:
      await pg.wait_for_timeout(400);await pg.screenshot(path=os.path.join(SHOTS,'anim_p5c1_390.png'))
    s,dt=await wait_mode(pg,lambda s:s['mode']=='talk',12)
    check('スマホの画面でも動画のあと章へ進む',dt is not None,s['mode'])
    # 5. 第六部の最後の章（st=19）と、第七部の最初の章（st=20）
    await ctx.close()
    ctx,pg,errs2=await boot(b,19,900,560)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第六部 第五章の動画（p6c5）が流れる',dt is not None and s['src'].endswith('p6c5.mp4'),s)
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p6c5_900.png'))
    check('第六部 第五章が最後まで進む',await finish_chapter(pg,19))
    await pg.wait_for_timeout(300)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第七部 第一章の動画（p7c1）が流れ、見出し「第七部」が出る',dt is not None and r is not None and r[0]==20 and s['src'].endswith('p7c1.mp4') and s['cardOn'] and '第七部' in s['cardT'],(r,s))
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p7c1_900.png'))
    check('第七部 第一章が最後まで進む',await finish_chapter(pg,20))
    check('ページのエラーなし（390×780・第五部／900×560・第六部・第七部）',not errs and not errs2,(errs+errs2)[:3])
    await ctx.close()
    # 6. 第八部の最後の章（st=29）と、第九部の最初の章（st=30）。スマホの画面
    ctx,pg,errs3=await boot(b,29,390,780,True)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第八部 第五章の動画（p8c5）が流れ、縦長の画面では全体を見せる',dt is not None and s['src'].endswith('p8c5.mp4') and s['fit']=='contain' and '第八部' in s['cardT'],s)
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p8c5_390.png'))
    check('第八部 第五章が最後まで進む',await finish_chapter(pg,29))
    await pg.wait_for_timeout(300)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第九部 第一章の動画（p9c1）が流れ、見出し「第九部」が出る（縦長の画面では全体を見せる）',dt is not None and r is not None and r[0]==30 and s['src'].endswith('p9c1.mp4') and s['fit']=='contain' and s['cardOn'] and '第九部' in s['cardT'],(r,s))
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p9c1_390.png'))
    check('第九部 第一章が最後まで進む',await finish_chapter(pg,30))
    check('ページのエラーなし（390×780・第八部・第九部）',not errs3,errs3[:3])
    await ctx.close()
    # 7. 第十部の最後の章（st=39）と、第十一部の最初の章（st=40。2026年12月20日から動画あり）。パソコンの画面
    ctx,pg,errs4=await boot(b,39,900,560)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第十部 第五章の動画（p10c5）が流れ、見出し「第十部」が出る',dt is not None and r is not None and r[0]==39 and s['src'].endswith('p10c5.mp4') and s['fit']=='cover' and s['cardOn'] and '第十部' in s['cardT'],(r,s))
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p10c5_900.png'))
    check('第十部 第五章が最後まで進む',await finish_chapter(pg,39))
    await pg.wait_for_timeout(300)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第十一部 第一章の動画（p11c1）が流れ、見出し「第十一部」が出る',dt is not None and r is not None and r[0]==40 and s['src'].endswith('p11c1.mp4') and s['fit']=='cover' and s['cardOn'] and '第十一部' in s['cardT'],(r,s))
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p11c1_900.png'))
    check('第十一部 第一章が最後まで進む',await finish_chapter(pg,40))
    check('ページのエラーなし（900×560・第十部・第十一部）',not errs4,errs4[:3])
    await ctx.close()
    # 9. 第十二部 第三章（st=47、山あいの古い工場）。パソコンの画面
    ctx,pg,errs6=await boot(b,47,900,560)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第十二部 第三章の動画（p12c3）が流れ、見出し「第十二部」が出る',dt is not None and r is not None and r[0]==47 and s['src'].endswith('p12c3.mp4') and s['cardOn'] and '第十二部' in s['cardT'],(r,s))
    check('第十二部 第三章が最後まで進む',await finish_chapter(pg,47))
    check('ページのエラーなし（900×560・第十二部）',not errs6,errs6[:3])
    await ctx.close()
    # 10. 第十三部の最後の章（st=54）と、動画がない第十四部（st=55）。スマホの画面
    ctx,pg,errs7=await boot(b,54,390,780,True)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    s,dt=await wait_mode(pg,lambda s:s['mode']=='cut' and s['src'] and s['t']>0.4,10)
    check('第十三部 第五章の動画（p13c5）が流れ、縦長の画面では全体を見せる',dt is not None and r is not None and r[0]==54 and s['src'].endswith('p13c5.mp4') and s['fit']=='contain' and s['cardOn'] and '第十三部' in s['cardT'],(r,s))
    if SHOTS:
      await pg.wait_for_timeout(1200);await pg.screenshot(path=os.path.join(SHOTS,'anim_p13c5_390.png'))
    check('第十三部 第五章が最後まで進む',await finish_chapter(pg,54))
    await pg.wait_for_timeout(300)
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    seen=False;t0=time.time()
    while time.time()-t0<4:
      s=await pg.evaluate(VSTATE)
      if s['mode']=='cut' or s['src']:seen=True
      await pg.wait_for_timeout(80)
    check('第十四部 第一章では動画は流れない（これまでどおり）',not seen and r is not None and r[0]==55,r)
    check('ページのエラーなし（390×780・第十三部・第十四部）',not errs7,errs7[:3])
    await ctx.close()
    # 8. 動画が出た直後（次の描画の前）のスキップ（2026年12月18日）。前は、閉じたあとに表示の印 'on' が付いて、
    #    動画の画面がけんかの画面の上に残り続けた（第九部 第四章の蔵）。動画が画面に入ったその場でスキップを押す
    ctx,pg,errs5=await boot(b,33,390,780)
    await pg.evaluate("""(()=>{const c=document.getElementById('cut');window.__sk=0;new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.tagName==='VIDEO'&&!window.__sk){window.__sk=1;document.getElementById('cutskip').click();}}).observe(c,{childList:true});return 1})()""")
    r=await pg.evaluate(START_CH);print('  start',r,flush=True)
    t0=time.time();sk=0
    while time.time()-t0<20:
      sk=await pg.evaluate("window.__sk")
      if sk:break
      await pg.wait_for_timeout(100)
    await pg.wait_for_timeout(1500)
    s=await pg.evaluate(VSTATE);disp=await pg.evaluate("document.getElementById('cut').style.display")
    check('動画が出た直後にスキップしても、動画の画面が閉じる（章の画面の上に残らない）',r is not None and r[0]==33 and sk==1 and s['src'] is None and not s['cutOn'] and disp=='none' and s['mode']!='cut',(r,sk,disp,s))
    check('ページのエラーなし（390×780・すぐにスキップ）',not errs5,errs5[:3])
    await b.close()
  ng=[n for n,ok in R if not ok];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));
  if ng:print('NG:',ng);raise SystemExit(1)
asyncio.run(main())
