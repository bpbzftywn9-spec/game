# 車道の歩行者・第十一部 第三章・暴走バイク Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 車道を歩く人を約1/10に、第十一部 第三章の敵を強く、第十一部 第二章の暴走バイクを派手な動き＋こだまする排気音に。

**Architecture:** すべて `web/index.html`（Three.js r128 の一つのファイル）。歩く人は行き先・湧き場所・道筋の車道判定で選び直す。第三章は敵ごとの `slots`（同時に詰める人数）と味方の `help`（手助けの割合）を足す。バイクは `c.stunt` の車だけ `driveNPC` で別の動き、エンジン音は Web Audio の2声＋ディレイのこだま。

**Tech Stack:** Three.js r128、Web Audio、Playwright（Python、仮想時間 `__step`）。

**Spec:** `docs/superpowers/specs/2026-12-21-road-peds-ch11-3-bikes-design.md`

## Global Constraints
- 一つのファイル `web/index.html` のまま。スマホ対応と `__G` の仕組みを保つ。
- 行の途中に `//` を書かない（`/* */` を使う）。`*/` のすぐ後に `/*` を書かない。
- 第三章：人数 8＋8 のまま、セリフ変更なし。体力 104→156、パンチ 11→14、同時に詰める人数 3、村上の攻撃間隔 2.2〜3.2秒。
- 歩く人：車道の上の割合 0.05 以下（今 0.218）、歩く人の数はほぼ同じ（1回の観測で平均 50人以上）。
- 鳴らすのは近い2台だけ。消音・遊んでいない画面では鳴らない。
- 暴走は迷惑な行為として描く。血や死の描写なし。
- テストは `nakasu-night/` で `python3 -m http.server 8123` を起動してから。`CHROME=/opt/pw-browsers/chromium`。
- コミットは日本語。終わったら `tests/__pycache__` を消す。

## Review Focus
1. 止めた（体力0の）バイクが傾いたまま・ウイリーのまま・音が鳴ったままにならない → Task 3・4 のテストに入れる。
2. 章をやめた・失敗したなどでバイクが消えたとき、音が止まる → Task 4 のテスト「バイクがいなくなると無音」。
3. 交差点の真ん中に主人公がいても、通行人がちゃんと湧く（人数が減りすぎない）→ Task 1 の人数チェック。
4. ストーリー通しテストの「体力0にして止める」流れが今まで通り進む → Task 5 で story_3_15 の第十一部（START=40 END=45）。
5. スマホの負担（煙の粒・音の声の数）→ Task 5 で perf_check・perf2_check。

---

### Task 1: 歩く人を車道から減らす

**Files:**
- Modify: `web/index.html`（`walkable` の近く、`aiPed`、`managePop`、町の初期配置、`window.__G`）
- Create: `tests/ped_bike_check.py`（`car_look_check` の `Game` を使い、`T.INIT` の SAVE を差し替えられるようにする）

**Interfaces:**
- Produces: `onRoad(x,z)→bool`（ROADS の四角の中）、`pedOK(x,z)→bool`（歩けて、車道なら 1/10 だけ true）、`pedWay(x0,z0,x1,z1)→bool`（道筋が車道を横切るなら 1/10 だけ true）。`__G.onRoad`。
- テストの `story(p,st)`：SAVE の `st` を指定してゲームを開き、黄色い「！」で章を始める（Task 2〜4 でも使う）。

- [ ] **Step 1: テスト `ped`**：ROADS の式をソースから読み取り `window.__RD` に入れ、40回（30フレーム×50ms おき）に type ped・倒れていない人を数える。`share=on/total<=0.05`、`total/40>=50`。
- [ ] **Step 2: 走らせて失敗を見る**：`python3 tests/ped_bike_check.py ped` → Expected: NG（share 約0.2）
- [ ] **Step 3: 実装**：`onRoad`・`pedOK`・`pedWay`（2mおきに onRoad を見る）。`aiPed` の行き先選びは試行 6→10回、条件を `pedOK(x,z)&&pedWay(e.x,e.z,x,z)` に。湧き場所：`linePoint` の結果が車道なら 9割捨てる、予備の `randPoint` は `pedOK` を使う（`managePop` と初期配置）。`__G` に `onRoad`。
- [ ] **Step 4: 走らせて通る**：Expected: OK 2/2
- [ ] **Step 5: コミット**

### Task 2: 第十一部 第三章を難しく

**Files:**
- Modify: `web/index.html`（`spawnActor`、`spawnFoes`、敵の詰め方の行、`ally`、`ST[11]` の第三章）
- Test: `tests/ped_bike_check.py ch3`

**Interfaces:**
- Consumes: Task 1 の `story(p,st)`。
- Produces: `spawnActor(...,{slots})` → `e.slots`；`spawnFoes` が `o.slots` を渡す；`ally(look,x,z,name,o)` の `o.help`（0〜1、既定1）。

- [ ] **Step 1: テスト `ch3`**：st=42 で始め、最初の8人が出たら
  - 全員 `maxhp==round(156*FOE.hp)`・`dmg==round(14*FOE.dmg)`・`slots==3`
  - 主人公を動かさず（体力は毎回戻す）6秒：主人公から `reach+.25` 以内の敵が同時に3人以上いる瞬間がある
  - 村上（`__G.ALLY[0]`）の攻撃（`atkT` の立ち上がり）の平均間隔が 2.0秒以上（15秒観測）
