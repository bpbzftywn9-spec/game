# 料金ページ（web/about.html の「料金について」）に、ゲームで売っている物が正しい価格で載っているかを確かめる（2026年12月24日、オーナーの指摘「「料金について」に、月額の中洲パス、カジノチップ、復活、タクシー券が見当たりません。購入前の不信感につながります」）
# 使い方：nakasu-night/ で python3 tests/about_price_check.py [about.html のパス]
# 価格の正本はゲームの KINKO_ITEMS と PREM（web/index.html。決済サーバーの server/products-nakasu.js と同じ値）。ページの価格がずれたら NG になる
import re, sys, os
H=os.path.join(os.path.dirname(__file__),'..','web')
about=open(sys.argv[1] if len(sys.argv)>1 else os.path.join(H,'about.html'),encoding='utf-8').read()
game=open(os.path.join(H,'index.html'),encoding='utf-8').read()
sec=about[about.find('<h2>料金について</h2>'):]
sec=sec[:sec.find('</section>')]
txt=re.sub(r'<[^>]+>','',sec)
R=[]
def check(name,cond,info=''):
  R.append(bool(cond));print(('OK  ' if cond else 'NG  ')+name,str(info)[:200])
def yen(n):return f'{n:,}円'
def gy(key):
  m=re.search(key+r":\{[^}]*?yen:(\d+)",game);return int(m.group(1)) if m else None
# ページに出す名前 → ゲームの id
ITEMS=[('シノギ倍増','shinogi_x2'),('タクシー乗り放題','taxi_unlimited'),('その場で復活','revive_1'),('裏ストーリーを見送る','ura_skip'),
       ('自分のバー','own_bar'),('自分の屋台','own_yatai'),('中洲パス','nakasu_pass'),('中洲デビューセット','starter')]
for nm,k in ITEMS:
  y=gy(k) if k!='starter' else int(re.search(r"KINKO_ITEMS\.starter=\{[^}]*?yen:(\d+)",game).group(1))
  if k=='nakasu_pass':y=int(re.search(r"KINKO_ITEMS\.nakasu_pass=\{[^}]*?yen:(\d+)",game).group(1))
  ok=y is not None and re.search(re.escape(nm)+r'[^。]{0,12}?'+re.escape(yen(y)),txt)
  check(f'{nm} {yen(y) if y else "?"}',ok)
t1,t10=gy('taxi_1'),gy('taxi_10')
check(f'タクシー回数券 1回{yen(t1)}・10回{yen(t10)}・6か月有効','タクシー回数券' in txt and f'1回 {yen(t1)}' in txt and f'10回 {yen(t10)}' in txt and '6か月有効' in txt)
noads=int(re.search(r"PREM\.noads=\{[^}]*?yen:(\d+)",game).group(1))
check(f'広告なし {yen(noads)}',f'広告なし {yen(noads)}' in txt,noads)
check('中洲パスの自動更新・解約・日割りなし・特典',all(w in txt for w in ['毎月自動で更新','いつでもできます','次の請求はありません','次の更新日までは特典','日割りの返金はありません','ログインボーナスが2倍']))
check('復活は倒れたときの画面で買い、お金は減らず、ミッションも続く',all(w in txt for w in ['倒れたときの画面','お金は減らず','ミッションも続き']))
check('カジノのチップ：いまは販売していないことと、現実のお金・景品に換えられないこと','カジノのチップ' in txt and '販売していません' in txt and '現実のお金や景品には換えられません' in txt)
lk=[gy(k) for k in ['bx_back_dragon','bx_felt_royal','bx_felt_black','bx_chip_gold']]
check('カジノの台の見た目（買い切り・見た目だけ）の価格',all(yen(v) in txt for v in lk) and '見た目だけ' in txt,lk)
check('税込・無料で最後まで・1か月の上限・20歳以上',all(w in txt for w in ['税込','無料で最後まで遊べます','100,000円','20歳以上']))
print(f'\n{sum(R)}/{len(R)} OK');sys.exit(0 if all(R) else 1)
