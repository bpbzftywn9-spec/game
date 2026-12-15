# BGM の曲の切り替えのテスト（2026年12月16日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーがGoogleドライブに入れた7曲（title_theme・ending・wanted_chase・talk_warm・tension・victory・hospital）を入れた。
# - 7曲のファイルがあって読み込める。曲の音量の表（BGM_VOL）の曲は、全部ファイルがある
# - タイトル画面で最初にタップすると title_theme が鳴る
# - 街を歩くと、これまでどおり場所の曲（中洲なら nakasu_night）
# - 手配中は wanted_chase。警官が近くにいても けんかの曲（street_fight）に変わらない。振り切って4秒たつと場所の曲に戻る
# - 手配されていないけんかは、これまでどおり street_fight。近くの敵を全員倒すと victory（頭の5秒）が鳴って、場所の曲に戻る
# - 会話の曲の選び方（talkMood）：源さん・千鶴ママとの3行以上の会話は talk_warm、指示役・闇バイトなどの話とボス戦の直前は tension、
#   ボス戦の途中・ふつうの会話は曲を変えない。会話が終わると場所の曲に戻る
# - ミッション達成（reward）で victory が1回鳴る（ループしない）
# - 倒れた画面（病院送り）で hospital が1回鳴る（ループしない）。復帰すると場所の曲に戻る
# - エンディングの画面では ending が鳴り、最後まで流れたら頭に戻らずに終わる（ループしない）。「OK」で街の曲に戻る
# - 画面の写真（SHOTS に保存先を入れたときだけ）：タイトル・倒れた画面・エンディングを 900×560 と 390×780 で
import asyncio, os, json, time
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SHOTS=os.environ.get('SHOTS','')
NEW=['title_theme','ending','wanted_chase','talk_warm','tension','victory','hospital']
def save():return json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':66,'subs':{},'maxhp':200})
INIT=("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
      "localStorage.setItem('nakasu_night_v1',"+json.dumps(save())+");}}catch(e){}})();")
MSTATE='''(()=>{const M=__G.Music,c=M.cur;const playing=M.pool.filter(v=>v.busy&&!v.ending&&!v.el.paused&&!v.el.ended).map(v=>v.name);
return {mode:__G.mode,ok:M.ok,want:M.want,cur:c?c.name:null,t:c?Math.round(c.el.currentTime*100)/100:-1,dur:c?c.el.duration:-1,paused:c?c.el.paused:null,ended:c?c.el.ended:null,playing,wanted:__G.S.wanted}})()'''
CLEAR="(()=>{const G=__G;G.S.wanted=0;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'||a.boss))G.rm(a);return 1})()"
HOME="(()=>{const G=__G;G.P.x=G.POS.snack.x+2;G.P.z=G.POS.snack.z;G.P.y=0;G.P._lx=G.P.x;G.P._lz=G.P.z;G.P.hp=G.S.maxhp;return 1})()"
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def wait_for(pg,pred,sec):
  t0=time.time();s=None
  while time.time()-t0<sec:
    s=await pg.evaluate(MSTATE)
    if pred(s):return s,round(time.time()-t0,2)
    await pg.wait_for_timeout(100)
  return s,None
async def shot(pg,name):
  if SHOTS:await pg.screenshot(path=f'{SHOTS}/{name}.png')
async def boot(b,vw,vh,mobile=False):
  ctx=await b.new_context(viewport={'width':vw,'height':vh},**({'is_mobile':True,'has_touch':True} if mobile else {}))
  await ctx.add_init_script(INIT)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
  return ctx,pg,errs
async def play(pg):
  await pg.click('#bCont')
  for i in range(300):
    if await pg.evaluate("__G.mode==='play'||__G.mode==='daily'"):break
    await pg.wait_for_timeout(100)
  for i in range(90):
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()");break
    await pg.wait_for_timeout(100)
  await pg.evaluate("__G.S.nextEnc=1e9")
  await pg.evaluate(HOME);await pg.evaluate(CLEAR)
