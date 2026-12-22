'use strict';
// Run: cd server && npm test
const test = require('node:test');
const assert = require('node:assert');
const crypto = require('node:crypto');
const os = require('node:os');
const path = require('node:path');
const fs = require('node:fs');

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'jingi-'));
process.env.DB_PATH = path.join(tmp, 'test.db');
process.env.PAYMENT_MODE = 'mock';
process.env.STRIPE_WEBHOOK_SECRET = 'whsec_test123';
process.env.MONTHLY_LIMIT_JPY = '700';
process.env.PORT = '0';
process.env.SELLER_NAME = 'テスト<商店>';
process.env.SELLER_EMAIL = 'shop@example.com';
process.env.NAKASU_URL = 'https://nakasu.example/';
process.env.NAKASU_MONTHLY_LIMIT_JPY = '5000';
process.env.ADMIN_KEY = 'admin-key-for-tests-0123456789';
const { server, isOnPersistentMount, kinkoCompute, passCompute } = require('../server');

let base;
test.before(() => new Promise(r => server.listen(0, () => { base = `http://127.0.0.1:${server.address().port}`; r(); })));
test.after(() => { server.close(); fs.rmSync(tmp, { recursive: true, force: true }); });

async function call(method, p, body, token, headers = {}) {
  const r = await fetch(base + p, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}), ...headers },
    body: body === undefined ? undefined : typeof body === 'string' ? body : JSON.stringify(body),
  });
  return { status: r.status, body: await r.json().catch(() => null) };
}
const sign = (raw, secret = 'whsec_test123', t = Math.floor(Date.now() / 1000)) =>
  `t=${t},v1=` + crypto.createHmac('sha256', secret).update(t + '.' + raw).digest('hex');

test('serves the game with the API flag injected', async () => {
  const html = await (await fetch(base + '/')).text();
  assert.match(html, /window\.GAME_API=''/);
});

test('session, save, purchase, grants, monthly limit, transfer', async () => {
  const s = await call('POST', '/api/session');
  assert.equal(s.status, 200);
  const tok = s.body.token;
  assert.equal((await call('GET', '/api/save', undefined, 'f'.repeat(64))).status, 401);

  assert.equal((await call('PUT', '/api/save', { data: { money: 123, savedAt: 1 } }, tok)).status, 200);
  assert.equal((await call('GET', '/api/save', undefined, tok)).body.data.money, 123);

  assert.equal((await call('POST', '/api/checkout', { product: 'jingi' }, tok)).status, 400, 'needs consent');
  const c = await call('POST', '/api/checkout', { product: 'jingi', consent: true }, tok);
  assert.equal(c.status, 200);
  const order = new URL(c.body.url, base).searchParams.get('order');
  assert.equal((await call('GET', '/api/grants', undefined, tok)).body.grants.length, 0, 'nothing before payment');

  const pay = await call('POST', '/api/mock/pay', { order });
  assert.equal(pay.status, 200);
  await call('POST', '/api/mock/pay', { order }); // paying twice must not double-grant
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants;
  assert.equal(g.length, 1);
  assert.deepEqual(g[0].items, { fan: 2, hammer: 3, katana: 3, board: 3 });

  // 600 spent, limit 700: a 120 item is refused
  const over = await call('POST', '/api/checkout', { product: 'katana3', consent: true }, tok);
  assert.equal(over.status, 403);
  assert.equal((await call('GET', '/api/me', undefined, tok)).body.spentThisMonth, 600);

  await call('POST', '/api/grants/ack', { ids: [g[0].id] }, tok);
  assert.equal((await call('GET', '/api/grants', undefined, tok)).body.grants.length, 0);

  const code = s.body.transferCode;
  const t = await call('POST', '/api/transfer', { code: code.toLowerCase() });
  assert.equal(t.status, 200);
  assert.equal((await call('GET', '/api/save', undefined, t.body.token)).body.data.money, 123);
  assert.equal((await call('GET', '/api/save', undefined, tok)).status, 401, 'old device signed out');
  assert.equal((await call('POST', '/api/transfer', { code })).status, 404, 'code is single-use');
});

test('stripe webhook: signature check and fulfilment', async () => {
  const tok = (await call('POST', '/api/session')).body.token;
  const c = await call('POST', '/api/checkout', { product: 'fan', consent: true }, tok);
  const order = new URL(c.body.url, base).searchParams.get('order');
  const ev = (amount, status = 'paid') => JSON.stringify({ type: 'checkout.session.completed',
    data: { object: { id: 'cs_test_1', payment_status: status, currency: 'jpy', amount_total: amount, metadata: { order_id: order } } } });

  let raw = ev(300);
  assert.equal((await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw, 'wrong') })).status, 400);
  assert.equal((await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw, undefined, 1000) })).status, 400, 'old timestamp');

  raw = ev(1); // wrong amount is ignored
  assert.equal((await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) })).status, 200);
  raw = ev(300, 'unpaid'); // e.g. konbini not paid yet
  await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) });
  assert.equal((await call('GET', '/api/grants', undefined, tok)).body.grants.length, 0);

  raw = ev(300);
  assert.equal((await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) })).status, 200);
  await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) }); // Stripe retries
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants;
  assert.equal(g.length, 1);
  assert.deepEqual(g[0].items, { fan: 1 });
});

