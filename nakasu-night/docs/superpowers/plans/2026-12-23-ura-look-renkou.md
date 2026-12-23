# 裏ストーリー：宗七の服・芦塚刑事の顔・連行の場面 作業手順

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 宗七をタンクトップとグレーのスウェットに、芦塚刑事を主人公と見分けられる顔と灰色の背広にし、「裏ストーリーへ進む」のあとに連行の場面を足す。広告2本を撮り直す。

**Architecture:** すべて `web/index.html` の中。服は `topTex` に `tank` の塗り分け（骨の重みから作る上着の絵の地図）を足す。顔は `faceFor` の芦塚用の顔 `FACE_ASHI`。連行は `jailStart` の保存のあと、取調室の前に `uraRenkou(spot)` を呼ぶ。手錠の形は `animRig` に `e.cuff` の時の `cuffPose`。

**Tech Stack:** three.js（ゲーム内）、Playwright（tests/ura_check.py）、ffmpeg（広告）

**Spec:** `docs/superpowers/specs/2026-12-23-ura-look-renkou-design.md`

## Global Constraints
- 1つのファイル `web/index.html`。スマホ対応と `__G` のフックを残す。新しい JS の行の途中に `//` を書かない（`/* */`）。`*/` のすぐあとに `/*` を書かない。
- セリフ・章の順番・値段・敵の数は変えない（連行の「乗れ。」だけ足す）。見送り（¥500）を選んだ人には連行を出さない。
- 警官は味方。乱暴な扱い・血は出さない。
- 公開は `claude/gta6-yakuza-mobile-game-yoz8wt` へ（オーナー承認済み「公開してよい」）。作業は `claude/new-session-r83g9h`。
- 広告は AI の生成なし。言葉の決まり（`check.py words` の URA_BAN）を守る。

## Review Focus
- 連行の途中でゲームを閉じて開き直す → 留置場から始まる（S.ura は場面の前に保存）。
- 車に乗ったまま逮捕された時も、連行では歩いている（P.car なし）。
- 連行のあと、主人公の手錠の形・見えない状態・覆面パトカーが残らない（取調室で普通に立つ）。
- 見送り（¥500）・予備で見送った時は連行が出ず、街に戻る。
- 宗七の新しい服の絵が、ほかの人（背広の人・通行人）の上着の絵を変えない（キャッシュのキーが別）。

---

### Task 1: 宗七のタンクトップとスウェット
**Files:** Modify `web/index.html`（`rigLook0` の soushichi、`topTex`、`makeRigged0`）／Test `tests/ura_check.py`（新しい区分 `look`）
- [ ] Step 1：`t_look` を書く。宗七の上着の絵で、腕の骨の部分の色が肌の色に近く（宗七の肌 [170,120,92] から各色±40）、胴の部分が明るい白（R,G,B すべて 200 以上）、ズボンの色が灰色（R≈G≈B、120〜170）。背広の人（suit）の上着の絵は変わらない。
- [ ] Step 2：`python3 tests/ura_check.py look` → NG を確かめる。
- [ ] Step 3：`soushichi` の色を tank:1・p:0x8c8c88 にし、`topTex` に tank の塗り分けを足す（地図は上着の形の骨の重みから1回だけ作る）。
- [ ] Step 4：`look` → OK。スクショで見る。
- [ ] Step 5：コミット。

### Task 2: 芦塚刑事の顔と背広
- [ ] Step 1：`t_look` に足す：`faceFor('keiji')` が `ashi`（髪 buzz・灰色）で、主人公の顔と髪型も髪の色も違い、瀬尾弁護士・宗七と同じ顔でない。背広（j）が明るい灰色（各色 0x70 以上）。
- [ ] Step 2：NG を確かめる。
- [ ] Step 3：`FACE_ASHI` を足し、`keiji` の色を変える。
- [ ] Step 4：OK。スクショで見る。コミット。

### Task 3: 連行の場面
- [ ] Step 1：`t_renkou` を書く。選ぶ画面で「進む」→ 連行の間に：S.ura.jail が保存済み、主人公は手錠の形（P.cuff）で車に乗っていない、覆面パトカー3台に回転灯、芦塚刑事が主人公から2m以内、セリフ「芦塚刑事：乗れ。」。そのあと走り去る車が10m以上動く。最後は留置場（JAILED）、P.cuff なし・P.g が見える・URA_CARS 0。見送りでは「乗れ。」が出ない（t_skip に足す）。連行の途中で読み直すと留置場から。
- [ ] Step 2：NG を確かめる。
- [ ] Step 3：`uraRenkou(sp)`・`cuffPose`・`arrest` で場所を `Ura.spot` に残す・`jailStart` から呼ぶ。
- [ ] Step 4：`renkou`・`arrest`・`skip`・`jail` → OK。スクショで見る。コミット。

### Task 4: 通しのテスト・記録・公開
- [ ] `python3 tests/ura_check.py`（全部）・`tests/flows_check.py`・`tests/people_check.py` を流す。
- [ ] AGENTS.md に記録。コミット・プッシュ。公開ブランチへ。本番で index.html が同じか確かめる。

### Task 5: 広告2本の撮り直し
- [ ] `ura_shots.py` に連行の撮影を足し、A・B を撮り直す。`build.py` に連行の場面を入れ、18〜24秒に収める。`check.py words`・`check.py video` OK。見直して、`ads/` に保存・記録・送る。
