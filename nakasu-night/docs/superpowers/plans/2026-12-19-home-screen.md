# ホーム画面への追加のすすめ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** スマホのブラウザで初めて「はじめから」を押した人に一度だけホーム画面への追加をすすめ、アイコンから枠なしで開けるようにする。

**Architecture:** `web/index.html` に案内の画面と小さな仕組み `A2HS` を足し、「はじめから」を `A2HS.gate()` を通してから始める。Android 用にアプリの設定ファイル（`manifest.webmanifest`）とページを開くときだけ働く `sw.js`、iPhone 用に `apple-touch-icon` と meta を置く。iPhone には設定ファイルを渡さず（追加したときのアドレスを使わせるため）、案内のあいだだけアドレスに `?ref=` を付ける。

**Tech Stack:** 素の HTML/CSS/JS（three.js r128 のゲームの1ファイル）、Playwright（Python）でのテスト、アイコンは Playwright + Google Fonts で作る。

**Spec:** `nakasu-night/docs/superpowers/specs/2026-12-19-home-screen-design.md`

## Global Constraints

- ゲーム本体は `web/index.html` の1ファイルのまま。スマホ対応と `window.__G` のフックを保つ。
- JS の行の途中に `//` コメントを書かない（`/* */` を使う）。`*/` のすぐあとに `/*` を続けない。
- 古い版を手元に残す仕組み（キャッシュ）は入れない。更新はいままでどおりすぐ届く。
- 本人用の合言葉（`nakasu_token`）と引き継ぎコードをアドレス（URL）に入れない。
- 案内は自動では1回だけ（`localStorage` の `nakasu_a2hs`）。パソコン・ホーム画面から開いたとき・`?autostart` では出さない。
- 文言は日本語。名前は「仁義 中洲ナイト」（ホーム画面の表示名は「中洲ナイト」）。
- テストは `nakasu-night/` で `python3 -m http.server 8123` を起動してから。URL は `http://localhost:8123/web/index.html`。

## Review Focus

- 小さいスマホ（320×568）で案内のパネルが画面からはみ出す → パネルの中がスクロールでき、ボタンが押せる（Task 2 のテストで確かめる）。
- 「はじめから」を続けて2回押す → 案内が開いているあいだは2回目を無視し、ゲームが二重に始まらない（Task 2）。
- `localStorage` が使えない（プライベートモードなど）→ 例外を出さず、そのページを開いているあいだは1回だけ出す（Task 2）。
- 電波がないときにアイコンから開く → 真っ白ではなく「電波がつながっていません」の画面、つながれば普通に開ける（Task 1）。
- iPhone 実機で、追加したアイコンのアドレスに `?ref=` が残るか → ここでは確かめられない。公開後にオーナーの iPhone で確かめてもらう（報告に書く）。

---

### Task 1: アイコン・設定ファイル・電波なしの画面

**Files:**
- Create: `nakasu-night/tools/icons/make_icons.py`
- Create: `nakasu-night/web/icons/icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`（180×180）
- Create: `nakasu-night/web/manifest.webmanifest`
- Create: `nakasu-night/web/sw.js`
- Modify: `nakasu-night/web/index.html`（`<head>` の meta と、iPhone 以外に設定ファイルの link を足す小さなスクリプト、`sw.js` の登録）
- Modify: `nakasu-night/web/_headers`
- Test: `nakasu-night/tests/home_screen_check.py`

**Interfaces:**
- Produces: `IS_IOS`（`index.html` の `<head>` のスクリプトで `window.__IS_IOS` として置く。iPhone・iPad・iPod か、`Macintosh` で `maxTouchPoints>1`）。Task 2 はこれを使う。
- Produces: テストの土台 `boot(b, dev, url_q='', init_js='')`（`dev` は Playwright の端末名か `None`=パソコン）と `check(name, cond, info)`。Task 2 も同じファイルに足す。

- [ ] **Step 1: テストを書く**（`tests/home_screen_check.py`。いまの `room_foes_check.py` と同じ書き方：`check()` で OK/NG を出し、最後に件数と、NG があれば終了コード 1）
  - `設定ファイル（Android）`：Pixel 7 で `link[rel=manifest]` があり、中身が `name=='仁義 中洲ナイト'`、`short_name=='中洲ナイト'`、`display=='fullscreen'`、`background_color=='#07081a'`、`icons` に 192x192・512x512・`purpose` が `maskable` の 512x512。
  - `アイコンの絵の大きさ`：設定ファイルの各アイコンと `apple-touch-icon` を `Image` で読み、`naturalWidth` がそれぞれ 192・512・512・180。
  - `iPhone には設定ファイルを渡さない`：iPhone 13 で `link[rel=manifest]` が無く、`link[rel=apple-touch-icon]` と `meta[name=apple-mobile-web-app-capable][content=yes]` と `meta[name=apple-mobile-web-app-title][content=中洲ナイト]` がある。
  - `Chrome の追加の条件`：パソコンの Chromium で `sw.js` が動き出したあと、CDP `Page.getInstallabilityErrors` の `installabilityErrors` が空。
  - `電波なし`：`sw.js` がページを受け持ったあと `context.set_offline(True)` で再読み込み → 本文に「電波がつながっていません」。`set_offline(False)` で再読み込み → `#bNew` がある。
