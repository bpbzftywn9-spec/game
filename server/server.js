'use strict';
// 仁義サンシャイン game server: serves the game, keeps saves and purchases,
// and takes card payments through Stripe Checkout. No npm dependencies
// (Node 22.13+ for node:sqlite).
// The same server also handles saves and payments for 仁義 中洲ナイト, which is
// hosted elsewhere (Cloudflare Pages) and calls this API across origins (CORS).
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { DatabaseSync } = require('node:sqlite');
const PRODUCTS_JINGI = require('./products');
const PRODUCTS_NAKASU = require('./products-nakasu');

// ---------- config ----------
function loadEnvFile(file) {
  if (!fs.existsSync(file)) return;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (m && process.env[m[1]] === undefined) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
}
loadEnvFile(path.join(__dirname, '.env'));
const PORT = Number(process.env.PORT || 8787);
const CFG = {
  port: PORT,
  // RENDER_EXTERNAL_URL is set automatically on Render
  publicUrl: (process.env.PUBLIC_URL || process.env.RENDER_EXTERNAL_URL || `http://localhost:${PORT}`).replace(/\/$/, ''),
  mode: process.env.PAYMENT_MODE || 'mock', // 'stripe' | 'mock'
  stripeKey: process.env.STRIPE_SECRET_KEY || '',
  webhookSecret: process.env.STRIPE_WEBHOOK_SECRET || '',
  // Pinned so Stripe API changes never reach production unannounced. Bump deliberately.
  stripeVersion: process.env.STRIPE_API_VERSION || '2026-11-18.endive',
  // Product tax code (needed for Managed Payments / Stripe Tax). Browser game, consumable in-game items.
  taxCode: process.env.STRIPE_TAX_CODE || 'txcd_10201003',
  // 'off' sends managed_payments[enabled]=false; otherwise the account's default applies.
  managedPayments: process.env.STRIPE_MANAGED_PAYMENTS || 'default',
  monthlyLimit: Number(process.env.MONTHLY_LIMIT_JPY || 10000),
  dbPath: process.env.DB_PATH || path.join(__dirname, 'data', 'game.db'),
  trustProxy: process.env.TRUST_PROXY === '1',
  gameFile: process.env.GAME_FILE || path.join(__dirname, '..', 'index.html'),
  // Password for the owner's referral report page (/admin/referrals). Disabled unless 16+ chars.
  adminKey: process.env.ADMIN_KEY || '',
  // Days a referral keeps counting after the code is entered. 0 = no limit.
  refDays: Number(process.env.REF_DAYS || 0),
};
const originOf = u => { try { return new URL(u).origin; } catch { return ''; } };
// Games served by this API. Each user (device token) belongs to one game.
const GAMES = {
  jingi: { name: '仁義サンシャイン', products: PRODUCTS_JINGI, url: CFG.publicUrl + '/', monthlyLimit: CFG.monthlyLimit },
  nakasu: { name: '仁義 中洲ナイト', products: PRODUCTS_NAKASU, url: process.env.NAKASU_URL || '',
    monthlyLimit: Number(process.env.NAKASU_MONTHLY_LIMIT_JPY || 100000) },
};
const PRODUCTS = Object.values(GAMES).flatMap(g => g.products);
if (new Set(PRODUCTS.map(p => p.id)).size !== PRODUCTS.length) throw new Error('product ids must be unique across games');
const gameOf = u => GAMES[u.game] || GAMES.jingi;
// Browsers allowed to call the API from another origin (the 中洲ナイト site, plus CORS_ORIGINS for previews).
const CORS_ORIGINS = new Set([originOf(GAMES.nakasu.url), ...(process.env.CORS_ORIGINS || '').split(',').map(s => originOf(s.trim()))].filter(Boolean));
// Seller details for the legal pages (特定商取引法). Kept in env vars, not in the repo.
const SELLER = {
  SELLER_NAME: process.env.SELLER_NAME || '',
  SELLER_REPRESENTATIVE: process.env.SELLER_REPRESENTATIVE || process.env.SELLER_NAME || '',
  SELLER_ADDRESS: process.env.SELLER_ADDRESS || '請求があった場合には遅滞なく開示します',
  SELLER_PHONE: process.env.SELLER_PHONE || '請求があった場合には遅滞なく開示します',
  SELLER_EMAIL: process.env.SELLER_EMAIL || '',
  LEGAL_EFFECTIVE_DATE: process.env.LEGAL_EFFECTIVE_DATE || '',
  LEGAL_COURT: process.env.LEGAL_COURT || '',
};
// True when `dir` sits on its own persistent mount (e.g. a Render disk at /data),
// not on the container's throwaway root or on a RAM disk.
const VOLATILE_FS = new Set(['overlay', 'tmpfs', 'ramfs', 'proc', 'sysfs', 'devtmpfs', 'rootfs', 'aufs']);
function isOnPersistentMount(dir, mountsText) {
  if (mountsText === undefined) { try { mountsText = fs.readFileSync('/proc/mounts', 'utf8'); } catch { return false; } }
  let best = null;
  for (const line of mountsText.split('\n')) {
    const [, mnt, type] = line.split(' ');
    if (!mnt || mnt === '/') continue;
    const m = mnt.replace(/\\040/g, ' ');
    if ((dir === m || dir.startsWith(m.endsWith('/') ? m : m + '/')) && (!best || m.length > best.m.length)) best = { m, type };
  }
  return !!best && !VOLATILE_FS.has(best.type);
}
const DB_ON_DISK = isOnPersistentMount(path.dirname(path.resolve(CFG.dbPath)));
// Real sales only open once everything a buyer and the law need is in place.
function salesBlockers(game) {
  if (CFG.mode !== 'stripe') return [];
  const missing = [];
  if (game === GAMES.nakasu && !GAMES.nakasu.url) missing.push('NAKASU_URL');
  if (!CFG.stripeKey) missing.push('STRIPE_SECRET_KEY');
  if (!CFG.webhookSecret) missing.push('STRIPE_WEBHOOK_SECRET');
  if (!SELLER.SELLER_NAME) missing.push('SELLER_NAME');
  if (!SELLER.SELLER_EMAIL) missing.push('SELLER_EMAIL');
  // Set on hosting without persistent storage (e.g. Render Free), where purchase records would be lost.
  if (process.env.SALES_DISABLED === '1') missing.push('SALES_DISABLED=1');
  // Purchase records must survive restarts before money can be taken.
  if (process.env.REQUIRE_PERSISTENT_DISK === '1' && !DB_ON_DISK) missing.push('persistent disk for ' + CFG.dbPath);
  return missing;
}
if (salesBlockers().length) console.warn('販売は停止中です。未設定の環境変数: ' + salesBlockers().join(', '));
if (CFG.mode === 'mock' && process.env.NODE_ENV === 'production') {
  console.error('本番環境（NODE_ENV=production）ではテスト決済（PAYMENT_MODE=mock）は使えません');
  process.exit(1);
}

// ---------- database ----------
fs.mkdirSync(path.dirname(CFG.dbPath), { recursive: true });
const db = new DatabaseSync(CFG.dbPath);
db.exec(`
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL, transfer_code TEXT UNIQUE NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS saves(user_id TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, user_id TEXT NOT NULL, product TEXT NOT NULL, amount INTEGER NOT NULL,
  status TEXT NOT NULL, stripe_session TEXT UNIQUE, created_at INTEGER NOT NULL, paid_at INTEGER);
CREATE TABLE IF NOT EXISTS grants(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, order_id TEXT UNIQUE NOT NULL,
  items TEXT NOT NULL, created_at INTEGER NOT NULL, acked_at INTEGER);
CREATE INDEX IF NOT EXISTS orders_user ON orders(user_id, status, paid_at);
CREATE INDEX IF NOT EXISTS grants_user ON grants(user_id, acked_at);
`);
function addColumn(table, col, def) {
  if (!db.prepare(`PRAGMA table_info(${table})`).all().some(c => c.name === col)) db.exec(`ALTER TABLE ${table} ADD COLUMN ${col} ${def}`);
}
addColumn('users', 'game', "TEXT NOT NULL DEFAULT 'jingi'");
// Referral codes (紹介コード): one per promoter. A player's code is fixed once entered.
db.exec(`CREATE TABLE IF NOT EXISTS refcodes(code TEXT PRIMARY KEY, game TEXT NOT NULL, name TEXT NOT NULL, rate REAL NOT NULL DEFAULT 0.2,
  active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL)`);
