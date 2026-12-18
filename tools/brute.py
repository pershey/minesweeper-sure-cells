"""Plain checker: try every placement of the M mines on the unknown cells.

Only for small boards. Reads a batch on stdin, writes "MINES SAFE" lines."""
import sys
from itertools import combinations


def solve(R, C, M, rows):
    unk = [(r, c) for r in range(R) for c in range(C) if rows[r][c] == '?']
    idx = {p: i for i, p in enumerate(unk)}
    digs = []
    for r in range(R):
        for c in range(C):
            ch = rows[r][c]
            if ch != '?':
                nb = [idx[(rr, cc)] for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
                      if (rr, cc) in idx]
                digs.append((nb, int(ch)))
    n = len(unk)
    ever_mine = [False] * n
    ever_safe = [False] * n
    found = 0
    for comb in combinations(range(n), M):
        s = set(comb)
        ok = True
        for nb, v in digs:
            if sum(1 for x in nb if x in s) != v:
                ok = False
                break
        if not ok:
            continue
        found += 1
        for i in range(n):
            if i in s:
                ever_mine[i] = True
            else:
                ever_safe[i] = True
    assert found, "no valid placement"
    mines = sum(1 for i in range(n) if not ever_safe[i])
    safe = sum(1 for i in range(n) if not ever_mine[i])
    return mines, safe


def main():
    tok = sys.stdin.read().split()
    t = int(tok[0])
    p = 1
    for _ in range(t):
        R, C, M = int(tok[p]), int(tok[p + 1]), int(tok[p + 2])
        p += 3
        rows = tok[p:p + R]
        p += R
        print(*solve(R, C, M, rows))


main()
