import tempfile
from statistics import median
from time import perf_counter as clock

from storage import change, connect, order, orders, setup, stats

with tempfile.TemporaryDirectory() as t:
    db = connect(t + "/speed.db")
    with db:
        setup(db, "onlytest", True)
    for n in (100, 1000, 5000):
        with db:
            for i in range(len(orders(db)), n):
                k = order(db, i % 6 + 1, [1, 3], "", "2026-12-10")
                change(db, k, 2, "2026-12-10")
        for f in [
            lambda: orders(db),
            lambda: orders(db, 1),
            lambda: stats(db, "2026-12-01", "2026-12-31"),
        ]:
            f()
            samples = []
            for _ in range(11):
                a = clock()
                f()
                samples.append((clock() - a) * 1000)
            print(n, round(median(samples), 2), round(max(samples), 2))
    db.close()
