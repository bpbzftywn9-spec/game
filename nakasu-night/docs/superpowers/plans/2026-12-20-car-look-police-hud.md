# 車の見た目・車ではねた警官・画面上の文字の重なり Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** スマホでも3Dモデルの車が出るようにし（読み込みのやり直し・軽い版・入れ替え・記録）、予備の車を車らしい形にし、車ではねた警官を倒れたままにし、左上の文字の重なりを直す。

**Architecture:** すべて `nakasu-night/web/index.html` の中（車のモデルの読み込み `loadAIModels` まわり・予備の車 `makeCarMesh0`・車ではねる判定 `updCars`・CSS `#stats`）。スマホ用の軽い車のモデルは Python の小さな道具で今の GLB から作る。テストは Playwright（Chromium・仮想時間）の新しいテスト1本。

**Tech Stack:** Three.js r128（同梱）、Python 3 + Pillow（GLB の絵の縮小）、Playwright（Chromium は `/opt/pw-browsers/chromium`）。

**Spec:** `nakasu-night/docs/superpowers/specs/2026-12-20-car-look-police-hud-design.md`

## Global Constraints
- 変えるのは `web/index.html` 1ファイル（＋ `web/models/car_*_m.glb` 5つ・道具・テスト・記録）。スマホ対応と `__G` のフックを保つ。
- 行の途中に `//` のコメントを書かない（`/* */` を使う）。`*/` のすぐ後に `/*` を続けない。
- 章の順番・会話・値段・敵の数・ボスの体力は変えない。血・死の表現は足さない（倒れて沈んで消える、今の `knockOut` のまま）。
- AI生成（クレジット）は使わない。公開（`claude/gta6-yakuza-mobile-game-yoz8wt` へのプッシュ）はオーナーの承認のあと。プッシュは `claude/new-session-r83g9h` だけ。
- コミットは日本語、最後に Co-Authored-By と Claude-Session の2行。
- テストの起動：`nakasu-night/` で `python3 -m http.server 8123`、`CHROME=/opt/pw-browsers/chromium`。

## Review Focus
- 主人公が箱の車を運転中にモデルが届いた時：運転中の車は入れ替えず、降りたあとの入れ替えで3Dモデルになる（Task 2 のテスト `運転中は入れ替えず降りたら入れ替える`）。
- 普通の車（`car`）で、セダンが読めず軽だけ読めた時：軽の3Dモデルになり、箱にならない（Task 2 `セダンが読めなくても軽で3Dモデルになる`）。
- ストーリーの味方の警官（`ally`、見た目は警官）を車ではねた時：倒れない（Task 4 `味方の警官は車で倒れない`）。
- ストーリーで追いかけるバン・博多レッドの新しい形：当たりの箱（`carHalf`）の大きさが前の形と1割以内（Task 3 `当たりの大きさが前とほぼ同じ`）。
- 幅320のスマホ（iPhone SE くらい）で左上の文字：重ならず、枠からはみ出さない（Task 5 で幅320も調べる）。

---

### Task 1: スマホ用の軽い車のモデル（絵 512×512）

**Files:**
- Create: `nakasu-night/tools/models/shrink_glb_tex.py`
- Create: `nakasu-night/web/models/car_sedan_m.glb`, `car_taxi_m.glb`, `car_kei_m.glb`, `car_bus_m.glb`, `car_police_m.glb`

**Interfaces:**
- Produces: `web/models/car_<n>_m.glb`（n は sedan・taxi・kei・bus・police）。形（accessor の数と中身）は元と同じで、埋め込みの絵だけ 512×512 の JPEG（品質 85）。

- [ ] **Step 1:** `shrink_glb_tex.py <入力.glb> <出力.glb> [--size 512]` を書く。GLB の JSON と BIN を読み、`images[].bufferView` の JPEG/PNG を Pillow で縮小（LANCZOS）して入れ替え、全 bufferView の `byteOffset` を詰め直し（4バイトそろえ）、`buffers[0].byteLength` とチャンク長を直して書き出す。`python3 shrink_glb_tex.py --check <a.glb> <b.glb>` で「accessor の数・各 accessor の count・絵の大きさ」を並べて出す。
- [ ] **Step 2:** 5台分を作る：`for n in sedan taxi kei bus police; do python3 tools/models/shrink_glb_tex.py web/models/car_$n.glb web/models/car_${n}_m.glb; done`
- [ ] **Step 3:** `--check` で、元と同じ accessor の数・count、絵が `(512, 512)` になっていること、ファイルが元より小さいことを確かめる。Chromium で `_m` の版を読み込んで、セダンとパトカーを画面に出した絵を見る（色と模様が崩れていない）。
- [ ] **Step 4:** Commit（`tools/models/shrink_glb_tex.py` と `web/models/car_*_m.glb`）。

