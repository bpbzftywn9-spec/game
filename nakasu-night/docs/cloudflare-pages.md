# Web版を Cloudflare Pages で公開する手順

公開するのは `nakasu-night/web/` フォルダだけです（約48MB。BGM 12曲で約23MB。いちばん大きいファイルでも約2.6MB）。BGMは場面に入ったときに少しずつ読み込むので、最初の読み込みは重くなりません。
ビルドは不要で、静的ファイルをそのまま配信します。

## 費用
- Cloudflare Pages の無料プランで公開できます（転送量の上限なし、商用利用可、1ファイル25MBまで）。
- 独自ドメイン（例：`nakasu-night.jp`）を使う場合だけ、ドメイン代が年に数千円かかります。使わなければ `nakasu-night.pages.dev` のようなURLになります。

## 準備済みのもの
| ファイル | 内容 |
|---|---|
| `web/lib/three/` | three.js r128 を同梱（CDNに頼らない。MITライセンスの文書も同梱） |
| `web/models/*.glb` | 人物モデルを base64入りJSON から元の `.glb` に戻した（約0.75MB軽くなった） |
| `web/_headers` | ゲーム本体は毎回更新を確認し、素材は1日キャッシュ。基本的なセキュリティヘッダー |
| `wrangler.toml` | プロジェクト名 `nakasu-night`、公開フォルダ `web` |

外部から読み込むのは Google Fonts（Dela Gothic One、看板用の Noto Sans JP / Noto Serif JP）と、決済サーバー（Render）です。広告を有効にすると Google AdSense も読み込みます。

## 公開の手順（どちらか一方）

### A. GitHub と連携する（おすすめ：プッシュするたびに自動で更新される）
1. Cloudflare のアカウントを作り、ダッシュボードで **Workers & Pages → 作成 → Pages → Git に接続** を選ぶ。
2. GitHub と連携して、このリポジトリを選ぶ。
3. ビルドの設定：
   - 本番ブランチ：`claude/gta6-yakuza-mobile-game-yoz8wt`（このリポジトリの既定ブランチ。決済サーバーの Render もこのブランチを使う）
   - フレームワーク：なし
   - ビルドコマンド：空欄
   - ビルド出力ディレクトリ：`web`
   - ルートディレクトリ（詳細設定）：`nakasu-night`
4. 「保存してデプロイ」。数分で `https://nakasu-night.pages.dev`（名前が使われていれば別の名前）が発行される。

※ このリポジトリには「仁義サンシャイン」も入っています。ルートディレクトリを `nakasu-night` にすれば、中洲ナイトだけが公開されます。
※ 本番以外のブランチにプッシュすると、プレビュー用のURLが別に作られます。不要なら Pages の設定で、プレビューのデプロイを止められます。

### B. 手元のパソコンからアップロードする
```bash
cd nakasu-night
npx wrangler@4 login     # ブラウザで Cloudflare にサインイン
npm run deploy           # = wrangler pages deploy（wrangler.toml の設定で web/ を公開）
```
初回はプロジェクトの作成を聞かれるので、本番ブランチ名を答えます。

## 課金を有効にする（決済サーバーは「仁義サンシャイン」と共用）
1. Cloudflare Pages のURLが決まったら、Render の環境変数 `NAKASU_URL` に入れる（例 `https://nakasu-night.pages.dev/`。最後の `/` まで）。
2. `web/index.html` の `NAKASU_API_URL` には、Render のサーバー `https://jingi-sunshine.onrender.com` を入れてある（2026年11月29日）。手元（localhost）では本番のサーバーにつながない（`?api=` で指定したときだけ）。
3. `https://jingi-sunshine.onrender.com/api/health` で `"nakasuSalesOpen":true` になれば販売が始まる。
4. 詳しくはリポジトリ直下の `DEPLOY.md`「7. 仁義 中洲ナイトの販売もこのサーバーで行う」。

`NAKASU_URL` が未設定のあいだ、課金アイテムは「準備中」と表示され、買えない（ゲームはそのまま遊べる）。

## 広告を有効にする（Google AdSense の H5 ゲーム広告）
広告の仕組みはゲームに入っている。`web/index.html` の `ADSENSE_CLIENT` が空のあいだは、広告は出ない。
1. **独自ドメイン**を用意して、Cloudflare Pages につなぐ（AdSense は自分のドメインのサイトで申し込むため）。→ 2026年11月29日、オーナーが **nakasu-night.com** を Cloudflare で買ってつないだ。旧アドレス `nakasu-night.pages.dev` で開くと、`index.html` の先頭のスクリプトが新しいドメインへ移す（セーブなどを引き継ぐ）。Render の `NAKASU_URL` は `https://nakasu-night.com/`、`CORS_ORIGINS` は `https://nakasu-night.pages.dev`。
2. オーナーが Google AdSense に申し込み、サイト（独自ドメイン）の審査を受ける。通ったら、H5 ゲーム広告（H5 Games Ads）の申し込みフォームも出す。H5 ゲーム広告は申し込み制で、承認は保証されない。
3. AdSense の「サイト運営者 ID」は `ca-pub-5137024824015020`（2026年11月29日、日本で申し込み）。サイトの確認用の meta（`index.html`・`about.html`）と `web/ads.txt` は入れてある。H5 ゲーム広告が承認されたら `ADSENSE_CLIENT` に入れる（それまで広告は出ず、「広告なし」も売らない）。
4. AdSense の「プライバシーとメッセージ」で、ヨーロッパ（EEA・英国・スイス）の利用者向けの同意メッセージを有効にする（無料。Google の決まり）。
5. `?adtest=1` を付けて開くと Google のテスト広告で確認できる（`?adtest=0` で戻る）。広告の出し方は `docs/premium.md` の「広告」。

## 公開した後に確認すること
- [ ] スマホ（iPhone・Android）の縦画面・横画面でタイトルから第一章まで遊べる
- [ ] カットシーンの動画（序章 v0）が再生される
- [ ] セーブして再読み込みすると続きから遊べる
- [ ] BAR YAHMAN の店内に「お酒は20歳になってから」とフィクションの表示が出ている
- [ ] テスト決済で、服装を1つとお酒を1杯買って、受け取れる
- [ ] 引き継ぎコードで、別の端末にセーブと購入アイテムが移る

## 公開前の確認（2026年11月24日、オーナーが全て確認済み）
- [x] Higgsfield で作った画像・動画の商用利用の条件（契約しているプラン）
- [x] 人物モデルの元データ（readyplayer.me のサンプル、Mixamo の Michelle）の利用条件
- [x] BAR YAHMAN の店舗情報とSNSのリンクが正しいか（店と確認）
- [x] セリフの「県警」：コンセプト変更（11月24日）でセリフから無くなった。警察は敵として描かない
