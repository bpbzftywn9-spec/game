# 裏ストーリー「留置場の二十日」 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ★5で警官100人を倒すと覆面パトカー8台に囲まれて逮捕され、見送る（¥500）か、留置場でからくり箱10箱（1日1箱・20日以内、過ぎたら20日やり直し）を解いて釈放される裏ストーリーを作り、公開する。

**Architecture:** 全部を `web/index.html` の中に足す。
- 留置場は今の部屋の仕組み（`ROOMS`・`buildRoom`・`enterRoom`・印 `makeMarker`）の新しい形 `style:'jail'`。
- からくり箱は画面に重ねる canvas のパズル `Kara`。
- 逮捕・日数・釈放は `Ura` のまとまり。
- ¥500 は組の金庫の「その場で復活」と同じ「買ってすぐ使う」品 `ura_skip`。決済サーバー `server/products-nakasu.js` にも足す。
- からくり箱の並びは Python の道具で作って確かめ、`KARA` として埋め込む。

**Tech Stack:** Three.js r128（今のまま）、canvas 2D、Python 3（並びを作る道具・テスト）、Playwright（`tests/*.py`）、Node（決済サーバーのテスト `npm test`）。

**Spec:** `docs/superpowers/specs/2026-12-22-ura-ryuchijo-design.md`

## Global Constraints

- 1つのファイル `web/index.html`。スマホで遊べること。`__G` から触れること（新しい名前は `__G` に足す）。
- 新しいコードの行の途中に `//` のコメントを書かない（`/* */`）。`*/` のすぐあとに `/*` を書かない。
- 警察を悪者にしない。逮捕は芦塚刑事。殴る・乱暴の場面なし。賄賂に見えるセリフなし（見送りの字幕は「裏ストーリーを見送った」だけ）。
- 脱走は描かない。出る方法は「処分保留で釈放」だけ。署は架空の「博多臨港警察署」。血・死・薬物・刃物なし。
- 本編（章の順番・セリフ・敵の数・ボスの体力・報酬・今の値段）は変えない。
- 品 `ura_skip`：名前「裏ストーリーを見送る」、¥500（税込）、`kind:'use'`。サーバーの説明「組の金庫（購入と同時に使用）裏ストーリー（逮捕）を見送って街に戻る」。
- 数：警官 `100` 人（★5のあいだ・ミッション外・手配0で0から・保存しない）、覆面パトカー `8` 台（半径およそ12m）、留置 `20` 日、からくり箱 `10` 箱、1日1箱。
- 日付は `jstDay()`（日本時間の `YYYY-MM-DD`）。逮捕した日が1日目。
- 21日目に10箱そろっていなければ、今日を1日目にして20日やり直し（開けた数は残る・何回でも）。
- からくり箱：7〜10箱目は最短80手以上。1箱目から10箱目へ最短の手数が増える。有名な並び（箱入り娘のはじめの形）は使わない。ヒントなし。1手＝1つの駒を縦か横にまっすぐ1マス以上動かす。
- 釈放の場所：千代の福岡県庁 `CHIYO_LM.kencho` のそばの歩ける所。
- 会話・字幕・記録は日本語。テストは `CHROME=/opt/pw-browsers/chromium`、`nakasu-night/` で `python3 -m http.server 8123` を起動して実行。

## Review Focus

- 選ぶ画面のまま再読み込み・タブを閉じた時：留置されず、お金もかからず、街から始まる（Task 3 の `reload_on_choice` で確かめる）。
- 見送るボタンを何度も押した時：購入は1回だけ（Task 3 の `double_tap` で確かめる）。
- 車に乗ったまま100人目：車から降ろされてから囲まれ、選ぶ画面まで進む（Task 3 の `from_car` で確かめる）。
- スマホの縦画面（390×844）でのからくり箱：盤が画面に収まり、1マスが指で押せる大きさ（56px 以上）（Task 2 の `fits_phone` で確かめる）。
- 日本時間の日付の境目：日数と「1日1箱」が端末の地域の時刻ではなく日本時間で切り替わる（Task 4 の `jst_day` で確かめる）。

---

### Task 1: からくり箱の並び（道具と `KARA`）

**Files:**
- Create: `tools/karakuri_gen.py`
- Create: `tests/karakuri_check.py`
- Modify: `web/index.html`（`const KARA=[…]` を `// ---- 裏ストーリー 留置場の二十日 ----` の見出しの下に置く）

