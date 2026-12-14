import sqlite3
import unittest

import storage as s

D = "2026-12-10"


class Checks(unittest.TestCase):
    def setUp(self):
        self.db = s.connect(":memory:")
        with self.db:
            s.setup(self.db, "garotest", True)

    def tearDown(self):
        self.db.close()

    def test_login(self):
        self.assertTrue(s.check(self.db, "garotest"))
        self.assertFalse(s.check(self.db, "garoTEST"))

    def test_empty(self):
        d = s.connect(":memory:")
        with d:
            s.setup(d, "abcdefgh", False)
        self.assertEqual(s.orders(d), [])
        d.close()

    def test_phone(self):
        with self.assertRaises(sqlite3.IntegrityError):
            s.save(self.db, "clients", 0, ["Копия", "8 (000) 000-00-01"])

    def test_badphone(self):
        with self.assertRaises(ValueError):
            s.save(self.db, "clients", 0, ["Имя", "123"])

    def test_price(self):
        for v in ["0", "-1", "1.50", "10000000"]:
            with self.assertRaises(ValueError):
                s.save(self.db, "services", 0, ["Проверка", v])

    def test_car(self):
        with self.assertRaises(ValueError):
            s.save(self.db, "cars", 1, [2, "Модель", "А101АА124"])

    def test_delete(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("delete from clients where id=1")

    def test_history(self):
        self.assertEqual([x[0] for x in s.orders(self.db, 1)], [7, 1])

    def test_zero(self):
        with self.assertRaises(ValueError):
            s.order(self.db, 1, [], "", D)

    def test_rollback(self):
        with self.assertRaises(ValueError), self.db:
            s.order(self.db, 1, [1, 123], "", D)
        self.assertEqual(
            self.db.execute("select count(*) from orders").fetchone()[0], 10
        )

    def test_snapshot(self):
        k = s.order(self.db, 1, [1, 3], "", D)
        s.save(self.db, "services", 1, ["Масло", "1100"])
        self.assertEqual(s.orders(self.db, k=k)[0][7], 1300)
        j = s.order(self.db, 1, [1, 3], "", D)
        self.assertEqual(s.orders(self.db, k=j)[0][7], 1500)

    def test_period(self):
        day = "2000-01-01"
        k = s.order(self.db, 1, [1, 3], "", day)
        for i, expected in [(0, []), (1, []), (2, [(day, 1, 1300)]), (3, [])]:
            s.change(self.db, k, i, day)
            self.assertEqual(s.stats(self.db, day, day), expected)

    def test_repeat(self):
        k = s.order(self.db, 1, [1], "", D)
        s.change(self.db, k, 2, D)
        s.change(self.db, k, 2, "2026-12-11")
        self.assertEqual(s.orders(self.db, k=k)[0][9], D)


if __name__ == "__main__":
    unittest.main(verbosity=2)