async def end_talk(pg):
  for i in range(12):
    if await pg.evaluate("__G.mode")!='talk':return
    await pg.evaluate("__G.advance();__G.advance()");await pg.wait_for_timeout(150)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    ctx,pg,errs=await boot(b,900,560)
    files=await pg.evaluate('''(names)=>Promise.all([...new Set(Object.keys(__G.BGM_VOL).concat(names))].map(n=>fetch('bgm/'+n+'.mp3').then(r=>r.blob().then(b=>[n,r.status,b.type,b.size]))))''',NEW)
    new=[f for f in files if f[0] in NEW]
    check('7曲のファイルが読み込める（mp3・150KB以上）',len(new)==7 and all(f[1]==200 and 'audio' in f[2] and f[3]>150000 for f in new),[(f[0],f[3]) for f in new])
    check('曲の音量の表の曲は、全部ファイルがある（19曲）',len(files)==19 and all(f[1]==200 for f in files),[(f[0],f[1]) for f in files if f[1]!=200])
    durs=await pg.evaluate('''(names)=>Promise.all(names.map(n=>new Promise(res=>{const a=new Audio();a.preload='metadata';a.onloadedmetadata=()=>res([n,Math.round(a.duration*10)/10]);a.onerror=()=>res([n,-1]);a.src='bgm/'+n+'.mp3';})))''',NEW)
    D=dict(durs)
    check('7曲の長さ（ループする曲は60秒以上、victory 約18秒、hospital 約26秒）',all(D[n]>60 for n in NEW[:5]) and 15<D['victory']<20 and 23<D['hospital']<28,durs)
    tm=await pg.evaluate('''(()=>{const G=__G,f=G.talkMood;const r={};
r.warm=f([['源さん','よう来たな'],['鉄二','ああ'],['源さん','ラーメン食っていけ']]);
r.warm2=f([['千鶴ママ','おかえり'],['鉄二','ただいま']]);
r.ten=f([['芦塚刑事','指示役が動いとる'],['鉄二','どこだ']]);
r.ten2=f([['','闇バイトの募集だ']]);
r.plain=f([['客','いらっしゃい'],['鉄二','どうも'],['客','また来てね']]);
const B=G.spawn('thug',G.P.x+30,G.P.z,{look:'suit',hp:200,boss:true});G.S.boss=B;r.boss=f([['ボス','来たか'],['鉄二','ああ']]);
B.hp=150;r.bossHurt=f([['ボス','やるな'],['鉄二','まだまだ']]);G.S.boss=null;G.rm(B);return r})()''')
    check('会話の曲：源さん・千鶴ママの3行以上は talk_warm、2行は変えない',tm['warm']=='talk_warm' and tm['warm2'] is None,tm)
    check('会話の曲：指示役・闇バイトの話は tension',tm['ten']=='tension' and tm['ten2']=='tension',tm)
    check('会話の曲：ボス戦の直前は tension、途中は変えない、ふつうの会話も変えない',tm['boss']=='tension' and tm['bossHurt'] is None and tm['plain'] is None,tm)
    # タイトル画面で最初にタップ
    check('タップ前は曲が鳴っていない',await pg.evaluate("!__G.AC||!__G.Music.cur"))
    await pg.mouse.click(450,40)
    s,t=await wait_for(pg,lambda s:s['cur']=='title_theme' and s['t']>0.3 and not s['paused'],15)
    check('タイトル画面で title_theme が鳴る',t is not None,s)
    await shot(pg,'bgm_title_900')
    await play(pg)
    await pg.evaluate("__G.R.render=()=>{}")
    area=await pg.evaluate("__G.Music.pick()")
    s,t=await wait_for(pg,lambda s:s['cur']==area and s['t']>0.3,12)
    check('街では場所の曲（中洲：nakasu_night）',area=='nakasu_night' and t is not None,(area,s))
    # 手配中
    await pg.evaluate("__G.addWanted(2)")
    s,t=await wait_for(pg,lambda s:s['cur']=='wanted_chase' and s['t']>0.2,6)
    check('手配中は wanted_chase（すぐに切り替わる）',t is not None and t<3,(s,t))
    await pg.evaluate("(()=>{const G=__G;const c=G.spawn('cop',G.P.x+3,G.P.z,{look:'cop',hp:70,dmg:0,speed:0,money:0});c.hostile=true;c.chase=true;return 1})()")
    seen=set()
    for i in range(25):
      seen.add((await pg.evaluate(MSTATE))['cur']);await pg.evaluate("__G.P.hp=__G.S.maxhp");await pg.wait_for_timeout(100)
    check('警官が近くにいても手配中の曲のまま',seen=={'wanted_chase'},seen)
    await pg.evaluate(CLEAR)
    t0=time.time();await pg.wait_for_timeout(2500)
    mid=await pg.evaluate(MSTATE)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night',10)
    check('振り切っても少し続けてから場所の曲に戻る（勝ちの曲は鳴らない）',mid['cur']=='wanted_chase' and t is not None,(mid['cur'],s['cur'],round(time.time()-t0,1)))
    # 手配されていないけんか → 勝つ
    await pg.evaluate("(()=>{const G=__G;const e=G.spawn('thug',G.P.x+4,G.P.z,{look:'thug',hostile:true,m:true,hp:999,dmg:0,speed:0,money:0});e.hostile=true;window._foe=e;return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='street_fight',5)
    check('手配されていないけんかは street_fight',t is not None and s['wanted']==0,s)
    await pg.evaluate("(()=>{const G=__G;G.knockOut(window._foe,0);return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='victory' and 'victory' in s['playing'],3)
    check('近くの敵を全員倒すと victory が鳴る',t is not None,(s,t))
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,12)
    check('勝ちの曲は短く鳴って、場所の曲に戻る',t is not None and t<9,(s,t))
    await pg.evaluate(CLEAR)
    # 敵が残ったまま離れたときは勝ちの曲を鳴らさない
    await pg.evaluate("(()=>{const G=__G;const e=G.spawn('thug',G.P.x+4,G.P.z,{look:'thug',hostile:true,m:true,hp:999,dmg:0,speed:0,money:0});e.hostile=true;window._foe=e;return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='street_fight',5)
    await pg.evaluate("(()=>{const G=__G;G.P.x+=25;G.P._lx=G.P.x;return 1})()")
    seen=set()
    for i in range(60):
      seen.add((await pg.evaluate(MSTATE))['cur']);await pg.wait_for_timeout(100)
    check('敵が残ったまま離れたときは勝ちの曲を鳴らさない',t is not None and 'victory' not in seen,seen)
    await pg.evaluate(CLEAR);await pg.evaluate(HOME)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,12)
    # 人情の会話
    await pg.evaluate("(()=>{__G.talk([['源さん','よう来たな、鉄二'],['鉄二','ああ'],['源さん','ラーメン一杯、食っていけ']]);return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='talk_warm' and s['t']>0.2,6)
    check('源さんとの会話で talk_warm が鳴る',t is not None and s['mode']=='talk',(s,t))
    await pg.wait_for_timeout(1200)
    vol=await pg.evaluate("Math.round(__G.Music.bus.gain.value*100)/100")
    check('会話の曲は小さくしすぎない（0.55×0.8＝0.44）',abs(vol-0.44)<0.03,vol)
    await end_talk(pg)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,8)
    check('会話が終わると場所の曲に戻る',t is not None,(s,t))
    # 緊張の会話
    await pg.evaluate("(()=>{__G.talk([['芦塚刑事','指示役が、まだ天神におる'],['鉄二','……行こう']]);return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='tension' and s['t']>0.2,6)
    check('指示役の話で tension が鳴る',t is not None,(s,t))
    await end_talk(pg)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,8)
    # ミッション達成
    await pg.evaluate("__G.reward(1000,'','')")
    s,t=await wait_for(pg,lambda s:s['cur']=='victory' and 'victory' in s['playing'],3)
    check('ミッション達成（reward）で victory が鳴る',t is not None,(s,t))
    await pg.evaluate("(()=>{const c=__G.Music.cur;c.el.currentTime=c.el.duration-1.5;return 1})()")
    await pg.wait_for_timeout(2500)
    s=await pg.evaluate(MSTATE)
    check('victory は1回だけ（ループしない）',s['playing'].count('victory')==0 and (s['cur']!='victory' or s['ended']),s)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,20)
    check('victory のあとは場所の曲に戻る',t is not None,(s,t))
    # 倒れた画面
    await pg.evaluate("__G.die()")
    s,t=await wait_for(pg,lambda s:s['cur']=='hospital' and s['t']>0.2,4)
    check('倒れた画面（病院送り）で hospital が鳴る',t is not None and s['mode']=='dead',(s,t))
    await shot(pg,'bgm_dead_900')
    await pg.evaluate("(()=>{const c=__G.Music.cur;c.el.currentTime=c.el.duration-1.5;return 1})()")
    await pg.wait_for_timeout(2500)
    s=await pg.evaluate(MSTATE)
    check('hospital は1回だけ（ループしない）',s['cur']=='hospital' and s['ended'] and s['playing']==[],s)
    await pg.evaluate("document.getElementById('bRevive').click()")
    s,t=await wait_for(pg,lambda s:s['mode']=='play' and s['cur']!='hospital' and s['t']>0.1,10)
    check('復帰すると場所の曲に戻る',t is not None,(s,t))
    await pg.evaluate(HOME)
    s,t=await wait_for(pg,lambda s:s['cur']=='nakasu_night' and s['t']>0.1,8)
    # エンディング
    await pg.evaluate("(()=>{document.getElementById('ending').querySelector('h2').textContent='テスト 完';document.getElementById('ending').style.display='flex';__G.mode='ending';return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='ending' and s['t']>0.3,8)
    check('エンディングの画面で ending が鳴る',t is not None,s)
    await shot(pg,'bgm_ending_900')
    await pg.evaluate("(()=>{const c=__G.Music.cur;c.el.currentTime=c.el.duration-4;return 1})()")
    await pg.wait_for_timeout(6500)
    s=await pg.evaluate(MSTATE)
    check('ending は最後まで流れたら終わる（ループしない）',s['cur']=='ending' and s['ended'] and s['playing']==[],s)
    check('エンディングの曲が終わっても電子音は鳴らさない',await pg.evaluate("__G.Music.covers()"))
    await pg.click('#bEndOk')
    s,t=await wait_for(pg,lambda s:s['mode']=='play' and s['cur']=='nakasu_night' and s['t']>0.2,10)
    check('「OK」で街の曲に戻る',t is not None,s)
    # ループする曲（手配中）は終わりの近くで頭に戻る
    await pg.evaluate("__G.addWanted(1)")
    s,t=await wait_for(pg,lambda s:s['cur']=='wanted_chase' and s['t']>0.2,6)
    await pg.evaluate("(()=>{const c=__G.Music.cur;c.el.currentTime=c.el.duration-3.5;return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='wanted_chase' and 0<s['t']<5 and 'wanted_chase' in s['playing'],8)
    check('手配中の曲は終わりで頭に戻ってループする',t is not None,s)
    await pg.evaluate(CLEAR)
    check('エラーなし（900×560）',not errs,errs[:3])
    await ctx.close()
    # スマホの縦長の画面
    ctx,pg,errs=await boot(b,390,780,True)
    await pg.tap('body',position={'x':195,'y':30})
    s,t=await wait_for(pg,lambda s:s['cur']=='title_theme' and s['t']>0.3,15)
    check('スマホ（390×780）でもタイトルで title_theme が鳴る',t is not None,s)
    await shot(pg,'bgm_title_390')
    await play(pg)
    await pg.evaluate("__G.die()")
    s,t=await wait_for(pg,lambda s:s['cur']=='hospital' and s['t']>0.2,4)
    check('スマホでも倒れた画面で hospital が鳴る',t is not None,s)
    await shot(pg,'bgm_dead_390')
    await pg.evaluate("document.getElementById('bRevive').click()")
    await pg.evaluate("(()=>{document.getElementById('ending').querySelector('h2').textContent='テスト 完';document.getElementById('ending').style.display='flex';__G.mode='ending';return 1})()")
    s,t=await wait_for(pg,lambda s:s['cur']=='ending' and s['t']>0.3,8)
    check('スマホでもエンディングで ending が鳴る',t is not None,s)
    await shot(pg,'bgm_ending_390')
    check('エラーなし（390×780）',not errs,errs[:3])
    await b.close()
  ok=sum(1 for _,c in R if c);print(f'RESULT {ok}/{len(R)}',flush=True)
asyncio.run(main())