**Interfaces:**
- Produces:
  - `KARA: {w:number,h:number,b:string,min:number}[]`（10個）。
  - `b` は1行ずつつなげた `w*h` 文字。各文字の意味：
    - `K`＝鍵（2×2）の左上、`k`＝鍵のほかのマス
    - `V`＝縦（1×2）の上、`v`＝縦の下
    - `B`＝横（2×1）の左、`b`＝横の右
    - `S`＝1×1
    - `.`＝空き
  - 出口：鍵の左上が `x=(w-2)/2, y=h-2` に来たら解けた。
- Produces：Python の `solve(w,h,b) -> list[(x,y,dx,dy,n)]`（最短の手順。`(x,y)` は動かす駒の左上、`n` は進むマス数）。`tests/karakuri_check.py` から import できるよう `tools/karakuri_gen.py` に置く。

- [ ] **Step 1: テストを書く** `tests/karakuri_check.py`：
  - `index.html` から `KARA` を読み、次を確かめて、すべて OK なら `N/N OK` を出す。
    - `len(KARA)==10`
    - 各 `b` の長さが `w*h`、駒の形が正しい
    - `solve` の最短手数が `min` と同じ
    - `min` が増えていく
    - `KARA[6:]` の `min>=80`
    - 10個とも違う
    - どれも箱入り娘のはじめの形 `'VKkV'+'vkkv'+'VBbV'+'vSSv'+'S..S'`（4×5）と同じでない
  - `--replay` で、各箱の解き方を JSON で出す（Task 2 が使う）。
- [ ] **Step 2: 実行して失敗を見る**
  - Run: `python3 tests/karakuri_check.py`
  - Expected: `KARA` がないので NG
- [ ] **Step 3: `tools/karakuri_gen.py` を作る**
  - 試作（盤 4×5、駒 K1 V4 B1 S4 で最遠 101 手、約26,000通り・46秒）と同じ考え方にする：
    - ランダムに置いた並びからつながる並びを全部たどる。
    - 解けた並びから逆に距離をつける。
    - 狙う手数ちょうどの並びを選ぶ。
  - 狙う手数：`[12,20,30,40,50,60,80,88,95,最遠（100以上）]`。
  - 駒の組み合わせを箱ごとに変えて、見た目を変える。
  - 結果は `KARA` の JS の1行と、各箱の最短手数を出す。
- [ ] **Step 4: 出た `KARA` を `web/index.html` に入れて、テストを通す**
  - Run: `python3 tests/karakuri_check.py`
  - Expected: `… 10/10 OK`（項目の数は書いたとおり）
- [ ] **Step 5: コミット**（`tools/karakuri_gen.py tests/karakuri_check.py web/index.html`、メッセージ「からくり箱の並び10箱（最短の手数を道具で確かめた）」）

### Task 2: からくり箱のパズル画面 `Kara`

**Files:**
- Modify: `web/index.html`（`KARA` の下に `Kara`。HTML に `<div class="ov" id="karaov">` を足す。中身は canvas `#karac`、手数 `#karam`、「最初から」`#bKaraReset`、「閉じる」`#bKaraClose`、題 `#karat`）
- Test: `tests/ura_check.py`（新規。section `kara`）

**Interfaces:**
- Consumes: `KARA`（Task 1）、`tools/karakuri_gen.py` の `solve`。
- Produces:
  - `karaMove(b,w,h,x,y,dx,dy,n) -> string|null`：動かせれば新しい `b`、だめなら `null`。
  - `karaSolved(b,w,h) -> boolean`
  - `Kara.open(i:number, b?:string, moves?:number)`
  - `Kara.close()`
  - `Kara.tryMove(x,y,dx,dy,n) -> boolean`：`(x,y)` は駒のどのマスでもよい。
  - `Kara.reset()`
  - `Kara.i`・`Kara.b`・`Kara.moves`
  - `Kara.onSolve: (i)=>void`（解けた時に1回呼ぶ）
  - `Kara.onChange: (b,moves)=>void`（動くたびに呼ぶ。保存は Task 4）
  - 開いているあいだ `mode='kara'`。閉じると前の `mode` に戻る。

- [ ] **Step 1: テストを書く** `tests/ura_check.py` の section `kara`：
  - `karakuri_check.py --replay` の手順を `Kara.tryMove` で全部動かすと、各箱で次のとおりになる。
    - 最後の手で `onSolve` が1回だけ呼ばれる
    - `Kara.moves==KARA[i].min`
  - 壁や駒にぶつかる動き・枠の外への動きは `false` で、`b` が変わらない。
  - `reset()` で `b==KARA[i].b`・`moves==0`。
  - `fits_phone`（390×844、`is_mobile`）：
    - `#karac` が画面の幅に収まる
    - 1マスが 56px 以上
    - 指でなぞる（`touchstart`→`touchmove`→`touchend` を盤の上で送る）と1手動く
  - ページのエラーなし。