addColumn('users', 'ref', 'TEXT');
addColumn('users', 'ref_at', 'INTEGER');
// Per order: the referral it counts for, and what actually reached the account (Stripe fee, refunds).
addColumn('orders', 'ref', 'TEXT');
addColumn('orders', 'payment_intent', 'TEXT');
addColumn('orders', 'fee', 'INTEGER');
addColumn('orders', 'net', 'INTEGER');
addColumn('orders', 'refunded', 'INTEGER NOT NULL DEFAULT 0');
addColumn('orders', 'qty', 'INTEGER NOT NULL DEFAULT 1'); // 「みんなに奢る」の人数（ほかの商品は1）
db.exec(`CREATE INDEX IF NOT EXISTS orders_ref ON orders(ref, status, paid_at);
CREATE INDEX IF NOT EXISTS orders_pi ON orders(payment_intent);
CREATE INDEX IF NOT EXISTS users_ref ON users(ref, ref_at);`);
// 組の金庫：タクシー回数券を使った記録（残りの枚数は、支払い済みの注文とこの記録から計算する）
db.exec(`CREATE TABLE IF NOT EXISTS kinko_use(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, kind TEXT NOT NULL, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS kinko_use_user ON kinko_use(user_id, kind, at);`);
// 中洲パス（月額）：Stripe の定期支払い（subscription）の状態。id は Stripe の sub_...（テスト決済では sub_mock_...）
db.exec(`CREATE TABLE IF NOT EXISTS subs(id TEXT PRIMARY KEY, user_id TEXT NOT NULL, product TEXT NOT NULL, status TEXT NOT NULL,
  period_end INTEGER, cancel_at_end INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS subs_user ON subs(user_id, status);`);
// 2回目からの月額の支払い（請求書ごとに1件の注文。紹介者の手数料と月の購入額に数える）
addColumn('orders', 'invoice', 'TEXT');
db.exec('CREATE UNIQUE INDEX IF NOT EXISTS orders_invoice ON orders(invoice)');
// Secret for each promoter's own read-only page (/ref/view). Older codes get one here.
addColumn('refcodes', 'view_key', 'TEXT');
for (const r of db.prepare('SELECT code FROM refcodes WHERE view_key IS NULL').all())
  db.prepare('UPDATE refcodes SET view_key=? WHERE code=?').run(crypto.randomBytes(12).toString('hex'), r.code);
// Codes that exist from the start. Inserted only if missing, so names and rates changed on /admin/referrals stay.
const SEED_REFS = [
  { code: '9HQ9S', game: 'nakasu', name: '紹介者1', rate: 0.2 },
  { code: 'SS4XQ', game: 'nakasu', name: 'プロモーター1', rate: 0.2 },
];
for (const r of SEED_REFS)
  db.prepare('INSERT OR IGNORE INTO refcodes(code,game,name,rate,active,created_at,view_key) VALUES(?,?,?,?,1,?,?)').run(r.code, r.game, r.name, r.rate, Date.now(), crypto.randomBytes(12).toString('hex'));
const q = {
  insUser: db.prepare('INSERT INTO users(id,token_hash,transfer_code,created_at,game) VALUES(?,?,?,?,?)'),
  userByToken: db.prepare('SELECT * FROM users WHERE token_hash=?'),
  userByCode: db.prepare('SELECT * FROM users WHERE transfer_code=?'),
  rotate: db.prepare('UPDATE users SET token_hash=?, transfer_code=? WHERE id=?'),
  getSave: db.prepare('SELECT data, updated_at FROM saves WHERE user_id=?'),
  putSave: db.prepare('INSERT INTO saves(user_id,data,updated_at) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at'),
  insOrder: db.prepare('INSERT INTO orders(id,user_id,product,amount,status,created_at,ref,qty) VALUES(?,?,?,?,?,?,?,?)'),
  setSession: db.prepare('UPDATE orders SET stripe_session=? WHERE id=?'),
  order: db.prepare('SELECT * FROM orders WHERE id=?'),
  orderBySession: db.prepare('SELECT * FROM orders WHERE stripe_session=?'),
  markPaid: db.prepare("UPDATE orders SET status='paid', paid_at=? WHERE id=? AND status<>'paid'"),
  markFailed: db.prepare("UPDATE orders SET status=? WHERE id=? AND status='pending'"),
  insGrant: db.prepare('INSERT OR IGNORE INTO grants(user_id,order_id,items,created_at) VALUES(?,?,?,?)'),
  pending: db.prepare('SELECT id, items, order_id FROM grants WHERE user_id=? AND acked_at IS NULL ORDER BY id'),
  ack: db.prepare('UPDATE grants SET acked_at=? WHERE id=? AND user_id=? AND acked_at IS NULL'),
  spent: db.prepare("SELECT COALESCE(SUM(amount),0) AS s FROM orders WHERE user_id=? AND status='paid' AND paid_at>=?"),
  refCode: db.prepare('SELECT * FROM refcodes WHERE code=?'),
  refCodes: db.prepare('SELECT r.*, (SELECT COUNT(*) FROM users u WHERE u.ref=r.code) AS users FROM refcodes r WHERE r.game=? ORDER BY r.created_at'),
  upsertRef: db.prepare('INSERT INTO refcodes(code,game,name,rate,active,created_at,view_key) VALUES(?,?,?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET name=excluded.name, rate=excluded.rate, active=excluded.active'),
  setUserRef: db.prepare('UPDATE users SET ref=?, ref_at=? WHERE id=? AND ref IS NULL'),
  setPI: db.prepare('UPDATE orders SET payment_intent=? WHERE id=? AND payment_intent IS NULL'),
  setMoney: db.prepare('UPDATE orders SET fee=?, net=?, refunded=? WHERE id=?'),
  setRefundByPI: db.prepare('UPDATE orders SET refunded=? WHERE payment_intent=?'),
  refOrders: db.prepare("SELECT * FROM orders WHERE ref IS NOT NULL AND status='paid' AND paid_at>=? AND paid_at<? AND user_id IN (SELECT id FROM users WHERE game=?)"),
  plainSales: db.prepare("SELECT COUNT(*) AS n, COALESCE(SUM(amount),0) AS s FROM orders WHERE ref IS NULL AND status='paid' AND paid_at>=? AND paid_at<? AND user_id IN (SELECT id FROM users WHERE game=?)"),
  // One row per player who entered the code: when, and what they bought under it (all time).
  refPlayers: db.prepare(`SELECT u.id, u.created_at, u.ref_at, s.updated_at AS played_at, s.data AS save,
    (SELECT COUNT(*) FROM orders o WHERE o.user_id=u.id AND o.ref=u.ref AND o.status='paid') AS orders,
    (SELECT COALESCE(SUM(o.amount),0) FROM orders o WHERE o.user_id=u.id AND o.ref=u.ref AND o.status='paid') AS gross,
    (SELECT COALESCE(SUM(o.refunded),0) FROM orders o WHERE o.user_id=u.id AND o.ref=u.ref AND o.status='paid') AS refunded,
    (SELECT MAX(o.paid_at) FROM orders o WHERE o.user_id=u.id AND o.ref=u.ref AND o.status='paid') AS last
    FROM users u LEFT JOIN saves s ON s.user_id=u.id WHERE u.ref=? AND u.game=? ORDER BY u.ref_at DESC LIMIT 1000`),
  // 紹介者ごとのプレイ人数：遊び始めた（セーブがある）・直近に遊んだ（セーブの更新）・課金した。ref が NULL は紹介なし
  refActivity: db.prepare(`SELECT u.ref AS ref, COUNT(*) AS users, COUNT(s.user_id) AS played,
    SUM(CASE WHEN s.updated_at>=? THEN 1 ELSE 0 END) AS a1, SUM(CASE WHEN s.updated_at>=? THEN 1 ELSE 0 END) AS a7, SUM(CASE WHEN s.updated_at>=? THEN 1 ELSE 0 END) AS a30,
    SUM(CASE WHEN EXISTS(SELECT 1 FROM orders o WHERE o.user_id=u.id AND o.status='paid') THEN 1 ELSE 0 END) AS payers
    FROM users u LEFT JOIN saves s ON s.user_id=u.id WHERE u.game=? GROUP BY u.ref`),
  refCodeOrders: db.prepare("SELECT o.* FROM orders o JOIN users u ON u.id=o.user_id WHERE o.ref=? AND u.game=? AND o.status='paid' AND o.paid_at>=? AND o.paid_at<? ORDER BY o.paid_at DESC LIMIT 1000"),
  kinkoOrders: db.prepare("SELECT product, amount, refunded, paid_at FROM orders WHERE user_id=? AND status='paid' AND product IN ('shinogi_x2','taxi_1','taxi_10','taxi_unlimited','own_bar','own_yatai','starter','nakasu_pass') ORDER BY paid_at"),
  ownsPaid: db.prepare("SELECT 1 FROM orders WHERE user_id=? AND product=? AND status='paid' AND refunded<amount LIMIT 1"),
  subsOf: db.prepare('SELECT * FROM subs WHERE user_id=? ORDER BY COALESCE(period_end,0) DESC'),
  sub: db.prepare('SELECT * FROM subs WHERE id=?'),
  insSub: db.prepare('INSERT OR IGNORE INTO subs(id,user_id,product,status,period_end,cancel_at_end,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)'),
  updSub: db.prepare('UPDATE subs SET status=?, period_end=COALESCE(?,period_end), cancel_at_end=?, updated_at=? WHERE id=?'),
  setCancel: db.prepare('UPDATE subs SET cancel_at_end=?, updated_at=? WHERE id=?'),
  orderByInvoice: db.prepare('SELECT * FROM orders WHERE invoice=?'),
  insRenewal: db.prepare("INSERT OR IGNORE INTO orders(id,user_id,product,amount,status,created_at,paid_at,ref,qty,invoice) VALUES(?,?,?,?,'paid',?,?,?,1,?)"),
  userById: db.prepare('SELECT * FROM users WHERE id=?'),
  kinkoUses: db.prepare("SELECT at FROM kinko_use WHERE user_id=? AND kind='taxi' ORDER BY at"),
  insKinkoUse: db.prepare('INSERT INTO kinko_use(user_id,kind,at) VALUES(?,?,?)'),
  newRefUsers: db.prepare('SELECT ref, COUNT(*) AS n FROM users WHERE game=? AND ref IS NOT NULL AND ref_at>=? AND ref_at<? GROUP BY ref'),
};

