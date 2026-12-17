# 傘を持つ通行人と、大濠公園の地面の点滅のテスト（2026年12月18日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの報告：
#  1)「傘をさしている人の手の動きや傘の位置が不自然すぎる」— 前は傘を体の左に立てて固定し、右手が体の前を横切って
#     腰の高さの柄の端に指を開いたまま触れるだけで、傘は頭より50cm上に浮いていた。遠くの人は手が傘に届いていなかった
#  2)「大濠公園の地面が点滅する」（画面録画）— 芝生（地面の3cm上）と地面が入れ替わって見えていた。原因は、画面効果（光のにじみ）
#     のための描画先の深度が16ビットだったこと（three.js はステンシルなしの描画先を16ビットで作る）。いまは24ビット
# このテストで見ること：
# - 画面効果の描画先（2枚とも）の深度が24ビット以上（900×560・390×780。画面の大きさを変えたあとも）
#   ※ この試験用のブラウザ（ソフトで描く）は16ビットでも点滅が出ないので、深度のビット数そのものを確かめる
# - 近くの傘の人：傘の柄が右手の中（手首と中指の付け根の近く）にあり、握る所は体の前（胸の前）で右寄り、胸の高さ。
#   傘のてっぺんは頭の真上（横に30cm以内・頭の骨から35〜85cm上）。右手の指が曲がっている（握っている）。歩いている間も柄が手から離れない
# - 遠くの傘の人（腕を合わせない）も、傘は体の前から頭の真上へ
# - 酔った人・客引き（歩き方が別で、手が傘に届かない）は傘を持たない
import asyncio, os, json
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SHOTS=os.environ.get('SHOTS','')
def save():return json.dumps({'v':2,'money':100000,'ch':7,'s2':6,'st':20,'subs':{},'maxhp':200})
INIT=("(()=>{try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');"
      "localStorage.setItem('nakasu_night_v1',"+json.dumps(save())+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
BITS='''(()=>{const G=__G,R=G.R,gl=R.getContext(),c=G.composer;if(!c)return null;const out=[];
for(const t of [c.renderTarget1,c.renderTarget2]){R.setRenderTarget(t);let b=0;try{b=gl.getFramebufferAttachmentParameter(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.FRAMEBUFFER_ATTACHMENT_DEPTH_SIZE);}catch(e){b=String(e);}out.push(b);}
R.setRenderTarget(null);return out})()'''
# 傘の人を、カメラの前に並べる（k 人。d：カメラからの距離）。walk=true なら歩かせる
PLACE='''(v)=>{const [n,d,walk]=v,G=__G,P=G.P;const L=G.actors.filter(a=>a.umb&&a.type==='ped'&&!a.hostile&&!a.npc&&!a.down);
for(const a of G.actors.slice())if(a!==P&&!L.slice(0,n).includes(a)&&G.dist(a,P)<12)G.rm(a);
const S=L.slice(0,n);window.__U=S;const cx=P.x,cz=P.z-1;window.__cam={p:new THREE.Vector3(cx,1.7,cz),t:new THREE.Vector3(cx,1.3,cz+10)};
S.forEach((e,i)=>{e.x=cx+(i-(S.length-1)/2)*1.6;e.z=cz+d+(i%2)*.8;e.y=0;e.lead=null;e.faceC=null;e.flee=0;e.stand=!walk;e.a=Math.PI+(i-2)*.5;e._ry=e.a;});return S.length}'''
MEAS='''(()=>{const G=__G,out=[];const v=()=>new THREE.Vector3();
for(const e of window.__U||[]){const rig=e.g.userData.rig;if(!rig||!e.umb)continue;e.g.updateMatrixWorld(true);
  const gp=e.g.position,ry=e.g.rotation.y,f=new THREE.Vector3(Math.sin(ry),0,Math.cos(ry));
  const ra=rig.b.RightArm.getWorldPosition(v()),la=rig.b.LeftArm.getWorldPosition(v()),r=ra.clone().sub(la);r.y=0;r.normalize();
  const grip=e.umb.getWorldPosition(v()),apex=e.umb.localToWorld(new THREE.Vector3(0,1.0,0)),head=rig.b.Head.getWorldPosition(v());
  const fg=rig.fg&&rig.fg[0];let hand=null,knu=null,curl=null;
  if(fg){hand=fg.hand.getWorldPosition(v());knu=fg.m1.getWorldPosition(v());const x=fg.b.find(x=>/Index2$/.test(x[0].name));curl=x?x[0].quaternion.angleTo(x[1]):null;}
  const rel=grip.clone().sub(gp);const dc=Math.hypot(e.x-G.cam.position.x,e.z-G.cam.position.z);
  out.push({look:e.look,dc:+dc.toFixed(1),fwd:+rel.dot(f).toFixed(2),lat:+rel.dot(r).toFixed(2),h:+rel.y.toFixed(2),sh:+(ra.y-gp.y).toFixed(2),
    dHand:hand?+grip.distanceTo(hand).toFixed(3):null,dKnu:knu?+grip.distanceTo(knu).toFixed(3):null,
    apexXZ:+Math.hypot(apex.x-head.x,apex.z-head.z).toFixed(2),apexY:+(apex.y-head.y).toFixed(2),curl:curl===null?null:+curl.toFixed(2),vis:e.umb.visible});}
return out})()'''
async def boot(b,vw,vh):
  ctx=await b.new_context(viewport={'width':vw,'height':vh});await ctx.add_init_script(INIT)
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  await pg.goto(URL);await pg.wait_for_function("!!window.__G&&!document.getElementById('bNew').disabled",timeout=240000)
  await pg.click('#bCont')
  for i in range(300):
    if await pg.evaluate("__G.mode==='play'||__G.mode==='daily'"):break
    await pg.wait_for_timeout(100)
  for i in range(60):
    if await pg.evaluate("__G.mode==='daily'"):await pg.evaluate("document.getElementById('bDailyOk').click()");break
    await pg.wait_for_timeout(100)
  await pg.evaluate("(()=>{const G=__G;G.S.nextEnc=1e9;G.S.wanted=0;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);return 1})()")
  await pg.wait_for_timeout(1200)
  return ctx,pg,errs
def ok_near(m):
  return (m['dHand'] is not None and m['dHand']<.13 and m['dKnu']<.12 and .12<=m['fwd']<=.5 and -.12<=m['lat']<=.3 and .85<=m['h']<=m['sh']+.05
          and m['apexXZ']<=.3 and .35<=m['apexY']<=.85)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    allerr=[]
    # 1) 深度のビット数（2つの画面の大きさ。途中で大きさを変えても）
    for vw,vh in [(900,560),(390,780)]:
      ctx,pg,errs=await boot(b,vw,vh)
      bits=await pg.evaluate(BITS)
      await pg.set_viewport_size({'width':vh,'height':vw});await pg.wait_for_timeout(800)
      bits2=await pg.evaluate(BITS)
      check(f'画面効果の描画先の深度が24ビット以上（{vw}×{vh}・向きを変えたあとも）',bits and bits2 and all(isinstance(x,int) and x>=24 for x in bits+bits2),(bits,bits2))
      if vw==390:
        # 4) 遠くの傘の人
        await pg.set_viewport_size({'width':vw,'height':vh});await pg.wait_for_timeout(500)
        n=await pg.evaluate(PLACE,[3,55,False]);await pg.wait_for_timeout(1500)
        far=await pg.evaluate(MEAS)
        check('遠くの傘の人（腕を合わせない）も、傘は体の前から頭の真上へ',n>=1 and all(m['dc']>36 and .1<=m['fwd']<=.5 and m['apexXZ']<=.35 and .3<=m['apexY']<=.9 for m in far),far)
        # 5) 酔った人・客引きは傘を持たない
        bad=await pg.evaluate("(()=>__G.actors.filter(a=>a.umb&&(a.drunk||a.tout)).length)()")
        tot=await pg.evaluate("(()=>[__G.actors.filter(a=>a.umb).length,__G.actors.filter(a=>a.type==='ped').length])()")
        check('酔った人・客引きは傘を持たない（傘の人はほかにいる）',bad==0 and tot[0]>0,(bad,tot))
      allerr+=errs;await ctx.close()
    # 2) 近くで立っている傘の人・3) 歩いている傘の人（900×560）
    ctx,pg,errs=await boot(b,900,560)
    n=await pg.evaluate(PLACE,[5,4,False]);await pg.wait_for_timeout(1500)
    near=await pg.evaluate(MEAS)
    for m in near:print('   ',m,flush=True)
    check('近くの傘の人：柄が右手の中、握る所は胸の前で右寄り、傘のてっぺんは頭の真上',n>=3 and all(ok_near(m) for m in near),[m for m in near if not ok_near(m)])
    check('近くの傘の人：右手の指が曲がっている（柄を握っている）',all(m['curl'] is not None and m['curl']>.7 for m in near),[m['curl'] for m in near])
    if SHOTS:await pg.screenshot(path=f'{SHOTS}/umb_near_900.png')
    await pg.evaluate(PLACE,[5,5,True]);bad=[]
    for i in range(6):
      await pg.wait_for_timeout(350);ms=await pg.evaluate(MEAS)
      bad+=[m for m in ms if m['dc']<14 and not ok_near(m)]
    check('歩いている傘の人も、柄が手から離れず、傘は頭の上',len(bad)==0,bad[:4])
    if SHOTS:await pg.screenshot(path=f'{SHOTS}/umb_walk_900.png')
    allerr+=errs;await ctx.close()
    check('ページのエラーなし',not allerr,allerr[:3])
    await b.close()
  print(f'\n{sum(1 for _,o in R if o)}/{len(R)} OK');raise SystemExit(0 if all(o for _,o in R) else 1)
asyncio.run(main())
