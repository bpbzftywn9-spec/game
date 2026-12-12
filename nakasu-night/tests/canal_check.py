# 運河沿いのショッピングモール（5階建て）のテスト（2026年12月12日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「運河沿いのショッピングモールの内装を充実させてください。5階まで設計してエレベーターとエスカレーターともに上下階の移動ができるようにしてください。」
# - 運河沿いのモールの入口から入ると5階建ての部屋（ROOMS.canal）。天神の百貨店・博多駅の駅ビルはこれまでどおり
# - エスカレーターを歩いて乗りついで 1F→5F、5F→1F と移動できる（上り・下りとも各階）
# - エレベーターで 1F→5F→2F と移動できる（かごが来て、乗って、動いて、降りる）
# - 吹き抜け・エスカレーターの穴・店の正面を通り抜けられない（落ちない）
# - 売り場の印はその階だけに出て、どれも使える。出口から外へ出られる
# - 買い物客はその階の床の上を歩き、吹き抜けや店の中に入らない
# - 中で重くならない（描く回数と三角形の数）
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html'
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{}})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
# 描かずに時間だけ進める（動きのテストを速くする）。__walk は主人公を (x,z) まで歩かせる（部屋の中の座標）
HELP=r"""(()=>{const G=__G;
  window.__norender=on=>{const R=G.R;if(on){if(!R.__r){R.__r=R.render;R.render=()=>{};}}else if(R.__r){R.render=R.__r;R.__r=null;}};
  window.__walk=(x,z,maxT)=>{const P=G.P,r=G.S.room;G.setYaw(0);let t=0;const tx=r.cx+x,tz=r.cz+z;while(t<(maxT||10)){const dx=tx-P.x,dz=tz-P.z,d=Math.hypot(dx,dz);if(d<.2||P.ride)break;G.stick.x=-dx/d;G.stick.y=dz/d;__step(33);t+=.033;}
    G.stick.x=0;G.stick.y=0;__step(33);return +Math.hypot(tx-P.x,tz-P.z).toFixed(2);};
  window.__path=(pts,maxT)=>{let d=0;for(const [x,z] of pts)d=__walk(x,z,maxT||12);return d;};
  window.__until=(f,maxT)=>{let t=0;while(t<maxT&&!f()){__step(33);t+=.033;}return +t.toFixed(2);};
  window.__pos=()=>{const P=G.P,r=G.S.room;return [+(P.x-r.cx).toFixed(2),+(P.z-r.cz).toFixed(2),+(P.y||0).toFixed(2),P.fl|0,!!P.ride];};
  return 1})()"""