const now = () => Date.now();
const rid = (n = 16) => crypto.randomBytes(n).toString('hex');
const sha = s => crypto.createHash('sha256').update(s).digest('hex');
// 12-char transfer code without look-alike characters
function newCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (const b of crypto.randomBytes(12)) s += A[b % A.length];
  return s.slice(0, 4) + '-' + s.slice(4, 8) + '-' + s.slice(8);
}
// Start of the current calendar month in Japan time, as epoch ms
function monthStartJST(t = now()) {
  const j = new Date(t + 9 * 3600e3);
  return Date.UTC(j.getUTCFullYear(), j.getUTCMonth(), 1) - 9 * 3600e3;
}
const spentThisMonth = uid => q.spent.get(uid, monthStartJST()).s;
// 'YYYY-MM'（日本時間の月）
const monthKeyJST = t => { const j = new Date(t + 9 * 3600e3); return j.getUTCFullYear() + '-' + String(j.getUTCMonth() + 1).padStart(2, '0'); };
// The amount for one order. Products with perPerson (中洲ナイトの「みんなに奢る」) cost per person × people × 0.9, rounded to ¥100,
// the same as the game's in-game price. Every other product is its fixed price.
function orderPrice(prod, qty) {
  if (!prod.perPerson) return { price: prod.price, qty: 1 };
  const n = Math.min(prod.maxQty || 1, Math.max(1, Math.floor(Number(qty)) || 1));
  return { price: Math.round(prod.perPerson * n * 0.9 / 100) * 100, qty: n };
}
// カジノのチップは購入（支払い）から180日で期限切れ。期限は受け取りの記録に入れる
const CHIP_DAYS = 180;
const grantItems = (p, o) => (p.perPerson ? { ...p.items, n: o.qty || 1 } : p.chipPack ? { ...p.items, exp: now() + CHIP_DAYS * 864e5 } : p.items);
// チップの販売は、オーナーが Stripe などに確認したあと CASINO_CHIPS_APPROVED=1 にするまで止める（テスト決済では売れる）
const chipSalesOpen = () => CFG.mode !== 'stripe' || process.env.CASINO_CHIPS_APPROVED === '1';

// Idempotent: marks the order paid and records the items to hand over once.
// subId: the Stripe subscription (sub_...) for a monthly product; test payments make a 30-day one.
function fulfill(orderId, subId) {
  const o = q.order.get(orderId);
  if (!o) return false;
  const p = PRODUCTS.find(x => x.id === o.product);
  if (!p) return false;
  db.exec('BEGIN');
  try {
    q.markPaid.run(now(), orderId);
    // 期間の終わりは Stripe から読み直すまでの仮の値（Stripe：31日後、テスト決済：30日後）
    if (p.sub) q.insSub.run(subId || 'sub_mock_' + orderId, o.user_id, p.id, 'active', now() + (subId ? 31 : 30) * 864e5, 0, now(), now());
    q.insGrant.run(o.user_id, orderId, JSON.stringify(grantItems(p, o)), now());
    if (CFG.mode !== 'stripe' && o.net === null) q.setMoney.run(0, o.amount, 0, orderId); // test payments: no fee
    db.exec('COMMIT');
  } catch (e) { db.exec('ROLLBACK'); throw e; }
  return true;
}

