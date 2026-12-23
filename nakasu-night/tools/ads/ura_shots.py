# 裏ストーリー「留置場の二十日」の広告用プレイ画面（1コマずつ。2026年12月22日）
# 引数：出力の親フォルダ 部（A＝街→逮捕→連行→取調室→留置室→一の箱、B＝面会室→点呼→十の箱→釈放、K＝一の箱と十の箱だけ撮り直す、O＝釈放だけ撮り直す、R＝天神の広場で輪と逮捕を撮り直す）
# 逮捕と留置場の場面は setTimeout・setInterval で進むので、撮影のあいだはタイマーも仮の時間で進める（ゲームのコードは変えない）
import asyncio,sys,os,json,subprocess
D=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,D)
from cap import *
ROOT=os.path.normpath(os.path.join(D,'..','..'))
DPR=8/3
VT="""(()=>{if(window.__vtOn)return 1;window.__vtOn=1;const T=[];let id=1e6;const st=window.__step;
 window.setTimeout=(f,ms,...a)=>{const i=++id;T.push({i,t:performance.now()+(+ms||0),f,a});return i;};
 window.setInterval=(f,ms,...a)=>{const i=++id;T.push({i,t:performance.now()+(+ms||0),f,a,iv:Math.max(1,+ms||0)});return i;};
 window.clearTimeout=window.clearInterval=i=>{const k=T.findIndex(o=>o.i===i);if(k>=0)T.splice(k,1);};
 window.__step=ms=>{const end=performance.now()+ms;for(let n=0;n<400;n++){T.sort((a,b)=>a.t-b.t);const o=T[0];if(!o||o.t>end)break;if(o.iv)o.t+=o.iv;else T.shift();try{if(typeof o.f==='function')o.f(...o.a);}catch(e){console.error(e);}}st(ms);};
 return 1})()"""
# からくり箱の絵を撮影の倍率（8/3）で描く（ゲームはふだん2倍まで）。広告の文字を上に置くので、箱を下へずらし（KTOP）、下の説明とボタンを隠して箱を大きく描く
KTOP=214
KHI="""(()=>{const K=__G.Kara;if(K.__hi)return 1;K.__hi=1;K.fit=function(){const c=document.getElementById('karac'),w=this.w,h=this.h,cw=Math.min(innerWidth-32,440),ch=innerHeight-%d;
 const cell=Math.max(30,Math.floor(Math.min(cw/(w+.6),ch/(h+.9))));this.cellPx=cell;const W=Math.round(cell*(w+.6)),H=Math.round(cell*(h+.9));c.style.width=W+'px';c.style.height=H+'px';c.width=Math.round(W*%f);c.height=Math.round(H*%f);this.dpr=%f;};return 1})()"""%(KTOP+80,DPR,DPR,DPR)
# 駒を指でなぞるように動かす：1手を F コマで滑らせ、P コマ止まる。mv は [x,y,dx,dy,マス数]
KPLAY="""(([mv,i,F,P])=>{const K=__G.Kara,per=F+P,k=Math.floor(i/per),f=i%per;if(k>=mv.length)return 'end';const [x,y,dx,dy,c]=mv[k];
 const b=K.b,w=K.w,ch=b[y*w+x];let t=null;if(/[A-Z]/.test(ch))t=[x,y];else if(ch==='b')t=[x-1,y];else if(ch==='v')t=[x,y-1];else{const ki=b.indexOf('K');t=[ki%w,(ki/w)|0];}
 if(f<F-1){const u=(f+1)/F,e=u<.5?2*u*u:1-2*(1-u)*(1-u);K.drag={id:-1,x0:0,y0:0,tx:t[0],ty:t[1],dir:[dx,dy],max:c,off:c*e};K.draw();return 'slide';}
 if(f===F-1){K.drag=null;return K.tryMove(x,y,dx,dy,c)?'move':'bad';}return 'hold';})"""
