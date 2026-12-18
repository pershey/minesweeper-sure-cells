"""Time main.solve on many generated boards and print the slowest ones.

usage: hardest.py SEED FILES RMIN RMAX CMIN CMAX KIND [TOP]"""
import os
import subprocess
import sys
import time

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import main as m  # noqa: E402


def main():
    seed, files = int(sys.argv[1]), int(sys.argv[2])
    rest = sys.argv[3:8]
    top = int(sys.argv[8]) if len(sys.argv) > 8 else 5
    res = []
    total = 0.0
    for s in range(seed, seed + files):
        txt = subprocess.run([sys.executable, os.path.join(here, 'gen.py'), str(s), '32'] + rest,
                             capture_output=True, text=True, check=True).stdout.split('\n')
        p = 1
        for _ in range(int(txt[0])):
            R, C, M = map(int, txt[p].split())
            rows = txt[p + 1:p + 1 + R]
            p += 1 + R
            t0 = time.perf_counter()
            m.solve(R, C, M, rows)
            dt = time.perf_counter() - t0
            total += dt
            res.append((dt, R, C, M, rows))
    res.sort(reverse=True)
    print('boards', len(res), 'total %.3f s' % total, 'mean %.2f ms' % (1000 * total / len(res)))
    for dt, R, C, M, rows in res[:top]:
        print('%.1f ms' % (dt * 1000), R, C, M)
        print('\n'.join(rows))


main()
