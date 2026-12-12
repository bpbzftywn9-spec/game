# 戦闘のテスト（2026年12月1日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# - 敵の攻撃で体力が減ること（11月29日から、hurtPlayer の途中のコメントでダメージの処理が消えていた不具合の再発防止）
# - 歩いている警官に見つかること（updWanted の同じ不具合）
# - 1行の途中の「//」コメントが後ろのコードを消していないこと（ファイル全体を調べる）
# - ストリートファイト：三連戦・毎回5人・戦の合間に体力が回復・賞金
# - 参考：パンチを連打するだけのボット（よけない・ガードしない）がストリートファイトの各戦で受けるダメージ
import asyncio, os, json, re, sys
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'subs':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
def scan_comments():
  # 「//」から行の終わりまでがコメントになる。コメントのあとに続けて書いたコードは動かない
  bad=[];inscript=False
  for i,l in enumerate(open(os.path.join(ROOT,'web','index.html'),encoding='utf-8').read().split('\n'),1):
    if '<script' in l:inscript=True
    if '</script>' in l:inscript=False
    if not inscript:continue
    q=None;j=0;pos=-1
    while j<len(l):
      c=l[j]
      if q:
        if c=='\\':j+=2;continue
        if c==q:q=None
      elif c in '"\'`':q=c
      elif l.startswith('//',j) and (j==0 or l[j-1] not in ':\\'):pos=j;break
      j+=1
    if pos<0:continue
    rest=l[pos+2:]
    if re.search(r"(;|\)|\}|\{)\s*(if\(|const |let |for\(|return|[A-Za-z_$][\w$.\[\]]*\s*(=|\+=|-=|\()[^=])",rest) and re.search(r"[;{}]",rest):bad.append((i,rest[:80]))
  return bad