test('legal pages are filled from env vars and escaped', async () => {
  const html = await (await fetch(base + '/legal/tokushoho.html')).text();
  assert.match(html, /テスト&lt;商店&gt;/);
  assert.match(html, /shop@example\.com/);
  assert.match(html, /請求があった場合には遅滞なく開示します/);
  assert.doesNotMatch(html, /\{\{/);
});

test('production stripe mode keeps sales closed until configured', async () => {
  const { spawn } = require('node:child_process');
  const port = 18000 + Math.floor(Math.random() * 1000);
  const env = { ...process.env, PORT: String(port), PAYMENT_MODE: 'stripe', NODE_ENV: 'production', DB_PATH: path.join(tmp, 'prod.db'),
    STRIPE_SECRET_KEY: 'sk_test_x', STRIPE_WEBHOOK_SECRET: 'whsec_x', SELLER_NAME: 'x', SELLER_EMAIL: 'x@example.com', SALES_DISABLED: '1' };
  const child = spawn(process.execPath, ['--disable-warning=ExperimentalWarning', path.join(__dirname, '..', 'server.js')], { env, stdio: 'ignore' });
  try {
    const url = `http://127.0.0.1:${port}`;
    let h;
    for (let i = 0; i < 50 && !h; i++) { try { h = await (await fetch(url + '/api/health')).json(); } catch { await new Promise(r => setTimeout(r, 100)); } }
    assert.equal(h.salesOpen, false);
    const tok = (await (await fetch(url + '/api/session', { method: 'POST' })).json()).token;
    const r = await fetch(url + '/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok, 'X-Lang': 'en' }, body: JSON.stringify({ product: 'fan', consent: true }) });
    assert.equal(r.status, 503);
    assert.equal((await r.json()).error, 'The shop is not open yet');
  } finally { child.kill(); }
});

test('about page lists products and seller from env', async () => {
  const html = await (await fetch(base + '/about')).text();
  assert.match(html, /仁義フルセット/);
  assert.match(html, /Jingi Full Set/);
  assert.match(html, /¥600/);
  assert.match(html, /テスト&lt;商店&gt;/);
  assert.doesNotMatch(html, /\{\{/);
});

test('persistent disk detection', () => {
  const mounts = ['overlay / overlay rw 0 0', 'tmpfs /tmp tmpfs rw 0 0', '/dev/sdb /data ext4 rw 0 0', '/dev/sdc /data2 ext4 rw 0 0'].join('\n');
  assert.equal(isOnPersistentMount('/data', mounts), true);
  assert.equal(isOnPersistentMount('/data/sub', mounts), true);
  assert.equal(isOnPersistentMount('/datax', mounts), false, 'prefix must be a path boundary');
  assert.equal(isOnPersistentMount('/app/server/data', mounts), false, 'container root is not persistent');
  assert.equal(isOnPersistentMount('/tmp/x', mounts), false, 'tmpfs is not persistent');
});

test('仁義 中洲ナイト: own products, own limit, CORS, redirect back to its site', async () => {
  const pre = await fetch(base + '/api/checkout', { method: 'OPTIONS', headers: { Origin: 'https://nakasu.example', 'Access-Control-Request-Method': 'POST' } });
  assert.equal(pre.status, 204);
  assert.equal(pre.headers.get('access-control-allow-origin'), 'https://nakasu.example');
  assert.match(pre.headers.get('access-control-allow-headers'), /Authorization/);
  const evil = await fetch(base + '/api/products?game=nakasu', { headers: { Origin: 'https://evil.example' } });
  assert.equal(evil.headers.get('access-control-allow-origin'), null, 'other sites get no CORS header');

  assert.equal((await call('POST', '/api/session', { game: 'nope' })).status, 400);
  const s = await call('POST', '/api/session', { game: 'nakasu' }, null, { Origin: 'https://nakasu.example' });
  assert.equal(s.status, 200);
  const tok = s.body.token;
  const me = (await call('GET', '/api/me', undefined, tok)).body;
  assert.equal(me.game, 'nakasu');
  assert.equal(me.monthlyLimit, 5000);
  const prods = (await call('GET', '/api/products?game=nakasu')).body.products;
  assert.equal(prods.find(p => p.id === 'd_ytower').price, 12200);
  assert.equal(prods.find(p => p.id === 'ura_skip')?.price, 500, '裏ストーリーを見送る（¥500）');
  assert.equal(prods.find(p => p.id === 'ura_skip').name, '裏ストーリーを見送る');
  assert.ok(!prods.some(p => p.id === 'fan'));

  assert.equal((await call('POST', '/api/checkout', { product: 'fan', consent: true }, tok)).status, 400, 'jingi items are not sold to nakasu players');
  assert.equal((await call('POST', '/api/checkout', { product: 'd_ytower', consent: true }, tok)).status, 403, 'over the monthly limit');
  const c = await call('POST', '/api/checkout', { product: 'o_white', consent: true }, tok);
  assert.equal(c.status, 200);
  assert.match(c.body.url, /^http.*\/mock-checkout\?order=/, 'absolute URL, the game is on another site');
  const order = new URL(c.body.url).searchParams.get('order');
  const page = await (await fetch(base + '/mock-checkout?order=' + order)).text();
  assert.match(page, /https:\/\/nakasu\.example\/\?purchase=cancel/);
  const pay = await call('POST', '/api/mock/pay', { order });
  assert.equal(pay.body.redirect, 'https://nakasu.example/?purchase=success&session_id=mock');
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants;
  assert.deepEqual(g[0].items, { own: 'o_white' });

  // a 中洲ナイト transfer code does not work in 仁義サンシャイン, and vice versa
  assert.equal((await call('POST', '/api/transfer', { code: s.body.transferCode })).status, 404);
  const t = await call('POST', '/api/transfer', { code: s.body.transferCode, game: 'nakasu' });
  assert.equal(t.status, 200);
});

test('中洲ナイト「みんなに奢る」: price from the number of guests, capped, and the grant carries the count', async () => {
  const tok = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const c = await call('POST', '/api/checkout', { product: 't_izakaya', qty: 5, consent: true }, tok);
  assert.equal(c.status, 200);
  const order = new URL(c.body.url).searchParams.get('order');
  const page = await (await fetch(base + '/mock-checkout?order=' + order)).text();
  assert.match(page, /¥3,600/, '800 × 5 people × 0.9');
  await call('POST', '/api/mock/pay', { order });
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants;
  assert.deepEqual(g[0].items, { treat: 'izakaya', n: 5 });
  assert.equal((await call('GET', '/api/me', undefined, tok)).body.spentThisMonth, 3600);
  // 99 people is cut to the club's 9 (3000 × 9 × 0.9 = 24,300), which is over this test's monthly limit
  assert.equal((await call('POST', '/api/checkout', { product: 't_club', qty: 99, consent: true }, tok)).status, 403);
  const tok2 = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const c2 = await call('POST', '/api/checkout', { product: 't_snack', qty: 'x', consent: true }, tok2);
  const page2 = await (await fetch(base + '/mock-checkout?order=' + new URL(c2.body.url).searchParams.get('order'))).text();
  assert.match(page2, /¥1,400/, 'a bad count is 1 person: 1500 × 0.9 rounded to ¥100');
});

test('about page lists 中洲ナイト products too', async () => {
  const html = await (await fetch(base + '/about')).text();
  assert.match(html, /シャンパンタワー/);
  assert.match(html, /¥12,200/);
  assert.match(html, /みんなに一杯奢る/);
  assert.match(html, /1人あたり¥800×人数×0\.9/);
  assert.match(html, /https:\/\/nakasu\.example\//);
});

test('紹介コード: register codes, fixed per player, referred sales and the promoter report', async () => {
  const ADMIN = { 'X-Admin-Key': 'admin-key-for-tests-0123456789' };
  assert.equal((await call('GET', '/api/admin/refcodes?game=nakasu')).status, 401, 'needs the password');
  assert.equal((await call('GET', '/api/admin/refcodes?game=nakasu', undefined, null, { 'X-Admin-Key': 'wrong' })).status, 401);
  assert.match(await (await fetch(base + '/admin/referrals')).text(), /紹介コードの集計/);

  assert.equal((await call('POST', '/api/admin/refcodes?game=nakasu', { code: 'x', name: 'a' }, null, ADMIN)).status, 400, 'too short');
  assert.equal((await call('POST', '/api/admin/refcodes?game=nakasu', { code: 'taiki', name: 'TAIKIさん' }, null, ADMIN)).status, 200);
  assert.equal((await call('POST', '/api/admin/refcodes?game=nakasu', { code: 'ONYO-1', name: 'おにょさん', rate: 0.25 }, null, ADMIN)).status, 200);
  const codes = (await call('GET', '/api/admin/refcodes?game=nakasu', undefined, null, ADMIN)).body;
  assert.deepEqual(codes.codes.filter(c => !['9HQ9S', 'SS4XQ'].includes(c.code)).map(c => [c.code, c.rate, c.link]), [['TAIKI', 0.2, 'https://nakasu.example/?ref=TAIKI'], ['ONYO1', 0.25, 'https://nakasu.example/?ref=ONYO1']]);

  // a referred player
  const a = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('GET', '/api/me', undefined, a)).body.ref, null);
  assert.equal((await call('POST', '/api/ref', { code: 'NOPE' }, a)).status, 404);
  const r1 = await call('POST', '/api/ref', { code: ' taiki ' }, a);
  assert.equal(r1.status, 200);
  assert.equal(r1.body.ref, 'TAIKI');
  assert.equal((await call('POST', '/api/ref', { code: 'TAIKI' }, a)).status, 200, 'same code again is fine');
  assert.equal((await call('POST', '/api/ref', { code: 'ONYO1' }, a)).status, 409, 'cannot switch to another code');
  assert.equal((await call('GET', '/api/me', undefined, a)).body.ref, 'TAIKI');

  // codes belong to one game
  const j = (await call('POST', '/api/session')).body.token;
  assert.equal((await call('POST', '/api/ref', { code: 'TAIKI' }, j)).status, 404);

  // referred purchase (test payment: no fee)
  const c = await call('POST', '/api/checkout', { product: 'o_white', consent: true }, a);
  await call('POST', '/api/mock/pay', { order: new URL(c.body.url, base).searchParams.get('order') });
  // referred purchase through the Stripe webhook, then partly refunded
  const c2 = await call('POST', '/api/checkout', { product: 'o_wine', consent: true }, a);
  const order2 = new URL(c2.body.url, base).searchParams.get('order');
  let raw = JSON.stringify({ type: 'checkout.session.completed', data: { object: { id: 'cs_test_ref', payment_status: 'paid', currency: 'jpy', amount_total: 2500, payment_intent: 'pi_test_ref', metadata: { order_id: order2 } } } });
  await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) });
  raw = JSON.stringify({ type: 'charge.refunded', data: { object: { payment_intent: 'pi_test_ref', amount_refunded: 1000 } } });
  assert.equal((await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) })).status, 200);

  // a player without a code
  const b = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const c3 = await call('POST', '/api/checkout', { product: 'o_leather', consent: true }, b);
  await call('POST', '/api/mock/pay', { order: new URL(c3.body.url, base).searchParams.get('order') });

  // stopping a code blocks new players but keeps counting the ones already in
  assert.equal((await call('POST', '/api/admin/refcodes?game=nakasu', { code: 'TAIKI', name: 'TAIKIさん', rate: 0.2, active: false }, null, ADMIN)).status, 200);
  const d = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('POST', '/api/ref', { code: 'TAIKI' }, d)).status, 404);

  // the referred player starts playing (第四部 第三章: st=7)
  assert.equal((await call('PUT', '/api/save', { data: { v: 2, ch: 7, s2: 6, st: 7 } }, a)).status, 200);
  const rep = (await call('GET', '/api/admin/referrals?game=nakasu', undefined, null, ADMIN)).body;
  const act = rep.activity.rows.find(x => x.code === 'TAIKI');
  assert.deepEqual([act.users, act.played, act.a1, act.a7, act.a30, act.payers], [1, 1, 1, 1, 1, 1]);
  assert.equal(rep.activity.rows.find(x => x.code === 'ONYO1').users, 0);
  assert.equal(rep.activity.none.name, '紹介なし');
  assert.ok(rep.activity.none.users >= 2 && rep.activity.none.played === 0 && rep.activity.none.payers >= 1);
  assert.equal(rep.activity.total.users, rep.activity.rows.reduce((t, r) => t + r.users, 0) + rep.activity.none.users);
  const t = rep.codes.find(x => x.code === 'TAIKI');
  assert.equal(t.users, 1);
  assert.equal(t.newUsers, 1);
  assert.equal(t.orders, 2);
  assert.equal(t.gross, 5000);
  assert.equal(t.refunded, 1000);
  assert.equal(t.pendingFee, 0, 'test payments have no fee');
  assert.equal(t.base, 2500 + 2500 - 1000);
  assert.equal(t.payout, 800);
  assert.equal(rep.codes.find(x => x.code === 'ONYO1').payout, 0);
  assert.equal(rep.total.payout, 800);
  assert.ok(rep.withoutCode.orders >= 1);
  assert.equal((await call('GET', '/api/admin/referrals?game=nakasu&month=2020-01', undefined, null, ADMIN)).body.total.orders, 0);
  assert.equal((await call('GET', '/api/admin/referrals?month=2026-13', undefined, null, ADMIN)).status, 400);
  // per-player detail for the owner, and the promoter's own page
  const meA = (await call('GET', '/api/me', undefined, a)).body;
  assert.match(meA.no, /^[0-9A-F]{6}$/);
  const det = (await call('GET', '/api/admin/referrals/players?game=nakasu&code=taiki', undefined, null, ADMIN)).body;
  assert.equal(det.summary.users, 1);
  assert.equal(det.summary.payers, 1);
  assert.equal(det.summary.gross, 5000);
  assert.equal(det.players[0].no, meA.no);
  assert.equal(det.players[0].orders, 2);
  assert.equal(det.players[0].progress, '第四部 第三章');
  assert.ok(det.players[0].playedAt > 0);
  assert.equal(det.summary.active7, 1);
  assert.equal(det.orders.length, 2);
  assert.ok(det.orders.every(o => o.no === meA.no && o.product && o.amount === 2500));
  assert.equal((await call('GET', '/api/admin/referrals/players?game=nakasu&code=TAIKI')).status, 401);
  assert.equal((await call('GET', '/api/admin/referrals/players?game=nakasu&code=NOPE', undefined, null, ADMIN)).status, 404);
  const tk = (await call('GET', '/api/admin/refcodes?game=nakasu', undefined, null, ADMIN)).body.codes.find(x => x.code === 'TAIKI');
  const vk = new URL(tk.viewLink).searchParams;
  assert.equal(vk.get('code'), 'TAIKI');
  assert.match(vk.get('k'), /^[0-9a-f]{24}$/);
  const view = await call('GET', `/api/refview?code=TAIKI&k=${vk.get('k')}`);
  assert.equal(view.status, 200);
  assert.equal(view.body.summary.payers, 1);
  assert.equal(view.body.payout, undefined, 'no payout on the promoter page');
  assert.equal(view.body.rate, undefined);
  assert.equal((await call('GET', '/api/refview?code=TAIKI&k=' + '0'.repeat(24))).status, 404, 'wrong key');
  assert.equal((await call('GET', '/api/refview?code=TAIKI')).status, 404);
  assert.match(await (await fetch(base + '/ref/view')).text(), /紹介の状況/);
  // the code made for the first promoter exists from the start
  const seed = (await call('GET', '/api/admin/refcodes?game=nakasu', undefined, null, ADMIN)).body.codes.find(x => x.code === '9HQ9S');
  assert.ok(seed && seed.active && seed.link.endsWith('?ref=9HQ9S'));
  const e = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('POST', '/api/ref', { code: '9hq9s' }, e)).status, 200);
  const e2 = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('POST', '/api/ref', { code: 'SS4XQ' }, e2)).status, 200);
});

