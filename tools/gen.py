"""Seeded board generator, modelled on the kinds the rules list.

usage: gen.py SEED T RMIN RMAX CMIN CMAX [KIND]
KIND: progress, endgame, scatter, openings, mix (default mix)."""
import random
import sys


def neighbours(R, C, r, c):
    for rr in range(r - 1, r + 2):
        for cc in range(c - 1, c + 2):
            if (rr != r or cc != c) and 0 <= rr < R and 0 <= cc < C:
                yield rr, cc


def make(rng, R, C, kind):
    cells = [(r, c) for r in range(R) for c in range(C)]
    if kind == 'mix':
        kind = rng.choice(['progress', 'endgame', 'scatter', 'openings', 'dense'])
    dens = {
        'progress': rng.uniform(0.12, 0.32),
        'endgame': rng.uniform(0.1, 0.3),
        'scatter': rng.uniform(0.1, 0.35),
        'openings': rng.uniform(0.06, 0.15),
        'dense': rng.uniform(0.3, 0.45),
    }[kind]
    clear = set()
    if kind == 'progress':
        r0, c0 = rng.randrange(R), rng.randrange(C)
        clear = {(r0, c0)} | set(neighbours(R, C, r0, c0))
    pool = [p for p in cells if p not in clear]
    m = min(len(pool), int(round(dens * R * C)))
    mines = set(rng.sample(pool, m))
    num = {}
    for r, c in cells:
        num[(r, c)] = sum(1 for q in neighbours(R, C, r, c) if q in mines)
    safe = [p for p in cells if p not in mines]
    shown = set()

    def flood(start):
        st = [start]
        while st:
            p = st.pop()
            if p in shown or p in mines:
                continue
            shown.add(p)
            if num[p] == 0:
                st.extend(neighbours(R, C, *p))

    if kind == 'progress':
        flood((r0, c0))
        extra = rng.randrange(0, 1 + len(safe) // 4)
        for _ in range(extra):
            edge = [q for p in shown for q in neighbours(R, C, *p) if q not in shown and q not in mines]
            if not edge:
                break
            shown.add(rng.choice(edge))
    elif kind == 'endgame':
        hide = rng.uniform(0.05, 0.3)
        shown = {p for p in safe if rng.random() >= hide}
    elif kind == 'scatter' or kind == 'dense':
        q = rng.uniform(0.2, 0.7)
        shown = {p for p in safe if rng.random() < q}
    elif kind == 'openings':
        zeros = [p for p in safe if num[p] == 0]
        rng.shuffle(zeros)
        for z in zeros[:rng.randint(1, 4)]:
            flood(z)
    rows = []
    for r in range(R):
        rows.append(''.join(str(num[(r, c)]) if (r, c) in shown else '?' for c in range(C)))
    return len(mines), rows


def main():
    seed = int(sys.argv[1])
    T = int(sys.argv[2])
    rmin, rmax, cmin, cmax = map(int, sys.argv[3:7])
    kind = sys.argv[7] if len(sys.argv) > 7 else 'mix'
    rng = random.Random(seed)
    out = [str(T)]
    for _ in range(T):
        R = rng.randint(rmin, rmax)
        C = rng.randint(cmin, cmax)
        m, rows = make(rng, R, C, kind)
        out.append('%d %d %d' % (R, C, m))
        out.extend(rows)
    sys.stdout.write('\n'.join(out) + '\n')


main()
