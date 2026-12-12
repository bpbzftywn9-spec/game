# 発熱対策のテスト（2026年12月12日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「このゲームを開くと携帯端末がすごい勢いで発熱するのですが、それを今後ないように原因解明とともに修正して」
# - 人のモデルの部品が骨格を1つ共有する（前は男性1人で10個。骨の行列の計算と GPU への転送が10倍）。形は前と同じ
# - 骨の転送（32x32 の表）は、画面の人の数くらいまでに減る（前は1フレーム約250回）
# - 部屋の明かりは街の明かりを借りる（明かりの数が 11→6。全部の面の計算が減る）。部屋に入る・出ると明かりが正しく付く
# - 頭・目・女性の体も画面の外なら描かない（どの部品も画面外で描かない設定になっている）
# - 書き換えの回数：スマホは1秒30回（120Hz でも）、パソコンは60回、メニュー・電話のあいだは15回
import asyncio, os, json
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':100000,'ch':7,'subs':{}})
def init(q):
  return ("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
    "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
    "window.__TX=0;for(const P of [WebGLRenderingContext.prototype,WebGL2RenderingContext.prototype]){const o=P.texImage2D;P.texImage2D=function(...a){if(a.length>=9&&a[3]===32&&a[4]===32)window.__TX++;return o.apply(this,a)};}"
    "try{if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','"+str(q)+"');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append(bool(cond));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def boot(b,mobile):
  kw={'viewport':{'width':390,'height':844},'is_mobile':True,'has_touch':True} if mobile else {'viewport':{'width':900,'height':560}}
  ctx=await b.new_context(**kw);await ctx.add_init_script(init(1))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  E=pg.evaluate
  await pg.goto(URL)
  for i in range(1500):
    if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
    await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
  await E("document.getElementById('bCont').click()")
  for i in range(600):
    if await E("__G.mode==='play'"):break
    await E('__step(50)')
  for i in range(60):
    await E('__step(33)')
    if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
  return pg,E,errs
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    pg,E,errs=await boot(b,True)
    r=await E("""(()=>{let bad=0,n=0,parts=0;for(const a of __G.actors){const s=new Set();let k=0;a.g.traverse(o=>{if(o.isSkinnedMesh){s.add(o.skeleton);k++;}});if(!k)continue;n++;parts+=k;if(s.size!==1)bad++;}
      let nc=0;__G.scene.traverse(o=>{if(o.isSkinnedMesh&&!o.frustumCulled)nc++;});return {people:n,parts,bad,noCull:nc}})()""")
    check('人のモデルの部品は、1人1つの骨格を共有する',r['people']>10 and r['parts']>r['people']*3 and r['bad']==0,r)
    check('頭・目・女性の体も、画面の外なら描かない設定（画面外でも描く部品が0）',r['noCull']==0,r)
    r=await E("""(()=>{const tpl=__G.RIG.man;const A=THREE.SkeletonUtils.clone(tpl),B=__G.shareSkeleton(THREE.SkeletonUtils.clone(tpl));
      for(const m of [A,B]){m.traverse(o=>{if(o.isBone&&/Arm|Leg|Spine|Head/.test(o.name)){o.rotation.x+=.5;o.rotation.z+=.25;}});m.position.set(3,0,2);m.updateMatrixWorld(true);}
      const v1=new THREE.Vector3(),v2=new THREE.Vector3();let rel=0,n=0;
      A.traverse(a=>{if(!a.isSkinnedMesh)return;const c=B.getObjectByName(a.name);const N=a.geometry.attributes.position.count;for(let i=0;i<N;i+=Math.max(1,N>>7)){a.boneTransform(i,v1);c.boneTransform(i,v2);rel=Math.max(rel,v1.distanceTo(v2)/Math.max(1e-9,v1.length()));n++;}});
      const sk=new Set();B.traverse(o=>{if(o.isSkinnedMesh)sk.add(o.skeleton)});return {rel,n,skeletons:sk.size}})()""")
    check('骨格を共有しても、動かした体の形は前と同じ（ずれ 10万分の1 未満）',r['skeletons']==1 and r['n']>300 and r['rel']<1e-5,r)
    r=await E("""(()=>{const vis=__G.actors.filter(a=>a.g.visible&&a.g.parent).length;__TX=0;for(let i=0;i<20;i++)__step(33.4);return {per:__TX/__G.DRAWN,vis,drawn:__G.DRAWN}})()""")
    r2=await E("(()=>{const d0=__G.DRAWN;__TX=0;for(let i=0;i<20;i++)__step(33.4);return {per:+(__TX/Math.max(1,__G.DRAWN-d0)).toFixed(1),actors:__G.actors.length}})()")
    check('骨の転送は1回の書き換えで人の数以下（前は約250回）',r2['per']<=r2['actors']+2 and r2['per']<120,r2)
    r=await E("""(()=>({points:__G.scene.children.filter(c=>c.isPointLight).length,pool:__G.LPOOL.length}))()""")
    check('明かり（点の光）の数は街の明かりの数だけ（部屋用の5つを別に置かない）',r['points']==r['pool'] and r['points']<=6,r)
    r=await E("(()=>{const d0=__G.DRAWN;for(let i=0;i<120;i++)__step(1000/120);return {touch:__G.TOUCH,fps:__G.DRAWN-d0}})()")
    check('スマホは画面が 120Hz でも1秒30回だけ書き換える',r['touch'] and 28<=r['fps']<=31,r)
    r=await E("(()=>{const d0=__G.DRAWN;for(let i=0;i<60;i++)__step(1000/60);return __G.DRAWN-d0})()")
    check('スマホ（60Hz）も1秒30回',28<=r<=31,r)
    await E("__G.openPhone()")
    r=await E("(()=>{const d0=__G.DRAWN;for(let i=0;i<120;i++)__step(1000/120);const n=__G.DRAWN-d0;return {mode:__G.mode,fps:n}})()")
    await E("__G.closePhone()")
    check('電話を開いているあいだは1秒15回',r['mode']=='phone' and 14<=r['fps']<=16,r)
    # 部屋の明かり
    await E("__G.enterRoom(__G.ROOMS.club)");await pg.wait_for_timeout(1100)
    for i in range(20):await E('__step(33)')
    r=await E("""(()=>({room:!!__G.S.room,rl:__G.RL.intensity,disco:__G.LPOOL.slice(1,5).filter(p=>p.l.intensity>0).length,points:__G.scene.children.filter(c=>c.isPointLight).length,rlpos:Math.hypot(__G.RL.position.x-__G.S.room.cx,__G.RL.position.z-__G.S.room.cz)}))()""")
    check('部屋に入ると部屋の明かりが付く（ディスコの光も）・明かりの数は増えない',r['room'] and r['rl']>1 and r['disco']>=2 and r['points']<=6 and r['rlpos']<6,r)
    await E("__G.exitRoom()");await pg.wait_for_timeout(1100)
    for i in range(40):await E('__step(33)')
    r=await E("""(()=>({room:!!__G.S.room,lit:__G.LPOOL.filter(p=>p.l.intensity>.05&&p.l.position.y>-10).length,far:__G.LPOOL.filter(p=>p.l.intensity>.05&&Math.hypot(p.l.position.x-1300,p.l.position.z-270)<60).length,dist:__G.LPOOL.map(p=>p.l.distance)}))()""")
    check('部屋を出ると街の明かりに戻る（部屋に明かりが残らない）',not r['room'] and r['far']==0 and all(d==17 for d in r['dist']),r)
    fe=await E('window.__ferr||[]')
    check('ページのエラーなし（スマホ）',not errs and not fe,(errs[:3],fe[:3]))
    await pg.context.close()
    pg,E,errs=await boot(b,False)
    r=await E("(()=>{const d0=__G.DRAWN;for(let i=0;i<144;i++)__step(1000/144);return {touch:__G.TOUCH,fps:__G.DRAWN-d0}})()")
    check('パソコンは 144Hz の画面でも1秒60回まで',not r['touch'] and 58<=r['fps']<=61,r)
    fe=await E('window.__ferr||[]')
    check('ページのエラーなし（パソコン）',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  print(f"{sum(R)}/{len(R)} OK")
  raise SystemExit(0 if all(R) else 1)
asyncio.run(main())