### Task 2: 3Dモデルの車を確実に出す（順番・やり直し・入れ替え・記録）

**Files:**
- Modify: `nakasu-night/web/index.html`（`CARM` の宣言のあたり〜`startAIModels`、`makeCarMesh0` の先頭、人を出し入れする定期の処理、`__G`、タイトル画面）
- Test: `nakasu-night/tests/car_look_check.py`（新規。引数で節を選ぶ：`load` `box` `cop` `hud`、なしは全部）

**Interfaces:**
- Produces（`__G` に出す）：`CARM`、`AISTAT`（`{sedan:'ok'|'fail'|'loading'|'wait',...}`）、`aiAvail(kind)->bool`、`swapAICars()`、`AIERR()`（localStorage `nakasu_aierr` の配列）。
- Produces：箱の車のグループは `g.userData.box=true`。
- テスト用のつまみ：`window.__aiRetryMs`（なければ 15000）＝3回目までの待ち時間。

- [ ] **Step 1: 失敗するテストを書く（`load` 節）**。3つのブラウザで調べる。
  - ① `car_sedan.glb` と `car_police.glb` の1回目だけ読み込みを止める（`route.abort()`、2回目からは通す）。`__aiRetryMs=300`。遊び始めて仮想時間で約8秒進めてから：
    - `メモリ節約のあとに読み直して、セダンとパトカーが3Dモデルになる`：`AISTAT.sedan==='ok'&&AISTAT.police==='ok'`。
    - `箱の車が残らない`：運転中でない車で `g.userData.box` が0台。主人公の前に `police` と `car` を出すと3Dモデル（`userData.box` なし）。
    - `失敗が記録される`：`AIERR()` に `{n:'sedan',try:1}` と `{n:'police',try:1}` がある。
    - `車のモデルを人より先に読み込む`：リクエストの順番で、`car_*.glb` 5つが `ped_*.glb` より前。
  - ② `car_sedan.glb` だけずっと止める：`セダンが読めなくても軽で3Dモデルになる`（`car` を5台出して全部 `userData.box` なし）、`AISTAT.sedan==='fail'`、試した回数が3。
  - ③ 全部の `car_*` の読み込みを待たせておき、主人公を箱の `car` に乗せてから通す：読み込みが終わっても運転中の車は `userData.box` のまま、`exitCar` のあと定期の処理で3Dモデルになる（`運転中は入れ替えず降りたら入れ替える`）。
  - タッチの端末（`has_touch=True,is_mobile=True`）：`スマホは軽い版を読む`＝リクエストが `car_sedan_m.glb`。パソコン（タッチなし）は `car_sedan.glb`。
  - `?diag=1` で開くと `#diag` が見え、`sedan` と「読めた」または失敗の理由が書いてある。付けないと `#diag` はない。
- [ ] **Step 2:** `python3 tests/car_look_check.py load` → 失敗（`AISTAT` がない）。
- [ ] **Step 3: 実装**。
  - `loadCarModel(n)`：最大3回。1回目は今すぐ、2回目は `LEAN===1` になるまで待つ（0.5秒ごと、最大20秒）、3回目はさらに `__aiRetryMs||15000` 待つ。URL は `models/car_<n>${TOUCH?'_m':''}.glb`。成功で `CARM[n]=prepCar(...)`・`AISTAT[n]='ok'`・`swapAICars()`。失敗ごとに記録（`{t:ISO時刻,n,try,e:String(e).slice(0,160)}` を `nakasu_aierr` に、最新10件）。3回とも失敗で `AISTAT[n]='fail'`。
  - `loadAIModels`：車を `['sedan','police','taxi','kei','bus']` の順に1台ずつ `await loadCarModel`、そのあと人のモデルを今まで通り。`AIREADY` と `crowdUseAI` は今まで通り最後。
  - `aiAvail(kind)`：`car` は `CARM.sedan||CARM.kei`、`taxi`・`police`・`bus` は `CARM[kind]`。`aiCarMesh` の `car` は読めた方から選ぶ（両方あれば今の割合 .28 で軽）。`makeCarMesh0` の条件を `CARM.sedan&&` から `aiAvail(kind)` に。
  - `swapAICars()`：`userData.box` の車で、運転中でない・壊れていない・`aiAvail` のものだけ入れ替える（今の `carFree` と位置・向きの写しはそのまま）。人を出し入れする定期の処理から、箱の車があれば呼ぶ。
  - `?diag=1`：`#diag`（左上固定・半透明の黒・12px・`pointer-events:none`・z-index 最前）を作り、1秒ごとに `AISTAT` と人のモデルの数、`nakasu_aierr` の最新5件、`navigator.userAgent` の先頭60文字を書く。
