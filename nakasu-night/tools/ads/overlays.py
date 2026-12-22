# 広告の文字の絵（透明PNG 1080×1920）を、ゲームと同じ書体で作る
import asyncio,os,sys,json
from playwright.async_api import async_playwright
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'ov')
CSS="""
@import url('https://fonts.googleapis.com/css2?family=Dela+Gothic+One&family=Noto+Sans+JP:wght@700;900&display=swap');
html,body{margin:0;width:1080px;height:1920px;background:transparent;overflow:hidden}
.w{position:absolute;left:0;right:0;text-align:center;padding:0 60px}
.dg{font-family:'Dela Gothic One',sans-serif;font-weight:400}
.main{font-size:92px;line-height:1.18;color:#fff;letter-spacing:.02em;
  text-shadow:0 0 6px #000,0 0 18px #ff2e88,0 0 44px #ff2e88,6px 6px 0 #5a0028;-webkit-text-stroke:2px rgba(40,0,20,.55)}
.main.big{font-size:124px}
.main.gold{color:#ffe3a0;text-shadow:0 0 6px #000,0 0 18px #ffb000,0 0 44px #ff7a00,6px 6px 0 #5a2a00}
.sub{font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:50px;color:#fff;margin-top:22px;
  text-shadow:0 0 4px #000,0 2px 10px #000,0 0 22px rgba(0,0,0,.8)}
.sub.gold{color:#ffe3a0}
.lab{display:inline-block;text-align:left}
.lab .a{font-size:120px;color:#fff;text-shadow:0 0 6px #000,0 0 18px #ff2e88,0 0 40px #ff2e88,6px 6px 0 #5a0028}
.lab .e{font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:36px;letter-spacing:.5em;color:#3de0ff;text-shadow:0 0 10px #3de0ff,0 2px 6px #000;margin-top:6px}
.corner{position:absolute;top:200px;right:36px;font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:30px;color:#fff;background:rgba(0,0,0,.55);border:2px solid rgba(255,255,255,.7);border-radius:10px;padding:6px 16px;letter-spacing:.06em}
.tag{display:inline-block;font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:40px;color:#111;background:#ffd84a;padding:10px 28px;border-radius:12px;box-shadow:0 6px 0 #a87800,0 0 30px rgba(255,216,74,.6);transform:rotate(-3deg)}
/* 終わりの画面 */
.end h1{margin:0;font-size:178px;line-height:1.02;color:#fff;text-shadow:0 0 18px #ff2e88,0 0 46px #ff2e88,8px 8px 0 #5a0028}
.end h1 small{display:block;font-size:110px}
.end h1 em{font-style:normal;color:#ffe3a0;text-shadow:0 0 18px #ffb000,0 0 40px #ff7a00,8px 8px 0 #5a2a00}
.end .en{font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:36px;letter-spacing:.42em;color:#3de0ff;text-shadow:0 0 10px #3de0ff;margin:22px 0 46px}
.end .pts{font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:50px;color:#fff;line-height:1.65;text-shadow:0 2px 10px #000}
.end .pts b{color:#ffd84a}
.end .btn{display:inline-block;margin-top:50px;font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:60px;color:#2a0a14;background:linear-gradient(180deg,#ffe98a,#ffb52e);padding:26px 70px;border-radius:70px;box-shadow:0 8px 0 #9a5a00,0 0 46px rgba(255,190,60,.75)}
.end .url{font-family:'Noto Sans JP',sans-serif;font-weight:900;font-size:64px;color:#fff;margin-top:40px;letter-spacing:.03em;text-shadow:0 0 12px #3de0ff,0 0 30px #3de0ff,0 2px 6px #000}
.end .note{font-family:'Noto Sans JP',sans-serif;font-weight:700;font-size:28px;color:rgba(255,255,255,.78);margin-top:34px;text-shadow:0 1px 4px #000}
"""
def main_(t,top=330,cls='',sub=None,subcls=''):
  return '<div class="w" style="top:%dpx"><div class="dg main %s">%s</div>%s</div>'%(top,cls,t,('<div class="sub %s">%s</div>'%(subcls,sub)) if sub else '')
def label(a,e,top=300):
  return '<div class="w" style="top:%dpx"><div class="lab"><div class="dg a">%s</div><div class="e">%s</div></div></div>'%(top,a,e)
