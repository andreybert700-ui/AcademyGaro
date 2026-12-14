import hashlib
import re
import secrets
import sqlite3
from datetime import date, timedelta

states = ["Принят", "В работе", "Выполнен", "Отменён"]
fields = {
    "clients": ["Имя клиента", "Телефон"],
    "cars": ["Клиент", "Марка и модель", "Госномер"],
    "services": ["Услуга", "Цена, ₽"],
}


def password(p, salt):
    return hashlib.pbkdf2_hmac("sha256", p.encode(), salt, 310000)


def connect(path):
    db = sqlite3.connect(path)
    db.execute("pragma foreign_keys=on")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS admin(salt BLOB, digest BLOB);
    CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY,name TEXT,phone TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS cars(id INTEGER PRIMARY KEY,client INTEGER REFERENCES clients,model TEXT,plate TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY,title TEXT UNIQUE,price INTEGER CHECK(price>0));
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,car INTEGER REFERENCES cars,created TEXT,status INTEGER CHECK(status BETWEEN 0 AND 3),closed TEXT,note TEXT);
    CREATE TABLE IF NOT EXISTS items(ord INTEGER REFERENCES orders,service INTEGER REFERENCES services,title TEXT,price INTEGER,PRIMARY KEY(ord,service));
    CREATE INDEX IF NOT EXISTS by_car ON orders(car);
    CREATE INDEX IF NOT EXISTS by_closed ON orders(status,closed);
    """)
    return db


def check(db, p):
    a = db.execute("SELECT * FROM admin").fetchone()
    return bool(a and secrets.compare_digest(a[1], password(p, a[0])))


def setup(db, p, demo):
    if len(p) < 8 or not p.strip():
        raise ValueError("Минимум 8 символов")
    salt = secrets.token_bytes(16)
    db.execute("INSERT INTO admin VALUES(?,?)", (salt, password(p, salt)))
    if not demo:
        return
    for i, (name, model, plate) in enumerate(
        zip(
            [
                "Илья Миронов",
                "Анна Ветрова",
                "Олег Орлов",
                "Нина Смирнова",
                "Лев Волков",
                "Мария Соколова",
            ],
            [
                "Toyota Camry",
                "Kia Rio",
                "Lada Vesta",
                "Škoda Rapid",
                "Renault Logan",
                "Mazda 3",
            ],
            ["А101АА124", "В202ВВ24", "Е303ЕЕ124", "К404КК24", "М505ММ124", "Н606НН24"],
        ),
        1,
    ):
        save(db, "clients", 0, [name, f"+7000000000{i}"])
        save(db, "cars", 0, [i, model, plate])
    for name, cost in zip(
        [
            "Замена масла",
            "Диагностика ходовой",
            "Замена воздушного фильтра",
            "Шиномонтаж комплекта",
            "Проверка аккумулятора",
            "Регулировка углов колёс",
            "Замена свечей",
        ],
        [900, 1200, 400, 3200, 500, 2400, 1600],
    ):
        save(db, "services", 0, [name, str(cost)])
    for i, s in enumerate([2, 3, 2, 2, 2, 2, 1, 0, 1, 0]):
        day = (date.today() - timedelta(days=(9 - i) // 2)).isoformat()
        order(db, i % 6 + 1, [i % 7 + 1, (i + 2) % 7 + 1], "", day)
        change(db, i + 1, s, day)


def save(db, t, k, v):
    if not all(str(x).strip() and len(str(x)) <= 90 for x in v):
        raise ValueError("Заполните все поля, до 90 символов")
    if t == "clients":
        n = re.sub(r"[ +()-]", "", v[1])
        if not re.fullmatch("[78][0-9]{10}", n):
            raise ValueError("Введите 11 цифр с 7 или 8")
        v[1] = "+7" + n[1:]
        cols = "name,phone"
    elif t == "cars":
        v[2] = "".join(v[2].upper().split())
        if not re.fullmatch("[А-ЯA-Z0-9]{5,12}", v[2]):
            raise ValueError("Проверьте госномер")
        if (
            k
            and db.execute(
                "SELECT 1 FROM orders JOIN cars ON car=cars.id WHERE car=? AND client<>?",
                (k, v[0]),
            ).fetchone()
        ):
            raise ValueError("У автомобиля есть заказы. Изменение владельца запрещено")
        cols = "client,model,plate"
    elif t == "services":
        if not re.fullmatch("[0-9]{1,7}", v[1]) or int(v[1]) < 1:
            raise ValueError("Цена от 1 до 9 999 999 целых рублей")
        cols = "title,price"
    else:
        raise ValueError()
    args = ",".join("?" * len(v))
    if k:
        db.execute(f"UPDATE {t} SET ({cols})=({args}) WHERE id=?", v + [k])
    else:
        db.execute(f"INSERT INTO {t}({cols}) VALUES({args})", v)


def order(db, car, ids, note, day):
    if not ids:
        raise ValueError("Выберите хотя бы одну услугу")
    if len(note) > 300:
        raise ValueError("Примечание до 300 символов")
    k = db.execute(
        "INSERT INTO orders(car,created,status,note) VALUES(?,?,0,?)", (car, day, note)
    ).lastrowid
    for i in ids:
        if not db.execute(
            "INSERT INTO items SELECT ?,id,title,price FROM services WHERE id=?", (k, i)
        ).rowcount:
            raise ValueError("Услуга отсутствует")
    return k


def change(db, k, s, day):
    db.execute(
        "UPDATE orders SET status=?,closed=CASE WHEN ?=2 THEN COALESCE(closed,?) END WHERE id=?",
        (s, s, day, k),
    )


query = """SELECT o.id,created,model,plate,name,phone,status,sum(price),note,closed,car
FROM orders o JOIN cars c ON car=c.id JOIN clients a ON client=a.id JOIN items i ON i.ord=o.id """


def orders(db, car=0, k=0):
    return db.execute(
        query
        + "WHERE (?=0 OR car=?) AND (?=0 OR o.id=?) GROUP BY o.id ORDER BY o.id DESC",
        (car, car, k, k),
    ).fetchall()


def stats(db, start, end):
    return db.execute(
        "SELECT closed,count(distinct ord),sum(price) FROM orders JOIN items ON orders.id=ord WHERE status=2 AND closed BETWEEN ? AND ? GROUP BY closed ORDER BY closed DESC",
        (start, end),
    ).fetchall()