- [ ] **Step 4:** `python3 tests/car_look_check.py load` → 全部 OK。
- [ ] **Step 5:** Commit。

### Task 3: 予備の車を車らしい形にする

**Files:**
- Modify: `nakasu-night/web/index.html`（`makeCarMesh0` の箱の車の部分を `boxCarMesh(kind)` に分ける。`makeCarMesh` の「自分の形」の判定）
- Test: `nakasu-night/tests/car_look_check.py`（`box` 節）

**Interfaces:**
- Consumes: Task 2 の `userData.box`（`car`・`taxi`・`police`・`bus` 以外の箱の種類 `van`・`sports`・`vip` にも付けない。入れ替えの対象は Task 2 の4種類だけ）。
- Produces: `boxCarMesh(kind)->THREE.Group`。種類ごとの形は一度だけ作って使い回し、その形には `geometry.userData.keep=1`。`makeCarMesh` は `keep` の形を `ownGeo` に入れない。

- [ ] **Step 1: 失敗するテストを書く（`box` 節）**。全部の `car_*.glb` を止めて遊び始め、主人公の前に `car`・`taxi`・`police`・`van`・`sports`・`vip` を1台ずつ出す。
  - `予備の車に屋根のガラス・タイヤ・ライトがある`：各車のグループに、`userData.part` が `glass`・`tire`・`head`・`tail` の Mesh がある。
  - `描く回数が少ない`：各車の Mesh の数が 14 以下（ライトの光の帯・影を含む）。
  - `形を使い回す`：`car` を2台出すと、車体（`userData.part==='body'`）の geometry が同じもの。その車を `removeCar` しても、その geometry は dispose されない（`__G.R.info.memory.geometries` が減らない、`userData.keep===1`）。
  - `当たりの大きさが前とほぼ同じ`：`carHalf` の x・z が、前の値（`car`・`taxi`・`police`・`vip` は x .95 z 2.16、`sports` は x .98 z 2.2、`van` は x 1.06 z 2.55。テストの最初に今のコードで測った値で置き換えてよい）の1割以内。
  - `パトカーは白黒で赤と青の灯り`：`police` に `polR`・`polB` の材質の Mesh と、黒い下まわり（`userData.part==='lower'` の色が 0x111111）がある。
  - 画面の絵（`car_box.png`）を撮って目で見る。
- [ ] **Step 2:** `python3 tests/car_look_check.py box` → 失敗。
- [ ] **Step 3: 実装** `boxCarMesh(kind)`：`luxCarMesh` と同じやり方（`sideGeo` で横から見た形を押し出す・`luxMerge` と同じく材質ごとに1つにまとめる）。形は3種類（セダン：`car`・`taxi`・`police`・`vip`、長さ4.3・幅1.9・屋根1.5前後。スポーツ：長さ4.4・幅1.96・屋根1.2前後。ワゴン：長さ5.1・幅2.1・屋根2.0前後）。部品と `userData.part`：`body`（色）・`lower`（下まわり。パトカーは黒、ほかは車体の色）・`glass`（斜めの前後のガラスと横の窓）・`tire`（ゴム）・`rim`（ホイール）・`trim`（バンパー・ミラー・グリルの黒）・`head`（前照灯 `bas(0xfff2c0)`）・`tail`（尾灯 `bas(0xff2020)`）。色の決め方・パトカーの灯り（`polR`・`polB`）・タクシーの屋根の灯り・VIP の金の線・光の帯（`beamG`）・影（`shadowM`）・`castShadow`・`lin(g)`・`scene.add(g)` は今のまま。曲線の分割は少なめ（`curveSegments` 6・ベベル2段）。
- [ ] **Step 4:** `python3 tests/car_look_check.py box` → OK。`car_box.png` を見る。
- [ ] **Step 5:** Commit。