test('組の金庫: 回数券は購入から6か月・期限の早い順に使う・全額返金で取り消し・上限', () => {
  const D = 864e5, t0 = 1.7e12, o = (product, amount, paid_at, refunded = 0) => ({ product, amount, paid_at, refunded });
  const orders = [o('taxi_10', 5000, t0), o('taxi_1', 600, t0 + 10 * D)], uses = [{ at: t0 + D }, { at: t0 + 2 * D }];
  let st = kinkoCompute(orders, uses, t0 + 20 * D);
  assert.equal(st.taxi_tickets, 9);
  assert.equal(st.taxi_exp, t0 + 180 * D, 'the earliest expiry is shown');
  st = kinkoCompute(orders, uses, t0 + 181 * D);
  assert.equal(st.taxi_tickets, 1, 'the 10-ticket book expired after 6 months; the later 1-ticket is left');
  assert.equal(kinkoCompute([o('shinogi_x2', 790, t0, 790)], [], t0).shinogi_x2, false, 'fully refunded');
  assert.equal(kinkoCompute([o('shinogi_x2', 790, t0, 100)], [], t0).shinogi_x2, true, 'partly refunded stays');
  assert.equal(kinkoCompute(Array(7).fill(o('own_bar', 6000, t0)), [], t0).bars, 5);
  assert.equal(kinkoCompute(Array(9).fill(o('own_yatai', 1800, t0)), [], t0).yatai, 7);
  assert.equal(kinkoCompute([o('taxi_unlimited', 8000, t0)], [], t0).taxi_unlimited, true);
});

