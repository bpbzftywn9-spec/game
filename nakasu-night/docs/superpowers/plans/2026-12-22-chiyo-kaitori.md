# 千代エリア・車の買取り屋・手配中の地下街とカジノ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 手配中でも地下街とカジノに入れるようにし、石堂川の東に千代エリアを足して、車の買取り屋「くるま買取 千代屋」を置く。

**Architecture:** すべて `web/index.html`（1ファイル）。世界の定数（`XMAX`・`RIVERS`・`ROADS`・`BRIDGES`・`PATHS`・`AREAS`・`outB`・`geoTile`）を広げ、千代の建物と目印は新しい `buildChiyo()`、買取り屋は `KAI`・`buildKaitori()`・`kaiQuote(c)`・`kaiSell(c)`・`openKaitori(c)`。テストは新しい `tests/chiyo_check.py`。

**Tech Stack:** Three.js r128、Playwright（Python、`CHROME=/opt/pw-browsers/chromium`）。

**Spec:** `docs/superpowers/specs/2026-12-22-chiyo-kaitori-design.md`

## Global Constraints

- 1ファイル `web/index.html`。スマホ対応と `__G` のフックを保つ。行の途中に `//` のコメントを書かない（`/* */`）。`*/` のすぐ後に `/*` を書かない。
- 実在の会社名・ロゴ・商業施設名は使わない。店名は「くるま買取 千代屋」。地名・寺・公園・県庁は実在の名前を使う。
- 物語・敵・今の値段は変えない。地下街・カジノ以外の店は手配中は入れないまま。
- `XMAX=640`、石堂川 x 402〜420、千代の陸 x 420〜640・z −470〜−30、国道3号 x 514〜528・z −456〜−30。
- 値段：自分の高級車 = 買値×0.6×状態、乗用車 50,000／タクシー 40,000／バン 40,000／バイク(moto) 30,000／スクーター 10,000／その他 50,000、状態 = 0.5＋0.5×hp÷新品のhp（0〜1に収める）。
- 売れない：パトカー・バス・課金の車とバイク・手配中・ミッション中。
- 街の車を売るたび数え、5回の組ごとに1回だけ手配★2以上（組の初めに当たりの回をランダムに決める）。セーブのキー `kai:{n,hit}`。
- 報告・コミットは日本語。

## Review Focus

1. 千代を作ったあとも中洲・天神の描く回数が増えない（`@E` にまとまっていない形があると、どこにいても描かれる）→ Task 4 の perf_check・perf2_check。
2. `XMAX` を変えたことで、国体道路・z300の道・南の暗い所・水の判定が x 400 より東にはみ出す → Task 2 の「国体道路は x 400 まで」「(500,50) は歩けない」。
3. 高級車を売ったあと「マイカーを呼ぶ」で売った車が来る → Task 3 の「売ったら `S.eq.car` が空・`S.luxc` から消える」。
4. 査定の枠の中で降りられない・ボタンが消えない → Task 3 の「枠の外では『降りる』」。
5. セーブを読み直すと5回の数が0に戻る → Task 3 の「保存して読み直しても n・hit が同じ」。

---

### Task 1: 手配中でも地下街とカジノに入れる

**Files:**
- Modify: `web/index.html`（`enterShopDoor`、`enterCasino`）
- Test: `tests/chiyo_check.py`（新規、節 `wanted`）

**Interfaces:**
- Produces: `tests/chiyo_check.py` の骨組み（`python3 tests/chiyo_check.py [wanted|area|kai]`、`check(name,cond,info)`、最後に `n/m OK`）。`car_look_check.Game` を使う。

- [ ] **Step 1: テストを書く** — `t_wanted`：`S.wanted=3` にして
  - 地下街の入口（`MALLDOORS`／`SHOPDOORS` のうち `cat==='chika'` のもの）で `enterShopDoor(d)` → `S.room===ROOMS.chika`。
  - 出てから `S.wanted=3` で `enterCasino()` → `S.room===ROOMS.casino`。
  - 中で 60 秒進めると `S.wanted===0`。
  - コンビニの扉（`cat!=='chika'` の店の扉）は `S.wanted=2` で `S.room` が null のまま。