CSS="#obj{display:none!important}#fade{transition:none!important}#karaov{padding-top:%dpx!important}#karaov>p,#karaov>div:last-child{display:none!important}"%KTOP
DRY=bool(os.environ.get('DRY'))  # 1 なら写真を撮らずに流れだけ確かめる
class Run:
  def __init__(s,c,root):s.c=c;s.root=root;s.ng=[]
  async def E(s,js,arg=None):return await (s.c.pg.evaluate(js) if arg is None else s.c.pg.evaluate(js,arg))
  async def step(s,n=1):
    for i in range(n):await s.E('__step(%f)'%(1000/30))
  async def need(s,js,what):
    v=await s.E(js);print(('OK  ' if v else 'NG  ')+what,v if not isinstance(v,bool) else '',flush=True)
    if not v:s.ng.append(what);raise SystemExit(1)
  async def until(s,js,n=2400,adv=False):
    for i in range(n):
      if await s.E(js):return True
      if adv:await s.E("(()=>{const G=__G;if(G.mode==='talk'&&G.dlg)G.advance();return 1})()")
      await s.step()
    await s.need('false','待ちが終わらない：'+js[:80])
  # セリフを送り、text で始まる行になったら止める（その行の文字送りはこれから）
  async def advto(s,text,n=3000):
    for i in range(n):
      cur=await s.E("(()=>{const d=__G.dlg;return __G.mode==='talk'&&d?d.lines[d.i][1]:null})()")
      if cur is not None and cur.startswith(text):return
      if cur is not None:await s.E('__G.advance()')
      await s.step()
    await s.need('false','セリフが出ない：'+text)
  async def shoot(s,name,n,per=None,arg=None):
    out=os.path.join(s.root,name);os.makedirs(out,exist_ok=True)
    import time;t0=time.time();res=[]
    for i in range(n):
      if per and arg is not None:res.append(await s.E(per,[*arg,i]))
      elif per:res.append(await s.E(per.replace('$I',str(i)).replace('$N',str(n))))
      await s.step()
      if not DRY:await s.c.pg.screenshot(path=os.path.join(out,'f%04d.jpg'%i),type='jpeg',quality=92)
    print('shot',name,n,'frames',round(time.time()-t0,1),'s',flush=True)
    return res
def moves():
  return json.loads(subprocess.check_output([sys.executable,os.path.join(ROOT,'tests','karakuri_check.py'),'--replay']))
KP="""(([mv,F,P,i])=>(%s)([mv,i,F,P]))"""%KPLAY
async def part_a(r):
  mv=moves()[0]['moves']
  await r.E(TPJS%(30,-40,0,0));await r.step(40)
  # 1. 中洲のネオンの通りを歩く
  await r.shoot('ura_walk',75,"(()=>{const G=__G;G.stick.x=0;G.stick.y=.7;G.setYaw(.16*Math.sin($I/75*Math.PI));return 1})()")
  await r.E("(()=>{const G=__G;G.stick.x=0;G.stick.y=0;G.S.wanted=5;G.S.uraKO=100;G.P.inv=1e9;G.uraCheck();return G.Ura.busy})()")
  await r.need("__G.Ura.busy",'逮捕が始まった')
  await r.until("!!__G.Ura.orbit&&document.getElementById('fade').style.opacity==='0'")
  await r.need("__G.URA_CARS.length===8&&__G.URA_CARS.every(c=>c.fukumen)",'覆面パトカー8台の輪')
  # 2. 覆面パトカーの輪（カメラが回る）
  await r.shoot('ura_ring',80)
  # 3. 芦塚刑事「公務執行妨害の現行犯で逮捕する。」（その前の「警官百人は」の行は撮らない）
  await r.advto('公務執行妨害')
  await r.need("!!__G.Ura.ashi&&__G.dlg.lines[__G.dlg.i][0]==='芦塚刑事'",'芦塚刑事が話している')
  await r.shoot('ura_arrest',66)
  # 選ぶ画面（¥500 が出るので撮らない）→ 裏ストーリーへ進む
  await r.until("__G.Ura.choosing",adv=True)
  await r.E("document.getElementById('bUraGo').click()")
  # 4. 連行：後ろ手に手錠の主人公を、芦塚刑事が腕をつかんで覆面パトカーへ（2026年12月23日）→「乗れ。」→ 走り去る
  await r.until("!!__G.Ura.rk&&__G.Ura.rk.ph==='walk'")
  await r.need("__G.P.cuff&&__G.URA_CARS.length===3&&!!__G.Ura.ashi&&__G.Ura.ashi.hold===__G.P",'連行の場面（手錠・覆面パトカー3台・芦塚刑事）')
  await r.shoot('ura_renkou',110)
  await r.advto('乗れ。')
  await r.shoot('ura_nore',36)
  await r.until("!!__G.Ura.rk&&__G.Ura.rk.ph==='drive'&&document.getElementById('fade').style.opacity==='0'",adv=True)
  await r.shoot('ura_drive',90)
  # 5. 取調室の芦塚刑事
  await r.advto('ここは博多臨港署だ')
  await r.need("__G.S.room===__G.ROOMS.jail&&__G.actors.some(a=>a.name==='芦塚刑事')",'取調室に芦塚刑事')
  await r.shoot('ura_tori',72)
  # 6. 留置室の宗七「十個ぜんぶ開けたら」
  await r.advto('若いの、暇なら')
  await r.need("__G.actors.some(a=>a.name==='宗七')&&__G.dlg.lines[__G.dlg.i][0]==='宗七'",'留置室で宗七が話している')
  await r.shoot('ura_cell',84)
  await r.until("__G.mode==='play'&&!__G.J.busy",adv=True);await r.step(10)
  # 7. 一の箱を解く（駒を1手ずつ滑らせる）→ 鍵が出口から出る
  await r.E(KHI);await r.E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='j_box'));return G.mode})()")
  await r.need("__G.mode==='kara'&&__G.Kara.i===0",'一の箱が開いた画面')
  res=await r.shoot('ura_box1',len(mv)*7+44,KP,[mv,5,2])
  await r.need(json.dumps('bad' not in res),'一の箱の手順がすべて動いた')
  # 8. 一枚目のメモ
  await r.advto('一枚目のメモ')
  await r.shoot('ura_memo',72)