- [ ] **Step 2: 実行して失敗を見る**
  - Run: `python3 tests/ura_check.py kara`
  - Expected: `Kara` がないので NG
- [ ] **Step 3: `Kara` を作る**
  - 木の盤と駒を canvas に描く（鍵は濃い朱色、ほかは木目の色）。出口は枠の下の切り欠き。
  - なぞりは最初に動いた向きに固定し、指を離した時に、何マス進むかを `karaMove` で決める。
  - 1回のなぞりで1手。解けたら駒が出口から抜けて開く短い動きのあと、`onSolve`。
- [ ] **Step 4: テストを通す**
  - Run: `python3 tests/ura_check.py kara`
  - Expected: すべて OK
- [ ] **Step 5: コミット**（「からくり箱のパズル画面（指でなぞって動かす・手数・最初から）」）

### Task 3: きっかけ・逮捕・選ぶ画面・見送り（¥500）

**Files:**
- Modify: `web/index.html`
  - `knockOut`・`updWanted`・毎秒の処理（`popAcc` の所）
  - `KINKO_ITEMS`・`Kinko.load` の初期値・届いた品の処理（`revive_1` の予備と同じ所）・組の金庫の一覧（`revive_1` と同じく押せない表示）
  - HTML に `<div class="ov" id="uraov">`（`#bUraGo`「裏ストーリーへ進む（留置場へ）」、`#bUraSkip`「今回は見送る（¥500）」）
- Modify: `server/products-nakasu.js`（`kin('ura_skip', …, 500)` を `revive_1` の次に）
- Test: `tests/ura_check.py`（section `trigger`・`arrest`・`skip`）、`server` の `npm test`

**Interfaces:**
- Consumes: `addWanted`・`S.wanted`・`mission`・`Kinko.buy`・`Kinko.ent`・`spawnCar(x,z,a,'vip',{parked:true})`（`c.keep=true;c.noEnter=true;c.fukumen=true`）・`npc('salary',x,z,a,'芦塚刑事')`・`talk`・`card`・`fadeTo`・`ROADS`。
- Produces:
  - `S.uraKO:number`（保存しない）
  - `uraNote(e)`：`knockOut` から、警官が倒れた時に呼ぶ
  - `uraCheck()`：100人に達していて、次の条件がそろったら `arrest()` を始める（毎秒の処理から呼ぶ）
    - `mode==='play'`
    - `!S.room`・`!mission`・`!S.cine`・`!P.rope`
    - 屋上ではない（`(P.y||0)<1`）
    - 倒れていない（`P.downT<=0`・`P.hp>0`）
  - `arrest() -> Promise<void>`
  - `uraChoice() -> Promise<'go'|'skip'>`
  - `uraSkip()`
  - `URA_CARS:car[]`
  - `Kinko.ent.ura_spare:number`
  - `'go'` の時は `jailStart()` を呼ぶ（Task 4）。Task 3 のあいだは `jailStart` がなければ何もしない。

- [ ] **Step 1: テストを書く** `tests/ura_check.py`：
  - section `trigger`
    - ★4 で警官を倒しても `S.uraKO` は 0。
    - ★5 で倒すと増える。素手でも車でも増える（`knockOut` を呼ぶ）。
    - 手配が0になると `uraKO==0`。
    - `mission` 中は増えない。
    - 99人では逮捕なし、100人で `arrest` が始まる。
    - 部屋の中・ロープ中では始まらず、外に出たら始まる。
  - section `arrest`
    - `URA_CARS.length==8`。主人公から 8〜16m に輪になって並び、どれも `noEnter`・`fukumen`。
    - 芦塚刑事の「黒田……警官百人は、やりすぎだ。」が出る。
    - 最後に `#uraov` が出る。
    - `from_car`：車に乗ったまま100人目でも、`P.car==null` になって選ぶ画面まで進む。
  - section `skip`
    - モックの決済で見送ると：`S.wanted==0`、`uraKO==0`、`URA_CARS` が消える、`!S.ura||!S.ura.jail`、トースト「裏ストーリーを見送った」。
    - 確認画面で「やめる」を押すと、`#uraov` が出たまま。
    - `Kinko.on=false` の時は、トースト「今は支払いができません。少し待ってからもう一度お試しください」が出て、`#uraov` が出たまま。
    - `ura_spare=1` なら、ボタンが「今回は見送る（予備を使う）」になり、購入の画面なしで見送れて、`ura_spare==0` になる。
    - 届いた品の処理：待っていない注文の `ura_skip` なら `ura_spare` が1増える。
    - `double_tap`：見送るを3回続けて押しても、購入の確認は1回だけ。
    - `reload_on_choice`：選ぶ画面で保存して読み込み直すと、留置されていない・お金も減らない・街から始まる。
  - `server/test/api.test.js` に足す：`/api/products?game=nakasu` に `ura_skip`（¥500）がある。
