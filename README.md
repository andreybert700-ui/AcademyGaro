# Академия Гаро

Оконная программа для учёта заказов автосервиса. Написана на Python с PyQt5 и SQLite. Работает локально, без браузера.

**[Скачать весь комплект для Windows x64](https://github.com/andreybert700-ui/AcademyGaro/raw/refs/heads/main/AcademyGaro.zip)** · [Отчёт Word](Report.docx) · [Отчёт PDF](Report.pdf) · [Пример заказ-наряда](example.pdf)

## Запуск в Windows

1. Скачайте файл [AcademyGaro.zip](AcademyGaro.zip) кнопкой **Download raw file** и полностью распакуйте архив.
2. Откройте папку `Garo` и запустите `AcademyGaro.exe`. Для запуска с диагностикой используйте `Start.cmd`.
3. При первом запуске задайте пароль для пользователя `admin`. Для повторения примера из отчёта включите «Добавить учебные данные».

База сохраняется в `%LOCALAPPDATA%\AcademyGaro\garo.sqlite`. Для резервного копирования сначала закройте программу.

![Обзор заказов](Screenshots/0.png)

## Материалы

- [Исходники и тесты](Garo) и [инструкция](Garo/Readme.txt)
- [21 снимок интерфейса](Screenshots)
- [Результаты тестов](Garo/tests.txt) и [замеры запросов](Garo/speed.txt)

## Запуск из исходников

При установленном Python 3.12 выполните в Windows из корня репозитория

```powershell
cd Garo
py -3.12 -m pip install -r requirements.txt
py -3.12 garo.py
```

Команда `py -3.12 test_garo.py` запускает 13 автоматических проверок. Тесты и интерфейс проверены в Linux. Запуск переносного комплекта в Windows требует проверки на целевом компьютере.

Архив содержит встроенный интерпретатор и библиотеки. Контрольная сумма SHA-256 файла AcademyGaro.zip

```
60c8cebfb984717a2a10cba20144b9fb3f65c0cd78c99882b72b5ca5c4d2b8a5
```