async def part_b(r):
  mv=moves()[9]['moves']
  await r.E("(()=>{const G=__G,t=G.jstDay();G.S.ura={jail:true,start:t,round:1,opened:1,last:'',board:null,moves:0,hand:0,seen:'2000-01-01'};G.save();G.jailResume();return 1})()")
  # 8. 面会室の瀬尾弁護士にメモを渡す
  await r.advto('宗七さんの箱から出たメモだ')
  await r.need("__G.actors.some(a=>a.name==='瀬尾弁護士')",'面会室に瀬尾弁護士')
  await r.shoot('ura_men',70)
  # 9. 点呼
  await r.advto('点呼！')
  await r.need("__G.actors.some(a=>a.name==='看守')",'看守がいる')
  await r.shoot('ura_tenko',56)
  await r.until("__G.mode==='play'&&!__G.J.busy",adv=True);await r.step(10)
  # 10. 十の箱（最短120手）を少しだけ動かす → 残りを一気に解く
  await r.E("(()=>{const U=__G.S.ura;U.opened=9;U.hand=9;U.last='';U.board=null;U.moves=0;__G.save();return 1})()")
  await r.E(KHI);await r.E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='j_box'));return G.mode})()")
  await r.need("__G.mode==='kara'&&__G.Kara.i===9",'十の箱が開いた画面')
  k=6
  res=await r.shoot('ura_box10',k*13+6,KP,[mv[:k],7,6])
  await r.need(json.dumps('bad' not in res),'十の箱の最初の手が動いた')
  bad=await r.E("((mv)=>{const K=__G.Kara;for(let n=0;n<mv.length;n++){const [x,y,dx,dy,c]=mv[n];if(!K.tryMove(x,y,dx,dy,c))return n;}return -1})",mv[k:])
  await r.need(json.dumps(bad==-1),'十の箱の残りの手で開いた')
  # 11. 宗七「それで全部たい」 12. 芦塚刑事「処分保留で釈放だ。」
  await r.advto('……それで全部たい')
  await r.shoot('ura_zenbu',60)
  await r.advto('お前の協力は検察にも伝えた')
  await r.need("__G.actors.some(a=>a.name==='瀬尾弁護士')&&__G.actors.some(a=>a.name==='芦塚刑事')",'面会室に瀬尾弁護士と芦塚刑事')
  await r.shoot('ura_final',78)
  # 13. 釈放：福岡県庁の前を歩き出す
  await r.until("__G.mode==='play'&&!__G.S.ura.jail&&!__G.S.room&&!__G.J.busy",adv=True);await r.step(24)
  await r.shoot('ura_out',80,"(()=>{const G=__G;G.stick.x=0;G.stick.y=.55;return 1})()")
# 箱だけ撮り直す（留置室から始める。点呼などは済ませた日にする）
async def part_k(r):
  M=moves()
  await r.E("(()=>{const G=__G,t=G.jstDay();G.S.ura={jail:true,start:t,round:1,opened:0,last:'',board:null,moves:0,hand:0,seen:t};G.save();G.jailResume();return 1})()")
  await r.until("__G.mode==='play'&&!__G.J.busy&&__G.S.room===__G.ROOMS.jail",adv=True);await r.step(10)
  await r.E(KHI);await r.E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='j_box'));return G.mode})()")
  await r.need("__G.mode==='kara'&&__G.Kara.i===0",'一の箱が開いた画面')
  res=await r.shoot('ura_box1',len(M[0]['moves'])*7+44,KP,[M[0]['moves'],5,2])
  await r.need(json.dumps('bad' not in res),'一の箱の手順がすべて動いた')
  await r.until("__G.mode==='play'&&!__G.J.busy",adv=True);await r.step(10)
  await r.E("(()=>{const U=__G.S.ura;U.opened=9;U.hand=9;U.last='';U.board=null;U.moves=0;__G.save();return 1})()")
  await r.E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='j_box'));return G.mode})()")
  await r.need("__G.mode==='kara'&&__G.Kara.i===9",'十の箱が開いた画面')
  k=6;res=await r.shoot('ura_box10',k*13+6,KP,[M[9]['moves'][:k],7,6])
  await r.need(json.dumps('bad' not in res),'十の箱の最初の手が動いた')