test('組の金庫: 別タブで購入→権利→回数券を使う→二重購入はできない→返金で取り消し', async () => {
  const a = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('GET', '/api/kinko', undefined, a)).body.taxi_tickets, 0);
  const buy = async (tok, product) => { const c = await call('POST', '/api/checkout', { product, consent: true, tab: true }, tok);
    assert.equal(c.status, 200, JSON.stringify(c.body)); assert.match(c.body.url, /tab=1/); assert.ok(c.body.orderId);
    const r = await call('POST', '/api/mock/pay', { order: c.body.orderId, tab: true }); assert.equal(r.body.redirect, '/kinko/done'); return c.body.orderId; };
  await buy(a, 'taxi_1'); await buy(a, 'taxi_1');
  let k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.equal(k.taxi_tickets, 2);
  assert.ok(k.taxi_exp > Date.now() + 179 * 864e5 && k.taxi_exp < Date.now() + 181 * 864e5);
  k = (await call('POST', '/api/kinko/use', { kind: 'taxi' }, a)).body;
  assert.equal(k.taxi_tickets, 1);
  await call('POST', '/api/kinko/use', { kind: 'taxi' }, a);
  assert.equal((await call('POST', '/api/kinko/use', { kind: 'taxi' }, a)).status, 409, 'no tickets left');
  await buy(a, 'shinogi_x2');
  assert.equal((await call('GET', '/api/kinko', undefined, a)).body.shinogi_x2, true);
  assert.equal((await call('POST', '/api/checkout', { product: 'shinogi_x2', consent: true, tab: true }, a)).status, 409, 'a one-time item cannot be bought twice');
  assert.match(await (await fetch(base + '/kinko/done')).text(), /購入が完了しました/);
  assert.match(await (await fetch(base + '/kinko/cancel')).text(), /購入をやめました/);
  // Stripe の通知で支払い→全額返金で、買い切りの権利が消える
  const b = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const c = await call('POST', '/api/checkout', { product: 'shinogi_x2', consent: true, tab: true }, b);
  let raw = JSON.stringify({ type: 'checkout.session.completed', data: { object: { id: 'cs_test_kinko', payment_status: 'paid', currency: 'jpy', amount_total: 790, payment_intent: 'pi_test_kinko', metadata: { order_id: c.body.orderId } } } });
  await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) });
  assert.equal((await call('GET', '/api/kinko', undefined, b)).body.shinogi_x2, true);
  raw = JSON.stringify({ type: 'charge.refunded', data: { object: { payment_intent: 'pi_test_kinko', amount_refunded: 790 } } });
  await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) });
  assert.equal((await call('GET', '/api/kinko', undefined, b)).body.shinogi_x2, false, 'refunded');
  const g = (await call('GET', '/api/grants', undefined, a)).body.grants;
  assert.ok(g.some(x => x.items.kinko === 'taxi_1') && g.every(x => x.orderId));
});

