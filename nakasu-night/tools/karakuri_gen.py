# からくり箱（裏ストーリー「留置場の二十日」）の並びを作る道具（2026年12月22日）。
# 盤は w×h のマス。駒は 4 種類で、盤は1行ずつつないだ文字列で表す。
#   K/k … 鍵（2×2。K が左上、k がほかの3マス）
#   V/v … 縦（1×2。V が上、v が下）
#   B/b … 横（2×1。B が左、b が右）
#   S   … 1×1
#   .   … 空き
# 1手＝1つの駒を縦か横にまっすぐ1マス以上動かす。鍵の左上が ((w-2)/2, h-2) に来たら解けた（出口は下の真ん中）。
# 同じ形の駒は区別しないので、並びの文字列がそのまま状態になる。
#
# 使い方：python3 tools/karakuri_gen.py explore [種類 …]   … 駒の組み合わせごとに、届く最長の手数を調べる
#         python3 tools/karakuri_gen.py make                … 10箱を作り、index.html に入れる1行（const KARA=…;）を出す
import collections, json, random, sys
from concurrent.futures import ProcessPoolExecutor

SH = {'K': (2, 2), 'V': (1, 2), 'B': (2, 1), 'S': (1, 1)}
LOW = {'K': 'k', 'V': 'v', 'B': 'b'}


def goal_of(w, h):
  return (h - 2) * w + (w - 2) // 2


def is_goal(w, h, b):
  return b[goal_of(w, h)] == 'K'


def shape_ok(w, h, b):
  """駒の形が正しく、鍵がちょうど1つあるか。"""
  if len(b) != w * h or b.count('K') != 1:
    return False
  seen = [False] * (w * h)
  for i, c in enumerate(b):
    if c == '.':
      seen[i] = True
      continue
    if c not in SH:
      continue
    pw, ph = SH[c]
    x, y = i % w, i // w
    if x + pw > w or y + ph > h:
      return False
    for j in range(ph):
      for k in range(pw):
        t = (y + j) * w + x + k
        want = c if (j, k) == (0, 0) else LOW[c]
        if b[t] != want or seen[t]:
          return False
        seen[t] = True
  return all(seen)