- [ ] **Step 2: 実行して失敗を見る**
  - Run: `python3 tests/ura_check.py trigger arrest skip; (cd ../server && npm test)`
  - Expected: NG／テストの失敗
- [ ] **Step 3: 作る**
  - 輪の置き方：主人公をいちばん近い道（`ROADS` の中で歩ける点）へ移し、半径12mの円に45°ずつ8台、主人公の方を向けて止める。
    - 建物や水に当たる位置は、半径を 9〜15m で調べ直す。
  - 屋根の赤い回転灯：小さな赤い箱を光らせ、点滅させる。
  - 場面のあいだ：
    - `S.cine=true`。
    - 警官とパトカーは止めて、選んだあとで消す。
    - サイレンは今の仕組みのまま（★5のあいだ鳴る）。
  - 手錠の音と暗転のあとに `card('裏ストーリー　留置場の二十日','')`、そして選ぶ画面。
  - セリフは次の2行。
    - 「黒田……警官百人は、やりすぎだ。」
    - 「公務執行妨害の現行犯で逮捕する。」
  - サーバー：`revive_1` の次の行。
- [ ] **Step 4: テストを通す**
  - Run: 同じ
  - Expected: すべて OK・`npm test` が通る
- [ ] **Step 5: コミット**（「裏ストーリー：★5で警官100人で逮捕・覆面パトカー8台・見送り¥500（ura_skip）」。`web/index.html tests/ura_check.py ../server/products-nakasu.js ../server/test/api.test.js`）

### Task 4: 留置場・物語・20日・1日1箱・釈放

**Files:**
- Modify: `web/index.html`
  - `ROOMS.jail`、`buildRoom` から `buildJail`
  - `useMarker`、`save`・`begin`（`ura` の保存と読み込み、留置中なら留置場から）
  - `openPause`（タクシー・マイカー・バイクを出さない）
  - 電話のボタン（留置中はトースト「電話は預けている」）、`openTaxi`
- Test: `tests/ura_check.py`（section `jail`・`box`・`days`・`release`）

**Interfaces:**
- Consumes:
  - `Kara`（Task 2）、`uraChoice` の `'go'`（Task 3）
  - `enterRoom`・`exitRoom`・`makeMarker`・`npc`・`talk`・`card`・`post`・`setObj`・`jstDay`・`CHIYO_LM.kencho`
- Produces:
  - `S.ura:{jail:boolean,start:string,round:number,opened:number,last:string,board:string|null,moves:number,hand:number,seen:string}`（保存の名前 `ura`。古いセーブは `{jail:false,…}`）
  - 関数：
    - `jailStart()`
    - `jailResume()`
    - `jailDay() -> number`（1以上）
    - `jailTick()`：日が変わった時の点呼・面会・21日目のやり直し
    - `jailOpenBox()`
    - `jailSolved(i)`
    - `jailRelease()`
  - `ROOMS.jail`：`cx:3100,cz:0`、`style:'jail'`、`n:'博多臨港警察署 留置場'`