- [ ] **Step 2: テストを流して落ちることを確かめる**
  Run: `cd nakasu-night && python3 tests/home_screen_check.py`
  Expected: 上の5つが NG
- [ ] **Step 3: アイコンを作る `make_icons.py`**：1枚の HTML（背景 `#07081a` から少し明るい藍への放射グラデーション、「仁義」を Dela Gothic One・白・ネオン桃 `#ff3d8b` の光、下に小さく「中洲ナイト」を提灯の橙 `#ffb238`）を Playwright で撮る。`maskable` は文字を中央 80% の円に収める。`apple-touch-icon` は透明なし。
- [ ] **Step 4: `manifest.webmanifest`**：`id`/`start_url`/`scope` は `./`、`lang: ja`、`theme_color` と `background_color` は `#07081a`、上の4つの値とアイコン。
- [ ] **Step 5: `sw.js`**：`install` で `skipWaiting`、`activate` で `navigationPreload` を有効にして `clients.claim`。`fetch` は `request.mode==='navigate'` のときだけ `respondWith`（`preloadResponse` か `fetch`、失敗したら電波なしの HTML。見出し「電波がつながっていません」、本文「つながってから、もう一度開いてください。」、ボタン「もう一度」で再読み込み）。それ以外の通信には触らない（何も返さない）。
- [ ] **Step 6: `index.html` の `<head>`**：上の meta 3つ（`apple-mobile-web-app-capable`、`mobile-web-app-capable`、`apple-mobile-web-app-title`）、`apple-mobile-web-app-status-bar-style` は `black`、`<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">`。小さなスクリプトで `window.__IS_IOS` を決め、iPhone でなければ `<link rel="manifest" href="manifest.webmanifest">` を足す。読み込みが終わったら `navigator.serviceWorker.register('sw.js')`（失敗は無視）。
- [ ] **Step 7: `_headers`**：`/sw.js` と `/manifest.webmanifest` は `Cache-Control: no-cache`、`/icons/*` は `public, max-age=86400`。
- [ ] **Step 8: テストを流して通ることを確かめる**（Expected: 5つ OK、ページのエラーなし）
- [ ] **Step 9: コミット**（`git add` は上のファイルだけ。メッセージは日本語）

### Task 2: 案内の画面と「はじめから」の前の一度だけの案内

**Files:**
- Modify: `nakasu-night/web/index.html`（CSS、タイトル画面のボタン `#bA2hs`、案内の画面 `#a2hs`、`A2HS` の仕組み、`$('bNew').onclick`、`window.__G` に `A2HS`）
- Test: `nakasu-night/tests/home_screen_check.py`

**Interfaces:**
- Consumes: `window.__IS_IOS`（Task 1）、`Ref.pending`・`Net.me`（`ref`・`transferCode`）・`lsGet`/`lsSet`・`load()`・`begin()`（いまのコード）
- Produces: `A2HS` オブジェクト（`Ref` の定義のあとに置く）
  - `A2HS.env()` → `{ios, android, inapp, standalone, mobile}`（`inapp` は `''`・`'line'`・`'other'`）
  - `A2HS.kind()` → `'android-prompt' | 'android-steps' | 'ios' | 'inapp-line' | 'inapp-android' | 'inapp-ios'`
  - `A2HS.can()` → スマホで、ホーム画面から開いておらず、追加済みでない
  - `A2HS.gate(next)` → 出すべきなら案内を開いて `next` を「このまま始める」に回す、そうでなければすぐ `next()`
  - `A2HS.open(from)`（`'start'` か `'title'`）、`A2HS.close()`、`A2HS.bip`（Chrome の合図のイベント）
  - DOM：`#a2hs`（`data-kind` に `kind()`）、`#a2hsAdd`（Android でボタン一つ）、`#a2hsOpen`（`<a>`。アプリ内ブラウザから外で開く）、`#a2hsGo`（このまま始める／閉じる）、`#a2hsCode`（引き継ぎコードの欄）、タイトル画面 `#bA2hs`「📲 ホーム画面に追加」