# 釈放の場面だけ撮り直す：県庁を背に、主人公が歩き出すのを前から撮る（カメラは少し横から、ゆっくり下がる）
OUTCAM="""(()=>{const G=__G,P=G.P,i=$I,n=$N,A=window.__outA;G.stick.x=0;G.stick.y=.5;G.setYaw(A);
 const sx=Math.sin(A),sz=Math.cos(A),k=i/n,d=4.6-.5*k,s=1.3;window.__cam={p:G.V3(P.x+sx*d+sz*s,1.45,P.z+sz*d-sx*s),t:G.V3(P.x-sx*1.5,1.55,P.z-sz*1.5)};return 1})()"""
async def part_o(r):
  await r.E("(()=>{const G=__G,t=G.jstDay();G.S.ura={jail:true,start:t,round:1,opened:10,last:t,board:null,moves:0,hand:9,seen:t};G.save();G.jailResume();return 1})()")
  await r.until("__G.mode==='play'&&!!__G.S.ura&&!__G.S.ura.jail&&!__G.S.room&&!__G.J.busy",adv=True);await r.step(20)
  await r.need("Math.hypot(__G.P.x-__G.CHIYO_LM.kencho.x,__G.P.z-__G.CHIYO_LM.kencho.z)<45",'福岡県庁の前に出た')
  await r.E("(()=>{const P=__G.P;window.__outA=P.a+Math.PI;P.a=window.__outA;P.g.rotation.y=P.a;return 1})()")
  await r.shoot('ura_out',84,OUTCAM)
# 覆面パトカーの輪だけ撮り直す：天神の広場（広いので輪がきれいに作れる）で、真上から回りながら降りてくるカメラで撮る（中洲の狭い道では、ゲームのカメラが建物の中を通った。横からだと縦長の画面に車が1〜2台しか入らない）
RINGCAM="""(()=>{const G=__G,o=window.__ro||(window.__ro=G.Ura.orbit),k=$I/$N,e=k*k*(3-2*k),a=o.a+.7*k,h=40-13*e,r=8+3*e;window.__cam={p:G.V3(o.x+Math.sin(a)*r,h,o.z+Math.cos(a)*r),t:G.V3(o.x,0,o.z)};return 1})()"""
# 輪の中の通行人をどける（輪の形が見えるように）
NOPED="""(()=>{const G=__G,o=G.Ura.orbit;let n=0;for(const a of G.actors.slice())if(a.type==='ped'&&Math.hypot(a.x-o.x,a.z-o.z)<22){G.rm(a);n++;}return n})()"""
async def part_r(r):
  await r.E(TPJS%(-150,24,3.1416,3.1416));await r.step(40)
  await r.E("(()=>{const G=__G;G.S.wanted=5;G.S.uraKO=100;G.P.inv=1e9;G.uraCheck();return G.Ura.busy})()")
  await r.until("!!__G.Ura.orbit&&document.getElementById('fade').style.opacity==='0'")
  await r.need("__G.URA_CARS.length===8&&Math.hypot(__G.Ura.orbit.x+150,__G.Ura.orbit.z-24)<60",'天神の広場に覆面パトカー8台の輪')
  print('通行人をどけた',await r.E(NOPED),flush=True)
  await r.shoot('ura_ring',84,RINGCAM)
  await r.E("(()=>{window.__cam=null;return 1})()")
  await r.advto('公務執行妨害')
  await r.shoot('ura_arrest',66)
async def main():
  root,part=sys.argv[1],sys.argv[2]
  async with async_playwright() as p:
    b=await browser(p)
    c=await Cap(b,dpr=DPR,hud=False).open()
    await c.pg.add_style_tag(content=CSS);await c.E(NOMARK);await c.E(VT)
    r=Run(c,root);code=0
    try:await {'A':part_a,'B':part_b,'K':part_k,'O':part_o,'R':part_r}[part](r)
    except SystemExit:code=1
    print('part',part,'errs',c.errs[:3],'NG',r.ng,flush=True)
    await c.close();await b.close()
    if code or c.errs:sys.exit(1)
asyncio.run(main())