def tag(t,top=300):
  return '<div class="w" style="top:%dpx"><span class="tag">%s</span></div>'%(top,t)
# 裏ストーリーの「STEP 1」などの札と、その下の大きな文字（2026年12月22日）
def step_(n,t,top=250,cls='',sub=None):
  return '<div class="w" style="top:%dpx"><div><span class="tag">STEP %d</span></div><div class="dg main %s" style="margin-top:30px">%s</div>%s</div>'%(top,n,cls,t,('<div class="sub">%s</div>'%sub) if sub else '')
# 裏ストーリーの題字（画面のまん中）
URA_TITLE='''<div class="w" style="top:610px"><div><span class="tag">裏ストーリー</span></div>
<div class="dg main big gold" style="margin-top:40px;font-size:150px;line-height:1.08">留置場の<br>二十日</div>
<div class="sub" style="margin-top:34px">博多臨港警察署・留置場</div></div>'''
END='''<div class="w end" style="top:420px">
<h1 class="dg"><small>仁義</small><em>中洲</em>ナイト</h1>
<div class="en">JINGI NAKASU NIGHT</div>
<div class="pts">無料で最後まで遊べる<br><b>インストール不要</b>・スマホでもPCでも</div>
<div class="btn">今すぐ無料で遊ぶ ▶</div>
<div class="url">nakasu-night.com</div>
<div class="note">※ゲーム内に有料アイテムがあります</div>
</div>'''
OV={
 # 1 ストーリー編
 's_hook':main_('五年ぶりに、<br>博多へ帰ってきた。',top=300,sub='福岡・中洲が舞台の3Dアクション'),
 's_2':main_('夜の街を<br>狙う影。',top=250),
 's_3':main_('守るのは、<br>拳ひとつ。',top=250,cls='gold'),
 's_4':main_('武器は使わない。<br>素手で決めろ。',top=300),
 's_5':main_('追え。',top=250,cls='big'),
 's_6':main_('仲間と、<br>街を取り戻せ。',top=250,cls='gold'),
 's_7':main_('全15部の物語',top=250,sub='すべて無料で最後まで'),
 # 2 バトル編
 'b_hook':main_('5人に<br>囲まれた。',top=300,cls='big'),
 'b_2':main_('殴る。蹴る。<br>かわす。',top=300),
 'b_3':main_('極（きわみ）で<br>決めろ！',top=300,cls='gold',sub='たまったら、とどめの大技'),
 'b_4':main_('河川敷の<br>ストリートファイト',top=250),
 'b_5':main_('最強の王者に<br>挑め。',top=250,cls='gold'),
 'b_6':main_('スマホでも<br>この手ごたえ。',top=300,sub='スマホのブラウザで、そのまま遊べる'),
 # 3 街編
 'c_hook':main_('福岡の夜を、<br>歩き回れ。',top=300,sub='中洲・天神・博多…街ごと遊べる'),
 'c_nakasu':label('中洲','NAKASU'),
 'c_yatai':label('屋台通り','YATAI STREET'),
 'c_tenjin':label('天神','TENJIN'),
 'c_chika':label('天神地下街','TENJIN UNDERGROUND'),
 'c_ohori':label('大濠公園','OHORI PARK'),
 'c_car':label('夜のドライブ','NIGHT DRIVE'),
 'c_fight':main_('ケンカは、<br>素手で。',top=300,cls='gold'),
 'c_clip':main_('街の数だけ、<br>物語がある。',top=250),
 # 4 組織を叩け編（第十部・第十二部。2026年12月20日）。薬物の言葉は出さない
 'r_hook':main_('街の裏で、<br>金が動く。',top=262,sub='福岡・中洲が舞台の3Dアクション'),
 'r_2':main_('追え。',top=250,cls='big'),
 'r_3':main_('逃がすな。',top=300),
 'r_4':main_('刑事と組んで、<br>踏み込め。',top=250,cls='gold'),
 'r_5':main_('素手で、<br>制圧。',top=300),
 'r_6':main_('組織ごと、<br>叩きつぶせ。',top=250),
 'r_7':main_('黒幕を、<br>引きずり出せ。',top=250,cls='gold'),
 # 5 カラーギャング編（第十一部）。警察は味方
 'g_hook':main_('夜の公園に、<br>青い集団。',top=262,sub='福岡・中洲が舞台の3Dアクション'),
 'g_2':main_('白バイと、<br>並んで走れ。',top=250),
 'g_3':main_('8人に<br>囲まれた。',top=300,cls='big'),
 'g_4':main_('ひとりずつ、<br>止める。',top=300),
 'g_5':main_('止めるのは、<br>拳ひとつ。',top=250,cls='gold'),
 'g_6':main_('総長の待つ、<br>港の倉庫へ。',top=250),
 # 6 濡れ衣編（第十三部）。黒幕の名前と結末は出さない
 'f_hook':main_('ある夜、<br>事件の黒幕に<br>された。',top=262),
 'f_2':main_('誰が、<br>俺をはめた？',top=300),
 'f_3':main_('ネットに、<br>うその噂が広がる。',top=250),
 'f_4':main_('追っ手は、<br>スーツの男たち。',top=300),
 'f_5':main_('信じてくれる<br>仲間がいる。',top=250,cls='gold'),
 'f_6':main_('すべての糸は、<br>ひとりにつながる。',top=250),
 'f_7':main_('顔のない指示役の<br>正体は……',top=300,cls='gold'),
 # 7 逮捕編（裏ストーリー「留置場の二十日」。2026年12月22日）。入る条件はぼかす。警官を倒す場面は映さない。見送りの課金に触れない
 'a_hook':main_('手配度★5のまま、<br>暴れ続けると――',top=262,sub='福岡・中洲が舞台の3Dアクション'),
 'a_2':main_('ある夜、<br>突然の逮捕。',top=250,cls='big'),
 'a_title':URA_TITLE,
 'a_3':main_('ここから、<br>二十日間。',top=250),
 'a_4':main_('同じ房の老人が<br>差し出したのは――',top=250),
 'a_5':main_('からくり箱。',top=150,cls='gold',sub='駒を動かして、鍵を出口へ'),
 'a_6':main_('二十日で、十箱。<br>開けられるか。',top=150,cls='gold'),
 # 8 脱出編（裏ストーリーの進め方）
 'e_hook':main_('中洲ナイトには、<br>裏ストーリーがある。',top=262,sub='福岡・中洲が舞台の3Dアクション'),
 'e_1':step_(1,'手配度★5のまま<br>暴れ続けると、逮捕'),
 'e_2':step_(2,'留置場で、<br>1日1箱。'),
 'e_3':main_('駒を動かして、<br>鍵を出口へ。',top=150),
 'e_4':step_(3,'大人でも<br>手こずる難しさ',top=120,cls='gold',sub='最後の箱は、最短でも120手'),
 'e_5':main_('箱の中のメモが、<br>事件を動かす。',top=250),
 'e_6':step_(4,'20日以内に10箱で、<br>釈放。',cls='gold'),
 'e_7':main_('出られるかは、<br>指先しだい。',top=300),
 'end':END,
 'lbl_play':'<div class="corner">実際のプレイ画面</div>',
 # からくり箱の画面は文字を上に置き、箱が下いっぱいまであるので、札は文字よりさらに上に
 'lbl_play_k':'<div class="corner" style="top:44px">実際のプレイ画面</div>',
 'lbl_movie':'<div class="corner">ゲーム内ムービー</div>',
}
def shade_top():
  # 文字の後ろの暗いぼかし（上 180px は不透明度 .62、740px で 0 になる）
  from PIL import Image
  im=Image.new('RGBA',(1080,1920),(0,0,0,0));px=im.load()
  for y in range(740):
    a=.62 if y<180 else .62*(1-(y-180)/560)
    for x in range(1080):px[x,y]=(0,0,0,int(round(a*255)))
  im.save(os.path.join(OUT,'shade_top.png'))
async def main():
  os.makedirs(OUT,exist_ok=True)
  if not sys.argv[1:]:shade_top()
  names=sys.argv[1:] or list(OV)
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    pg=await b.new_page(viewport={'width':1080,'height':1920})
    for n in names:
      await pg.set_content('<html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>'%(CSS,OV[n]))
      await pg.evaluate("document.fonts.ready")
      await pg.wait_for_timeout(300)
      ok=await pg.evaluate("[document.fonts.check('40px \"Dela Gothic One\"'),document.fonts.check('900 40px \"Noto Sans JP\"','あ')]")
      await pg.screenshot(path=os.path.join(OUT,n+'.png'),omit_background=True)
      print(n,ok,flush=True)
    await b.close()
if __name__=='__main__':asyncio.run(main())
