import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

from PyQt5 import QtCore as C
from PyQt5 import QtGui as G
from PyQt5 import QtWidgets as W
from PyQt5.QtPrintSupport import QPrinter

import storage as S

titles = ["Обзор", "Клиенты", "Автомобили", "Услуги", "Заказы", "Статистика"]
keys = ["", "clients", "cars", "services", "", ""]
colors = ["#215abb", "#aa5c00", "#08715a", "#995470"]
style = """
QWidget{font:15px "Segoe UI","DejaVu Sans";color:#142942;background:#f3f6fb}
QWidget#nav,QWidget#nav *{background:#112740;color:#c2d3e6}
QWidget#nav QPushButton{text-align:left;padding:13px;border:none;}
QWidget#nav QPushButton:hover,QWidget#nav QPushButton:checked{background:#214679;color:white}
QWidget#nav QLabel#logo{font-size:21px;font-weight:bold;color:white;padding:18px 4px}
QLabel#title{font-size:26px;font-weight:bold}
QLabel#sub{font-size:18px;font-weight:bold;padding:6px 0}
QLabel#card{background:white;border:1px solid #dfe6f2;border-radius:10px;padding:17px}
QPushButton,QLineEdit,QComboBox,QDateEdit{background:white;border:1px solid #cfdaea;border-radius:7px;padding:9px 12px}
QPushButton:hover{background:#e2edff}
QPushButton#primary{background:#245ee5;color:white;border:1px solid #245ee5;font-weight:bold}
QPushButton#primary:hover{background:#194abf}
QLineEdit:focus,QComboBox:focus{border:1px solid #245ee5}
QTableWidget,QListWidget{background:white;border:1px solid #dfe6f2;border-radius:8px;outline:none;selection-background-color:#dae9ff;selection-color:#163666}
QTableWidget::item{border-bottom:1px solid #edf1f7;padding:5px}
QListWidget::item{padding:7px}
QHeaderView::section{background:#e7edf7;border:none;color:#47607a;padding:10px;text-align:left}
QCheckBox{padding:6px}
"""


def rub(n):
    return f"{n:,} ₽".replace(",", " ")


def dt(s):
    return ".".join(s.split("-")[::-1])


def label(t, kind=""):
    w = W.QLabel(t)
    w.setObjectName(kind)
    w.setTextFormat(C.Qt.PlainText)
    w.setWordWrap(True)
    return w


def btn(t, fn, primary=False):
    w = W.QPushButton(t)
    w.clicked.connect(lambda: fn())
    w.setCursor(C.Qt.PointingHandCursor)
    if primary:
        w.setObjectName("primary")
    return w


def row(l, *args):
    h = W.QHBoxLayout()
    l.addLayout(h)
    for w in args:
        if w is None:
            h.addStretch()
        else:
            h.addWidget(w)
    return h


def dialog(parent, title):
    d = W.QDialog(parent)
    d.setWindowTitle("Академия Гаро")
    d.setMinimumWidth(490)
    l = W.QVBoxLayout(d)
    l.setContentsMargins(26, 24, 26, 24)
    l.setSpacing(12)
    l.addWidget(label(title, "title"))
    return d, l


def table(l, heads, rows, fn=None):
    t = W.QTableWidget(len(rows), len(heads))
    t.setHorizontalHeaderLabels(heads)
    t.verticalHeader().hide()
    t.setShowGrid(False)
    t.verticalHeader().setDefaultSectionSize(46)
    t.setSelectionBehavior(t.SelectRows)
    t.setSelectionMode(t.SingleSelection)
    t.setEditTriggers(t.NoEditTriggers)
    h = t.horizontalHeader()
    h.setDefaultAlignment(C.Qt.AlignLeft | C.Qt.AlignVCenter)
    for j, name in enumerate(heads):
        h.setSectionResizeMode(
            j,
            W.QHeaderView.Stretch
            if name in ["Автомобиль", "Клиент", "Услуга", "Дата", "Имя клиента"]
            else W.QHeaderView.ResizeToContents,
        )
    for i, r in enumerate(rows):
        for j, x in enumerate(r):
            a = W.QTableWidgetItem(str(x))
            a.setToolTip(str(x))
            if heads[j] == "Статус":
                a.setForeground(G.QColor(colors[S.states.index(x)]))
            t.setItem(i, j, a)
    if fn:
        t.cellDoubleClicked.connect(lambda i, j: fn(i))
    l.addWidget(t, 1)
    if rows:
        t.selectRow(0)
    else:
        t.setToolTip("Нет записей")
    return t


