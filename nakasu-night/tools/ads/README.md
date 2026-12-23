# 縦型広告動画の作り方（tools/ads）

ゲームの実際のプレイ画面と、章の始めの動画（`web/cut/p*c*.mp4`）をつないで、縦型（1080×1920・30fps）の広告動画を作る。AIの生成は使わない（クレジットを使わない）。できた動画は `../../ads/` に置く（`web/` の外なので公開されない）。

## 必要なもの

- Python 3 と Playwright（Chromium）、Pillow、ffmpeg 6 以上
- 文字の書体は Google Fonts（Dela Gothic One・Noto Sans JP）から読む

## 手順（このフォルダで実行する）

1. ゲームを手元で動かす：`nakasu-night/` で `python3 -m http.server 8123`（`cap.py` は `http://localhost:8123/web/index.html` を開く）
2. プレイ画面を1コマずつ撮る：`CHROME=/path/to/chromium python3 shots.py hi 2.6666667 gate yatai fighthud fighthud2 fight tenjin car ohori chika`
   - 画面は 405×720 で開き、拡大率 8/3 で 1080×1920 のコマ（`hi/<ショット名>/f0000.jpg`〜）にする
   - 時計を止めて 1コマずつ（1/30秒）進めるので、遅い機械でもなめらかになる
   - 撮るたびに少し違う絵になる（通行人・車・敵の動きが毎回変わる）。つなぐコマの範囲は `build.py` の `AD` で決めているので、撮り直したら絵を見て合わせる
3. 文字の絵を作る：`python3 overlays.py`（`ov/*.png`。引数なしで全部と文字の後ろの暗いぼかし `shade_top.png`）
4. 組み立てる：`python3 build.py story battle city`、第十部〜第十三部の3本は `python3 build.py raid gang framed`（`out/nakasu_ad_<名前>.mp4`）
5. 確かめる：`python3 check.py words`（広告に出さない言葉がないか）、`python3 check.py video out/*.mp4`（1080×1920・30fps・H.264/AAC・18〜24秒・約 −14 LUFS）

## 作った広告

| 名前 | 日付 | 中身 | 使うショット |
|---|---|---|---|
| `story`・`battle`・`city` | 2026年12月18日 | ストーリー編・バトル編・街編（第四部〜第十部の動画） | `gate yatai fighthud fighthud2 fight tenjin car ohori chika` |
| `raid`・`gang`・`framed` | 2026年12月20日 | 組織を叩け編（第十部・第十二部）・カラーギャング編（第十一部）・濡れ衣編（第十三部） | `fightblue fightblue2 fightsuit carport rainwalk fightrain` |
| `arrest`・`escape` | 2026年12月22日（12月23日に撮り直し） | 裏ストーリー「留置場の二十日」の逮捕編・脱出編（すべて実際のプレイ画面。入る条件はぼかす）。12月23日：宗七のタンクトップとスウェット・芦塚刑事の新しい顔と灰色の背広で撮り直し、連行の場面を足した | `ura_shots.py` の A・B・K・O・R（下） |

第十部〜第十三部の3本の撮影：`CHROME=… python3 shots.py hi 2.6666667 fightblue fightblue2 fightsuit carport rainwalk fightrain`（1コマ数秒かかるので、2〜3個ずつ別々に同時に流すと早い）。

裏ストーリーの2本の撮影：`CHROME=… python3 ura_shots.py hi A`（街→逮捕→連行〔`ura_renkou`・`ura_nore`・`ura_drive`〕→取調室→留置室→一の箱→メモ）、`… hi B`（面会室→点呼→十の箱→釈放）。逮捕と留置場の場面は `setTimeout`・`setInterval` で進むので、撮影のあいだはタイマーも仮の時間で進める（ゲームは変えない）。撮る前に場面がそろっているかを確かめ、違えば NG で止まる。`DRY=1` で写真を撮らずに流れだけ確かめられる。広告に使ったのは、A・B のあとに `K`（からくり箱を下へずらして大きく撮り直す）・`O`（釈放を前から撮り直す）・`R`（覆面パトカーの輪を天神の広場で真上から撮り直す）で撮り直したもの。`K`・`O`・`R` は別のフォルダに撮り、`hi/` の同じ名前のフォルダと入れ替えた。`R` は逮捕のコマ（`ura_arrest`）も撮るが、通行人が多いので使わない（広告の逮捕は A の中洲のコマ）。`R` からは `ura_ring` だけを移す。選ぶ画面（¥500）と「警官百人は」のセリフは撮らない。

## ファイル

| ファイル | 中身 |
|---|---|
| `cap.py` | 撮影のしくみ（時計を止める・HUDを隠す・セーブの中身・オートで戦う `FIGHT`） |
| `shots.py` | 撮るショットの一覧（場所・向き・動き・コマ数・HUDの有無） |
| `overlays.py` | 文字の絵（コピー・場所の名前・終わりの画面・右上の「実際のプレイ画面」「ゲーム内ムービー」） |
| `check.py` | 広告の確かめ（言葉の決まり・動画の形式と音量） |
| `build.py` | 8本の構成（`AD`：場面の順番・長さ・文字・曲）と ffmpeg での組み立て |
| `ura_shots.py` | 裏ストーリーの場面の撮影（仮の時間のタイマー・からくり箱の8/3倍の絵・場面の確かめ） |

12月23日の撮り直し：A・B を別のフォルダに撮り、新しい見た目の人が映る `ura_arrest`・`ura_tori`・`ura_cell`・`ura_memo`・`ura_tenko`・`ura_final`・`ura_men`・`ura_zenbu` と、連行の `ura_renkou`・`ura_nore`・`ura_drive` を `hi/` へ移した（前のものは `hi/_old_1222/`）。`ura_walk`・`ura_ring`（R）・`ura_box1`・`ura_box10`（K）・`ura_out`（O）は前のまま（新しい見た目の人は映らない）。逮捕編は 23.9秒、脱出編は 23.2秒（18〜24秒に収めるため、逮捕編は輪・逮捕・題名・一の箱を少し短くした）。