test('スターターパックと中洲パス：権利の計算', () => {
  const D = 864e5, t0 = Date.UTC(2026, 11, 20), o = (product, amount, paid_at, refunded = 0) => ({ product, amount, paid_at, refunded });
  let st = kinkoCompute([o('starter', 500, t0)], [], t0 + D);
  assert.equal(st.starter, true);
  assert.equal(st.taxi_tickets, 1, 'the set has one taxi ticket');
  assert.equal(kinkoCompute([o('starter', 500, t0)], [], t0 + 181 * D).taxi_tickets, 0, 'the ticket ends after 6 months');
  assert.equal(kinkoCompute([o('starter', 500, t0, 500)], [], t0).starter, false, 'fully refunded');
  // 支払った月（日本時間）ごとに限定の服。12月31日23時(UTC 14時)は12月、1月1日0時30分(JST)は1月
  st = kinkoCompute([o('nakasu_pass', 480, Date.UTC(2026, 11, 31, 14)), o('nakasu_pass', 480, Date.UTC(2026, 11, 31, 15, 30)), o('nakasu_pass', 480, t0)], [], t0);
  assert.deepEqual(st.pass_months, ['2026-12', '2027-01']);
  assert.deepEqual(kinkoCompute([o('nakasu_pass', 480, t0, 480)], [], t0).pass_months, [], 'refunded months do not count');
  const row = (status, period_end, cancel_at_end = 0) => ({ status, period_end, cancel_at_end });
  assert.deepEqual(passCompute([], t0), { pass_active: false, pass_until: null, pass_cancel: false, pass_status: 'none' });
  assert.deepEqual(passCompute([row('active', t0 + D)], t0), { pass_active: true, pass_until: t0 + D, pass_cancel: false, pass_status: 'active' });
  assert.equal(passCompute([row('active', t0 + D, 1)], t0).pass_status, 'canceling', 'canceled passes still work until the end');
  assert.equal(passCompute([row('active', t0 - 1)], t0).pass_active, false, 'period over');
  assert.equal(passCompute([row('canceled', t0 + D)], t0).pass_active, false);
  assert.equal(passCompute([row('past_due', t0 + D)], t0).pass_status, 'past_due');
});

