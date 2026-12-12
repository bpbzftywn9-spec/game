# カジノ「CASINO LUNA」のテスト（2026年12月11日）。nakasu-night/ で `python3 -m http.server 8123` を起動してから実行する。
# オーナーの指示「ウェブ版でカジノ施設にいてバカラとスロットのゲームを作って」。
# - 中洲の入口から入れて、中にはバカラ2台・スロット2か所・出口の印だけが出る
# - バカラのルール（3枚目の引き方）と配当、スロットの配当と還元率
# - 2026年12月12日（オーナーの指示「中洲ナイトのゲームを遊んでる途中にカジノ施設に入ってプレイする流れに切り替えて」）：
#   カジノの中はチップで遊ぶ。奥の両替所で所持金⇔チップ（1枚＝1円）。チップは課金でも買える（購入日から180日・期限の早いものから使う）。
#   バカラの台は単体版「バーチャル バカラ」の画面（伏せて配ってめくる・ビーズロード・台の見た目の課金）。/baccarat/ は ?go=casino でゲームのカジノの前へ
# - 画面で賭けて配る・回すと、チップが配当どおりに増減し、閉じると遊べる状態に戻る
# - チップより多くは賭けられない。VIP の台はチップ 100,000 枚以上から
# - 主人公はバカラの台やスロットの列を通り抜けられない。出口から入口の前へ出る。もう一度入っても人が増えない
# - 収支がセーブに残る。スクリーンショット（横長 900×560・縦長 390×780）を shots/ に保存する
import asyncio, os, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8123/web/index.html?go=casino'
SHOTS=os.environ.get('SHOTS','')
SAVE=json.dumps({'v':2,'money':500000,'ch':7,'subs':{},'tools':{},'chips':0})
INIT=("(()=>{let vt=1000;let q=[];performance.now=()=>vt;window.requestAnimationFrame=cb=>{q.push(cb);return q.length;};"
      "window.__step=ms=>{vt+=ms;const c=q;q=[];for(const f of c){try{f(vt);}catch(e){console.error(e);window.__ferr=(window.__ferr||[]).concat(String(e));}}};"
      "try{localStorage.setItem('nakasu_q','1');if(!sessionStorage.getItem('booted')){sessionStorage.setItem('booted','1');localStorage.clear();localStorage.setItem('nakasu_q','1');localStorage.setItem('nakasu_bar_offer','1');localStorage.setItem('nakasu_starter_offer','1');localStorage.setItem('nakasu_night_v1',"+json.dumps(SAVE)+");}}catch(e){}})();")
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
    async def shot(name):
      if SHOTS:
        os.makedirs(SHOTS,exist_ok=True);await pg.screenshot(path=os.path.join(SHOTS,name))
    await pg.goto(URL)
    for i in range(1200):
      if await E("!!window.__G&&!document.getElementById('bNew').disabled"):break
      await E('window.__step&&__step(50)');await pg.wait_for_timeout(20)
    await E("document.getElementById('bCont').click()")
    for i in range(600):
      if await E("__G.mode==='play'"):break
      await E('__step(50)')
    for i in range(200):
      await E('__step(33)')
      if await E("__G.mode==='daily'"):await E("document.getElementById('bDailyOk').click()")
    r=await E("[__G.GO,location.search,Math.hypot(__G.P.x-__G.CASINO_DOOR.x,__G.P.z-__G.CASINO_DOOR.z)]")
    check('/baccarat/ から来た（?go=casino）ときはカジノの入口の前から始まり、URL から消える',r[0]=='casino' and r[1]=='' and r[2]<3.5,r)
    await E("(()=>{const G=__G;for(const a of G.actors.slice())if(a!==G.P&&(a.hostile||a.type==='cop'))G.rm(a);G.S.nextEnc=1e9;G.S.wanted=0;return 1})()")
    # --- 1. 入口
    r=await E("""(()=>{const G=__G,D=G.CASINO_DOOR,m=G.markers.find(m=>m.id==='casino');G.P.x=D.x+Math.sin(D.a)*3;G.P.z=D.z+Math.cos(D.a)*3;G.P.a=D.a+Math.PI;G.setYaw(D.a+Math.PI);
      return {on:!!m&&m.on,area:G.areaOf(m.p.x,m.p.z).n,walk:G.walkable(m.p.x,m.p.z)}})()""")
    check('中洲にカジノの入口の印がある（歩いて行ける場所）',r['on'] and r['area']=='中洲エリア' and r['walk'],r)
    await step(20);await shot('casino_front.png')
    async def enter():
      await E("(()=>{const G=__G,m=G.markers.find(m=>m.id==='casino');G.P.x=m.p.x;G.P.z=m.p.z;G.useMarker(m);return 1})()");await step(40,40)
    await enter()
    r=await E("[__G.S.room&&__G.S.room.style,__G.markers.filter(m=>m.on).map(m=>m.id).sort()]")
    check('入るとカジノの部屋で、両替所・バカラ2台・スロット2か所・出口の印だけが出る',r[0]=='casino' and r[1]==sorted(['cz_cash','cz_b0','cz_b1','cz_s0','cz_s1','cz_exit']),r)
    await E("(()=>{const G=__G,r=G.S.room,P=G.P;P.x=r.cx;P.z=r.cz-r.d/2+1.6;P.a=0;G.setYaw(0);return 1})()");await step(20);await shot('casino_in.png')
    # --- 2. 印に近づける・台は通り抜けられない
    r=await E("""(()=>{const G=__G,r=G.S.room;const ids=['cz_cash','cz_b0','cz_b1','cz_s0','cz_s1','cz_exit'];
      return ids.map(id=>{const m=G.markers.find(m=>m.id===id);return [id,!G.BLD.some(b=>m.p.x>b.x0-.42&&m.p.x<b.x1+.42&&m.p.z>b.z0-.42&&m.p.z<b.z1+.42)]})})()""")
    check('どの印も台や柱に埋まっていない',all(x[1] for x in r),r)
    r=await E("""(()=>{const G=__G,P=G.P,r=G.S.room,[tx,tz]=G.CAS_BAC[0];P.x=r.cx+tx;P.z=r.cz+tz-3.2;P._lx=P.x;P._lz=P.z;P.a=0;G.setYaw(0);G.stick.x=0;G.stick.y=1;
      for(let k=0;k<90;k++)__step(33);G.stick.y=0;__step(33);const z1=P.z-r.cz;
      P.x=r.cx+G.CAS_ISL[0]-2.4;P.z=r.cz;P._lx=P.x;P._lz=P.z;P.a=Math.PI/2;G.setYaw(Math.PI/2);G.stick.y=1;for(let k=0;k<90;k++)__step(33);G.stick.y=0;__step(33);
      return [+z1.toFixed(2),+(tz-1.4).toFixed(2),+(P.x-r.cx).toFixed(2),+(G.CAS_ISL[0]-.85).toFixed(2)]})()""")
    check('主人公はバカラの台とスロットの列を通り抜けられない',r[0]<r[1] and r[2]<r[3],r)
    # --- 3. バカラのルール（10万回）
    r=await E("""(()=>{const C=__G.Casino;C.newShoe();let bad=0,n=200000,ev={P:0,B:0,T:0,PP:0},cnt={P:0,B:0,T:0};
      for(let i=0;i<n;i++){const R=C.deal();const p2=(C.val(R.p[0])+C.val(R.p[1]))%10,b2=(C.val(R.b[0])+C.val(R.b[1]))%10,nat=p2>=8||b2>=8;
        if(nat&&(R.p.length>2||R.b.length>2))bad++;if(!nat&&(R.p.length>2)!==(p2<=5))bad++;
        if(!nat){const p3=R.p.length>2?R.p[2]:null;if((R.b.length>2)!==C.bankerDraws(b2,p3))bad++;}
        if(R.pt!==C.tot(R.p)||R.bt!==C.tot(R.b))bad++;cnt[R.win]++;
        for(const k of ['P','B','T','PP']){const bets={P:0,B:0,T:0,PP:0,BP:0};bets[k]=1000;ev[k]+=C.payout(bets,R)-1000;}}
      const o={bad};for(const k in ev)o[k]=+(ev[k]/n/1000*100).toFixed(2);for(const k in cnt)o['n'+k]=+(cnt[k]/n*100).toFixed(1);return o})()""")
    check('バカラ：3枚目の引き方が正しい',r['bad']==0,r)
    check('バカラ：控除率がふつう（PLAYER 約-1.2%・BANKER 約-1.1%・TIE 約-14%）',-2.2<r['P']<-0.3 and -2.1<r['B']<-0.2 and -20<r['T']<-8 and 44<r['nB']<47 and 43<r['nP']<46,r)
    r=await E("""(()=>{const C=__G.Casino,c=(r,su)=>({r,su});
      const t=[[{p:[c(9,0),c(13,1)],b:[c(5,0),c(2,0)],pt:9,bt:7,win:'P',pp:false,bp:false},{P:1000},2000],
        [{p:[c(1,0),c(2,1)],b:[c(5,0),c(3,0)],pt:3,bt:8,win:'B',pp:false,bp:false},{B:1000},1950],
        [{p:[c(3,0),c(3,1)],b:[c(3,2),c(3,3)],pt:6,bt:6,win:'T',pp:true,bp:true},{P:1000,B:1000,T:1000,PP:1000,BP:1000},1000+1000+9000+12000+12000]];
      return t.map(([R,b,want])=>C.payout(Object.assign({P:0,B:0,T:0,PP:0,BP:0},b),R)===want)})()""")
    check('バカラ：配当（PLAYER 1:1・BANKER 0.95:1・TIE 8:1 で PLAYER/BANKER は返す・ペア 11:1）',all(r),r)
    # --- 4. スロットの配当と還元率
    r=await E("""(()=>{const C=__G.Casino;let n=300000,w=0,h=0;for(let i=0;i<n;i++){const x=C.slotWin(C.spinRes());w+=x;if(x)h++;}
      return {rtp:+(w/n).toFixed(3),hit:+(h/n).toFixed(3),t:[C.slotWin([0,0,0]),C.slotWin([6,6,6]),C.slotWin([0,1,2]),C.slotWin([6,6,3]),C.slotWin([6,3,4]),C.slotWin([0,0,3])]}})()""")
    check('スロット：配当表どおり（777 ×777・🍒🍒🍒 ×8・7💎⭐ ×8・🍒2つ ×2・🍒1つ 0・77と別 0）',r['t']==[777,8,8,2,0,0],r)
    check('スロット：還元率 約95%・当たり 約18%',0.85<r['rtp']<1.05 and 0.16<r['hit']<0.21,r)
    # --- 5. チップがないと台で遊べない・両替所で替える
    r=await E("""(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_b0'));const o={cage:document.getElementById('czBox').className};
      const m0=G.S.money;document.querySelector('#czBox [data-in="100000"]').click();o.d1=[m0-G.S.money,G.S.chips];
      document.querySelector('#czBox [data-out="10000"]').click();o.d2=[m0-G.S.money,G.S.chips];
      G.S.money=5000;document.querySelector('#czBox [data-in="10000"]').click();o.d3=G.S.chips;G.S.money=m0-90000;
      o.packs=document.querySelectorAll('#czBox [data-buy^="bx_chips"]').length;o.skins=document.querySelectorAll('#czBox .cgit').length;return o})()""")
    check('チップがないと台を開けず両替所が開く・所持金⇔チップは1枚＝1円・足りなければ替えられない',('cage' in r['cage']) and r['d1']==[100000,100000] and r['d2']==[90000,90000] and r['d3']==90000 and r['packs']==3 and r['skins']==9,r)
    await shot('casino_cage.png')
    # 購入（テスト購入モード）：チップは期限つき・見た目は買い切りで台に出る
    r=await E("""(async()=>{const G=__G,C=G.Casino;const o={mode:G.Pay.mode};const c0=G.S.chips;
      document.querySelector('#czBox [data-buy="bx_chips_s"]').click();await new Promise(r=>setTimeout(r,50));document.getElementById('pcok').click();document.getElementById('bPcBuy').click();await new Promise(r=>setTimeout(r,100));
      o.chips=G.S.chips-c0;o.lots=G.S.chipLots.map(l=>[l.n,Math.round((l.exp-Date.now())/864e5)]);o.paid=C.paidLeft();
      document.querySelector('#czBox [data-buy="bx_felt_crimson"]').click();await new Promise(r=>setTimeout(r,50));document.getElementById('pcok').click();document.getElementById('bPcBuy').click();await new Promise(r=>setTimeout(r,100));
      o.felt=G.S.bx.felt;o.own=!!G.S.own.bx_felt_crimson;
      C.useChips(10000);o.after=[G.S.chips-c0,C.paidLeft()];
      G.S.chipLots.push({n:5000,exp:Date.now()-1});const before=G.S.chips;C.expire();o.exp=before-G.S.chips;
      document.getElementById('czClose').click();return o})()""")
    check('チップを買うと180日の期限つきで増え、賭けると購入チップから減る・期限切れは消える・テーブルの色を買うと使用中になる',
      r['mode']=='test' and r['chips']==30000 and r['lots']==[[30000,180]] and r['after']==[20000,20000] and r['exp']==5000 and r['felt']=='bx_felt_crimson' and r['own'],r)
    # --- 6. バカラの画面で賭けて配る
    r=await E("""(async()=>{const G=__G,m=G.markers.find(m=>m.id==='cz_b0');G.useMarker(m);const o={mode:G.mode,vis:document.getElementById('casino').style.display};
      o.felt=document.getElementById('bxT').className;const m0=G.S.chips,y0=G.S.money;document.querySelector('#czBox .czchip[data-v="5000"]').click();document.querySelector('#czBox .czs[data-k="B"]').click();document.querySelector('#czBox .czs[data-k="B"]').click();
      o.bet=G.Casino.sum();o.shown=document.getElementById('czCur').textContent;document.getElementById('czDeal').click();o.mid=m0-G.S.chips;o.money=G.S.money-y0;
      for(let i=0;i<60&&G.Casino.busy;i++)await new Promise(r=>setTimeout(r,100));const R=G.Casino.res;o.win=R.win;o.cards=document.querySelectorAll('#czBox .bxc.open').length;o.road=document.querySelectorAll('#czRoad i').length;o.n=R.p.length+R.b.length;
      o.delta=G.S.chips-m0;o.want=(R.win==='B'?Math.floor(10000*1.95):R.win==='T'?10000:0)-10000;o.msg=document.getElementById('czMsg').textContent;return o})()""")
    check('バカラ：単体版の画面（買ったテーブルの色）で、賭けて配るとカードがめくれ、罫線に残り、チップが配当どおりに変わる（所持金は変わらない）',r['mode']=='shop' and r['vis']=='flex' and 'f-crimson' in r['felt'] and r['bet']==10000 and r['shown']=='10,000' and r['mid']==10000 and r['cards']==r['n'] and r['road']>=1 and r['delta']==r['want'] and r['money']==0,r)
    await shot('casino_baccarat.png')
    r=await E("""(()=>{const G=__G,C=G.Casino,m0=G.S.chips;G.S.chips=3000;document.querySelector('#czBox .czchip[data-v="5000"]').click();document.querySelector('#czBox .czs[data-k="P"]').click();
      const o=[C.sum()];G.S.chips=m0;document.getElementById('czClose').click();o.push(G.mode,document.getElementById('casino').style.display);return o})()""")
    check('バカラ：チップより多くは賭けられない・閉じると遊べる状態に戻る',r==[0,'play','none'],r)
    r=await E("""(()=>{const G=__G,m0=G.S.chips,y0=G.S.money;G.S.chips=50000;G.S.money=0;G.useMarker(G.markers.find(m=>m.id==='cz_b1'));const a=[G.mode];G.S.chips=150000;G.useMarker(G.markers.find(m=>m.id==='cz_b1'));a.push(G.mode,document.getElementById('czBox').className.includes('bxw'));document.getElementById('czClose').click();a.push(G.mode);G.S.chips=m0;G.S.money=y0;return a})()""")
    check('VIP バカラはチップ 100,000 枚以上から',r==['play','shop',True,'play'],r)
    # --- 6. スロットの画面で回す
    r=await E("""(async()=>{const G=__G,C=G.Casino;G.useMarker(G.markers.find(m=>m.id==='cz_s0'));const m0=G.S.chips;let spent=0,won=0;
      document.querySelector('#czBox .czchip[data-v="500"]').click();
      for(let k=0;k<4;k++){const s=C.stat().net;document.getElementById('czSpin').click();for(let i=0;i<60&&C.busy;i++)await new Promise(r=>setTimeout(r,100));
        const x=C.slotWin(C.cur.map(c=>c[1]));won+=500*x;spent+=500;}
      const vis=C.cur.map(c=>c.length);return {delta:G.S.chips-m0,want:won-spent,vis,syms:document.querySelectorAll('#czR0 .czsym').length,mode:G.mode}})()""")
    check('スロット：回すと3つのリールが止まり、真ん中の列の配当どおりにチップが変わる',r['delta']==r['want'] and r['vis']==[3,3,3] and r['syms']==3 and r['mode']=='shop',r)
    await shot('casino_slot.png')
    r=await E("""(async()=>{const G=__G,C=G.Casino;document.getElementById('czAuto').click();await new Promise(r=>setTimeout(r,4500));const a=C.auto;document.getElementById('czAuto').click();
      for(let i=0;i<60&&C.busy;i++)await new Promise(r=>setTimeout(r,100));document.getElementById('czClose').click();return [a||C.stat().n>0,C.auto,G.mode]})()""")
    check('スロット：オートで回り続け、止められる・閉じられる',r==[True,False,'play'],r)
    # --- 7. 縦長の画面でも収まる
    await pg.set_viewport_size({'width':390,'height':780})
    r=await E("""(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_b0'));const b=document.getElementById('czBox').getBoundingClientRect(),d=document.getElementById('czDeal').getBoundingClientRect();
      return [b.width<=390,b.bottom<=780,d.bottom<=780&&d.right<=390]})()""")
    await shot('casino_baccarat_portrait.png')
    await E("document.getElementById('czClose').click()")
    await E("""(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_s1'));return 1})()""")
    r2=await E("""(()=>{const b=document.getElementById('czBox').getBoundingClientRect(),d=document.getElementById('czSpin').getBoundingClientRect();return [b.width<=390,b.bottom<=780,d.bottom<=780&&d.right<=390]})()""")
    await shot('casino_slot_portrait.png')
    await E("document.getElementById('czClose').click()")
    await pg.set_viewport_size({'width':900,'height':560})
    r3=await E("""(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_b0'));const d=document.getElementById('czDeal').getBoundingClientRect(),b=document.getElementById('czBox');const o=[d.bottom<=560,b.scrollWidth<=b.clientWidth+2];document.getElementById('czClose').click();return o})()""")
    check('縦長（390×780）・横長（900×560）の画面で、台の画面と「配る」「回す」が画面に収まる',all(r) and all(r2) and r3[0],(r,r2,r3))
    # --- 8. 重さ
    rnd=await E("""(()=>{const G=__G,r=G.S.room,P=G.P;P.x=r.cx;P.z=r.cz-r.d/2+1.6;P.a=0;G.setYaw(0);const I=G.R.info;I.autoReset=false;__step(33);__step(33);I.reset();__step(33);const o={calls:I.render.calls,tris:I.render.triangles};I.autoReset=true;return o})()""")
    check('中で重くならない（描く回数400回以下・三角形90万以下）',rnd['calls']<=400 and rnd['tris']<=900000,rnd)
    # --- 9. 出口・もう一度入る・セーブ
    n1=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2).length})()")
    await E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_exit'));return 1})()");await step(40,40)
    out=await E("[__G.S.room,__G.mode,Math.hypot(__G.P.x-__G.CASINO_DOOR.x,__G.P.z-__G.CASINO_DOOR.z)]")
    check('出口から外へ出る（入口の前に戻る）',out[0] is None and out[1]=='play' and out[2]<3,out)
    await enter();await step(10)
    n2=await E("(()=>{const r=__G.S.room;return __G.actors.filter(a=>Math.abs(a.x-r.cx)<r.w/2&&Math.abs(a.z-r.cz)<r.d/2).length})()")
    check('ディーラーとお客さんがいて、もう一度入っても増えない',n1>=12 and n2<=n1,(n1,n2))
    r=await E("(()=>{const G=__G;G.S.wanted=0;const s=JSON.parse(localStorage.getItem('nakasu_night_v1'));return [s.cas,G.S.cas,s.money===G.S.money,s.chips===G.S.chips&&s.chips>0,JSON.stringify(s.chipLots)===JSON.stringify(G.S.chipLots),s.bx.felt]})()")
    check('収支・チップ・購入チップの期限・台の見た目がセーブに残る',r[0] and r[0]['n']==r[1]['n'] and r[0]['n']>=5 and all(r[2:5]) and r[5]=='bx_felt_crimson',r)
    # --- 10. タクシーでカジノへ（2026年12月12日、オーナーの指示「タクシーの行き先にカジノを追加して」）
    await E("(()=>{const G=__G;G.useMarker(G.markers.find(m=>m.id==='cz_exit'));return 1})()");await step(40,40)
    r=await E("""(async()=>{const G=__G,K=G.Kinko;K.ent.taxi_unlimited=true;G.P.x=-150;G.P.z=20;const L=G.taxiDests(),d=L.find(d=>d.n.startsWith('カジノ'));
      const ok=await G.taxiGo(d);for(let i=0;i<60;i++)__step(40);const m=G.markers.find(m=>m.id==='casino');
      return {names:L.map(d=>d.n).slice(0,4),ok,dist:+Math.hypot(G.P.x-m.p.x,G.P.z-m.p.z).toFixed(2),walk:G.walkable(G.P.x,G.P.z),ctx:G.ctxLabel,mode:G.mode}})()""")
    check('タクシーの行き先に「カジノ LUNA」があり、乗ると入口の前で降りて「カジノに入る」が出る',r['ok'] and 'カジノ LUNA（中洲）' in r['names'] and r['dist']<3 and r['walk'] and r['ctx']=='カジノに入る' and r['mode']=='play',r)
    fe=await E("window.__ferr||[]")
    check('ページのエラーなし',not errs and not fe,(errs[:3],fe[:3]))
    await b.close()
  ng=[n for n,o in R if not o]
  print('\n%d/%d OK'%(len(R)-len(ng),len(R)));sys.exit(1 if ng else 0)
asyncio.run(main())