### Task 4: 車ではねた警官は倒れたまま

**Files:**
- Modify: `nakasu-night/web/index.html`（`updCars` の「はねる」判定の `c.driver==='player'` の枝）
- Test: `nakasu-night/tests/car_look_check.py`（`cop` 節）

**Interfaces:**
- Consumes: 今の `knockOut(e,ang)`・`addWanted(n)`・`panic(src)`。

- [ ] **Step 1: 失敗するテストを書く（`cop` 節）**。主人公をセダンに乗せ、`c.v=15`（約54km/h）で前に向けて走らせ、前4mに置いた相手にぶつける（仮想時間 33ms × 20 回）。そのあと仮想時間で6秒進める。
  - `追ってこない警官を車ではねると1回で倒れて起き上がらない`：`spawn('cop',…,{look:'cop',hp:70,dmg:8,speed:4.4,money:0})` → `dead===true`、6秒後には `actors` にいない（沈んで消えた）か `dead`。`S.wanted>=2`。
  - `追ってくる警官も1回で倒れる`：`hostile=true;chase=true` の警官、`S.wanted=3` → `dead===true`。
  - `ゆっくり（4m/s）でも倒れる`：`c.v=4` で同じ。
  - `味方の警官は車で倒れない`：`spawn('ally',…,{look:'cop',name:'白バイ隊員 村上',hp:9999,m:true})` に `ally=true` → `dead` にならない。
  - `通行人は今まで通り起き上がる`：`spawn('ped',…)` → はねた直後 `down`、6秒後は `down` でも `dead` でもない。
- [ ] **Step 2:** `python3 tests/car_look_check.py cop` → 失敗（警官が起き上がる）。
- [ ] **Step 3: 実装**：`c.driver==='player'` の枝の最初で、`a.type==='cop'` なら（`hostile` かどうかを先に覚えて）`knockOut(a,ang)`・`panic(a)`、もともと `hostile` でなかったら `addWanted(S.wanted<2?2-S.wanted:1)`。それ以外は今のまま。
- [ ] **Step 4:** `python3 tests/car_look_check.py cop` → OK。`tests/car_rope_check.py` も通る。
- [ ] **Step 5:** Commit。

### Task 5: 左上の文字が重ならない

**Files:**
- Modify: `nakasu-night/web/index.html`（CSS の `#stats` の行）
- Test: `nakasu-night/tests/car_look_check.py`（`hud` 節）

- [ ] **Step 1: 失敗するテストを書く（`hud` 節）**。幅390・360・320（高さ844）で、`S.money=4597000`・`S.followers=43580`・主人公をセダンに乗せて速さを出し（`c.v=12`）、数フレーム進める。
  - `左上の文字が重ならない（幅N）`：`#money` `#clock` `#fol` `#spd` の見えているものの `getClientRects()` が互いに重ならない（1px の余裕）。
  - `数字が途中で折り返さない`：各 span の `getClientRects().length===1`。
  - `枠からはみ出さない`：各 span の右端 ≤ `#hud` の右端 + 1。
- [ ] **Step 2:** `python3 tests/car_look_check.py hud` → 失敗。
- [ ] **Step 3: 実装**：`#stats` に `flex-wrap:wrap;column-gap:10px;row-gap:0`（`gap:10px` を置き換える）、`#stats>span{white-space:nowrap}`。
- [ ] **Step 4:** `python3 tests/car_look_check.py hud` → OK。
- [ ] **Step 5:** Commit。

### Task 6: 通しの確認・記録

**Files:**
- Modify: `nakasu-night/AGENTS.md`（履歴）、`nakasu-night/README.md`（テストの一覧があれば追記）

- [ ] **Step 1:** `python3 tests/car_look_check.py`（全部）と、今のテスト `car_rope_check.py`・`perf_check.py`・`perf2_check.py`・`combat_check.py`・`flows_check.py` を流して全部 OK。落ちたら直す（テストを弱めない）。
- [ ] **Step 2:** スマホの大きさ（390×844）で、3Dモデルの車・予備の車・左上の文字の絵を撮って見る。
- [ ] **Step 3:** AGENTS.md に 2026-12-20 の記録（原因の調べ・やったこと・`?diag=1` の使い方・テスト）。`__pycache__` を消す。
- [ ] **Step 4:** Commit・`claude/new-session-r83g9h` にプッシュ。オーナーに報告（公開するかを最後に聞く）。