- [ ] **Step 1: テストを足す**（Task 1 と同じファイル）
  - `パソコン：案内を出さずに始まる`：`#bNew` → `__G.mode==='play'`、`#a2hs` と `#bA2hs` が見えない
  - `Android：初めての「はじめから」で案内（手順）`：Pixel 7 → `#a2hs` が見える、`data-kind=='android-steps'`、`#bA2hs` が見える
  - `Android：「このまま始める」で始まる`：`#a2hsGo` → `mode==='play'`
  - `Android：2回目は出ない`：同じ端末で開き直して `#bNew` → すぐ `play`、`#a2hs` は見えない
  - `Android：合図が来ていればボタン一つ`：新しい端末で `beforeinstallprompt` のイベント（`prompt()` で `window.__prompted=1`、`userChoice` は `{outcome:'accepted'}`）を送ってから `#bNew` → `data-kind=='android-prompt'`、`#a2hsAdd` → `__prompted==1` かつ `mode==='play'`
  - `iPhone：手順と紹介コード付きのアドレス`：iPhone 13 を `?ref=TESTREF` で開く → `#bNew` → `data-kind=='ios'`、`location.search` に `ref=TESTREF`。`#a2hsGo` → `location.search` に `ref=` が無い、`mode==='play'`
  - `iPhone：途中まで遊んだ人には引き継ぎコード`：セーブあり、`__G.Net.me={transferCode:'ABCD-EFGH-IJKL'}` にして `#bA2hs` → `#a2hsCode` に `ABCD-EFGH-IJKL`。`#a2hsGo` の文字は「閉じる」
  - `ホーム画面から開いたとき：出さない`：`matchMedia('(display-mode: fullscreen)')` が当たるようにした Pixel 7 → `#bA2hs` が見えない、`#bNew` → すぐ `play`
  - `?autostart：出さない`：Pixel 7 を `?autostart=1` → `play`、`#a2hs` は見えない
  - `スレッズの中（iPhone）`：iPhone の UA の末尾に ` Barcelona 289.0.0.18.111` → `data-kind=='inapp-ios'`
  - `LINE の中`：iPhone の UA の末尾に ` Line/14.20.0` と `?ref=TESTREF` → `data-kind=='inapp-line'`、`#a2hsOpen` の `href` に `openExternalBrowser=1` と `ref=TESTREF`
  - `Instagram の中（Android）`：Pixel 7 の UA の末尾に ` Instagram 300.0.0.0` → `data-kind=='inapp-android'`、`#a2hsOpen` の `href` が `intent://` で始まり、`package=com.android.chrome` と `S.browser_fallback_url=` を含む
  - `2回押しても二重に始まらない`：Pixel 7 で `#bNew` を2回 → 案内が1つ、`#a2hsGo` 後に `begin` が1回（`__G.A2HS.started` の数え）
  - `小さい画面`：320×568 の Android で案内を開き、`#a2hsGo` がパネルの中をスクロールすれば見える（`scrollIntoView` 後に画面内）。`SHOTS` を付けたら `home_screen_*.png` を撮る
  - `localStorage が使えない`：`Storage.prototype.setItem`/`getItem` が例外を投げるようにした Pixel 7 → `#bNew` で案内が出る、`#a2hsGo` で始まる、ページのエラーなし
- [ ] **Step 2: テストを流して落ちることを確かめる**（Expected: 新しい項目が NG）
- [ ] **Step 3: タイトル画面のボタンと案内の画面（HTML・CSS）**：`#bA2hs` は `#bXfer2` と同じ小さいボタンの見た目で、`#bXfer2` の上に置く（最初は `display:none`）。`#a2hs` は `.ov` と `.panel`（`z-index:37`、背景 `rgba(0,0,0,.72)`）。文言は次のとおり（種類ごとに出し分ける）：
  - 見出し「ホーム画面に追加しよう」、本文「追加すると、次からはホーム画面のアイコンをタップするだけで遊べます。リンクを探す必要はありません（無料・インストール不要）。」
  - `android-prompt`：ボタン「ホーム画面に追加する」
  - `android-steps`：「① 画面右上の ︙（メニュー）をタップ」「② 『ホーム画面に追加』か『アプリをインストール』を選ぶ」「③ 『追加』（『インストール』）をタップ」
  - `ios`：「① 共有ボタン（四角から上向きの矢印。画面の下か上にあります。見当たらないときは『…』の中）をタップ」「② 『ホーム画面に追加』を選ぶ（見当たらないときは下へスクロール）」「③ 右上の『追加』をタップ」、注意「追加したら、ホーム画面の『中洲ナイト』のアイコンから始めてください。Safariで遊んだ分は、アイコンのほうには引き継がれません。」共有ボタンの絵は小さな SVG
  - `ios` でセーブがあるとき：注意を「アイコンから開くと最初からになります。続きを遊ぶには、アイコンから開いてタイトル画面の『機種変更（引き継ぎ）』にこのコードを入れてください（使うと、Safariのほうでは遊べなくなります）。」にして `#a2hsCode` にコード。`Net.me` が無いときは「通信がつながると、ここに引き継ぎコードが出ます」
  - `inapp-*`：「いま開いているのはアプリの中のブラウザなので、ホーム画面に追加できません。」と、`inapp-ios` は「右上（または右下）の『…』から『Safariで開く』（『ブラウザで開く』）を選び、開いたページでもう一度『はじめから』を押してください。」、`inapp-line` はボタン「ブラウザで開く」、`inapp-android` はボタン「Chromeで開く」
  - 下のボタン `#a2hsGo`：`from==='start'` は「このまま始める」、`'title'` は「閉じる」