def commit(d, db, fn):
    try:
        with db:
            fn()
    except (ValueError, sqlite3.Error) as e:
        msg = str(e)
        if "UNIQUE" in msg:
            msg = "Такая запись уже есть. Проверьте телефон, номер или название."
        if "FOREIGN KEY" in msg:
            msg = "Запись используется. Сначала проверьте связанные данные."
        W.QMessageBox.warning(d, "Проверка данных", msg)
        return False
    return True


def login(db):
    first = not db.execute("select 1 from admin").fetchone()
    d, l = dialog(None, "Академия Гаро")
    l.addWidget(
        label("Создайте пароль администратора" if first else "Вход в систему", "sub")
    )
    u = W.QLineEdit("admin")
    p = W.QLineEdit()
    p.setPlaceholderText("Пароль • минимум 8 символов")
    p.setEchoMode(p.Password)
    l.addWidget(u)
    l.addWidget(p)
    u.setReadOnly(bool(first))
    demo = W.QCheckBox("Добавить учебные данные")
    if first:
        l.addWidget(demo)

    def enter():
        if u.text() == "admin":
            if first:
                if commit(d, db, lambda: S.setup(db, p.text(), demo.isChecked())):
                    d.accept()
                return
            if S.check(db, p.text()):
                d.accept()
                return
        W.QMessageBox.warning(d, "Вход", "Неверный логин или пароль")

    b = btn("Создать базу" if first else "Войти", enter, True)
    b.setDefault(True)
    l.addWidget(b)
    p.setFocus()
    return d.exec_()


