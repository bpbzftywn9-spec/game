# 車の見た目・車ではねた警官・画面上の文字の重なりのテスト（2026年12月20日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「車の見栄えが以前よりクオリティ下がって気がするのですがもう少しリアルに見えるように修正してください。
#   それと警察だけは車で何回もアタックしても起き上がるのはおかしいので警察も車で攻撃されたら死ぬようにしてください。」「文字の重なりも一緒に直して」
# オーナーの iPhone では車の3Dモデル（web/models/car_*.glb）が読み込めず、予備の箱の車が出ていた（原因は確定できず。メモリが一番あやしい）。
#   python3 tests/car_look_check.py [load|box|cop|hud]   （なしは全部）
# - load：車のモデルを人より先に1台ずつ読み、失敗したらメモリ節約のあとに読み直す（最大3回）。スマホは絵を512にした軽い版。
#         届いたら箱の車を入れ替える（運転中の車は降りてから）。セダンが読めなくても普通の車は軽で3Dモデル。失敗の記録と ?diag=1 の表示。
# - box ：予備の車が車らしい形（ガラス・タイヤ・ライト）で、描く回数が少なく、形を使い回し、当たりの大きさが前とほぼ同じ。
# - cop ：車ではねた警官は1回で倒れて起き上がらない。味方の警官と通行人は今まで通り。
# - hud ：左上のお金・時刻・フォロワー数・速さが重ならず、途中で折り返さず、枠からはみ出さない（幅390・360・320）。
import asyncio, os, json, sys, re
from playwright.async_api import async_playwright
URL=os.environ.get('URL','http://localhost:8123/web/index.html')
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "window.__aiRetryMs=300;"
      "try{if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_a2hs','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,str(info)[:400],flush=True)
CARN=['sedan','police','taxi','kei','bus']
def carname(u):
  m=re.search(r'/models/car_([a-z]+?)(_m)?\.glb',u);return m.group(1) if m else None

class Game:
  """ブラウザを1つ開いてゲームを「つづきから」始める。route(r) で models/*.glb の読み込みを差し替えられる"""
  def __init__(s,p,touch=False,route=None,query='',w=390,h=844):
    s.p,s.touch,s.route,s.query,s.w,s.h=p,touch,route,query,w,h;s.reqs=[];s.errs=[]
  async def open(s,play=True):
    s.b=await s.p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    s.ctx=await s.b.new_context(viewport={'width':s.w,'height':s.h},has_touch=s.touch,is_mobile=s.touch);await s.ctx.add_init_script(INIT)
    s.pg=await s.ctx.new_page();s.pg.on('pageerror',lambda e:s.errs.append(str(e)))
    s.pg.on('request',lambda r:s.reqs.append(r.url) if '/models/' in r.url and r.url.endswith('.glb') else None)
    if s.route:await s.pg.route('**/models/*.glb',s.route)
    await s.pg.goto(URL+s.query,wait_until='domcontentloaded')
    for i in range(1500):
      if await s.E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await s.E('window.__step&&__step(50)');await s.pg.wait_for_timeout(20)
    if play:await s.play()
    return s
  async def play(s):
    await s.E("document.getElementById('bCont').click()")
    for i in range(600):
      if await s.E("__G.mode==='play'"):break
      await s.E('__step(50)')
    await s.step(160)
    await s.E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
  def E(s,js):return s.pg.evaluate(js)
  async def step(s,n,ms=33):
    for i in range(n):
      await s.E('__step(%d)'%ms)
      if i%20==0 and await s.E("__G.mode==='daily'"):await s.E("document.getElementById('bDailyOk').click()")
  async def wait(s,js,sec=30,step=True):
    for i in range(int(sec*5)):
      if await s.E(js):return True
      if step:await s.step(3)
      await s.pg.wait_for_timeout(200)
    return False
  async def close(s):await s.b.close()

# 主人公の前（カメラの向き）に車を出す
FRONT="""((kind,f,side,park)=>{const G=__G,P=G.P,c=G.cam,fx=P.x-c.position.x,fz=P.z-c.position.z,l=Math.hypot(fx,fz)||1,ux=fx/l,uz=fz/l,rx=-uz,rz=ux;
  return G.spawnCar(P.x+ux*f+rx*side,P.z+uz*f+rz*side,Math.atan2(rx,rz),kind,{parked:park!==false});})"""