async def boot(pg):
  for i in range(1200):
    if await pg.evaluate("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await pg.evaluate('window.__step&&__step(50)');await pg.wait_for_timeout(20)
async def play(pg):
  await pg.evaluate("document.getElementById('bCont').click()")
  for i in range(600):
    if await pg.evaluate("__G.mode==='play'"):break
    await pg.evaluate('__step(50)')
  await pg.evaluate("__G.R.render=()=>{}")
  for i in range(220):
    await pg.evaluate('__step(33)')
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()")
  await pg.evaluate("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P)G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;})()")
# パンチを連打するだけのボット（2026年12月12日：敵が打ったあと下がる・回り込むようになったので、遠い相手には歩いて近づく）。体力の減りを足し上げる（戦の合間の回復は数えない）
BOT="""(n)=>{const G=__G,P=G.P;let lost=0;for(let k=0;k<n;k++){if(!G.actors.some(e=>e.hostile&&!e.dead&&e!==P))return lost;if(G.mode==='talk'){G.advance();}
  const h=G.hostiles().filter(e=>!e.dead&&!e.down);if(h.length){let b=h[0],bd=1e9;for(const e of h){const d=Math.hypot(e.x-P.x,e.z-P.z);if(d<bd){bd=d;b=e;}}
    P.a=Math.atan2(b.x-P.x,b.z-P.z);G.setYaw(P.a);if(bd<2.1&&k%3===0)G.btnA();else if(bd>=2.1&&!P.act){const v=Math.min(.16,bd-1.6)/bd;P.x+=(b.x-P.x)*v;P.z+=(b.z-P.z)*v;}}
  const hp=P.hp;__step(33);if(P.hp<hp)lost+=hp-P.hp;if(P.hp<200)P.hp=9999;}return lost;}"""
async def main():
  bad=scan_comments()
  check('「//」コメントのあとに続けて書いたコードがない（書くなら /* */）',not bad,bad[:3])
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL);await boot(pg);await play(pg)
    # 敵の攻撃が当たる
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;P.hp=100;G.S.maxhp=100;const e=G.spawn('thug',P.x+1.2,P.z,{look:'thug',hostile:true,m:true,hp:500,dmg:9});
      let hits=0;for(let k=0;k<300;k++){const h=P.hp;__step(33);if(P.hp<h)hits++;}const out=[hits,P.hp,e.dmg,(window.__ferr||[]).length];G.rm(e);P.hp=100;return out})()""")
    check('敵の攻撃が当たり、体力が減る（エラーなし）',r[0]>=2 and r[1]<100 and r[3]==0,r)
    # 歩いている警官に見つかる（手配中）
    r=await pg.evaluate("""(()=>{const G=__G,P=G.P;G.S.wanted=2;G.S.lostT=0;const c=G.spawn('cop',P.x+8,P.z,{look:'cop'});c.chase=true;
      for(let k=0;k<5;k++)__step(33);const seen=G.S.seen;G.rm(c);G.S.wanted=0;return [seen,(window.__ferr||[]).length]})()""")
    check('歩いている警官に見つかる（手配度が下がらない）',r==[True,0],r)
    # ストリートファイト
    await pg.evaluate("(()=>{const G=__G,P=G.P;for(const a of G.actors.slice())if(a!==P&&(a.hostile||a.type==='cop'))G.rm(a);const m=G.markers.find(m=>m.id==='fight');P.x=m.p.x;P.z=m.p.z;P.hp=9999;G.S.maxhp=200;window.__m0=G.S.money;G.useMarker(m);return 1})()")
    rounds=[];heal=[]
    for rd in range(3):
      for i in range(300):# 次の戦の相手が出るまで
        await pg.evaluate("(()=>{const G=__G;if(G.mode==='talk')G.advance();__step(33);return 1})()")
        n=await pg.evaluate("__G.hostiles().filter(e=>!e.dead).length")
        if n>=5:break
      info=await pg.evaluate("(()=>{const h=__G.hostiles().filter(e=>!e.dead);return [h.length,h.map(e=>e.name),h.map(e=>e.maxhp),h.map(e=>e.dmg)]})()")
      lost=0;t=0
      # 尻もちをついている敵（down）は hostiles() に入らないので、倒し切ったかは dead で見る（2026年12月12日）
      while await pg.evaluate("__G.actors.filter(e=>e.hostile&&!e.dead&&e!==__G.P).length")>0 and t<6000:
        lost+=await pg.evaluate(BOT,300);t+=300
      # 戦の合間の回復：体力を最大の半分にしておき、回復を見る
      await pg.evaluate("(()=>{__G.P.hp=100;return 1})()")
      h=100
      for i in range(60):
        h=await pg.evaluate("(()=>{__step(33);return __G.P.hp})()")
        if h!=100:break
      heal.append(round(h))
      rounds.append((info[0],len(set(info[1])),info[2][0],info[3][0],round(lost),round(t*.033)))
    for i in range(200):
      await pg.evaluate("(()=>{const G=__G;if(G.mode==='talk')G.advance();__step(33);return 1})()")
      if await pg.evaluate("!__G.mission&&__G.mode==='play'"):break
    got=await pg.evaluate("[!__G.mission,__G.S.money-window.__m0]")
    print('  ボットが受けたダメージ（各戦：人数・名前の数・体力・攻撃・被ダメージ・秒）',rounds)
    check('ストリートファイト：三連戦で毎回5人（名前はそれぞれ違う）',len(rounds)==3 and all(r[0]==5 and r[1]==5 for r in rounds),rounds)
    check('ストリートファイト：戦の合間に最大体力の4割を回復（最後の戦のあとは回復しない）',heal[0]==180 and heal[1]==180 and heal[2]==100,heal)
    check('ストリートファイト：勝ち抜くと終わり、賞金が入る（何度でも遊べる）',got[0] and got[1]>=25000,got)
    check('ページのエラーなし',not errs and not await pg.evaluate("(window.__ferr||[]).length"),(errs[:3],await pg.evaluate("(window.__ferr||[]).slice(0,3)")))
    await b.close()
  ng=[n for n,o in R if not o];print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