- [ ] **Step 2: 走らせて落ちるのを見る** — `python3 tests/chiyo_check.py wanted`。Expected：地下街とカジノの2つが NG。
- [ ] **Step 3: 直す** — `enterShopDoor` の手配チェックを `d.cat!=='chika'` の時だけに、`enterCasino` の手配チェックを消す。
- [ ] **Step 4: 走らせて通るのを見る** — Expected：wanted の全部 OK。
- [ ] **Step 5: コミット**

### Task 2: 千代エリア

**Files:**
- Modify: `web/index.html`（定数、`geoTile`、`outB`、`buildWorld` の地面・道の切れ目、`AREAS`・`areaOf`、`mapLayers`、`fmLandmarks`、新しい `buildChiyo()`）
- Modify: `tests/ped_bike_check.py`（`roads_js` の `XMAX=400` → ソースの値を読む）
- Test: `tests/chiyo_check.py`（節 `area`）

**Interfaces:**
- Produces: `CHIYO={x0:420,x1:640,z0:-470,z1:-30}`、`ISHIDO`（`RIVERS` の要素）、`R3={x0:514,x1:528,z0:-456,z1:-30}`、`CHIYO_LM`（目印の座標 `{kencho,park,sofuku,sub,chidori}`）、`roadSegs(x0,x1)`（川の x 範囲を除いた [a,b] の配列）。`__G` に `CHIYO, CHIYO_LM, areaOf, isWater, walkable, outB` を出す。

- [ ] **Step 1: テストを書く** — `t_area`：
  - `areaOf(470,-160).n==='千代エリア'`、`areaOf(560,-400).n==='千代エリア'`、`areaOf(300,-160).n` は今と同じ（呉服町エリア）。
  - `isWater(411,-160)`、`!isWater(411,-100)`（明治通りの橋）・`!isWater(411,-230)`・`!isWater(411,-451)`。
  - `walkable(470,-60)`、`!walkable(500,50)`、`!walkable(650,-200)`。
  - 国体道路の四角の `x1===400`、明治通り・昭和通りの `x1===640`、那の津通りの `x1===528`、`ROADS` に 国道3号（x0 514）。
  - `CHIYO_LM` の5つが千代の陸で、県庁・崇福寺・地下鉄の入口が `inBld` で建物（当たり判定）になっている。
  - `fmLandmarks()` に「千代屋」「福岡県庁」「崇福寺」。
  - 主人公を (470,-160) に置いて30コマ進めてページのエラーなし、`geoTile(500,-200)==='@E'`。
- [ ] **Step 2: 走らせて落ちるのを見る** — Expected：ほぼ全部 NG（`CHIYO` がない）。
- [ ] **Step 3: 定数と判定** — `XMAX=640`、国体道路と z300 の道の `x1:400`、那の津通り `x1:528`、国道3号を `ROADS` に、`RIVERS` に石堂川、`BRIDGES` に3本（x0 399・x1 423、z −100/w16・−230/w14・−451/w12）、`outB` に `x>402&&z>CHIYO.z1`、`geoTile` の先頭に `x>=CORE.x1?'@E'`、`AREAS` の先頭に千代（`x>=420`）、`areaOf` の川名に石堂川（ISHIDO RIVER）、`PATHS` に2つの輪。
- [ ] **Step 4: 地面と道の切れ目** — `roadSegs` で横の道を川で切る（今の `[[r.x0,-30],[-10,70],[84,r.x1]]` の置きかえ。2か所とも）。地面 `gp(84,XMAX+60,…)` を `gp(84,402,…)` と `gp(420,XMAX+60,-470,-30+40)` に分ける。
- [ ] **Step 5: `buildChiyo()`** — `buildWorld` から呼ぶ。`RESERVE` に目印の場所を入れてから `genDistrict` で千代の4つの区画と南の外側の建物を作る。目印：地下鉄 千代県庁口（今の地下鉄入口と同じ作り）、県庁（大きな箱＋広場＋銘板）、東公園（芝生・松 `treeAt`・台座と立像2つ＋銘板）、崇福寺（山門・土塀・本堂・銘板）、千鳥橋の交差点名の標識。形はすべて `addGeo`（`@E` にまとまる）。
- [ ] **Step 6: 地図** — `mapLayers` の南の暗い所を x 640 まで・千代の南（z>−30、x>402）も暗く、東公園を緑に。`fmLandmarks` に3つ。
- [ ] **Step 7: 走らせて通るのを見る** — Expected：area の全部 OK。`python3 tests/ped_bike_check.py ped` も OK。
- [ ] **Step 8: コミット**

