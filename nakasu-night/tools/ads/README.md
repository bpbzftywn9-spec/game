# 縦型広告動画の作り方（tools/ads）

ゲームの実際のプレイ画面と、第四部〜第十部の章の始めの動画（`web/cut/p*c*.mp4`）をつないで、縦型（1080×1920・30fps）の広告動画を作る。AIの生成は使わない（クレジットを使わない）。できた動画は `../../ads/` に置く（`web/` の外なので公開されない）。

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
4. 組み立てる：`python3 build.py story battle city`（`out/nakasu_ad_<名前>.mp4`）

## ファイル

| ファイル | 中身 |
|---|---|
| `cap.py` | 撮影のしくみ（時計を止める・HUDを隠す・セーブの中身・オートで戦う `FIGHT`） |
| `shots.py` | 撮るショットの一覧（場所・向き・動き・コマ数・HUDの有無） |
| `overlays.py` | 文字の絵（コピー・場所の名前・終わりの画面・右上の「実際のプレイ画面」「ゲーム内ムービー」） |
| `build.py` | 3本の構成（`AD`：場面の順番・長さ・文字・曲）と ffmpeg での組み立て |