R=[]
def check(name,cond,info=''):
  R.append((name,bool(cond)));print(('OK  ' if cond else 'NG  ')+name,info,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}),args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':900,'height':560});await ctx.add_init_script(INIT)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    E=pg.evaluate
    async def step(n,ms=33):
      for i in range(n):await E('__step(%d)'%ms)
      if n>=30:await pg.wait_for_timeout(900);await E('__step(33)')  # 入る・出るときの暗転は本当の時間で 0.76 秒
    await pg.goto(URL,wait_until='domcontentloaded')
    for i in range(1200):
      if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await E("document.getElementById('bCont').click()")
    for i in range(600):
      if await E("__G.mode==='play'"):break
      await E('__step(50)')
    await E(HELP)
    await E("__norender(1)")
    for i in range(200):
      await E('__step(33)')
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    # --- 1. 入口ごとの部屋
    styles=[]
    for i in range(await E("__G.MALLDOORS.length")):
      await E("(i=>{const G=__G,d=G.MALLDOORS[i];G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})(%d)"%i);await step(40,40)
      styles.append(await E("(i=>[__G.MALLDOORS[i].nm,__G.S.room&&__G.S.room.style])(%d)"%i))
      await E("__G.exitRoom()");await step(30,40)
    sd=dict(styles)
    check('運河沿いのモールは5階建ての部屋、天神の百貨店・駅ビルはこれまでどおり',sd.get('運河沿いのショッピングモール')=='canal' and sd.get('天神の百貨店')=='dept' and sum(1 for s in styles if s[1]=='mall')==len(styles)-2,styles)
    async def enter():
      await E("(()=>{const G=__G,d=G.MALLDOORS.find(d=>d.nm==='運河沿いのショッピングモール');G.P.x=d.x;G.P.z=d.z;G.enterShopDoor(d);return 1})()");await step(40,40)
    await enter()
    st=await E("[__pos(),__G.S.room.n,__G.mode]")
    check('入ると1Fの入口の内側に立つ（高さ0）',st[0][3]==0 and st[0][2]==0 and abs(st[0][1]+11.5)<.6 and st[2]=='play',st)
    # --- 2. 印：その階の分だけ見える
    mk=await E("__G.markers.filter(m=>m.on).map(m=>[m.id,m.fl,m.sp.visible])")
    katana=await E("__G.katanaOpen()")
    kb=[m for m in mk if m[0].startswith('kb_')];kel=[m for m in mk if m[0].startswith('kel_')]
    vis=[m[0] for m in mk if m[2]]
    check('売り場の印（9つ）・エレベーターの印（5階分）・出口が出て、ほかの場所の印は出ない',len(kb)==8+(1 if katana else 0) and len(kel)==5 and 'gx_canal' in [m[0] for m in mk] and len(mk)==len(kb)+len(kel)+1,(katana,mk))
    check('見えている印は1Fの分だけ',all((m[1]==0)==m[2] for m in mk),vis)
    # --- 3. エスカレーター：1F→5F（各階で乗りついで歩く）
    log=await E("""(()=>{const G=__G,C=G.CANAL,L=C.LANE,out=[];
      for(let f=0;f<4;f++){const o=f%2?-1:1,x=L[f%2?2:0];const w1=__walk(x,-8.5*o,14);const w2=__walk(x,0,4);const st=G.P.ride?'ride':'noride';
        const t=__until(()=>!G.P.ride,12);out.push([f,w1,st,t,__pos()]);}
      return out})()""")
    check('上りのエスカレーターを乗りついで 1F→5F へ行ける',[x[4][3] for x in log]==[1,2,3,4] and all(x[2]=='ride' for x in log) and abs(log[-1][4][2]-4*5.2)<.01,log)
    vis=await E("__G.markers.filter(m=>m.on&&m.sp.visible).map(m=>m.id)")
    check('5Fでは5Fの印だけ見える（映画館・ラーメン・居酒屋・エレベーター）',sorted(vis)==sorted(['kb_cinema','kb_ramen','kb_izakaya','kel_4']),vis)
    # --- 4. エスカレーター：5F→1F
    log=await E("""(()=>{const G=__G,C=G.CANAL,L=C.LANE,out=[];
      for(let f=4;f>0;f--){const k=f-1,o=k%2?-1:1,x=L[k%2?3:1];const w1=__walk(x,8.5*o,14);const w2=__walk(x,0,4);const st=G.P.ride?'ride':'noride';
        const t=__until(()=>!G.P.ride,12);out.push([f,w1,st,t,__pos()]);}
      return out})()""")
    check('下りのエスカレーターを乗りついで 5F→1F へ戻れる',[x[4][3] for x in log]==[3,2,1,0] and all(x[2]=='ride' for x in log) and abs(log[-1][4][2])<.01,log)
    # --- 5. 逆向きには乗らない（下りの乗り口に下から歩いて行っても乗らない）
    r=await E("""(()=>{const G=__G,L=G.CANAL.LANE;__walk(L[1],-8.5,10);G.P.a=0;const w=__walk(L[1],0,3);return [w,__pos()]})()""")
    check('1Fで下りエスカレーターの降り口から逆向きには乗れない（穴にも入らない）',not r[1][4] and r[1][3]==0 and r[1][1]<-5.7,r)
    # --- 6. エレベーター：1F→5F、5F→2F
    r=await E("""(()=>{const G=__G,EL=G.CANAL.EL;__path([[12,-9.5],[-17,-9.5],[-17,EL.z1+1.7],[EL.x,EL.z1+1.7]]);const m=G.markers.find(m=>m.id==='kel_0');const near=Math.hypot(m.p.x-G.P.x,m.p.z-G.P.z);
      G.useMarker(m);const md=G.mode,btn=[...document.querySelectorAll('#shop button')].filter(b=>b.textContent.includes('5F'));
      if(btn.length)btn[0].click();const t=__until(()=>!G.S.room.el.busy,30);__until(()=>G.S.room.el.open<=0,4);return [+near.toFixed(2),md,btn.length,t,__pos(),G.mode,+G.S.room.el.y.toFixed(2)]})()""")
    check('エレベーターの印からメニューを開き、5Fを選ぶと5Fへ行って降りる',r[1]=='shop' and r[2]>=1 and r[4][3]==4 and abs(r[4][2]-20.8)<.01 and not r[4][4] and r[5]=='play' and abs(r[6]-20.8)<.01 and r[4][1]>2.15,r)
    r=await E("""(()=>{const G=__G;G.canalElevGo(4,1);let ys=[];let t=0;while(t<30&&G.S.room.el.busy){__step(33);t+=.033;if(G.P.ride&&G.P.ride.el)ys.push(+G.P.y.toFixed(1));}return [__pos(),ys.length?Math.max(...ys):0,ys.length?Math.min(...ys):0]})()""")
    check('エレベーターで5F→2F（乗っている間は主人公がかごと一緒に動く）',r[0][3]==1 and abs(r[0][2]-5.2)<.01 and r[1]>=20.7 and r[2]<=5.3,r)
    # --- 7. 吹き抜け・穴・店の正面を通り抜けない（2Fで）
    r=await E("""(()=>{const G=__G,C=G.CANAL,E=C.E;const out=[];
      __path([[-17,3.9],[-17,-9.5],[-1,-9.5]]);out.push(['void',__walk(-1,1,4),__pos()]);
      __walk(17,-8.5,10);out.push(['well',__walk(17,0,4),__pos()]);
      __path([[12,-6.4],[12,10.5],[-8,10.5]]);out.push(['shop',__walk(-8,16,4),__pos()]);
      __walk(-17,1,10);out.push(['west',__walk(-23,1,4),__pos()]);
      return out})()""")
    ok=r[0][2][1]<1-6.2+.2 and r[1][2][1]<-5.6 and r[2][2][1]<14.0 and r[3][2][0]>-20.1 and all(x[2][3]==1 and abs(x[2][2]-5.2)<.01 for x in r)
    check('2Fで吹き抜け・エスカレーターの穴・店の正面・西の店を通り抜けない（落ちない）',ok,r)
    # --- 8. 売り場の印：その階で使える
    res=await E("""(()=>{const G=__G,out=[];for(const id in G.CANALB){if(id==='katana'&&!G.katanaOpen())continue;const q=G.CANALB[id],m=G.markers.find(m=>m.id==='kb_'+id);
        G.P.fl=q[0];G.P.y=q[0]*G.CANAL.FH;G.P.x=m.p.x;G.P.z=m.p.z;if(Math.abs(q[2])>=12)G.P.z-=Math.sign(q[2])*1.2;else G.P.x+=1.2;G.P._lx=G.P.x;G.P._lz=G.P.z;__step(33);__step(33);
        const near=G.markers.filter(k=>k.on&&k.sp.visible&&Math.hypot(k.p.x-G.P.x,k.p.z-G.P.z)<2.6).map(k=>k.id);
        G.useMarker(m);const md=G.mode;const bc=document.getElementById('bShopClose');if(bc&&bc.offsetParent)bc.click();const pc=document.getElementById('bPremClose');if(G.mode!=='play'&&pc&&pc.offsetParent)pc.click();__step(33);
        out.push([id,q[0],near.includes('kb_'+id),md,G.mode]);}
      G.P.fl=0;G.P.y=0;return out})()""")
    check('どの売り場の印もその階で近づけて、メニューが開いて閉じられる',all(x[2] and x[3]!='play' and x[4]=='play' for x in res),res)
    # --- 9. 買い物客
    stt=await E("""(()=>{const G=__G,r=G.S.room,C=G.CANAL,E=C.E,WL=C.WELL,FH=C.FH;const sh=r.shop.filter(a=>!a.esc),rd=r.shop.filter(a=>a.esc);
      const s0=sh.map(a=>[a.x,a.z]);let bad=[],far=sh.map(()=>0);
      for(let k=0;k<600;k++){__step(33);sh.forEach((a,i)=>{far[i]=Math.max(far[i],Math.hypot(a.x-s0[i][0],a.z-s0[i][1]));const x=a.x-r.cx,z=a.z-r.cz;
        if(Math.abs(a.y-a.fl*FH)>.01)bad.push(['y',a.fl,a.y]);
        if(a.fl>0&&((x-E.x)/E.a)**2+((z-E.z)/E.b)**2<1)bad.push(['void',a.fl,x,z]);
        if(x>WL.x0&&x<WL.x1&&z>WL.z0&&z<WL.z1)bad.push(['well',a.fl,x,z]);
        if(Math.abs(z)>14.2||x<-20.2||x>23.6)bad.push(['out',a.fl,x,z]);});}
      const fl=[0,0,0,0,0];sh.forEach(a=>fl[a.fl]++);
      return {n:sh.length,riders:rd.length,fl,moved:far.filter(f=>f>3).length,bad:bad.slice(0,5),nbad:bad.length,ry:rd.map(a=>+a.y.toFixed(1))}})()""")
    check('買い物客が各階にいて、ほとんどが歩き回る（20秒で3m以上）',stt['n']>=10 and all(n>=2 for n in stt['fl']) and stt['moved']>=stt['n']-3,stt)
    check('買い物客はその階の床の上だけを歩き、吹き抜け・穴・店の中に入らない',stt['nbad']==0,stt)
    check('エスカレーターに乗っている人がいる',stt['riders']>=3 and len(set(stt['ry']))>=2,stt)
    # --- 10. 重さ（1Fの入口と3Fで1回描く）
    await E("__norender(0)")
    rnd=await E("""(()=>{const G=__G,r=G.S.room,P=G.P,o=[];for(const [f,x,z,a] of [[0,0,-11.5,0],[2,-17,-8,0.8]]){P.fl=f;P.y=f*G.CANAL.FH;P.x=r.cx+x;P.z=r.cz+z;P.a=a;P._lx=P.x;P._lz=P.z;G.setYaw(a);
      const I=G.R.info;I.autoReset=false;__step(33);__step(33);I.reset();__step(33);o.push({calls:I.render.calls,tris:I.render.triangles});I.autoReset=true;}P.fl=0;P.y=0;return o})()""")
    check('中で重くならない（描く回数400回以下・三角形90万以下）',all(x['calls']<=400 and x['tris']<=900000 for x in rnd),rnd)
    await E("__norender(1)")
    # --- 11. エレベーターに乗っている途中で出ても、次に入るとふつうに使える
    await E("(()=>{const G=__G;G.P.x=G.S.room.cx;G.P.z=G.S.room.cz-11.5;G.P._lx=G.P.x;G.P._lz=G.P.z;G.canalElevGo(0,3);for(let k=0;k<60;k++)__step(33);return 1})()")
    await E("__G.exitRoom()");await step(30,40)
    out=await E("(()=>{const G=__G,d=G.MALLDOORS.find(d=>d.nm==='運河沿いのショッピングモール');return [G.S.room,G.mode,+Math.hypot(G.P.x-d.x,G.P.z-d.z).toFixed(2),G.P.y,G.P.fl|0,!!G.P.ride]})()")
    check('途中で外へ出ても、入口の前に高さ0で戻る',out[0] is None and out[1]=='play' and out[2]<8 and out[3]==0 and out[4]==0 and not out[5],out)
    await enter()
    r=await E("""(()=>{const G=__G,EL=G.CANAL.EL;__path([[-6,-9.5],[-17,-9.5],[-17,EL.z1+1.7],[EL.x,EL.z1+1.7]]);G.canalElevGo(0,2);const t=__until(()=>!G.S.room.el.busy,30);return [t,__pos()]})()""")
    check('入りなおすとエレベーターがまた使える',r[1][3]==2 and not r[1][4],r)
    # --- 12. 出口から出る・人が増え続けない
    n1=await E("__G.S.room.shop.length+__G.S.room.staff.length")
    await E("(()=>{const G=__G;G.P.fl=0;G.P.y=0;const m=G.markers.find(m=>m.id==='gx_canal');G.P.x=m.p.x;G.P.z=m.p.z+1;G.P._lx=G.P.x;G.P._lz=G.P.z;__step(33);G.useMarker(m);return 1})()");await step(40,40)
    out=await E("(()=>{const G=__G,d=G.MALLDOORS.find(d=>d.nm==='運河沿いのショッピングモール');return [G.S.room,G.mode,+Math.hypot(G.P.x-d.x,G.P.z-d.z).toFixed(2),G.P.y]})()")
    check('出口から外へ出る（入った入口の前に戻る）',out[0] is None and out[1]=='play' and out[2]<8 and out[3]==0,out)
    await enter();await step(10)
    n2=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<30&&Math.abs(a.z-r.cz)<30).length})()")
    await E("__G.exitRoom()");await step(30,40)
    await enter();await step(10)
    n3=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<30&&Math.abs(a.z-r.cz)<30).length})()")
    check('もう一度入っても中の人が増え続けない',n3<=n2+1 and n2<=n1+2,(n1,n2,n3))
    await E("__G.exitRoom()");await step(30,40)
    fe=await E("window.__ferr||[]")
    check('ページのエラーなし',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