test('スターターパック：1人1回・革ジャンを持っている人は買えない', async () => {
  const a = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const pay = async (tok, product) => { const c = await call('POST', '/api/checkout', { product, consent: true, tab: true }, tok);
    assert.equal(c.status, 200, JSON.stringify(c.body)); await call('POST', '/api/mock/pay', { order: c.body.orderId, tab: true }); return c.body.orderId; };
  const id = await pay(a, 'starter');
  const k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.equal(k.starter, true); assert.equal(k.taxi_tickets, 1);
  const g = (await call('GET', '/api/grants', undefined, a)).body.grants.find(x => x.orderId === id);
  assert.deepEqual(g.items, { kinko: 'starter', own: 'o_leather' });
  assert.equal((await call('POST', '/api/checkout', { product: 'starter', consent: true, tab: true }, a)).status, 409, 'one per player');
  const b = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  await pay(b, 'o_leather');
  const r = await call('POST', '/api/checkout', { product: 'starter', consent: true, tab: true }, b);
  assert.equal(r.status, 409); assert.match(r.body.error, /1人1回/);
  const prods = (await call('GET', '/api/products?game=nakasu')).body.products;
  assert.equal(prods.find(p => p.id === 'nakasu_pass').sub, 'month');
  assert.match(prods.find(p => p.id === 'nakasu_pass').priceText, /月額¥480/);
  assert.equal(prods.find(p => p.id === 'starter').sub, undefined);
});