- [ ] **Step 1: テストを書く** `tests/ura_check.py`：
  - section `jail`
    - `'go'` を選ぶと：`S.ura.jail`、`S.room===ROOMS.jail`、`S.ura.start==jstDay()`、取調室で芦塚刑事の「二十日のうちに、起訴するかどうかが決まる。」が出る。
    - 留置室に出口の印がない。主人公は留置室の外へ歩けない（鉄格子・壁）。
    - 宗七と棚のからくり箱の印がある。
    - ポーズでタクシー・マイカー・バイクが出ない。電話を押すとトースト「電話は預けている」。
    - 左上の目的に「勾留 1日目／20日　からくり箱 0／10」。
    - 保存して `begin(load())` で読み込むと、留置場から始まる。
    - 古いセーブ（`ura` なし）は留置されない。
  - section `box`
    - 1日目に1箱目を開けられる。手順で解くと `opened==1`・`last==jstDay()`、メモの会話が出る。
    - 同じ日に2箱目を触ると、トースト「次の箱は明日」。
    - `last` を前の日にすると開けられる。
    - 途中で閉じて保存・読み込みすると、駒の位置と手数が残る。
    - 次の日の最初に、面会室の場面（瀬尾弁護士）が1回出て、`hand` が増える。
  - section `days`
    - `start` を19日前（20日目）にすると、やり直さない。
    - 20日前（21日目）で `opened==3` なら：`round==2`、`start==jstDay()`、`opened==3`、芦塚刑事の「別の件でも話を聞くことになった。……あと二十日だ。」が出る。
    - `start` を明日にすると（時計を戻した時）、`jailDay()==1`。
    - `jst_day`：`start` を「日本時間で今から24時間前の日付」にすると `jailDay()==2`。
  - section `release`
    - `opened==9` で10箱目を解くと、釈放の会話（「処分保留で釈放だ。」を含む）のあとで次のとおりになる。
      - `!S.ura.jail`、`S.room==null`
      - 主人公が `CHIYO_LM.kencho` から 40m 以内の歩ける所
      - 手配 0
      - SNS の投稿1つ
  - ページのエラーなし。
- [ ] **Step 2: 実行して失敗を見る**
  - Run: `python3 tests/ura_check.py jail box days release`
  - Expected: NG
- [ ] **Step 3: 作る**
  - 留置場の形（`buildJail`、形は素材ごとにまとめる。今の `buildConv` と同じやり方）：
    - 留置室：およそ 6×5m、畳、低い仕切りの奥の囲い、毛布、通路側の鉄格子、通路と看守の机。
    - 取調室・面会室：同じ部屋の中の離れた所の小さな場面用の部屋。
  - 場面の時は、主人公と人を場面用の部屋へ移し、終わったら留置室へ戻す。
  - 人物：
    - 宗七＝年配の男の見た目
    - 瀬尾弁護士＝スーツ
    - 芦塚刑事＝今と同じ `salary`
  - 会話：
    - 設計書のセリフをそのまま使う。
    - 宗七の毎日のひとこと（20種類）と10枚のメモ（真壁の悪事のあらすじ。薬物・刃物・血なし）は、ここで書く。
  - 日数は文字の日付どうしの差（`Date.UTC` で日付だけを比べる）。
  - `Kara.onChange` で `S.ura.board/moves` を保存し、`Kara.onSolve` で `jailSolved`。
  - 釈放：`exitRoom` の出口を県庁のそばにする。SNS「博多臨港署から、あの男が出てきたらしい」。
- [ ] **Step 4: テストを通す**
  - Run: `python3 tests/ura_check.py`（全部）
  - Expected: すべて OK
- [ ] **Step 5: コミット**（「裏ストーリー：留置場・宗七のからくり箱・20日（過ぎたらやり直し）・釈放」）

### Task 5: 通しのテスト・スクリーンショット・記録・公開

**Files:**
- Modify: `AGENTS.md`（コードの地図に `Ura`・`Kara`・`KARA`・`ROOMS.jail`・`ura_skip`、テストの一覧に `ura_check.py`・`karakuri_check.py`、作業の記録）

- [ ] **Step 1: 今のテストを流す**
  - 対象：perf・perf2・flows・fullmap・chika・casino・car_look・car_rope・combat・ped_bike・chiyo・store_mock・story_3_15（START=40 END=45）
  - Expected: どれも NG なし
- [ ] **Step 2: スクリーンショットを撮る**（390×844、deviceScaleFactor 2）
  - 覆面パトカーの輪
  - 選ぶ画面
  - 留置室
  - 取調室
  - 面会室
  - からくり箱（1箱目・10箱目）
  - 釈放
  - 1枚にまとめて見て確かめる。
- [ ] **Step 3: `AGENTS.md` に記録する**
  - 決めたこと、テストの結果、からくり箱の最短手数の一覧。
- [ ] **Step 4: コミットして作業ブランチへプッシュする**
- [ ] **Step 5: 公開する**（オーナーの承認「この設計で作って公開して」）
  - `git push origin HEAD:claude/gta6-yakuza-mobile-game-yoz8wt`（早送り）。
  - 本番の確認：
    - https://nakasu-night.com/ が手元の `web/index.html` と1バイトも違わない。
    - 決済サーバー `https://jingi-sunshine.onrender.com/api/products?game=nakasu` に `ura_skip`（500）が出る。Render の自動の反映を待つ。
  - `AGENTS.md` に公開の行を足し、両方のブランチへプッシュする。