BOXN="(()=>__G.cars.filter(c=>c!==__G.P.car&&!c.dead&&!c.bike&&c.g.userData.box).length)()"

async def sec_load(p):
  # ① セダンとパトカーの1回目だけ読み込みを止める（パソコン）
  tried={}
  async def once(r):
    n=carname(r.request.url)
    if n in ('sedan','police'):
      tried[n]=tried.get(n,0)+1
      if tried[n]==1:return await r.abort()
    await r.continue_()
  g=await Game(p,route=once).open()
  ok=await g.wait("__G.AISTAT&&__G.AISTAT.sedan==='ok'&&__G.AISTAT.police==='ok'&&__G.AISTAT.bus==='ok'",40)
  check('メモリ節約のあとに読み直して、セダンとパトカーが3Dモデルになる',ok,await g.E("JSON.stringify(window.__G&&__G.AISTAT)"))
  await g.step(40)
  n=await g.E(BOXN)
  made=await g.E("(()=>{const f="+FRONT+";return [f('police',7,-2),f('car',9,2),f('car',12,0)].map(c=>!!c.g.userData.box)})()")
  check('箱の車が残らない（走っている車も、あとから出す車も3Dモデル）',n==0 and made==[False,False,False],(n,made))
  er=await g.E("(()=>{try{return __G.AIERR()}catch(e){return null}})()") or []
  check('失敗が記録される（モデルの名前・何回目か・理由）',any(e.get('n')=='sedan' and e.get('try')==1 and e.get('e') for e in er) and any(e.get('n')=='police' and e.get('try')==1 for e in er),er)
  first={};ped=None
  for i,u in enumerate(g.reqs):
    n=carname(u)
    if n and n not in first:first[n]=i
    if '/ped_' in u and ped is None:ped=i
  check('車のモデルを人より先に読み込む（セダン→パトカー→タクシー→軽→バス）',sorted(first,key=first.get)==CARN and ped is not None and max(first.values())<ped,(first,ped))
  check('パソコンは今までの版（絵1024）を読む',any(u.endswith('/car_sedan.glb') for u in g.reqs) and not any('_m.glb' in u for u in g.reqs),[u.split('/')[-1] for u in g.reqs][:8])
  check('?diag=1 でないと読み込みの結果は出ない',await g.E("!document.getElementById('diag')"))
  check('ページのエラーなし（①）',not g.errs and not await g.E('window.__ferr||[]'),g.errs[:3])
  await g.close()
  # ② セダンをずっと読めなくする：普通の車は軽で3Dモデル。3回試して「失敗」
  cnt={'sedan':0}
  async def nosedan(r):
    if carname(r.request.url)=='sedan':cnt['sedan']+=1;return await r.abort()
    await r.continue_()
  g=await Game(p,route=nosedan).open()
  ok=await g.wait("__G.AISTAT&&__G.AISTAT.sedan==='fail'&&__G.AISTAT.kei==='ok'",40)
  check('セダンを3回試して読めなければ「失敗」にする',ok and cnt['sedan']==3,(await g.E("JSON.stringify(window.__G&&__G.AISTAT)"),cnt))
  made=await g.E("(()=>{const f="+FRONT+";return [0,1,2,3,4].map(i=>!!f('car',8+i*3,(i%2)*4-2).g.userData.box)})()")
  check('セダンが読めなくても普通の車は軽で3Dモデルになる',made==[False]*5,made)
  await g.close()
  # ③ 車のモデルの読み込みを待たせ、主人公を箱の車に乗せてから通す
  gate=asyncio.Event()
  async def hold(r):
    if carname(r.request.url):await gate.wait()
    await r.continue_()
  g=await Game(p,route=hold).open()
  await g.E("(()=>{const f="+FRONT+";const c=f('car',3,0);__G.enterCar(c);window.__myc=c;return 1})()")
  b0=await g.E("!!__myc.g.userData.box&&__G.P.car===__myc")
  gate.set()
  await g.wait("__G.AISTAT&&__G.AISTAT.bus==='ok'",40)
  await g.step(40)
  b1=await g.E("!!__myc.g.userData.box")
  await g.E("(()=>{__G.exitCar();return 1})()");await g.step(70)
  b2=await g.E("!!__myc.g.userData.box")
  check('運転中は入れ替えず、降りたら入れ替える',b0 and b1 and not b2,(b0,b1,b2))
  await g.close()
  # スマホ（タッチ）は軽い版。?diag=1 で読み込みの結果が出る
  g=await Game(p,touch=True,query='?diag=1').open()
  await g.wait("__G.AISTAT&&__G.AISTAT.bus==='ok'",40)
  check('スマホは軽い版（絵512の car_*_m.glb）を読む',any(u.endswith('/car_sedan_m.glb') for u in g.reqs) and not any(u.endswith('/car_sedan.glb') for u in g.reqs),[u.split('/')[-1] for u in g.reqs][:8])
  await g.pg.wait_for_timeout(1500);await g.step(5)
  t=await g.E("(()=>{const d=document.getElementById('diag');if(!d)return null;const r=d.getBoundingClientRect(),cs=getComputedStyle(d);return r.width>0&&r.height>0&&cs.display!=='none'&&cs.visibility!=='hidden'?d.textContent:null})()")
  check('?diag=1 で開くと読み込みの結果（車ごとに読めたか）が出る',t and 'sedan' in t and '読めた' in t,t)
  check('ページのエラーなし（スマホ）',not g.errs and not await g.E('window.__ferr||[]'),g.errs[:3])
  await g.close()