### Task 3: 車の買取り屋

**Files:**
- Modify: `web/index.html`（`KAI`、`buildKaitori()`、`kaiQuote`、`kaiSell`、`openKaitori`、`updCtx`、セーブと読み込み、`S` の初期値）
- Test: `tests/chiyo_check.py`（節 `kai`）

**Interfaces:**
- Consumes: Task 2 の `R3`・`CHIYO`。
- Produces: `KAI={x0,x1,z0,z1,bay:{x0,x1,z0,z1},door:{x,z}}`、`kaiQuote(c) → {ok:boolean, yen:number, why:string, own:boolean}`、`kaiSell(c) → {yen:number, police:boolean}|null`、`openKaitori(c)`、`inKaiBay(c) → boolean`。`S.kai={n:0..4, hit:0..4}`。`__G` に `KAI, kaiQuote, kaiSell, openKaitori, inKaiBay`。

- [ ] **Step 1: テストを書く** — `t_kai`：
  - `kaiQuote` の値：新品の乗用車 50,000、hp 75 の乗用車 37,500、hp 0 の乗用車 25,000、タクシー 40,000、スクーター 10,000、パトカー・バスは `ok:false`、手配中は `ok:false`。
  - 自分の高級車（`S.luxc.l_saloon=1; S.eq.car='l_saloon'; callMyCar('car')`）は 4,200,000（新品）で `own:true`。売ると `S.money` が増え、`S.luxc.l_saloon` が消え、`S.eq.car` が空、その車が `cars` にない。
  - 課金の車（`PREM` の cat 'car' の1つを `S.own`・`S.eq.car` にして `callMyCar`）は `ok:false`。
  - 査定の枠に車を置いて主人公を乗せ、速さ0で `updCtx` → ボタンの文字が「査定」。枠の外では「降りる」。
  - 街の車を10回売ると、手配になったのがちょうど2回（毎回 `S.wanted=0` に戻す）。各組で1回ずつ。高級車を売っても `S.kai.n` は変わらない。
  - `S.kai` を {n:3,hit:4} にして `save()` → 読み直しで同じ。
  - ページのエラーなし。
- [ ] **Step 2: 走らせて落ちるのを見る** — Expected：kai の全部 NG。
- [ ] **Step 3: 店を作る** — `buildKaitori()`（`buildChiyo` から呼ぶ）：国道3号の東、明治通りと昭和通りの間に展示場（地面の板・白線・値札付きの止めた車の形・のぼり旗）と事務所（`addBldK`）と看板「くるま買取 千代屋」、査定の枠（黄色い線と「査定」の文字）。
- [ ] **Step 4: 値段と売る** — `kaiQuote`・`kaiSell`（設計の値段・売れない車・5回に1回）。売ると `exitCar(true)` → `removeCar(c)` → `addMoney`（`'kaitori'`）→ 当たりなら `addWanted` で★2以上・`toast('窃盗の疑いで警察に追われている！')`・`post`。`S.kai` は新しいゲームで `{n:0,hit:ri(0,4)}`、セーブ／読み込みに `kai`。
- [ ] **Step 5: ボタンとメニュー** — `updCtx` の `P.car` の所で、`inKaiBay(P.car)` かつ速さ2未満なら「査定」→ `openKaitori(P.car)`（`shopPanel` に値段と「売る」、売れない時は理由だけ）。
- [ ] **Step 6: 走らせて通るのを見る** — Expected：kai の全部 OK。
- [ ] **Step 7: コミット**

### Task 4: 通しのテストと記録

**Files:**
- Modify: `AGENTS.md`（表の行と、作業の記録）

- [ ] **Step 1: 前からのテスト** — flows・perf・perf2・car_look・car_rope・combat・chika・casino・fullmap・ped_bike・story_3_15（START=40 END=45）。Expected：すべて前と同じ OK（perf・perf2 は中洲・天神の描く回数が増えない）。
- [ ] **Step 2: 見た目の確認** — 千代の昼夜・県庁・東公園・崇福寺・買取り屋・査定のメニューをスマホの大きさで撮って見る。
- [ ] **Step 3: AGENTS.md** — 表に `CHIYO`・`buildChiyo`・`KAI` などの行、作業の記録（オーナーの言葉・決めたこと・テスト結果・未公開）。
- [ ] **Step 4: コミット・プッシュ**