def pieces(w, h, b):
  return [(c, i % w, i // w) for i, c in enumerate(b) if c in SH]


def moves(w, h, b):
  """(x, y, dx, dy, n, 新しい並び) を返す。(x, y) は動かす駒の左上。"""
  out = []
  for c, x, y in pieces(w, h, b):
    pw, ph = SH[c]
    own = [(y + j) * w + x + k for j in range(ph) for k in range(pw)]
    base = list(b)
    for t in own:
      base[t] = '.'
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
      n = 1
      while True:
        nx, ny = x + dx * n, y + dy * n
        if nx < 0 or ny < 0 or nx + pw > w or ny + ph > h:
          break
        cells = [(ny + j) * w + nx + k for j in range(ph) for k in range(pw)]
        if any(base[t] != '.' for t in cells):
          break
        g = base[:]
        for idx, t in enumerate(cells):
          g[t] = c if idx == 0 else LOW[c]
        out.append((x, y, dx, dy, n, ''.join(g)))
        n += 1
  return out


def solve(w, h, b):
  """いちばん短い解き方（(x, y, dx, dy, n) の並び）。解けなければ None。"""
  if is_goal(w, h, b):
    return []
  prev = {b: None}
  q = collections.deque([b])
  while q:
    s = q.popleft()
    for x, y, dx, dy, n, t in moves(w, h, s):
      if t in prev:
        continue
      prev[t] = (s, (x, y, dx, dy, n))
      if is_goal(w, h, t):
        path = []
        while prev[t] is not None:
          s0, mv = prev[t]
          path.append(mv)
          t = s0
        return path[::-1]
      q.append(t)
  return None


def random_board(w, h, spec, rnd):
  for _ in range(2000):
    g = ['.'] * (w * h)
    ok = True
    for c in spec:
      pw, ph = SH[c]
      cand = [(x, y) for y in range(h - ph + 1) for x in range(w - pw + 1)
              if all(g[(y + j) * w + x + k] == '.' for j in range(ph) for k in range(pw))]
      if not cand:
        ok = False
        break
      x, y = rnd.choice(cand)
      for j in range(ph):
        for k in range(pw):
          g[(y + j) * w + x + k] = c if (j, k) == (0, 0) else LOW[c]
    if ok:
      return ''.join(g)
  return None


def component(w, h, start, limit=2_000_000):
  """start からたどれる並びを全部たどり、解けた並びからの距離（最短の手数）をつける。"""
  adj = {}
  q = collections.deque([start])
  adj[start] = None
  while q:
    s = q.popleft()
    ns = [m[5] for m in moves(w, h, s)]
    adj[s] = ns
    for t in ns:
      if t not in adj:
        adj[t] = None
        q.append(t)
    if len(adj) > limit:
      return None
  goals = [s for s in adj if is_goal(w, h, s)]
  if not goals:
    return None
  d = {s: 0 for s in goals}
  q = collections.deque(goals)
  while q:
    s = q.popleft()
    for t in adj[s]:
      if t not in d:
        d[t] = d[s] + 1
        q.append(t)
  return d


def parse_spec(spec):
  out = ''
  num = ''
  for ch in spec + ' ':
    if ch.isdigit():
      num += ch
    else:
      if out and num:
        out = out[:-1] + out[-1] * int(num)
      num = ''
      if ch in SH:
        out += ch
  return out


def _explore_one(args):
  w, h, spec, seed = args
  rnd = random.Random(seed)
  b = random_board(w, h, parse_spec(spec), rnd)
  if b is None:
    return (spec, seed, -1, 0)
  d = component(w, h, b)
  if not d:
    return (spec, seed, -1, 0)
  return (spec, seed, max(d.values()), len(d))


def explore(specs, seeds=24, w=4, h=5):
  jobs = [(w, h, sp, sd) for sp in specs for sd in range(seeds)]
  best = {}
  with ProcessPoolExecutor() as ex:
    for sp, sd, far, n in ex.map(_explore_one, jobs):
      if far > best.get(sp, (-1,))[0]:
        best[sp] = (far, sd, n)
  for sp in specs:
    print(sp, 'best far', best.get(sp))


# 10箱：(駒の組み合わせ, 乱数の種, 狙う最短の手数)。種は explore で調べて、狙う手数に届く盤を選んだ。
# 狙う手数が None の箱は、その盤でいちばん遠い並び（最長の手数）を使う。
BOXES = [
  (4, 5, 'K1V4B2S2', 5, 12, 1),
  (4, 5, 'K1V5S4', 0, 20, 2),
  (4, 5, 'K1V4B1S3', 0, 30, 3),
  (4, 5, 'K1V4B1S3', 0, 40, 4),
  (4, 5, 'K1V2B2S6', 0, 50, 5),
  (4, 5, 'K1V2B3S4', 0, 60, 6),
  (4, 5, 'K1V3B2S4', 1, 80, 7),
  (4, 5, 'K1V2B3S4', 0, 88, 8),
  (4, 5, 'K1V3B2S4', 1, 95, 9),
  (4, 5, 'K1V2B3S4', 0, 120, 10),
]  # (幅, 高さ, 駒, 乱数の種, 狙う最短の手数, 選ぶ時の種)。箱入り娘と同じ駒の組（K1V4B1S4）は、有名な並びと同じつながりになるので使わない


def _make_one(args):
  w, h, spec, seed, target, pick = args
  rnd = random.Random(seed)
  b = random_board(w, h, parse_spec(spec), rnd)
  d = component(w, h, b)
  if target is None:
    far = max(d.values())
    cand = sorted(s for s, v in d.items() if v == far)
  else:
    cand = sorted(s for s, v in d.items() if v == target)
  if not cand:
    return None
  s = random.Random(pick).choice(cand)
  return {'w': w, 'h': h, 'b': s, 'min': d[s]}


def make():
  with ProcessPoolExecutor() as ex:
    out = list(ex.map(_make_one, BOXES))
  for i, k in enumerate(out):
    print(i + 1, k and k['min'], k and k['b'], file=sys.stderr)
  print('const KARA=' + json.dumps(out, separators=(',', ':')) + ';')


if __name__ == '__main__':
  if sys.argv[1:2] == ['explore']:
    explore(sys.argv[2:] or ['K1V4B1S4'])
  elif sys.argv[1:2] == ['make']:
    make()
  else:
    print(__doc__ or 'explore / make')
