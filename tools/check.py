"""Compare main.py with a checker on generated boards.

usage: check.py CHECKER MAXUNK SEED COUNT RMIN RMAX CMIN CMAX [KIND]
Boards with more than MAXUNK unknown cells are dropped (0: keep all)."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
py = sys.executable


def run(script, data):
    return subprocess.run([py, '-P', '-s', script], input=data, capture_output=True,
                          text=True, check=True).stdout.split()


def main():
    checker, maxunk, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    rest = sys.argv[5:]
    boards = []
    s = seed
    while len(boards) < count:
        txt = subprocess.run([py, os.path.join(here, 'gen.py'), str(s), '200'] + rest,
                             capture_output=True, text=True, check=True).stdout.split('\n')
        s += 1
        p = 1
        for _ in range(int(txt[0])):
            R, C, M = map(int, txt[p].split())
            rows = txt[p + 1:p + 1 + R]
            p += 1 + R
            unk = sum(row.count('?') for row in rows)
            if maxunk and unk > maxunk:
                continue
            boards.append((R, C, M, rows))
    boards = boards[:count]
    data = str(len(boards)) + '\n' + ''.join(
        '%d %d %d\n' % b[:3] + ''.join(r + '\n' for r in b[3]) for b in boards)
    a = run(os.path.join(root, 'main.py'), data)
    b = run(os.path.join(here, checker), data)
    bad = 0
    skipped = 0
    for i in range(len(boards)):
        if b[2 * i] == 'SKIP':
            skipped += 1
            continue
        if a[2 * i:2 * i + 2] != b[2 * i:2 * i + 2]:
            bad += 1
            if bad <= 5:
                R, C, M, rows = boards[i]
                print('MISMATCH', R, C, M, rows, 'main', a[2 * i:2 * i + 2], 'chk', b[2 * i:2 * i + 2])
    nontriv = sum(1 for i in range(len(boards)) if b[2 * i:2 * i + 2] != ['0', '0'])
    print('boards', len(boards), 'skipped', skipped, 'mismatch', bad, 'nonzero answers', nontriv)


main()
