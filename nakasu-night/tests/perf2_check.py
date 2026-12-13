# ゲームを軽くした変更その2のテスト（2026年12月12日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「ゲームを開くたびに端末がとても熱くなるので、ゲーム自体を少し軽くするように修正してください。」
# （書き換え回数の上限・明かりの整理・骨格の共有は別の会話の発熱対策で、tests/perf_check.py が調べる）
# - 人の影：カメラから遠い人は影を落とさない。目と歯は影を落とさない
# - 頭の飾り（髪の部品・眼鏡など）は同じ素材ごとに1つにまとめる。形は人どうしで使い回す
# - 天神ビジョンは遠い所にいる時は描き直さない
# - 画面の数字（お金・体力）は変わった時だけ書き換えるが、ちゃんと変わる
# - 街で描く回数・三角形の数が前より少ない。部屋に入って出てもエラーがない
# - 地下街・運河のモールに入っても、描き方（シェーダー）を一度にたくさん作り直さない（スマホでブラウザが落ちていた）
# - 人・警官・車が出て消えるのを繰り返しても、GPUの絵と形が増え続けない（遊ぶほどメモリが増えて途中で落ちていた。2026年12月13日）
# - GPU に送り済みの看板・部屋の絵と大きな形の写しを捨てる。捨てた絵を送り直さない（2026年12月13日）
# - 画面の描画（WebGL）が失われたら、保存して読み込み直す（2026年12月13日）
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL=os.environ.get('URL','http://localhost:8123/web/index.html')
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "for(const C of [window.WebGLRenderingContext,window.WebGL2RenderingContext]){if(!C)continue;for(const f of ['texImage2D','texSubImage2D']){const o=C.prototype[f];C.prototype[f]=function(...a){if(a.some(x=>x&&x.__freed))window.__freedUp=(window.__freedUp||0)+1;return o.apply(this,a);};}}"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':390,'height':780});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    E=pg.evaluate
    async def step(n,ms=33):
      for i in range(n):await E('__step(%d)'%ms)
    async def nodaily():# 毎日のログインボーナスが出たら閉じる（出ているあいだは遊べない）
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()");await step(3)
    await pg.goto(URL,wait_until='domcontentloaded')
    for i in range(1200):
      if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await E("document.getElementById('bCont').click()")
    for i in range(600):
      if await E("__G.mode==='play'"):break
      await E('__step(50)')
    for i in range(160):
      await E('__step(33)')
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    await nodaily()
    await step(100)
    lean0=await E("[__G.LEAN,Object.assign({},__G.LEAN_ST)]")
    # --- 1. 人の影・目と歯・頭の飾り
    await step(30)
    r=await E("""(()=>{const G=__G,c=G.cam.position;let near=[0,0],far=[0,0],eyes=0,dup=[],merged=0,geos=new Set();
      for(const a of G.actors){if(!a.g.userData.rig)continue;const d=Math.hypot(a.x-c.x,a.z-c.z);let cs=0;a.g.traverse(o=>{if(o.isMesh&&o.castShadow)cs++;if(o.isMesh&&o.castShadow&&/Eye|Teeth/.test(o.name))eyes++;});
        if(a!==G.P&&a.g.userData.rig.model.visible){if(d<20){near[0]++;if(cs>0)near[1]++;}else if(d>28){far[0]++;if(cs===0)far[1]++;}}
        a.g.traverse(o=>{if(o.isMesh&&!o.isSkinnedMesh&&o.geometry&&G.MKC&&[...G.MKC.values()].includes(o.geometry)){merged++;geos.add(o.geometry.uuid);}
          if(!o.children.length)return;const by={};for(const k of o.children)if(k.isMesh&&!k.isSkinnedMesh&&k.visible&&!k.children.length&&k.parent&&(k.parent.name==='Head'||k.parent.type==='Group'&&k.parent.parent&&/Head/.test(k.parent.parent.name))){const key=k.material.uuid+(k.castShadow?1:0)+(k.userData.hair?1:0);by[key]=(by[key]||0)+1;}
          for(const k in by)if(by[k]>2)dup.push([a.look,o.name||o.type,by[k]]);});}
      return {near,far,eyes,dup:dup.slice(0,5),merged,uniq:geos.size,cache:G.MKC.size}})()""")
    check('近くの人は影を落とし、遠くの人は落とさない',r['near'][0]>0 and r['near'][1]==r['near'][0] and r['far'][0]>0 and r['far'][1]==r['far'][0],r)
    check('目と歯は影を落とさない',r['eyes']==0,r['eyes'])
    check('頭の飾りは同じ素材ごとに1つにまとまっていて（影を落とす部品と落とさない部品は別）、形を人どうしで使い回している',not r['dup'] and r['merged']>5 and r['uniq']<r['merged'] and r['cache']<120,r)
    await nodaily()
    # --- 2. 天神ビジョン
    r=await E("""(()=>{const G=__G,P=G.P,t=G.visionTex;P.x=30;P.z=-40;P._lx=P.x;P._lz=P.z;for(let i=0;i<30;i++)__step(33);const v0=t.version;for(let i=0;i<90;i++)__step(33);const far=t.version===v0;
      const m=G.visionMesh.position;P.x=m.x+14;P.z=m.z;P._lx=P.x;P._lz=P.z;G.setYaw(-Math.PI/2);const v1=t.version;let k=0;for(;k<900&&t.version===v1;k++)__step(33);return [far,t.version>v1,k]})()""")
    check('天神ビジョンは遠い時は描き直さず、近くでは描き直す',r[0] and r[1],r)
    await nodaily()
    # --- 3. 画面の数字
    r=await E("""(()=>{const G=__G,P=G.P,f=n=>'¥'+Math.floor(n).toLocaleString('ja-JP');const m0=G.S.money;G.S.money=m0+12345;P.hp=G.S.maxhp*.7;for(let i=0;i<3;i++)__step(33);const m=document.getElementById('money').textContent,w=document.getElementById('hpb').style.width;
      G.S.money=m0;P.hp=G.S.maxhp;for(let i=0;i<3;i++)__step(33);return [m===f(m0+12345),w,document.getElementById('money').textContent===f(m0),document.getElementById('hpb').style.width]})()""")
    check('お金と体力の表示が変わる（変わった時だけ書き換える）',r[0] and r[1]=='70%' and r[2] and r[3]=='100%',r)
    await nodaily()
    # --- 4. 街で描く量
    await E("(()=>{const G=__G,P=G.P;P.x=-110;P.z=-20;P._lx=P.x;P._lz=P.z;G.setYaw(0);for(let i=0;i<30;i++)__step(33);return 1})()")
    r=await E("""(()=>{const G=__G,R=G.R,I=R.info;const rr=R.render.bind(R);let L=[];R.render=function(s,c){I.reset();rr(s,c);L.push([I.render.calls,I.render.triangles]);};
      I.autoReset=false;__step(33);L=[];__step(33);R.render=rr;I.autoReset=true;return {calls:L.reduce((a,b)=>a+b[0],0),tris:L.reduce((a,b)=>a+b[1],0),actors:G.actors.length}})()""")
    check('街で描く回数900回以下・三角形240万以下（この変更の前は約1000回・約250万）',r['calls']<=900 and r['tris']<=2400000,r)
    await nodaily()
    # --- 5. 部屋に入って出る。地下街・運河のモールに入っても、描き方（シェーダー）を一度にたくさん作り直さない
    #     （月の影を切っていた時は、入るたびに約19個を一度に作り直し、スマホではブラウザが落ちていた。2026年12月13日）
    PK="__G.R.info.programs.map(p=>p.cacheKey)"
    NEWP="(k0=>{const s=new Set(k0);return __G.R.info.programs.filter(p=>!s.has(p.cacheKey)).length})(%s)"
    k0=await E(PK)
    await E("(()=>{const G=__G,d=G.SHOPDOORS.find(d=>d.cat==='chika'&&d.ex.nm==='西3');G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})()")
    await step(10,40);await pg.wait_for_timeout(900);await step(10)
    rn=await E("__G.S.room&&__G.S.room.n");np=await E(NEWP%json.dumps(k0))
    sh=await E("[__G.moonL.castShadow,__G.R.shadowMap.autoUpdate]")
    check('天神地下街に入れる（中の人の頭の飾りもまとまる）',rn=='天神地下街',rn)
    check('地下街に入っても描き方の作り直しは5個以下（月の影は切らず、描き直しだけ止める）',np<=5 and sh==[True,False],(np,sh))
    await E("__G.exitRoom()");await step(10,40);await pg.wait_for_timeout(900);await step(10)
    await nodaily()
    sh2=await E("[__G.moonL.castShadow,__G.R.shadowMap.autoUpdate]")
    k1=await E(PK)
    await E("(()=>{const G=__G,d=G.MALLDOORS.find(d=>d.nm==='運河沿いのショッピングモール');G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})()")
    await step(10,40);await pg.wait_for_timeout(900);await step(10)
    rn2=await E("__G.S.room&&__G.S.room.style");np2=await E(NEWP%json.dumps(k1))
    await E("__G.exitRoom()");await step(10,40);await pg.wait_for_timeout(900);await step(10)
    await nodaily()
    check('外に出ると月の影が戻る。運河のモールでも作り直しは5個以下',sh2==[True,True] and rn2=='canal' and np2<=5,(sh2,rn2,np2))
    # --- 6. 長く遊んでもメモリが増え続けない（2026年12月13日。オーナー「まだ端末が熱くなるし途中でブラウザが落ちます」）
    #     人・警官・車（バス・バイク・特別な車）が出て消えるのを何度も繰り返す。前は人の服の絵・頭の飾りの形・警官の制服の形・車の部品の形が
    #     消えた後も残り、遊ぶほどGPUの絵と形が増えていた（本当の時間で7分で絵 541→1038 枚）
    CH="""(n=>{const G=__G,P=G.P,M=G.R.info.memory;const L=[...new Map(G.actors.filter(a=>a!==P&&a.look&&a.type!=='cop'&&!/taiki|onyo/.test(a.look)).map(a=>[a.look,a.type])).entries()];
      const K=['bus','scooter','moto','kei','dekotora','limo'];
      for(let r=0;r<n;r++){const made=[],cs=[];for(let i=0;i<24;i++){const [lk,ty]=L[(r*24+i)%L.length];made.push(G.spawn(ty,P.x+3+i%6,P.z+4+(i/6|0),{look:lk}));}
        for(let i=0;i<3;i++)made.push(G.spawn('cop',P.x-3-i,P.z+3,{look:'cop',hp:70,dmg:8,speed:4.4,money:0}));
        for(let i=0;i<K.length;i++)cs.push(G.spawnCar(P.x-8+i*3,P.z+12,0,K[(r+i)%K.length],{parked:true}));
        __step(33);__step(33);for(const a of made)G.rm(a);for(const c of cs)G.removeCar(c);__step(33);}
      return {tex:M.textures,geo:M.geometries,rig:Object.keys(G.RIG.tex).length,mkc:G.MKC.size,looks:L.length}})(NROUND)"""
    await E("(()=>{const G=__G;G.P.x=-110;G.P.z=-20;G.P._lx=G.P.x;G.P._lz=G.P.z;G.S.nextEnc=1e9;return 1})()")
    m0=await E(CH.replace("NROUND","4"))
    m1=await E(CH.replace("NROUND","16"))
    await nodaily()
    d={k:m1[k]-m0[k] for k in ('tex','geo','rig','mkc')}
    check('人・警官・車が出て消えるのを16回繰り返しても、GPUの絵・形と服の絵のキャッシュが増え続けない（人432人・車96台）',m0['looks']>=4 and d['tex']<=25 and d['geo']<=40 and d['rig']<=60 and m1['mkc']<=120,(m0,m1,d))
    # --- 7. GPU に送り済みの看板・部屋の絵と大きな形の写しを捨てる（2026年12月13日）。捨てた絵を GPU に送り直していない（送り直すと看板が消える）
    lean1=await E("[__G.LEAN,Object.assign({},__G.LEAN_ST),window.__freedUp||0]")
    check('遊び始めて約3秒で看板などの絵（40MB以上）と大きな形（20MB以上）の写しを捨て、部屋に入った時も送った直後に捨てる。捨てた絵を送り直していない',lean0[0]==1 and lean0[1]['cvMB']>=40 and lean0[1]['geoMB']>=20 and lean1[1]['cv']>lean0[1]['cv'] and lean1[2]==0,(lean0,lean1))
    st=await E("[__G.S.room,__G.mode]");fe=await E("window.__ferr||[]")
    check('ページのエラーなし',st[0] is None and st[1]=='play' and not errs and not fe,(st,errs[:3],fe[:3]))
    # --- 8. 画面の描画（WebGL）が失われたら、遊んでいる途中なら保存して読み込み直す（黒い画面のまま止まらない。2026年12月13日）
    await E("(()=>{__G.S.money=777777;return 1})()")
    try:
      async with pg.expect_navigation(timeout=20000):
        await E("(()=>{__G.R.getContext().getExtension('WEBGL_lose_context').loseContext();return 1})()")
      nav=True
    except Exception as e:
      nav=str(e)[:80]
    sv=await E("(()=>{try{return JSON.parse(localStorage.getItem('nakasu_night_v1')).money}catch(e){return null}})()")
    check('画面の描画が失われたら、保存してから読み込み直す',nav is True and sv==777777,(nav,sv))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