// ---------- Stripe (REST, no SDK) ----------
function form(obj, prefix, out = []) {
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}[${k}]` : k;
    if (v !== null && typeof v === 'object') form(v, key, out);
    else out.push(encodeURIComponent(key) + '=' + encodeURIComponent(String(v)));
  }
  return out.join('&');
}
async function stripe(method, p, body, idem) {
  const headers = { Authorization: 'Bearer ' + CFG.stripeKey, 'Stripe-Version': CFG.stripeVersion };
  if (body) headers['Content-Type'] = 'application/x-www-form-urlencoded';
  if (idem) headers['Idempotency-Key'] = idem;
  const r = await fetch('https://api.stripe.com/v1' + p, { method, headers, body: body ? form(body) : undefined });
  const j = await r.json();
  if (!r.ok) throw new Error('Stripe: ' + (j.error && j.error.message || r.status));
  return j;
}
// Stripe-Signature: t=timestamp,v1=hex(hmac_sha256(secret, `${t}.${rawBody}`))
function verifyStripeSignature(raw, header, secret, tolerance = 300) {
  if (!header || !secret) return false;
  const parts = Object.fromEntries(header.split(',').map(kv => { const i = kv.indexOf('='); return [kv.slice(0, i), kv.slice(i + 1)]; }));
  const sigs = header.split(',').filter(kv => kv.startsWith('v1=')).map(kv => kv.slice(3));
  const t = Number(parts.t);
  if (!t || !sigs.length || Math.abs(now() / 1000 - t) > tolerance) return false;
  const expected = crypto.createHmac('sha256', secret).update(t + '.' + raw).digest('hex');
  return sigs.some(s => s.length === expected.length && crypto.timingSafeEqual(Buffer.from(s), Buffer.from(expected)));
}
function fulfillFromSession(s) {
  const orderId = s.metadata && s.metadata.order_id;
  const o = orderId && q.order.get(orderId);
  if (!o) return false;
  if (s.payment_status !== 'paid' || s.currency !== 'jpy' || s.amount_total !== o.amount) return false;
  const subId = s.mode === 'subscription' && typeof s.subscription === 'string' ? s.subscription : null;
  const ok = fulfill(orderId, subId);
  if (ok && subId) syncSub(subId).catch(e => console.warn('subscription lookup failed:', e.message));
  if (ok && typeof s.payment_intent === 'string') {
    q.setPI.run(s.payment_intent, orderId);
    // Referred sales: note the Stripe fee and refunds so the promoter's share is taken from what really arrived.
    if (o.ref) syncOrderMoney(q.order.get(orderId)).catch(e => console.warn('fee lookup failed:', e.message));
  } else if (ok && typeof s.invoice === 'string') {
    // 定期支払いの最初の支払いは、請求書（invoice）から PaymentIntent をたどる（返金・手数料のため）
    piFromInvoice(s.invoice).then(pi => { if (pi) { q.setPI.run(pi, orderId); if (o.ref) return syncOrderMoney(q.order.get(orderId)); } }).catch(e => console.warn('invoice lookup failed:', e.message));
  }
  return ok;
}
// ---------- 中洲パス（Stripe の定期支払い）----------
// Stripe の Subscription から、状態・今の期間の終わり・解約の予約を写す（2025-03-31.basil 以降は期間が items 側にある）
function subFromStripe(sub) {
  if (!sub || !sub.id) return false;
  const row = q.sub.get(sub.id);
  const md = sub.metadata || {};
  const item = sub.items && sub.items.data && sub.items.data[0];
  const endSec = (item && item.current_period_end) || sub.current_period_end || null;
  const cancel = sub.cancel_at_period_end || !!sub.cancel_at ? 1 : 0;
  if (!row) {
    const u = md.user_id && q.userById.get(md.user_id);
    if (!u) return false;
    q.insSub.run(sub.id, u.id, md.product || 'nakasu_pass', sub.status, endSec ? endSec * 1000 : null, cancel, now(), now());
  } else q.updSub.run(sub.status, endSec ? endSec * 1000 : null, cancel, now(), sub.id);
  return true;
}
async function syncSub(id) {
  if (CFG.mode !== 'stripe' || !/^sub_[A-Za-z0-9_]+$/.test(id)) return false;
  return subFromStripe(await stripe('GET', '/subscriptions/' + encodeURIComponent(id)));
}
// 請求書の支払い（InvoicePayment）から PaymentIntent の ID を探す
async function piFromInvoice(invoiceId) {
  if (CFG.mode !== 'stripe' || !/^in_[A-Za-z0-9_]+$/.test(invoiceId)) return null;
  const r = await stripe('GET', '/invoice_payments?invoice=' + encodeURIComponent(invoiceId) + '&limit=5');
  const p = (r.data || []).filter(x => x.status === 'paid').map(x => x.payment).find(x => x && typeof x.payment_intent === 'string');
  return p ? p.payment_intent : null;
}
// 2回目からの月額の支払い（invoice.paid）：注文を1件ふやす（月の購入額・紹介者の手数料に数える）。最初の支払いは Checkout の注文で数える
function invoicePaid(inv) {
  const det = inv.parent && inv.parent.subscription_details;
  const subId = (det && det.subscription) || inv.subscription;
  if (typeof subId !== 'string') return false;
  const row = q.sub.get(subId);
  const userId = (row && row.user_id) || (det && det.metadata && det.metadata.user_id);
  const u = userId && q.userById.get(userId);
  if (!u) return false;
  syncSub(subId).catch(e => console.warn('subscription lookup failed:', e.message));
  if (inv.billing_reason === 'subscription_create' || !(inv.amount_paid > 0) || inv.currency !== 'jpy') return true;
  if (q.orderByInvoice.get(inv.id)) return true; /* Stripe の再送 */
  const product = (row && row.product) || 'nakasu_pass';
  const paidAt = inv.status_transitions && inv.status_transitions.paid_at ? inv.status_transitions.paid_at * 1000 : now();
  const orderId = 'o_' + rid(12);
  q.insRenewal.run(orderId, u.id, product, inv.amount_paid, now(), paidAt, refForOrder(u), inv.id);
  const o = q.order.get(orderId);
  if (o) piFromInvoice(inv.id).then(pi => { if (pi) { q.setPI.run(pi, orderId); if (o.ref) return syncOrderMoney(q.order.get(orderId)); } }).catch(e => console.warn('invoice lookup failed:', e.message));
  return true;
}
// Reads the fee, the net amount and refunds of one paid order from Stripe. Only JPY balances are recorded.
async function syncOrderMoney(o) {
  if (CFG.mode !== 'stripe' || !o || !o.payment_intent) return false;
  const pi = await stripe('GET', '/payment_intents/' + encodeURIComponent(o.payment_intent) + '?expand[]=latest_charge.balance_transaction');
  const ch = pi.latest_charge && typeof pi.latest_charge === 'object' ? pi.latest_charge : null;
  const bt = ch && ch.balance_transaction && typeof ch.balance_transaction === 'object' ? ch.balance_transaction : null;
  const jpy = bt && bt.currency === 'jpy';
  q.setMoney.run(jpy ? bt.fee : o.fee, jpy ? bt.net : o.net, ch ? ch.amount_refunded || 0 : o.refunded, o.id);
  return true;
}

// ---------- http helpers ----------
const MAX_BODY = 64 * 1024;
function readBody(req) {
  return new Promise((res, rej) => {
    const chunks = []; let n = 0;
    req.on('data', c => { n += c.length; if (n > MAX_BODY) { rej(Object.assign(new Error('too large'), { status: 413 })); req.destroy(); } else chunks.push(c); });
    req.on('end', () => res(Buffer.concat(chunks).toString('utf8')));
    req.on('error', rej);
  });
}
const SEC_HEADERS = { 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin', 'X-Frame-Options': 'SAMEORIGIN' };
function send(res, status, body, type = 'application/json; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store', ...SEC_HEADERS, ...(res.cors || {}) });
  res.end(typeof body === 'string' ? body : JSON.stringify(body));
}
const err = (status, message, en) => Object.assign(new Error(message), { status, en });
const hits = new Map();
function rateLimit(key, max, windowMs) {
  const t = now(); const h = hits.get(key);
  if (!h || h.reset < t) { hits.set(key, { n: 1, reset: t + windowMs }); return; }
  if (++h.n > max) throw err(429, 'リクエストが多すぎます。少し待ってから試してください');
}
setInterval(() => { const t = now(); for (const [k, v] of hits) if (v.reset < t) hits.delete(k); }, 60e3).unref();
const ipOf = req => (CFG.trustProxy && (req.headers['x-forwarded-for'] || '').split(',')[0].trim()) || req.socket.remoteAddress;
function auth(req) {
  const m = (req.headers.authorization || '').match(/^Bearer ([a-f0-9]{64})$/);
  const u = m && q.userByToken.get(sha(m[1]));
  if (!u) throw err(401, 'ログイン情報が無効です');
  return u;
}
async function json(req) {
  const raw = await readBody(req);
  if (!raw) return {};
  try { return JSON.parse(raw); } catch { throw err(400, 'JSONが不正です'); }
}
const publicProduct = p => ({ id: p.id, name: p.name, desc: p.desc, name_en: p.name_en, desc_en: p.desc_en, price: p.price, items: p.items, ...(p.sub ? { sub: p.sub, priceText: p.priceText } : {}), ...(p.chipPack ? { onSale: chipSalesOpen() } : {}) });

// ---------- static ----------
function gameHtml() {
  const src = fs.readFileSync(CFG.gameFile, 'utf8');
  return src.replace('<style>', "<script>window.GAME_API='';</script>\n<style>");
}
const LEGAL_DIR = path.join(__dirname, 'public', 'legal');
const esc = v => String(v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Fills {{SELLER_NAME}} etc. Anything not set stays visibly marked 【未設定】.
const legalHtml = src => src.replace(/\{\{([A-Z_]+)\}\}/g, (m, k) => (k in SELLER ? (SELLER[k] ? esc(SELLER[k]) : '<span class="todo">【未設定】</span>') : m));
const mockPage = order => `<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>テスト決済</title><body style="font-family:sans-serif;background:#1d0030;color:#fff;display:flex;min-height:100vh;align-items:center;justify-content:center;margin:0">
<div style="max-width:360px;padding:24px;border:2px solid #ff4fd8;border-radius:14px;text-align:center">
<h2>テスト決済</h2><p>PAYMENT_MODE=mock のため、本物の請求は発生しません。</p>
<p><b>${order.product}</b><br>¥${order.amount.toLocaleString()}</p>
<button id="pay" style="font-size:18px;padding:12px 28px;border-radius:24px;border:0;background:#ff4fd8;color:#fff">支払う（テスト）</button>
<p><a href="${order.tab ? '/kinko/cancel' : esc(order.back) + '?purchase=cancel'}" style="color:#ccc">キャンセル</a></p></div>
<script>document.getElementById('pay').onclick=async()=>{const r=await fetch('/api/mock/pay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({order:${JSON.stringify(order.id)},tab:${order.tab ? 'true' : 'false'}})});const j=await r.json();location.href=j.redirect;};</script></body></html>`;

// ---------- 組の金庫（中洲ナイトの課金アイテム。権利の正本はここ）----------
const KINKO_ONCE = new Set(['shinogi_x2', 'taxi_unlimited']), KINKO_MAX = { own_bar: 5, own_yatai: 7 }, TICKET_MS = 180 * 864e5;
// 支払い済みの注文（全額返金を除く）と回数券を使った記録から、今の権利を計算する。回数券は期限の早いものから使う
function kinkoCompute(orders, uses, t) {
  const st = { shinogi_x2: false, taxi_unlimited: false, taxi_tickets: 0, taxi_exp: null, bars: 0, yatai: 0, starter: false, pass_months: [] }, batches = [];
  for (const o of orders) {
    if ((o.refunded || 0) >= o.amount) continue;
    // 中洲パス：支払った月（日本時間）ごとに、その月の限定の服がもらえる
    if (o.product === 'nakasu_pass') { const m = monthKeyJST(o.paid_at); if (!st.pass_months.includes(m)) st.pass_months.push(m); continue; }
    if (o.product === 'starter') { st.starter = true; batches.push({ n: 1, from: o.paid_at, exp: o.paid_at + TICKET_MS }); continue; }
    if (o.product === 'shinogi_x2') st.shinogi_x2 = true;
    else if (o.product === 'taxi_unlimited') st.taxi_unlimited = true;
    else if (o.product === 'own_bar') st.bars++;
    else if (o.product === 'own_yatai') st.yatai++;
    else if (o.product === 'taxi_1' || o.product === 'taxi_10') batches.push({ n: o.product === 'taxi_10' ? 10 : 1, from: o.paid_at, exp: o.paid_at + TICKET_MS });
  }
  batches.sort((a, b) => a.exp - b.exp);
  for (const u of uses) { const b = batches.find(b => b.n > 0 && b.from <= u.at && b.exp > u.at); if (b) b.n--; }
  for (const b of batches) if (b.exp > t && b.n > 0) { st.taxi_tickets += b.n; if (!st.taxi_exp || b.exp < st.taxi_exp) st.taxi_exp = b.exp; }
  st.bars = Math.min(st.bars, KINKO_MAX.own_bar); st.yatai = Math.min(st.yatai, KINKO_MAX.own_yatai);
  return st;
}
// 中洲パスが今使えるか。active／trialing で、期間の終わりがまだ来ていないとき。解約の予約中（cancel_at_end）も期間の終わりまでは使える
const PASS_OK = new Set(['active', 'trialing']);
function passCompute(rows, t) {
  const ok = rows.filter(r => PASS_OK.has(r.status) && (r.period_end || 0) > t).sort((a, b) => b.period_end - a.period_end)[0];
  if (ok) return { pass_active: true, pass_until: ok.period_end, pass_cancel: !!ok.cancel_at_end, pass_status: ok.cancel_at_end ? 'canceling' : 'active' };
  const late = rows.find(r => r.status === 'past_due' || r.status === 'unpaid' || r.status === 'incomplete');
  return { pass_active: false, pass_until: null, pass_cancel: false, pass_status: late ? 'past_due' : 'none' };
}
const activeSub = userId => q.subsOf.all(userId).find(r => PASS_OK.has(r.status) && (r.period_end || 0) > now());
const kinkoState = userId => ({ ...kinkoCompute(q.kinkoOrders.all(userId), q.kinkoUses.all(userId), now()), ...passCompute(q.subsOf.all(userId), now()) });
// 別のタブで支払ったあとに開くページ（ゲームのタブはそのまま待っている）
const kinkoPage = (title, msg) => `<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title>
<body style="font-family:system-ui,sans-serif;background:#120a1e;color:#fff;display:flex;min-height:100vh;align-items:center;justify-content:center;margin:0">
<div style="max-width:380px;padding:24px;border:2px solid #ffd84a;border-radius:14px;text-align:center"><h2 style="color:#ffd84a">${esc(title)}</h2><p style="line-height:1.8">${esc(msg)}</p>
<button onclick="window.close()" style="font-size:17px;padding:12px 26px;border-radius:24px;border:0;background:#ffd84a;color:#120a1e;font-weight:700">このタブを閉じる</button></div></body></html>`;

// ---------- referrals (紹介コード) ----------
const normRef = v => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 16);
// The code a new order counts for: the player's code, while it is active and inside REF_DAYS.
function refForOrder(u) {
  if (!u.ref) return null;
  if (CFG.refDays > 0 && now() - (u.ref_at || 0) > CFG.refDays * 86400e3) return null;
  return u.ref;
}
// 'YYYY-MM' → [start, end) in epoch ms, Japan time. Defaults to the current month.
function monthRange(m) {
  const mm = /^(\d{4})-(\d{2})$/.exec(m || '');
  const j = new Date(now() + 9 * 3600e3);
  const y = mm ? +mm[1] : j.getUTCFullYear(), mo = mm ? +mm[2] - 1 : j.getUTCMonth();
  if (mo < 0 || mo > 11) throw err(400, '月の指定が不正です');
  return { month: `${y}-${String(mo + 1).padStart(2, '0')}`, start: Date.UTC(y, mo, 1) - 9 * 3600e3, end: Date.UTC(y, mo + 1, 1) - 9 * 3600e3 };
}
// What a referred order is worth to the promoter's share: net of the Stripe fee, minus refunds.
// Until the fee is known (net is null) the paid amount stands in, and the report says so.
const orderBase = o => Math.max(0, (o.net === null ? o.amount : o.net) - (o.refunded || 0));
// 紹介者ごとに、何人が遊んでいるか（今の時点。月の指定に関係なく累計）。紹介なしの人と合計も出す
function referralActivity(game, codes) {
  const t = now(), by = new Map(q.refActivity.all(t - 864e5, t - 7 * 864e5, t - 30 * 864e5, game).map(r => [r.ref, r]));
  const z = { users: 0, played: 0, a1: 0, a7: 0, a30: 0, payers: 0 };
  const pick = r => ({ users: r.users | 0, played: r.played | 0, a1: r.a1 | 0, a7: r.a7 | 0, a30: r.a30 | 0, payers: r.payers | 0 });
  const rows = codes.map(c => ({ code: c.code, name: c.name, active: !!c.active, ...pick(by.get(c.code) || z) }));
  for (const [ref, r] of by) if (ref && !codes.some(c => c.code === ref)) rows.push({ code: ref, name: '（削除されたコード）', active: false, ...pick(r) });
  const none = { code: null, name: '紹介なし', active: true, ...pick(by.get(null) || z) };
  const sum = [...rows, none].reduce((a, r) => { for (const k in z) a[k] += r[k]; return a; }, { ...z });
  return { at: t, rows, none, total: sum };
}
function referralReport(game, m) {
  const { month, start, end } = monthRange(m);
  const codes = q.refCodes.all(game);
  const fresh = Object.fromEntries(q.newRefUsers.all(game, start, end).map(r => [r.ref, r.n]));
  const rows = new Map(codes.map(c => [c.code, { code: c.code, name: c.name, rate: c.rate, active: !!c.active, users: c.users, newUsers: fresh[c.code] || 0,
    orders: 0, gross: 0, fee: 0, refunded: 0, base: 0, pendingFee: 0 }]));
  for (const o of q.refOrders.all(start, end, game)) {
    let r = rows.get(o.ref);
    if (!r) { r = { code: o.ref, name: '（削除されたコード）', rate: 0, active: false, users: 0, newUsers: 0, orders: 0, gross: 0, fee: 0, refunded: 0, base: 0, pendingFee: 0 }; rows.set(o.ref, r); }
    r.orders++; r.gross += o.amount; r.fee += o.fee || 0; r.refunded += o.refunded || 0; r.base += orderBase(o);
    if (o.net === null) r.pendingFee++;
  }
  const list = [...rows.values()].map(r => ({ ...r, payout: Math.floor(r.base * r.rate) }));
  const plain = q.plainSales.get(start, end, game);
  return { game, month, refDays: CFG.refDays, paymentMode: CFG.mode, codes: list, activity: referralActivity(game, codes),
    total: list.reduce((t, r) => ({ orders: t.orders + r.orders, gross: t.gross + r.gross, base: t.base + r.base, payout: t.payout + r.payout }), { orders: 0, gross: 0, base: 0, payout: 0 }),
    withoutCode: { orders: plain.n, gross: plain.s } };
}
// ゲームの進み具合（セーブから）。中洲ナイト：ch＝第一部（0〜7）、s2＝第二部（0〜6）、st＝第三部〜第十五部で終えた章の数（0〜65）
const KANJI_NUM = n => ['〇','一','二','三','四','五','六','七','八','九','十','十一','十二','十三','十四','十五'][n] || String(n);
function progressOf(raw) {
  let d; try { d = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch { return ''; }
  if (!d || typeof d !== 'object') return '';
  const st = d.st | 0, s2 = d.s2 | 0, ch = d.ch | 0;
  if (st >= 65) return '第十五部 クリア';
  if (st > 0 || s2 >= 6) return `第${KANJI_NUM(3 + Math.floor(st / 5))}部 第${KANJI_NUM(st % 5 + 1)}章`;
  if (s2 >= 1) return `第二部 第${KANJI_NUM(Math.min(5, s2))}章`;
  if (ch >= 7) return '第二部 第一章';
  return `第一部 第${KANJI_NUM(ch + 1)}章`;
}
// Short number that identifies a player on the referral pages and in the game's settings (not a credential).
const playerNo = id => String(id || '').replace(/^u_/, '').slice(0, 6).toUpperCase();
const PRODUCT_NAME = Object.fromEntries(Object.values(GAMES).flatMap(g => g.products).map(x => [x.id, x.name]));
// Who entered one code, and what each bought. withMoney=false leaves out the promoter's share (for the promoter's own page).
function referralDetail(c, m) {
  const { month, start, end } = monthRange(m);
  const players = q.refPlayers.all(c.code, c.game).map(u => ({ no: playerNo(u.id), joinedAt: u.created_at, refAt: u.ref_at, playedAt: u.played_at || null, progress: u.save ? progressOf(u.save) : '',
    orders: u.orders, gross: u.gross, refunded: u.refunded, lastPaidAt: u.last }));
  const orders = q.refCodeOrders.all(c.code, c.game, start, end).map(o => ({ no: playerNo(o.user_id), paidAt: o.paid_at,
    product: PRODUCT_NAME[o.product] || o.product, qty: o.qty || 1, amount: o.amount, refunded: o.refunded || 0 }));
  const sum = (a, k) => a.reduce((t, x) => t + x[k], 0);
  return { code: c.code, name: c.name, month, players, orders,
    summary: { users: players.length, payers: players.filter(p => p.orders > 0).length, gross: sum(players, 'gross'), refunded: sum(players, 'refunded'),
      newUsers: players.filter(p => p.refAt >= start && p.refAt < end).length, monthOrders: orders.length, monthGross: sum(orders, 'amount'),
      played: players.filter(p => p.playedAt).length, active7: players.filter(p => p.playedAt >= now() - 7 * 864e5).length } };
}
const viewLink = c => `${CFG.publicUrl}/ref/view?code=${encodeURIComponent(c.code)}&k=${c.view_key}`;
function adminAuth(req) {
  if (CFG.adminKey.length < 16) throw err(503, '管理用のパスワード（ADMIN_KEY）が未設定です。Render の環境変数に16文字以上で設定してください');
  const key = 'adminfail:' + ipOf(req); const h = hits.get(key);
  if (h && h.reset > now() && h.n >= 10) throw err(429, 'パスワードの間違いが続いたため、15分ほど待ってから試してください');
  const given = String(req.headers['x-admin-key'] || '');
  if (!crypto.timingSafeEqual(Buffer.from(sha(given)), Buffer.from(sha(CFG.adminKey)))) {
    rateLimit(key, Infinity, 15 * 60e3);
    throw err(401, 'パスワードが違います');
  }
}

// ---------- routes ----------
async function handle(req, res) {
  const url = new URL(req.url, 'http://x');
  const p = url.pathname;
  const M = req.method;
  const origin = req.headers.origin;
  if (p.startsWith('/api/') && origin && CORS_ORIGINS.has(origin)) {
    res.cors = { 'Access-Control-Allow-Origin': origin, Vary: 'Origin', 'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Lang',
      'Access-Control-Allow-Methods': 'GET, POST, PUT, OPTIONS', 'Access-Control-Max-Age': '600' };
    if (M === 'OPTIONS') { res.writeHead(204, res.cors); return res.end(); }
  }
  if (p.startsWith('/api/')) rateLimit('api:' + ipOf(req), 240, 60e3);

  if (M === 'GET' && (p === '/' || p === '/index.html')) return send(res, 200, gameHtml(), 'text/html; charset=utf-8');
  if (M === 'GET' && (p === '/about' || p === '/about.html')) {
    const row = (n, d, price, text) => `<tr><td>${esc(n)}</td><td>${esc(d)}</td><td class="price">${text ? esc(text) : '¥' + price.toLocaleString()}</td></tr>`;
    const html = fs.readFileSync(path.join(__dirname, 'public', 'about.html'), 'utf8')
      .replace('{{PRODUCT_ROWS}}', PRODUCTS_JINGI.map(x => row(x.name, x.desc, x.price)).join(''))
      .replace('{{PRODUCT_ROWS_EN}}', PRODUCTS_JINGI.map(x => row(x.name_en || x.name, x.desc_en || x.desc, x.price)).join(''))
      .replace('{{NAKASU_ROWS}}', PRODUCTS_NAKASU.map(x => row(x.name, x.desc, x.price, x.priceText)).join(''))
      .replace('{{NAKASU_URL}}', esc(GAMES.nakasu.url || '#'));
    return send(res, 200, legalHtml(html), 'text/html; charset=utf-8');
  }
  if (M === 'GET' && /^\/legal\/[a-z]+\.html$/.test(p)) {
    const f = path.join(LEGAL_DIR, path.basename(p));
    if (fs.existsSync(f)) return send(res, 200, legalHtml(fs.readFileSync(f, 'utf8')), 'text/html; charset=utf-8');
  }
  if (M === 'GET' && p === '/api/health') return send(res, 200, { ok: true, mode: CFG.mode, salesOpen: !salesBlockers().length, waitingFor: salesBlockers(), nakasuSalesOpen: !salesBlockers(GAMES.nakasu).length, nakasuWaitingFor: salesBlockers(GAMES.nakasu), persistentDisk: DB_ON_DISK });

  if (M === 'POST' && p === '/api/session') {
    rateLimit('session:' + ipOf(req), 20, 60e3);
    const b = await json(req);
    const game = b.game === undefined ? 'jingi' : String(b.game);
    if (!GAMES[game]) throw err(400, 'ゲームが不正です');
    const token = rid(32), id = 'u_' + rid(10), code = newCode();
    q.insUser.run(id, sha(token), code, now(), game);
    return send(res, 200, { userId: id, token, transferCode: code });
  }
  if (M === 'GET' && p === '/api/me') {
    const u = auth(req);
    const g = gameOf(u);
    return send(res, 200, { userId: u.id, game: u.game, transferCode: u.transfer_code, spentThisMonth: spentThisMonth(u.id), monthlyLimit: g.monthlyLimit, paymentMode: CFG.mode, salesOpen: !salesBlockers(g).length, ref: u.ref || null, no: playerNo(u.id) });
  }
  // Enter a referral code (紹介コード). Once set it never changes.
  if (M === 'POST' && p === '/api/ref') {
    const u = auth(req);
    rateLimit('ref:' + ipOf(req), 10, 10 * 60e3);
    const code = normRef((await json(req)).code);
    if (u.ref) {
      if (u.ref === code) return send(res, 200, { ref: u.ref });
      throw err(409, `紹介コードは登録済みです（${u.ref}）。変更はできません`, `A referral code is already set (${u.ref}) and cannot be changed`);
    }
    const c = code.length >= 2 && q.refCode.get(code);
    if (!c || !c.active || c.game !== u.game) throw err(404, '紹介コードが見つかりません', 'Referral code not found');
    q.setUserRef.run(code, now(), u.id);
    return send(res, 200, { ref: code });
  }
  if (M === 'GET' && p === '/api/products') return send(res, 200, { products: (GAMES[url.searchParams.get('game')] || GAMES.jingi).products.map(publicProduct) });

  if (p === '/api/save') {
    const u = auth(req);
    if (M === 'GET') { const s = q.getSave.get(u.id); return send(res, 200, { data: s ? JSON.parse(s.data) : null, updatedAt: s ? s.updated_at : 0 }); }
    if (M === 'PUT') {
      const b = await json(req);
      if (!b.data || typeof b.data !== 'object' || Array.isArray(b.data)) throw err(400, 'セーブデータが不正です');
      q.putSave.run(u.id, JSON.stringify(b.data), now());
      return send(res, 200, { ok: true });
    }
  }

  if (M === 'POST' && p === '/api/transfer') {
    rateLimit('transfer:' + ipOf(req), 10, 10 * 60e3);
    const b = await json(req);
    const code = String(b.code || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
    const fmt = code.length === 12 ? code.slice(0, 4) + '-' + code.slice(4, 8) + '-' + code.slice(8) : '';
    const u = fmt && q.userByCode.get(fmt);
    if (!u || u.game !== (b.game === undefined ? 'jingi' : String(b.game))) throw err(404, '引き継ぎコードが見つかりません');
    const token = rid(32), next = newCode();
    q.rotate.run(sha(token), next, u.id); // old device is signed out, code is single-use
    return send(res, 200, { userId: u.id, token, transferCode: next });
  }

  if (M === 'POST' && p === '/api/checkout') {
    const u = auth(req);
    rateLimit('checkout:' + u.id, 10, 60e3);
    const b = await json(req);
    const g = gameOf(u);
    const prod = g.products.find(x => x.id === b.product);
    if (!prod) throw err(400, '商品が見つかりません');
    if (salesBlockers(g).length) throw err(503, '現在、販売の準備中です', 'The shop is not open yet');
    if (prod.chipPack && !chipSalesOpen()) throw err(503, 'チップの販売は準備中です', 'Chips are not on sale yet');
    if (b.consent !== true) throw err(400, '購入前の確認にチェックしてください');
    if (prod.kinko) {
      const st = kinkoState(u.id);
      if (KINKO_ONCE.has(prod.id) && st[prod.id]) throw err(409, 'もう持っています', 'You already own this');
      if (prod.id === 'own_bar' && st.bars >= KINKO_MAX.own_bar) throw err(409, 'これ以上は開店できません（最大5店）', 'You already have the most bars');
      if (prod.id === 'own_yatai' && st.yatai >= KINKO_MAX.own_yatai) throw err(409, 'これ以上は出せません（最大7軒）', 'You already have the most stalls');
      // スターターパックは1人1回。黒の革ジャンをもう買った人には出さない（中身が重なるため）
      if (prod.id === 'starter' && (st.starter || q.ownsPaid.get(u.id, 'o_leather'))) throw err(409, 'このセットは1人1回だけです', 'This set is one per player');
      if (prod.sub && st.pass_active) throw err(409, 'もう中洲パスに入っています', 'You already have the Nakasu Pass');
    }
    const { price, qty } = orderPrice(prod, b.qty);
    if (spentThisMonth(u.id) + price > g.monthlyLimit) throw err(403, `今月の購入上限（¥${g.monthlyLimit.toLocaleString()}）を超えるため購入できません`, `This purchase would go over the monthly limit (¥${g.monthlyLimit.toLocaleString()})`);
    const orderId = 'o_' + rid(12);
    const ref = refForOrder(u);
    q.insOrder.run(orderId, u.id, prod.id, price, 'pending', now(), ref, qty);
    const pname = prod.perPerson ? `${prod.name}（${qty}人）` : prod.name;
    const tab = b.tab === true;// 組の金庫：支払い画面を別のタブで開き、終わったら完了のページへ（ゲームのタブはそのまま）
    if (CFG.mode === 'mock') return send(res, 200, { orderId, url: `${u.game === 'jingi' ? '' : CFG.publicUrl}/mock-checkout?order=${orderId}${tab ? '&tab=1' : ''}` });
    const md = { order_id: orderId, user_id: u.id, product: prod.id, game: u.game, ...(qty > 1 ? { qty } : {}), ...(ref ? { ref } : {}) };
    const s = await stripe('POST', '/checkout/sessions', {
      mode: prod.sub ? 'subscription' : 'payment', locale: b.lang === 'en' ? 'en' : 'ja', client_reference_id: u.id,
      line_items: { 0: { quantity: 1, price_data: { currency: 'jpy', unit_amount: price, ...(prod.sub ? { recurring: { interval: prod.sub } } : {}), product_data: Object.assign(b.lang === 'en' ? { name: prod.name_en || pname, description: prod.desc_en || prod.desc } : { name: pname, description: prod.desc }, CFG.taxCode ? { tax_code: CFG.taxCode } : {}) } } },
      metadata: md,
      // 定期支払い：更新のたびの請求書・解約の Webhook からも、だれの注文か分かるようにする。支払いボタンの下に更新と解約の説明を出す
      ...(prod.sub ? {
        subscription_data: { metadata: md },
        custom_text: { submit: { message: b.lang === 'en' ? 'Renews every month until you cancel. Cancel any time from "Nakasu Pass" in the game; you keep it until the next renewal date. No refunds for partial months.' : '毎月、同じ日に自動で更新されます。解約はゲームの「中洲パス」からいつでもでき、次の更新日まで使えます。月の途中で解約しても日割りの返金はありません。' } },
      } : {}),
      ...(CFG.managedPayments === 'off' ? { managed_payments: { enabled: false } } : {}),
      success_url: tab ? `${CFG.publicUrl}/kinko/done?session_id={CHECKOUT_SESSION_ID}` : `${g.url}?purchase=success&session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: tab ? `${CFG.publicUrl}/kinko/cancel` : `${g.url}?purchase=cancel`,
    }, orderId);
    q.setSession.run(s.id, orderId);
    return send(res, 200, { orderId, url: s.url });
  }
  // Called when the buyer returns, in case the webhook has not arrived yet.
  if (M === 'POST' && p === '/api/checkout/confirm') {
    const u = auth(req);
    const b = await json(req);
    if (CFG.mode !== 'stripe' || !/^cs_[A-Za-z0-9_]+$/.test(b.sessionId || '')) return send(res, 200, { ok: true });
    const o = q.orderBySession.get(b.sessionId);
    if (!o || o.user_id !== u.id) throw err(404, '注文が見つかりません');
    const s = await stripe('GET', '/checkout/sessions/' + encodeURIComponent(b.sessionId));
    return send(res, 200, { ok: true, paid: fulfillFromSession(s) && q.order.get(o.id).status === 'paid' });
  }
  if (M === 'GET' && p === '/api/kinko') {
    const u = auth(req);
    return send(res, 200, { ...kinkoState(u.id), salesOpen: !salesBlockers(gameOf(u)).length });
  }
  // 回数券を1枚使う（乗り放題を持っていれば減らさない）
  if (M === 'POST' && p === '/api/kinko/use') {
    const u = auth(req);
    rateLimit('kinkouse:' + u.id, 30, 60e3);
    const b = await json(req);
    if (b.kind !== 'taxi') throw err(400, '種類が不正です');
    const st = kinkoState(u.id);
    if (st.taxi_unlimited) return send(res, 200, st);
    if (st.taxi_tickets <= 0) throw err(409, 'タクシー回数券がありません', 'No taxi tickets left');
    q.insKinkoUse.run(u.id, 'taxi', now());
    return send(res, 200, kinkoState(u.id));
  }
  // 中洲パスの解約（次の更新日に終わる。それまでは使える）と、解約の取り消し
  if (M === 'POST' && (p === '/api/pass/cancel' || p === '/api/pass/resume')) {
    const u = auth(req);
    rateLimit('pass:' + u.id, 10, 60e3);
    const sub = activeSub(u.id);
    if (!sub) throw err(404, '中洲パスに入っていません', 'You do not have the Nakasu Pass');
    const end = p === '/api/pass/cancel';
    if (CFG.mode === 'stripe' && !sub.id.startsWith('sub_mock_')) subFromStripe(await stripe('POST', '/subscriptions/' + encodeURIComponent(sub.id), { cancel_at_period_end: end ? 'true' : 'false' }));
    else q.setCancel.run(end ? 1 : 0, now(), sub.id);
    return send(res, 200, kinkoState(u.id));
  }
  if (M === 'GET' && (p === '/kinko/done' || p === '/kinko/cancel')) {
    if (p === '/kinko/cancel') return send(res, 200, kinkoPage('購入をやめました', '請求はされていません。ゲームの画面（もとのタブ）に戻ってください。'), 'text/html; charset=utf-8');
    const sid = url.searchParams.get('session_id') || '';
    if (CFG.mode === 'stripe' && /^cs_[A-Za-z0-9_]+$/.test(sid) && q.orderBySession.get(sid)) {
      try { fulfillFromSession(await stripe('GET', '/checkout/sessions/' + encodeURIComponent(sid))); } catch (e) { console.warn('kinko done:', e.message); }
    }
    return send(res, 200, kinkoPage('購入が完了しました', 'ゲームの画面（もとのタブ）に戻ってください。数秒でアイテムが反映されます。このタブは閉じて大丈夫です。'), 'text/html; charset=utf-8');
  }
  if (M === 'GET' && p === '/api/grants') {
    const u = auth(req);
    return send(res, 200, { grants: q.pending.all(u.id).map(g => ({ id: g.id, items: JSON.parse(g.items), orderId: g.order_id })) });
  }
  if (M === 'POST' && p === '/api/grants/ack') {
    const u = auth(req);
    const b = await json(req);
    for (const id of Array.isArray(b.ids) ? b.ids.slice(0, 50) : []) q.ack.run(now(), Number(id), u.id);
    return send(res, 200, { ok: true });
  }

  if (M === 'POST' && p === '/api/stripe/webhook') {
    const raw = await readBody(req);
    if (!verifyStripeSignature(raw, req.headers['stripe-signature'], CFG.webhookSecret)) return send(res, 400, { error: 'bad signature' });
    const ev = JSON.parse(raw);
    if (ev.type === 'checkout.session.completed' || ev.type === 'checkout.session.async_payment_succeeded') fulfillFromSession(ev.data.object);
    else if (ev.type === 'checkout.session.expired' || ev.type === 'checkout.session.async_payment_failed') {
      const id = ev.data.object.metadata && ev.data.object.metadata.order_id;
      if (id) q.markFailed.run(ev.type === 'checkout.session.expired' ? 'expired' : 'failed', id);
    } else if (ev.type === 'charge.refunded') {
      const ch = ev.data.object;
      if (typeof ch.payment_intent === 'string') q.setRefundByPI.run(ch.amount_refunded || 0, ch.payment_intent);
    } else if (ev.type === 'customer.subscription.created' || ev.type === 'customer.subscription.updated' || ev.type === 'customer.subscription.deleted') {
      subFromStripe(ev.data.object);
    } else if (ev.type === 'invoice.paid') invoicePaid(ev.data.object);
    return send(res, 200, { received: true });
  }

  // ----- owner's referral page (password: ADMIN_KEY) -----
  // ----- a promoter's own page: their code's players and sales, with the secret link from /admin/referrals -----
  if (M === 'GET' && p === '/ref/view') return send(res, 200, fs.readFileSync(path.join(__dirname, 'public', 'ref-view.html'), 'utf8'), 'text/html; charset=utf-8');
  if (M === 'GET' && p === '/api/refview') {
    rateLimit('refview:' + ipOf(req), 30, 60e3);
    const c = q.refCode.get(normRef(url.searchParams.get('code')));
    const k = String(url.searchParams.get('k') || '');
    if (!c || !c.view_key || k.length !== c.view_key.length || !crypto.timingSafeEqual(Buffer.from(k), Buffer.from(c.view_key))) throw err(404, 'リンクが正しくありません');
    return send(res, 200, { ...referralDetail(c, url.searchParams.get('month')), game: GAMES[c.game] ? GAMES[c.game].name : c.game, paymentMode: CFG.mode });
  }
  if (M === 'GET' && p === '/admin/referrals') return send(res, 200, fs.readFileSync(path.join(__dirname, 'public', 'admin-referrals.html'), 'utf8'), 'text/html; charset=utf-8');
  if (p.startsWith('/api/admin/')) {
    adminAuth(req);
    const game = GAMES[url.searchParams.get('game')] ? url.searchParams.get('game') : 'nakasu';
    if (M === 'GET' && p === '/api/admin/refcodes') {
      const link = GAMES[game].url;
      return send(res, 200, { game, link, codes: q.refCodes.all(game).map(c => ({ code: c.code, name: c.name, rate: c.rate, active: !!c.active, users: c.users, link: link ? `${link}?ref=${c.code}` : '', viewLink: viewLink(c) })) });
    }
    if (M === 'POST' && p === '/api/admin/refcodes') {
      const b = await json(req);
      const code = normRef(b.code), name = String(b.name || '').trim().slice(0, 40);
      const rate = b.rate === undefined ? 0.2 : Number(b.rate);
      if (code.length < 2) throw err(400, 'コードは英数字2〜16文字にしてください');
      if (!name) throw err(400, '紹介者の名前を入れてください');
      if (!(rate >= 0 && rate <= 1)) throw err(400, '報酬の割合は0〜100%にしてください');
      const old = q.refCode.get(code);
      if (old && old.game !== game) throw err(409, 'このコードは別のゲームで使われています');
      q.upsertRef.run(code, game, name, rate, b.active === false ? 0 : 1, now(), crypto.randomBytes(12).toString('hex'));
      return send(res, 200, { ok: true, code });
    }
    if (M === 'GET' && p === '/api/admin/referrals/players') {
      const c = q.refCode.get(normRef(url.searchParams.get('code')));
      if (!c || c.game !== game) throw err(404, '紹介コードが見つかりません');
      return send(res, 200, referralDetail(c, url.searchParams.get('month')));
    }
    if (M === 'GET' && p === '/api/admin/referrals') return send(res, 200, referralReport(game, url.searchParams.get('month')));
    // Re-reads fees and refunds from Stripe for that month's referred orders.
    if (M === 'POST' && p === '/api/admin/referrals/sync') {
      const { start, end } = monthRange(url.searchParams.get('month'));
      let n = 0;
      for (const o of q.refOrders.all(start, end, game).slice(0, 300)) if (await syncOrderMoney(o).catch(() => false)) n++;
      return send(res, 200, { ok: true, updated: n });
    }
  }

  if (CFG.mode === 'mock') {
    if (M === 'GET' && p === '/mock-checkout') {
      const o = q.order.get(url.searchParams.get('order') || '');
      if (!o || o.status !== 'pending') return send(res, 404, '注文が見つかりません', 'text/plain; charset=utf-8');
      const owner = db.prepare('SELECT game FROM users WHERE id=?').get(o.user_id);
      return send(res, 200, mockPage({ ...o, tab: url.searchParams.get('tab') === '1', back: (GAMES[owner && owner.game] || GAMES.jingi).url }), 'text/html; charset=utf-8');
    }
    if (M === 'POST' && p === '/api/mock/pay') {
      const b = await json(req);
      const o = q.order.get(String(b.order || ''));
      if (!o || !fulfill(o.id)) throw err(404, '注文が見つかりません');
      const owner = db.prepare('SELECT game FROM users WHERE id=?').get(o.user_id);
      return send(res, 200, { redirect: b.tab ? '/kinko/done' : (GAMES[owner && owner.game] || GAMES.jingi).url + '?purchase=success&session_id=mock' });
    }
  }
  send(res, 404, { error: 'not found' });
}

const server = http.createServer((req, res) => {
  handle(req, res).catch(e => {
    if (!e.status) console.error(e);
    const en = req.headers['x-lang'] === 'en';
    if (!res.headersSent) send(res, e.status || 500, { error: e.status ? (en && e.en ? e.en : e.message) : 'サーバーエラーが発生しました' });
  });
});
if (require.main === module) {
  server.listen(CFG.port, () => console.log(`仁義サンシャイン server: ${CFG.publicUrl} (payment: ${CFG.mode})`));
}
module.exports = { progressOf, server, verifyStripeSignature, monthStartJST, isOnPersistentMount, CFG, GAMES, kinkoCompute, passCompute };