test('中洲パス：加入→二重加入はできない→解約の予約→取り消し', async () => {
  const a = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  assert.equal((await call('POST', '/api/pass/cancel', {}, a)).status, 404, 'not a member yet');
  const c = await call('POST', '/api/checkout', { product: 'nakasu_pass', consent: true, tab: true }, a);
  assert.equal(c.status, 200, JSON.stringify(c.body));
  await call('POST', '/api/mock/pay', { order: c.body.orderId, tab: true });
  let k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.equal(k.pass_active, true); assert.equal(k.pass_status, 'active');
  assert.ok(k.pass_until > Date.now() + 29 * 864e5 && k.pass_until < Date.now() + 31 * 864e5);
  assert.equal(k.pass_months.length, 1);
  assert.equal((await call('POST', '/api/checkout', { product: 'nakasu_pass', consent: true, tab: true }, a)).status, 409);
  k = (await call('POST', '/api/pass/cancel', {}, a)).body;
  assert.equal(k.pass_active, true, 'usable until the renewal date'); assert.equal(k.pass_cancel, true); assert.equal(k.pass_status, 'canceling');
  k = (await call('POST', '/api/pass/resume', {}, a)).body;
  assert.equal(k.pass_cancel, false); assert.equal(k.pass_status, 'active');
  assert.equal((await call('GET', '/api/me', undefined, a)).body.spentThisMonth, 480);
});

test('中洲パス：Stripe の通知（定期支払いの作成・毎月の更新・終了）', async () => {
  const s = (await call('POST', '/api/session', { game: 'nakasu' })).body, a = s.token;
  const hook = async obj => { const raw = JSON.stringify(obj); const r = await call('POST', '/api/stripe/webhook', raw, null, { 'Stripe-Signature': sign(raw) }); assert.equal(r.status, 200); };
  const end = Math.floor(Date.now() / 1000) + 30 * 86400;
  const sub = (status, extra = {}) => ({ id: 'sub_test_pass1', status, cancel_at_period_end: false, metadata: { user_id: s.userId, product: 'nakasu_pass' }, items: { data: [{ current_period_end: end }] }, ...extra });
  await hook({ type: 'customer.subscription.created', data: { object: sub('active') } });
  let k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.equal(k.pass_active, true); assert.equal(k.pass_until, end * 1000);
  // 2か月目の支払い：注文が1件ふえ、その月の服がもらえる。同じ請求書の再送は数えない
  const paidAt = Math.floor(Date.UTC(2027, 0, 20) / 1000);
  const inv = { id: 'in_test_renew1', billing_reason: 'subscription_cycle', amount_paid: 480, currency: 'jpy', status_transitions: { paid_at: paidAt },
    parent: { subscription_details: { subscription: 'sub_test_pass1', metadata: { user_id: s.userId } } } };
  await hook({ type: 'invoice.paid', data: { object: inv } });
  await hook({ type: 'invoice.paid', data: { object: inv } });
  await hook({ type: 'invoice.paid', data: { object: { ...inv, id: 'in_test_first', billing_reason: 'subscription_create' } } });
  k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.deepEqual(k.pass_months, ['2027-01'], 'one renewal order; the first invoice is counted by checkout instead');
  await hook({ type: 'customer.subscription.updated', data: { object: sub('active', { cancel_at_period_end: true }) } });
  assert.equal((await call('GET', '/api/kinko', undefined, a)).body.pass_status, 'canceling');
  await hook({ type: 'customer.subscription.deleted', data: { object: sub('canceled') } });
  k = (await call('GET', '/api/kinko', undefined, a)).body;
  assert.equal(k.pass_active, false); assert.equal(k.pass_status, 'none');
  // だれのものか分からない通知は無視する
  await hook({ type: 'customer.subscription.created', data: { object: { ...sub('active'), id: 'sub_test_nobody', metadata: { user_id: 'u_nobody' } } } });
});