- [ ] **Step 2: 失敗を見る**：Expected: NG（104 系の体力、同時2人、間隔 約1.35秒）
- [ ] **Step 3: 実装**：`e.slots=o.slots||0`；詰める人数 `slot<(e.boss?3:(e.slots||2))`；`ally` の `cd=rand(1.1,1.6)/help`；第三章の2回の `brawl` を `foe(11,{name:'怒羅炎門',look:'blue',hp:156,dmg:14,slots:3})`、`ally('cop',q.x+2,q.z+1,'白バイ隊員 村上',{help:.5})`。
- [ ] **Step 4: 通る**：Expected: OK
- [ ] **Step 5: コミット**

### Task 3: 暴走バイクを派手な動きに

**Files:**
- Modify: `web/index.html`（`ST[11]` 第二章で `c.stunt=true`、`driveNPC`、車の更新の傾き・前輪上げの行）
- Test: `tests/ped_bike_check.py bike`

**Interfaces:**
- Consumes: `story(p,st)`。
- Produces: `c.stunt`（真のバイクだけ派手な動き）、`c.wh`（前輪上げの角度、0〜.45）、`c.sway`（蛇行のずれ）。

- [ ] **Step 1: テスト `bike`**：st=41 で始め、5台（`target&&kind==='moto'`）が出たら20秒観測：
  - 道の中心線からの横ずれの幅（最大−最小）が 3m を超えるバイクが3台以上
  - どれかの速さが 20 を超える
  - どれかの `g.rotation.x < -0.2`（ウイリー）
  - どれかの `|g.rotation.z| > 0.25`（傾き）
  - 1台の前12mの同じ車線に止まった車を置く → 3秒の最低速度 8 以上で、止まった車を追い越す
  - 1台の `hp=0` → 2秒後 `v<0.5`、`rotation.x==0`、`rotation.z==0`
- [ ] **Step 2: 失敗を見る**：Expected: NG（速さ17まで、傾き0、ウイリーなし、止まった車の後ろで止まる）
- [ ] **Step 3: 実装**：`c.stunt` の運転：車線 `c.lane + sin(S.t*周期+位相)*2.5 + よけるずれ`；前の物で減速せず横へよけ、最低速 12；ときどき 1〜1.5秒の急加速（目標 24）と後ろに白い煙 `burst`；ときどきウイリー（`c.wh` をなめらかに上げ下げ）。更新の行：stunt で運転中なら `rotation.z` を曲がる速さから、`rotation.x=-c.wh`；それ以外の NPC は 0。止めたら `c.stunt=false`。
- [ ] **Step 4: 通る**：Expected: OK
- [ ] **Step 5: コミット**

### Task 4: 排気音とこだま

**Files:**
- Modify: `web/index.html`（音のところに `BSND`・`bikeSndInit`・`updBikeSnd`、サイレンの更新の行の隣で呼ぶ、`__G.BSND`）
- Test: `tests/ped_bike_check.py snd`

**Interfaces:**
- Consumes: `c.stunt`（Task 3）。
- Produces: `BSND={v:[{car,g,f}×2],echo:{delay,fb}}`（`g`・`f` は目標の音量と高さ）、`updBikeSnd(dt)`。

- [ ] **Step 1: テスト `snd`**：st=41、`bMute` を2回押して音を有効に。
  - 5台を主人公から 6〜15m に集める → 鳴っている声（`g>0`）は2つ以下、いちばん近いバイクの声が `g>0.05`
  - こだま：`delay` 0.15〜0.3秒、`fb` 0.3〜0.45
  - 速さと高さ：同じ声の (v,f) を集めて、速いほど高い（相関が正）
  - 主人公を 150m 離す → すべて `g==0`
  - 消音 → すべて `g==0`
  - バイクを全部消す → すべて `g==0`
  - 1台 `hp=0`（止めた）→ その車に声がつかない
- [ ] **Step 2: 失敗を見る**：Expected: NG（`BSND` がない）
- [ ] **Step 3: 実装**：声＝のこぎり波＋半分の高さの矩形波 → 歪み（WaveShaper）→ ローパス → 音量。「ブォン」は低い周波数の揺れ（LFO）で音量を揺らす。空ぶかしは時々高さを一瞬上げる。こだまは Delay（約0.22秒）＋フィードバック（約0.38）＋ローパスで master へ。0.1秒ごとに近い2台（80m以内・`stunt`・運転中）に声を割り当て、音量は `(1-d/80)^2*0.35`。
- [ ] **Step 4: 通る**：Expected: OK
- [ ] **Step 5: コミット**

### Task 5: 通しのテスト・記録・保存
- [ ] `ped_bike_check.py`（全部）、`car_look_check.py`、`car_rope_check.py`、`perf_check.py`、`perf2_check.py`、`combat_check.py`、`flows_check.py`、`START=40 END=45 story_3_15.py`
- [ ] スクリーンショット（バイクのウイリー・傾き、第三章の囲まれ方）を確かめる
- [ ] `AGENTS.md` に 2026-12-21 の記録
- [ ] コミット・`claude/new-session-r83g9h` へプッシュ