- [ ] **Step 4: `A2HS` の仕組み**：
  - 判定：UA に `iPhone|iPad|iPod` か `window.__IS_IOS` → `ios`、`Android` → `android`。アプリ内ブラウザは `/\bLine\//i` → `'line'`、`/Barcelona|Instagram|FBAN|FBAV|FB_IAB|FBIOS|BytedanceWebview|musical_ly|TikTok|Twitter/i` → `'other'`。ホーム画面から：`display-mode` が `standalone` か `fullscreen`、または `navigator.standalone`。
  - `beforeinstallprompt` は `preventDefault()` して `A2HS.bip` に取っておき、タイトル画面のボタンを更新。`appinstalled` で `nakasu_a2hs` を `'installed'` にしてボタンを隠す。
  - 開いているあいだ（`ios`・`inapp-*`）、紹介コード（`Net.me&&Net.me.ref` か `Ref.pending`）があってアドレスに `ref` が無ければ、元のアドレスを覚えて `history.replaceState` で `ref=コード` を足す。`close()` で元に戻す。
  - `#a2hsOpen` の `href`：LINE は今のアドレス（`ref` 付き）に `openExternalBrowser=1` を足したもの。Android は `intent://<host><path><search>#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=<encodeURIComponent(https のアドレス)>;end`。
  - 読み込み時に `openExternalBrowser` をアドレスから消す（`Ref.fromUrl` と同じやり方）。
  - `gate(next)`：開いていれば何もしない（2回押し）。`can()` で、`nakasu_a2hs` が無く、このページでまだ出していなければ、`nakasu_a2hs='shown'` にして `open('start')`、`#a2hsGo` で `close()` のあと `next()`。それ以外はすぐ `next()`。`#a2hsAdd` は `bip.prompt()` → `userChoice` を待つ（失敗も含めて）→ `close()` → `next()`。
  - テスト用に `A2HS.started`（`gate` から `next` を呼んだ回数）。
- [ ] **Step 5: つなぐ**：`$('bNew').onclick=()=>A2HS.gate(()=>begin(null));`、`$('bA2hs').onclick=()=>A2HS.open('title')`、タイトル画面が出たとき（読み込み完了時）と合図が来たときに `#bA2hs` の表示を `A2HS.can()` に合わせる。`?autostart` はいままでどおり `begin(null)` を直接呼ぶ。`window.__G` に `A2HS` を足す。
- [ ] **Step 6: テストを流して通ることを確かめる**（Expected: 全部 OK、ページのエラーなし）。`SHOTS=1` でスクリーンショット（Android・iPhone・アプリ内・小さい画面）を撮って目で見る。
- [ ] **Step 7: コミット**

### Task 3: いまのテストを流す・記録・保存

**Files:**
- Modify: `nakasu-night/AGENTS.md`（フォルダ構成に `web/icons/`・`web/manifest.webmanifest`・`web/sw.js`・`tools/icons/`、テスト一覧に `home_screen_check.py`、経緯に今回の記録）

- [ ] **Step 1: いまのテストを流す**：`flows_check.py`（画面と流れ）・`full_playthrough.py` の最初の部分・`perf_check.py`。Expected: 前と同じ結果（「はじめから」から始めるテストが案内で止まっていないか。止まるならテストの端末はパソコンなので出ないはず。出たら原因を調べる）。
- [ ] **Step 2: AGENTS.md に記録**（日本語。何を・なぜ・iPhone 実機は未確認で公開後にオーナーに見てもらうこと）
- [ ] **Step 3: コミットして作業用ブランチ `claude/new-session-r83g9h` に push**（公開用ブランチには push しない）