test('進み具合の表示（セーブから）', () => {
  const { progressOf } = require('../server.js');
  assert.equal(progressOf({ v: 2, ch: 0 }), '第一部 第一章');
  assert.equal(progressOf({ v: 2, ch: 6 }), '第一部 第七章');
  assert.equal(progressOf({ v: 2, ch: 7 }), '第二部 第一章');
  assert.equal(progressOf({ v: 2, ch: 7, s2: 3 }), '第二部 第三章');
  assert.equal(progressOf({ v: 2, ch: 7, s2: 6 }), '第三部 第一章');
  assert.equal(progressOf({ v: 2, ch: 7, s2: 6, st: 64 }), '第十五部 第五章');
  assert.equal(progressOf({ v: 2, ch: 7, s2: 6, st: 65 }), '第十五部 クリア');
  assert.equal(progressOf('{bad'), '');
});

test('カジノ（中洲ナイト）: チップと見た目の品は中洲ナイトの商品・戻り先はゲーム・単体のバカラは無くなった', async () => {
  const tok = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const prods = (await call('GET', '/api/products?game=nakasu')).body.products;
  const bx = prods.filter(p => p.id.startsWith('bx_'));
  assert.equal(bx.length, 9);
  assert.equal((await call('GET', '/api/products?game=baccarat')).body.products?.some(p => p.id.startsWith('bx_')) || false, false);
  const c = await call('POST', '/api/checkout', { product: 'bx_felt_royal', consent: true }, tok);
  assert.equal(c.status, 200);
  const pay = await call('POST', '/api/mock/pay', { order: new URL(c.body.url).searchParams.get('order') });
  assert.equal(pay.body.redirect, 'https://nakasu.example/?purchase=success&session_id=mock');
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants;
  assert.deepEqual(g[0].items, { own: 'bx_felt_royal' });
  const about = await (await fetch(base + '/about')).text();
  assert.match(about, /テーブル「ロイヤルブルー」/);
  assert.doesNotMatch(about, /バーチャル バカラ/);
});

test('カジノのチップ: 180日の期限つきで受け取る・換金はゲーム内のお金だけ・本番は承認の設定まで売らない', async () => {
  const tok = (await call('POST', '/api/session', { game: 'nakasu' })).body.token;
  const prods = (await call('GET', '/api/products?game=nakasu')).body.products;
  const pk = prods.filter(p => p.items.chips);
  assert.ok(pk.length >= 3 && pk.every(p => p.onSale === true && /換金はゲーム内のお金だけ/.test(p.desc)), 'test payments sell chips');
  const t0 = Date.now();
  const c = await call('POST', '/api/checkout', { product: 'bx_chips_s', consent: true }, tok);
  assert.equal(c.status, 200);
  await call('POST', '/api/mock/pay', { order: new URL(c.body.url).searchParams.get('order') });
  const g = (await call('GET', '/api/grants', undefined, tok)).body.grants[0].items;
  assert.equal(g.chips, 30000);
  assert.ok(Math.abs(g.exp - (t0 + 180 * 864e5)) < 60e3, 'expires 180 days after payment');

  const { spawn } = require('node:child_process');
  const port = 19000 + Math.floor(Math.random() * 1000);
  const env = { ...process.env, PORT: String(port), PAYMENT_MODE: 'stripe', NODE_ENV: 'production', DB_PATH: path.join(tmp, 'prod2.db'),
    STRIPE_SECRET_KEY: 'sk_test_x', STRIPE_WEBHOOK_SECRET: 'whsec_x', SELLER_NAME: 'x', SELLER_EMAIL: 'x@example.com', SALES_DISABLED: '', CASINO_CHIPS_APPROVED: '' };
  const child = spawn(process.execPath, ['--disable-warning=ExperimentalWarning', path.join(__dirname, '..', 'server.js')], { env, stdio: 'ignore' });
  try {
    const url = `http://127.0.0.1:${port}`;
    for (let i = 0; i < 50; i++) { try { await fetch(url + '/api/health'); break; } catch { await new Promise(r => setTimeout(r, 100)); } }
    const ps = (await (await fetch(url + '/api/products?game=nakasu')).json()).products;
    assert.ok(ps.filter(p => p.items.chips).every(p => p.onSale === false));
    const tk = (await (await fetch(url + '/api/session', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ game: 'nakasu' }) })).json()).token;
    const r = await fetch(url + '/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tk }, body: JSON.stringify({ product: 'bx_chips_s', consent: true }) });
    assert.equal(r.status, 503);
    assert.equal((await r.json()).error, 'チップの販売は準備中です');
  } finally { child.kill(); }
});
