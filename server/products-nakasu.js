'use strict';
// 仁義 中洲ナイト の有料アイテム（日本円・税込）。基本はアイテムを直接売る（カジノのチップだけは例外。下の CASINO を参照）。
// id は nakasu-night/web/index.html の PREM と同じ。items.own＝買い切り（服装・武器・車・アクセサリー）、items.drink＝1杯ごとの酒代。
const own = (id, name, desc, price) => ({ id, name, desc, price, items: { own: id } });
const drink = (id, name, desc, price) => ({ id, name, desc, price, items: { drink: id } });
// みんなに奢る（店の客の人数で金額が変わる）。ゲーム内のお金で奢れるのは1日3回までで、4回目からはこの課金になる（2026年11月30日から）。
// 金額＝1人あたりの値段×人数×0.9（100円単位に丸める）。ゲームの index.html の VENUES.per と treatCost と同じ計算にすること。
// price は1人あたりの値段（一覧の表示用）。実際の請求額は server.js の orderPrice が人数から計算する。
const treat = (id, venue, name, per, maxQty) => ({ id, name, desc: 'ゲーム内の飲食（店の客みんなに1杯ずつ・1回分）', price: per, perPerson: per, maxQty,
  priceText: `1人あたり¥${per.toLocaleString()}×人数×0.9`, items: { treat: venue } });