# 前の箱の車の当たりの大きさ（carHalf の x・z。2026年12月20日に前のコードで測った値）
HALF0={'car':(1.07,2.185),'taxi':(1.07,2.185),'police':(1.07,2.185),'van':(1.198,2.578),'sports':(1.07,2.21),'vip':(1.07,2.185)}
BOXK=['car','taxi','police','van','sports','vip']
async def sec_box(p):
  async def nocar(r):
    if carname(r.request.url):return await r.abort()
    await r.continue_()
  g=await Game(p,route=nocar).open()
  await g.E("(()=>{const G=__G,P=G.P;for(const c of G.cars.slice())if(c!==P.car&&Math.hypot(c.x-P.x,c.z-P.z)<30)G.removeCar(c);return 1})()")
  info=await g.E("""(()=>{const f="""+FRONT+""",G=__G,out={},L=h=>new THREE.Color(h).convertSRGBToLinear().getHex();const ks="""+json.dumps(BOXK)+""";
    ks.forEach((k,i)=>{const c=f(k,6+i*1.2,(i%2?1:-1)*(2+(i%3)*2.2));window['__c_'+k]=c;const parts={},mats=[];let n=0;
      c.g.traverse(o=>{if(!o.isMesh)return;n++;if(o.userData.part)parts[o.userData.part]=o.material.color?o.material.color.getHex():0;mats.push(o.material);});
      const h=G.carHalf(c);out[k]={parts,n,hx:+h.x.toFixed(3),hz:+h.z.toFixed(3),polB:mats.some(m=>m.isMeshBasicMaterial&&m.color&&[L(0x2a6aff),L(0x001060)].includes(m.color.getHex()))};});
    out.L={black:L(0x111111),white:L(0xf2f2f2)};return out;})()""")
  LC=info.pop('L')
  print('当たりの大きさ',{k:(v['hx'],v['hz']) for k,v in info.items()})
  check('予備の車に屋根のガラス・タイヤ・ライトがある',all(all(x in v['parts'] for x in ('body','glass','tire','head','tail')) for v in info.values()),{k:sorted(v['parts']) for k,v in info.items()})
  check('描く回数が少ない（1台14個以下）',all(v['n']<=14 for v in info.values()),{k:v['n'] for k,v in info.items()})
  near=lambda a,b:abs(a-b)<=b*.1
  check('当たりの大きさが前とほぼ同じ（1割以内）',all(near(info[k]['hx'],HALF0[k][0]) and near(info[k]['hz'],HALF0[k][1]) for k in BOXK),{k:((info[k]['hx'],info[k]['hz']),HALF0[k]) for k in BOXK})
  pol=info['police']
  await g.step(2)
  pol['polB']=await g.E("(()=>{const L=h=>new THREE.Color(h).convertSRGBToLinear().getHex(),o=[];__c_police.g.traverse(m=>{if(m.isMesh&&m.material.isMeshBasicMaterial)o.push(m.material.color.getHex())});return o.some(h=>h===L(0x2a6aff)||h===L(0x001060))&&o.some(h=>h===L(0xff2020)||h===L(0x300000))})()")
  check('パトカーは白黒で赤と青の灯り',pol['polB'] and pol['parts'].get('lower')==LC['black'] and pol['parts'].get('body')==LC['white'],(pol,LC))
  sh=await g.E("""(()=>{const G=__G,f="""+FRONT+""";const a=f('car',30,0),b=f('car',33,0);const ga=a.g.children.find(o=>o.userData.part==='body'),gb=b.g.children.find(o=>o.userData.part==='body');
    if(!ga||!gb)return {same:false};const geo=ga.geometry;let disposed=false;geo.addEventListener('dispose',()=>{disposed=true;});G.removeCar(a);G.removeCar(b);
    const c=f('car',30,0);const gc=c.g.children.find(o=>o.userData.part==='body');return {same:ga.geometry===gb.geometry,keep:geo.userData.keep===1,disposed,again:gc&&gc.geometry===geo};})()""")
  check('形を使い回す（2台で同じ形・車が消えても捨てない）',sh.get('same') and sh.get('keep') and not sh.get('disposed') and sh.get('again'),sh)
  await g.step(5)
  await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'car_box.png'))
  check('ページのエラーなし（予備の車）',not g.errs and not await g.E('window.__ferr||[]'),g.errs[:3])
  await g.close()