class App(W.QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("Академия Гаро")
        self.resize(1160, 720)
        self.outer = W.QHBoxLayout(self)
        self.outer.setContentsMargins(0, 0, 0, 0)
        self.outer.setSpacing(0)
        nav = W.QFrame()
        nav.setObjectName("nav")
        nav.setFixedWidth(220)
        self.outer.addWidget(nav)
        l = W.QVBoxLayout(nav)
        l.setContentsMargins(15, 18, 15, 20)
        l.addWidget(label("Академия Гаро", "logo"))
        self.buttons = []
        for i, t in enumerate(titles):
            b = btn(t, lambda i=i: self.page(i))
            b.setCheckable(True)
            l.addWidget(b)
            self.buttons.append(b)
        l.addStretch()
        l.addWidget(label("   Администратор"))
        l.addWidget(btn("Выйти", self.close))
        self.content = None
        self.page(0)

    def page(self, n, car=0):
        self.n = n
        self.car = car
        for i, b in enumerate(self.buttons):
            b.setChecked(n == i)
        if self.content:
            self.content.hide()
            self.content.deleteLater()
        self.content = W.QWidget()
        self.outer.addWidget(self.content, 1)
        l = self.l = W.QVBoxLayout(self.content)
        l.setContentsMargins(26, 25, 26, 24)
        l.setSpacing(16)
        title = "История обслуживания" if car else titles[n]
        r = row(l, label(title, "title"), None)
        if n in [0, 4]:
            r.addWidget(btn("+  Новый заказ", self.new, True))
        if n in [1, 2, 3]:
            r.addWidget(btn("+  Добавить", self.edit, True))
            self.directory()
        elif n == 5:
            self.statistics()
        else:
            self.journal()

    def directory(self):
        t = keys[self.n]
        db = self.db
        data = db.execute(
            "SELECT cars.id,name,model,plate FROM cars JOIN clients ON clients.id=client ORDER BY cars.id DESC"
            if self.n == 2
            else f"SELECT * FROM {t} ORDER BY id DESC"
        ).fetchall()
        if self.n == 3:
            data = [(i, x, rub(y)) for i, x, y in data]
        q = self.search = W.QLineEdit()
        q.setPlaceholderText("Поиск по таблице")

        def action(f):
            i = self.grid.currentRow()
            if i >= 0 and not self.grid.isRowHidden(i):
                f(data[i][0])

        def remove(k):
            if (
                W.QMessageBox.question(self, "Удаление", "Удалить выбранную запись?")
                != W.QMessageBox.Yes
            ):
                return
            if commit(
                self, db, lambda: db.execute(f"DELETE FROM {t} WHERE id=?", (k,))
            ):
                self.page(self.n)

        h = row(
            self.l,
            q,
            btn("Изменить", lambda: action(self.edit)),
            btn("Удалить", lambda: action(remove)),
        )
        if self.n == 2:
            h.addWidget(btn("История", lambda: action(lambda k: self.page(4, k))))
        self.grid = table(
            self.l, ["№"] + S.fields[t], data, lambda i: self.edit(data[i][0])
        )
        self.filter(q)

    def filter(self, q, status=None):
        def run():
            t = self.grid
            visible = []
            for i in range(t.rowCount()):
                ok = (
                    q.text().strip().casefold()
                    in " ".join(
                        t.item(i, j).text() for j in range(t.columnCount())
                    ).casefold()
                )
                if status and status.currentIndex():
                    ok = ok and t.item(i, 4).text() == status.currentText()
                t.setRowHidden(i, not ok)
                if ok:
                    visible.append(i)
            if visible:
                t.selectRow(visible[0])
            self.count.setText("Показано записей • " + str(len(visible)))

        self.count = label("")
        self.l.addWidget(self.count)
        q.textChanged.connect(run)
        if status:
            status.currentIndexChanged.connect(run)
        run()

    def edit(self, k=0):
        db = self.db
        t = keys[self.n]
        d, l = dialog(self, ("Изменить • " if k else "Добавить • ") + titles[self.n])
        data = db.execute(f"SELECT * FROM {t} WHERE id=?", (k,)).fetchone()
        inputs = []
        for j, name in enumerate(S.fields[t], 1):
            l.addWidget(label(name))
            if t == "cars" and j == 1:
                w = W.QComboBox()
                for i, x, p in db.execute("SELECT * FROM clients ORDER BY name"):
                    w.addItem(x + "   " + p, i)
                if not w.count():
                    return W.QMessageBox.information(
                        self, "Автомобиль", "Сначала добавьте клиента"
                    )
                if data:
                    w.setCurrentIndex(w.findData(data[j]))
            else:
                w = W.QLineEdit(str(data[j]) if data else "")
            inputs.append(w)
            l.addWidget(w)

        def save():
            v = [
                w.text().strip() if isinstance(w, W.QLineEdit) else w.currentData()
                for w in inputs
            ]
            if commit(d, db, lambda: S.save(db, t, k, v)):
                d.accept()

        row(l, None, btn("Отмена", d.reject), btn("Сохранить", save, True))
        if d.exec_():
            self.page(self.n)

    def journal(self):
        data = S.orders(self.db, self.car)
        if self.n == 0:
            today = date.today().isoformat()
            self.cards(
                [
                    (
                        "Клиенты",
                        self.db.execute("select count(*) from clients").fetchone()[0],
                    ),
                    ("Заказы", len(data)),
                    ("В работе", sum(x[6] == 1 for x in data)),
                    ("Выручка сегодня", rub(sum(x[7] for x in data if x[9] == today))),
                ]
            )
            row(
                self.l,
                label("Последние заказы", "sub"),
                None,
                btn("Все заказы", lambda: self.page(4)),
            )
            data = data[:7]
        else:
            if self.car:
                model, plate = self.db.execute(
                    "select model,plate from cars where id=?", (self.car,)
                ).fetchone()
                row(
                    self.l,
                    label(model + "   " + plate, "sub"),
                    None,
                    btn("К автомобилям", lambda: self.page(2)),
                )
            q = self.search = W.QLineEdit()
            q.setPlaceholderText("Номер, автомобиль, клиент")
            s = self.status = W.QComboBox()
            s.addItems(["Все статусы"] + S.states)
            row(self.l, q, s)
        rows = [
            (
                f"{x[0]:04}",
                dt(x[1]),
                x[2] + "  " + x[3],
                x[4],
                S.states[x[6]],
                rub(x[7]),
            )
            for x in data
        ]

        def show(i):
            if i >= 0 and not self.grid.isRowHidden(i):
                self.detail(data[i][0])

        self.grid = table(
            self.l,
            ["№", "Принят", "Автомобиль", "Клиент", "Статус", "Сумма"],
            rows,
            show,
        )
        if self.n:
            self.filter(q, s)
        row(
            self.l,
            label("Выберите строку двойным щелчком" if data else "Заказов пока нет"),
            None,
            btn("Открыть заказ", lambda: show(self.grid.currentRow())),
        )

    def cards(self, values):
        h = row(self.l)
        for t, x in values:
            w = label("", "card")
            w.setTextFormat(C.Qt.RichText)
            w.setText(
                f'<span style="color:#536780">{t}</span><br><span style="font-size:23px;font-weight:bold">{x}</span>'
            )
            h.addWidget(w, 1)

    def new(self):
        db = self.db
        d, l = dialog(self, "Новый заказ")
        box = W.QComboBox()
        for i, m, p, n in db.execute(
            "select cars.id,model,plate,name from cars join clients on client=clients.id order by model"
        ):
            box.addItem(f"{m} · {p} · {n}", i)
        services = db.execute("select * from services order by title").fetchall()
        if not box.count() or not services:
            return W.QMessageBox.information(
                self, "Заказ", "Добавьте клиента, автомобиль и услуги"
            )
        if self.car:
            box.setCurrentIndex(box.findData(self.car))
        l.addWidget(box)
        l.addWidget(label("Работы по прайсу", "sub"))
        items = W.QListWidget()
        l.addWidget(items)
        items.setMinimumHeight(260)
        for i, x, p in services:
            a = W.QListWidgetItem(x + "    /    " + rub(p))
            a.setCheckState(C.Qt.Unchecked)
            items.addItem(a)

        def selected():
            return [v for j, v in enumerate(services) if items.item(j).checkState()]

        total = label("Итого   0 ₽", "sub")
        items.itemChanged.connect(
            lambda: total.setText("Итого   " + rub(sum(v[2] for v in selected())))
        )
        note = W.QLineEdit()
        note.setPlaceholderText("Примечание")
        note.setMaxLength(300)
        l.addWidget(note)
        l.addWidget(total)

        def save():
            if commit(
                d,
                db,
                lambda: S.order(
                    db,
                    box.currentData(),
                    [v[0] for v in selected()],
                    note.text(),
                    date.today().isoformat(),
                ),
            ):
                d.accept()

        row(l, None, btn("Отмена", d.reject), btn("Создать заказ", save, True))
        if d.exec_():
            self.page(4)

    def detail(self, k):
        db = self.db
        x = S.orders(db, k=k)[0]
        d, l = dialog(self, f"Заказ-наряд № {k:04}")
        d.resize(610, 530)
        info = [
            x[2] + "   " + x[3],
            x[4] + "   " + x[5],
            "Приём   " + dt(x[1]) + ("     Завершение   " + dt(x[9]) if x[9] else ""),
            x[8],
        ]
        l.addWidget(label("\n".join(filter(bool, info))))
        lines = [
            (t, rub(p))
            for t, p in db.execute("select title,price from items where ord=?", (k,))
        ]
        table(l, ["Услуга", "Стоимость"], lines)
        s = W.QComboBox()
        s.addItems(S.states)
        s.setCurrentIndex(x[6])
        row(l, s, None, label("Итого   " + rub(x[7]), "sub"))

        def save():
            if commit(
                d,
                db,
                lambda: S.change(db, k, s.currentIndex(), date.today().isoformat()),
            ):
                d.accept()

        def pdf():
            path = W.QFileDialog.getSaveFileName(
                d, "Заказ-наряд", f"Garo-{k}.pdf", "PDF (*.pdf)"
            )[0]
            if path:
                if not path.lower().endswith(".pdf"):
                    path += ".pdf"
                try:
                    export(path, x, info, lines)
                except OSError as e:
                    W.QMessageBox.warning(d, "Ошибка записи", str(e))
                    return
                W.QMessageBox.information(d, "Заказ-наряд", "Файл сохранён")

        export_btn = btn("Сохранить PDF", pdf)
        s.currentIndexChanged.connect(lambda i: export_btn.setEnabled(i == x[6]))
        row(
            l,
            export_btn,
            None,
            btn("Закрыть", d.reject),
            btn("Сохранить статус", save, True),
        )
        if d.exec_():
            self.page(self.n, self.car)

    def statistics(self):
        day = C.QDate.currentDate()
        a = W.QDateEdit(day.addDays(-29))
        b = W.QDateEdit(day)
        for w in [a, b]:
            w.setCalendarPopup(True)
            w.setDisplayFormat("dd.MM.yyyy")
        row(
            self.l,
            label("С"),
            a,
            label("по"),
            b,
            None,
            btn("Рассчитать", lambda: run(), True),
        )
        box = W.QWidget()
        self.l.addWidget(box, 1)

        def run():
            if a.date() > b.date():
                return W.QMessageBox.warning(
                    self, "Период", "Начало позже конца периода"
                )
            data = S.stats(
                self.db,
                a.date().toString(C.Qt.ISODate),
                b.date().toString(C.Qt.ISODate),
            )
            n = sum(i for _, i, _ in data)
            v = sum(p for _, _, p in data)
            nonlocal box
            box.hide()
            box.deleteLater()
            box = W.QWidget()
            self.l.addWidget(box, 1)
            outer = self.l
            self.l = W.QVBoxLayout(box)
            self.cards(
                [
                    ("Выполнено", n),
                    ("Выручка", rub(v)),
                    ("Средний заказ", rub(round(v / n)) if n else "—"),
                ]
            )
            table(
                self.l,
                ["Дата", "Выполнено", "Выручка"],
                [(dt(day), i, rub(p)) for day, i, p in data],
            )
            self.l.addWidget(
                label(
                    "Сумма выполненных заказов по дате завершения. Оплаты отдельно не учитываются."
                )
            )
            self.l = outer

        run()


def export(path, x, info, lines):
    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setPageSize(QPrinter.A4)
    printer.setOutputFileName(path)
    doc = G.QTextDocument()
    doc.setDefaultFont(G.QFont("Arial", 12))
    doc.setPlainText(
        f"\n\nАКАДЕМИЯ ГАРО\n\nЗаказ-наряд № {x[0]:04}\n"
        + "\n".join(info)
        + "\nСтатус   "
        + S.states[x[6]]
        + "\n\nРАБОТЫ\n\n"
        + "\n\n".join(f"{j}.  {t}    —    {p}" for j, (t, p) in enumerate(lines, 1))
        + "\n\nИтого    "
        + rub(x[7])
        + "\n\n\nИсполнитель ____________      Заказчик ____________"
    )
    doc.print_(printer)
    if printer.printerState() == QPrinter.Error or not Path(path).is_file():
        raise OSError("Не удалось создать PDF")


def main():
    W.QApplication.setAttribute(C.Qt.AA_EnableHighDpiScaling)
    app = W.QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(style)
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AcademyGaro"
    root.mkdir(parents=True, exist_ok=True)
    lock = C.QLockFile(str(root / "app.lock"))
    if not lock.tryLock(100):
        W.QMessageBox.warning(None, "Академия Гаро", "Приложение уже открыто")
        return
    db = S.connect(root / "garo.sqlite")
    if login(db):
        window = App(db)
        window.show()
        app.exec_()
    db.close()


if __name__ == "__main__":
    main()