// 組の金庫（2026年12月1日、オーナーの指示書 nakasu-night/docs/iap-spec.md・フェーズ4）。items.kinko＝商品ID。
// 権利の正本はサーバー：server.js の kinkoState が支払い済みの注文（全額返金されたものを除く）から計算する。
// タクシー回数券は購入日から6か月で期限切れ（オーナーの決定。前払式支払手段の適用除外の形にするため）。自分のバーは最大5店、屋台は最大7軒。
const kin = (id, name, desc, price) => ({ id, name, desc, price, kinko: true, items: { kinko: id } });
// カジノ LUNA（2026年12月12日、オーナーの指示「中洲ナイトのゲームを遊んでる途中にカジノ施設に入ってプレイする流れに切り替えて」
// ／「チップを売って換金できるのはゲーム内のお金にする」）。もとは単体ページ「バーチャル バカラ」の商品（id はそのまま）。
// チップはカジノの両替所でゲーム内のお金と1枚＝1円で替えられる。現実のお金・景品には換えられず、譲渡もできない。購入日から180日で期限切れ。
// 販売は CASINO_CHIPS_APPROVED=1 のときだけ（Stripe の確認のあと、オーナーが設定する）。見た目の品は買い切り（勝ち負けに影響しない）。価格・枚数は仮。
const chips = (id, n, price) => ({ id, name: `カジノチップ ${n.toLocaleString()}枚`, desc: 'カジノ LUNA のチップ（購入日から180日有効。換金はゲーム内のお金だけ・現実のお金や景品には換えられません・譲渡不可）', price, chipPack: true, items: { chips: n } });
const look = (id, name, desc, price) => ({ id, name, desc: desc + '（買い切り・見た目だけ）', price, items: { own: id } });
const CASINO = [
  chips('bx_chips_s', 30000, 160),
  chips('bx_chips_m', 200000, 980),
  chips('bx_chips_l', 650000, 2940),
  look('bx_back_dragon', 'カードの裏「金の龍」', 'カジノのバカラのカードの裏の柄', 480),
  look('bx_back_sakura', 'カードの裏「夜桜」', 'カジノのバカラのカードの裏の柄', 480),
  look('bx_felt_royal', 'テーブル「ロイヤルブルー」', 'カジノのバカラのテーブルの色', 600),
  look('bx_felt_crimson', 'テーブル「クリムゾン」', 'カジノのバカラのテーブルの色', 600),
  look('bx_felt_black', 'テーブル「ブラック＆ゴールド」', 'カジノのバカラのテーブルの色', 980),
  look('bx_chip_gold', 'チップの柄「純金」', 'カジノのチップの見た目', 480),
];
module.exports = [
  own('o_white', '白スーツ「中洲の帝王」', '服装（買い切り）', 2500),
  own('o_wine', 'ワインレッドのスーツ', '服装（買い切り）', 2500),
  own('o_leather', '黒の革ジャン', '服装（買い切り）', 2500),
  own('o_gold', '成金ゴールドのセットアップ', '服装（買い切り）', 4800),
  own('w_bandage', '龍のバンテージ', '武器（買い切り）攻撃力+15%', 1200),
  own('w_glove', '鉄甲グローブ', '武器（買い切り）攻撃力+25%・ヒート1.5倍', 3700),
  own('w_knuckle', '金のメリケンサック', '武器（買い切り）攻撃力+40%', 4800),
  own('c_sports', 'スポーツカー「博多レッド」', '車（買い切り）', 4800),
  own('c_vip', '黒塗りのVIPセダン', '車（買い切り）', 4800),
  own('b_naked', 'ネイキッド「博多ブラック」', 'バイク（買い切り）', 3700),
  own('b_american', 'アメリカン「那珂川クルーザー」', 'バイク（買い切り）', 4800),
  own('b_super', 'スーパースポーツ「天神ライトニング」', 'バイク（買い切り）', 6100),
  own('c_kei', 'ピンクの軽自動車', '車（買い切り）', 2500),
  own('c_suv', 'SUV「玄界灘」', '車（買い切り）', 4800),
  own('c_classic', '昭和の旧車', '車（買い切り）', 4800),
  own('c_ev', '未来のEV', '車（買い切り）', 6100),
  own('c_limo', '白いリムジン', '車（買い切り）', 7300),
  own('c_dekotora', 'デコトラ「中洲一番星」', '車（買い切り）', 7300),
  own('a_sun', 'サングラス', 'アクセサリー（買い切り）', 1200),
  own('a_chain', '金のネックレス', 'アクセサリー（買い切り）', 1200),
  own('a_watch', '金の腕時計', 'アクセサリー（買い切り）', 1200),
  own('noads', '広告なし', '区切りの広告が出なくなる（買い切り）', 800),
  kin('shinogi_x2', 'シノギ倍増', '組の金庫（買い切り）ゲーム内で稼ぐお金が2倍', 790),
  kin('taxi_1', 'タクシー回数券（1回）', '組の金庫（購入日から6か月有効）タクシー移動1回分', 600),
  kin('taxi_10', 'タクシー回数券（10回）', '組の金庫（購入日から6か月有効）タクシー移動10回分', 5000),
  kin('taxi_unlimited', 'タクシー乗り放題', '組の金庫（買い切り）タクシー移動が無制限', 8000),
  kin('revive_1', 'その場で復活', '組の金庫（購入と同時に使用）倒れた場所で立ち上がる', 300),
  kin('own_bar', '自分のバー開店', '組の金庫（1店ごと・最大5店）売上はゲーム内のお金のみ', 6000),
  kin('own_yatai', '自分の屋台開店', '組の金庫（1軒ごと・最大7軒）何度でも体力が全回復', 1800),
  drink('d_yset', 'BAR YAHMAN セット（60分）', 'ゲーム内の飲食（1回分）', 1200),
  drink('d_ychamp', 'BAR YAHMAN シャンパン', 'ゲーム内の飲食（1回分）', 3700),
  drink('d_ytower', 'BAR YAHMAN シャンパンタワー', 'ゲーム内の飲食（1回分）', 12200),
  drink('d_ibeer', '居酒屋ほたる 生ビール', 'ゲーム内の飲食（1回分）', 1200),
  drink('d_inomi', '居酒屋ほたる 飲み放題（2時間）', 'ゲーム内の飲食（1回分）', 3700),
  drink('d_cshot', 'CLUB LUMINAS テキーラショット', 'ゲーム内の飲食（1回分）', 1200),
  drink('d_cchamp', 'CLUB LUMINAS 店じゅうにシャンパン', 'ゲーム内の飲食（1回分）', 12200),
  drink('d_mizu', 'スナック月光 水割り', 'ゲーム内の飲食（1回分）', 1200),
  drink('d_shochu', 'スナック月光 焼酎ボトル', 'ゲーム内の飲食（1回分）', 2500),
  drink('d_mama', 'スナック月光 ママにも一杯', 'ゲーム内の飲食（1回分）', 2500),
  treat('t_izakaya', 'izakaya', '居酒屋ほたる みんなに一杯奢る', 800, 7),
  treat('t_snack', 'snack', 'スナック月光 みんなに一杯奢る', 1500, 4),
  treat('t_yahman', 'yahman', 'BAR YAHMAN みんなに一杯奢る', 2000, 7),
  treat('t_club', 'club', 'CLUB LUMINAS みんなに一杯奢る', 3000, 9),
  // 街の居酒屋・バー・スナック（店名は入った店で変わるので、商品名は種類だけ。2026年11月30日から）
  treat('t_g_izakaya', 'g_izakaya', '居酒屋 みんなに一杯奢る', 800, 6),
  treat('t_g_bar', 'g_bar', 'バー みんなに一杯奢る', 2000, 5),
  treat('t_g_snack', 'g_snack', 'スナック みんなに一杯奢る', 1500, 4),
  ...CASINO,
];