# 主人公をセダンに乗せ、前 d m（ふつう4.2。ゆっくりの時は歩いて離れる警官に届くよう3.2）に置いた相手へ速さ v で走らせてぶつける。直後と6秒後のようすを返す
HIT="""((type,o,v,extra,d)=>{d=d||4.2;const G=__G,P=G.P,cm=G.cam;if(P.car)G.exitCar();if(window.__hc){G.removeCar(window.__hc);window.__hc=null;}
  for(const a of G.actors.slice())if(a!==P&&!a.npc)G.rm(a);for(const c of G.cars.slice())if(c.police)G.removeCar(c);G.S.wanted=0;
  if(!window.__p0){const fx=P.x-cm.position.x,fz=P.z-cm.position.z,l=Math.hypot(fx,fz)||1;window.__p0={x:P.x,z:P.z,ux:fx/l,uz:fz/l};}
  const p0=window.__p0,ux=p0.ux,uz=p0.uz;P.x=p0.x;P.z=p0.z;
  const c=G.spawnCar(P.x+ux*3,P.z+uz*3,Math.atan2(ux,uz),'car',{parked:true});window.__hc=c;G.enterCar(c);c.a=Math.atan2(ux,uz);c.v=v;
  const a=G.spawn(type,c.x+ux*d,c.z+uz*d,o);if(extra)Object.assign(a,extra);if(extra&&extra.wanted){G.S.wanted=extra.wanted;delete a.wanted;}window.__ha=a;return 1;})"""
ST="(()=>{const a=window.__ha;return {dead:!!a.dead,down:!!a.down,in:__G.actors.includes(a),wanted:__G.S.wanted}})()"
async def hit(g,type,o,v,extra=None,n=24,d=4.2):
  await g.E("(()=>{if(__G.mode==='daily')document.getElementById('bDailyOk').click();return 1})()")
  await g.E("(()=>{const f="+HIT+";return f(%s,%s,%s,%s,%s)})()"%(json.dumps(type),json.dumps(o),v,json.dumps(extra),d))
  for i in range(n):
    await g.E("(()=>{if(__G.mode==='daily')document.getElementById('bDailyOk').click();__step(33);return 1})()")
    st=await g.E(ST)
    if st['dead'] or st['down']:break
  a=await g.E(ST)
  await g.E("(()=>{if(__G.P.car)__G.P.car.v=0;return 1})()")
  await g.step(125,50)
  b=await g.E(ST)
  return a,b
