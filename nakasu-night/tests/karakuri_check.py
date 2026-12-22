# からくり箱（裏ストーリー「留置場の二十日」）の10の並びを確かめる（2026年12月22日）。ブラウザは使わない。
# 使い方：python3 tests/karakuri_check.py          … 並びの検査
#         python3 tests/karakuri_check.py --replay … 各箱の最短の解き方を JSON で出す（tests/ura_check.py が使う）
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from karakuri_gen import solve, shape_ok, goal_of, component  # noqa: E402

CLASSIC = 'VKkV' + 'vkkv' + 'VBbV' + 'vSSv' + 'S..S'  # 箱入り娘のはじめの形（使わない）


def load_kara():
  src = open(os.path.join(HERE, '..', 'web', 'index.html'), encoding='utf-8').read()
  m = re.search(r'const KARA=(\[.*?\]);', src)
  return json.loads(m.group(1)) if m else None


def main():
  K = load_kara()
  if '--replay' in sys.argv:
    print(json.dumps([{'i': i, 'moves': solve(k['w'], k['h'], k['b'])} for i, k in enumerate(K)]))
    return 0
  res = []

  def check(name, ok, info=''):
    res.append(bool(ok)); print(('OK  ' if ok else 'NG  ') + name, info if not ok else '')
  check('KARA が index.html にある', K is not None)
  if K is None:
    print(f'{sum(res)}/{len(res)} OK'); return 1
  check('箱は10個', len(K) == 10, len(K))
  mins = []
  for i, k in enumerate(K):
    w, h, b = k['w'], k['h'], k['b']
    good = len(b) == w * h and shape_ok(w, h, b)
    check(f'{i+1}箱目：盤の大きさと駒の形が正しい', good, b)
    if not good:
      mins.append(-1); continue
    p = solve(w, h, b)
    n = len(p) if p is not None else -1
    mins.append(n)
    check(f'{i+1}箱目：解けて、最短の手数が記録どおり（{k["min"]}手）', n == k['min'], n)
  check('最短の手数が1箱目から10箱目へ増えていく', all(mins[i] < mins[i + 1] for i in range(len(mins) - 1)), mins)
  check('7〜10箱目は最短80手以上', all(m >= 80 for m in mins[6:]), mins[6:])
  check('10個とも違う並び', len({k['b'] for k in K}) == len(K))
  check('有名な並び（箱入り娘のはじめの形）を使っていない', all(k['b'] != CLASSIC for k in K))
  fam = component(4, 5, CLASSIC) or {}
  check('箱入り娘のはじめの形からたどれる並び（25,955通り）は使っていない', len(fam) == 25955 and all(k['b'] not in fam for k in K), len(fam))
  check('はじめから解けている箱はない', all(k['b'][goal_of(k['w'], k['h'])] != 'K' for k in K))
  print(f'{sum(res)}/{len(res)} OK')
  return 0 if all(res) else 1


if __name__ == '__main__':
  sys.exit(main())