COP={'look':'cop','hp':70,'dmg':8,'speed':4.4,'money':0}
async def sec_cop(p):
  g=await Game(p,w=260,h=460).open()
  await g.step(60)
  a,b=await hit(g,'cop',COP,15)
  check('追ってこない警官を車ではねると1回で倒れて起き上がらない',a['dead'] and (b['dead'] or not b['in']) and a['wanted']>=2,(a,b))
  a,b=await hit(g,'cop',COP,15,{'hostile':True,'chase':True,'wanted':3})
  check('追ってくる警官も1回で倒れる',a['dead'] and (b['dead'] or not b['in']),(a,b))
  a,b=await hit(g,'cop',COP,4,None,40,3.2)
  check('ゆっくり（4m/s）でも倒れる',a['dead'] and (b['dead'] or not b['in']),(a,b))
  a,b=await hit(g,'ally',{'look':'cop','name':'白バイ隊員 村上','hp':9999,'m':True},15,{'ally':True})
  check('味方の警官は車で倒れない',a['down'] and not a['dead'] and not b['dead'] and b['in'],(a,b))
  a,b=await hit(g,'ped',{},15)
  check('通行人は今まで通り起き上がる',a['down'] and not a['dead'] and not b['down'] and not b['dead'],(a,b))
  check('ページのエラーなし（警官）',not g.errs and not await g.E('window.__ferr||[]'),g.errs[:3])
  await g.close()

HUDR="""/* span の箱ではなく文字そのものの位置（Range）で測る。箱が縮んでも文字ははみ出して重なるため */(()=>{const H=document.getElementById('hud').getBoundingClientRect(),out={hudR:H.right,sp:{}};
  for(const id of ['money','clock','fol','spd']){const e=document.getElementById(id);if(!e||getComputedStyle(e).display==='none')continue;
    const rg=document.createRange();rg.selectNodeContents(e);out.sp[id]={rects:[...rg.getClientRects()].filter(r=>r.width>0).map(r=>[r.left,r.top,r.right,r.bottom].map(v=>+v.toFixed(1))),txt:e.textContent};}return out;})()"""
def overlap(a,b):return a[0]<b[2]-1 and b[0]<a[2]-1 and a[1]<b[3]-1 and b[1]<a[3]-1
async def sec_hud(p):
  for w in (390,360,320):
    g=await Game(p,w=w,h=844).open()
    await g.step(40)
    await g.E("(()=>{if(__G.mode==='daily')document.getElementById('bDailyOk').click();const G=__G,P=G.P,f="+FRONT+";G.S.money=4597000;G.S.followers=43580;const c=f('car',3,0);G.enterCar(c);c.v=12;return 1})()")
    await g.step(10)
    r=await g.E(HUDR)
    sp=r['sp'];ids=list(sp)
    rs=[(i,x) for i in ids for x in sp[i]['rects']]
    ov=[(a[0],b[0]) for k,a in enumerate(rs) for b in rs[k+1:] if a[0]!=b[0] and overlap(a[1],b[1])]
    check('左上の文字が重ならない（幅%d）'%w,len(ids)==4 and not ov,(ov,{i:(sp[i]['txt'],sp[i]['rects']) for i in ids}))
    check('数字が途中で折り返さない（幅%d）'%w,all(len(sp[i]['rects'])==1 for i in ids),{i:len(sp[i]['rects']) for i in ids})
    check('枠からはみ出さない（幅%d）'%w,all(x[2]<=r['hudR']+1 for i in ids for x in sp[i]['rects']),(r['hudR'],{i:sp[i]['rects'] for i in ids}))
    if w==320:await g.pg.screenshot(path=os.path.join(os.environ.get('SHOTS','/tmp'),'hud_320.png'),clip={'x':0,'y':0,'width':320,'height':200})
    check('ページのエラーなし（幅%d）'%w,not g.errs and not await g.E('window.__ferr||[]'),g.errs[:3])
    await g.close()

SECS={'load':sec_load,'box':sec_box,'cop':sec_cop,'hud':sec_hud}
async def main():
  want=sys.argv[1:] or list(SECS)
  async with async_playwright() as p:
    for k in want:
      print('---',k,flush=True);await SECS[k](p)
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
if __name__=="__main__":asyncio.run(main())
