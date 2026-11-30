# ЛР15 — Course Monitoring

Варіант 18: Кімната 3D друку.

План даних: Принтер стіл (V18-A), Принтер шафа (V18-B), Офіс (V18-C). Два паспорти: Стіл друку, Шафа матеріалу. Мітки: Друк, Полімер, Резерв. Планується 10 вимірювань UTC, пошук «Принтер», поріг 42 °C. Позначати лише температуру > 42, рівність не є перевищенням. Моделі та маршрути monitoring ще не реалізовано.

## Запуск Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -VV
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m django --version
.\.venv\Scripts\python.exe -c "import sqlite3, ctypes; print(sqlite3.sqlite_version)"
.\.venv\Scripts\python.exe -m pip freeze | Out-File -Encoding ascii requirements-lock.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Можна обрати Python 3.13 або 3.14 замість 3.12. Фактичний повний номер вписати після запуску. Django 6.1.2 задано методичкою. requirements-reference.txt — список зі зразка, не результат власного pip freeze. На Windows за потреби встановити tzdata в середовище, після чого повторити freeze.

Перевірити http://127.0.0.1:8000/ (200) та /missing/ (404) у Network. Зупинити Ctrl+C.

```powershell
.\.venv\Scripts\python.exe manage.py shell
```

```python
from django.http import HttpResponse
response = HttpResponse("Навчальний приклад")
print(response.status_code)
print(response.content.decode())
exit()
```

```powershell
.\.venv\Scripts\python.exe -m flask --app framework_examples.flask_app run --host 127.0.0.1 --port 5000
```

Перевірити / та /devices/1 на http://127.0.0.1:5000. Зупинити Ctrl+C.

Git: git init; git add .; git status; git diff --cached; git commit -m "Lab 15". Створити погоджений репозиторій GitHub, додати remote і виконати push. Клонувати в іншу порожню папку, створити нове .venv тієї ж версії Python, встановити requirements-lock.txt, повторити migrate, check і HTTP-перевірку.

Фактичні результати, версії та GitHub-посилання заповнюються після локального запуску. Секретний ключ у settings.py — лише публічна навчальна заглушка, не для розгортання.

## ЛР16 — варіант 18

Продовження ЛР15. Python та залежності залишаються з попередньої роботи. Фактичні версії перевірити у власному середовищі.

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations monitoring
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Через /admin/ додати три Device: Принтер стіл — V18-A; Принтер шафа — V18-B; Офіс — V18-C. Перед додаванням перевірити порожній перелік. Створити два навчальні облікові записи через admin, один звичайний без is_staff, інший staff без дозволів моделей; паролі вводити самостійно. Перевірити права окремими сеансами браузера.

Перевірки: / — 200; /?q=Принтер — два записи; /?q= — три; /?q=неіснуючий-зразок — жодного; детальна сторінка за фактичним pk — 200; /devices/999999/ — 404; POST — 405 (із дійсним CSRF або в тесті); дубль serial — помилка.

```powershell
.\.venv\Scripts\python.exe manage.py test monitoring -v 2
.\.venv\Scripts\python.exe inspect_db.py
```

Порівняння Flask: у framework_examples/templates/devices.html цикл Jinja виводить пристрої, url_for формує адресу; Django використовує тег url. /devices/wrong не відповідає маршруту з цілим параметром.

SQLite: monitoring_device належить застосунку; auth_user, auth_group, auth_permission, таблиці зв'язків auth_user_groups, auth_user_user_permissions, auth_group_permissions — авторизація Django; django_migrations — історія міграцій. Для PostgreSQL/MySQL змінюються ENGINE, NAME, USER, PASSWORD, HOST, PORT та потрібен драйвер. Паролі не зберігати у Git, права користувача БД мінімальні.

Після перевірок: git status, git add config monitoring inspect_db.py README.md, git diff --cached, git commit -m "Lab 16", git push. Посилання на коміт додати до звіту. Не включати .venv, db.sqlite3, кеші, .env.

## ЛР17 — пов’язані моделі

Збережено 0001_initial з ЛР16. Нова міграція 0002_related_models додає Tag, Passport, Measurement та зв’язок Device.tags. Виконуйте в PowerShell у папці проєкту (збережіть наявні .venv, db.sqlite3 та .git):

```powershell
.\.venv\Scripts\python.exe manage.py sqlmigrate monitoring 0002
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py load_profile
.\.venv\Scripts\python.exe manage.py orm_demo
.\.venv\Scripts\python.exe manage.py test monitoring -v 2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

load_profile використовує точні дані профілю 18 та наявні Device за serial. У чистій базі або базі ЛР16 без додаткових вимірювань очікуються 3 пристрої, 2 паспорти, 3 мітки, 10 вимірювань. Повторний запуск не створює ідентичних вимірювань. orm_demo використовує окремий тимчасовий запис і відкочує транзакцію; не створюйте власний DEMO-L17. Для ручної перевірки admin додайте тимчасове вимірювання та видаліть його після перевірки. Середні: A 35.4, B 39.6, загальне 37.5; C без даних. Понад 42: 43 і 44. Зв’язки: Device–Passport 1:0..1 (CASCADE), Device–Measurement 1:N (PROTECT), Device–Tag M:N. Валідатори full_clean та CheckConstraint БД незалежні; save не запускає full_clean. Поріг 42 не є межею допустимості. Не додавайте .venv, db.sqlite3, кеші або секрети до Git.

# ЛР18 — інтеграція та автоматизоване тестування

Варіант 18. Нові файли: forms.py, form.html, 0003_device_owner.py; попередні міграції збережено. Поріг: строго понад 42 °C, рівність не позначається. Публічне читання не обмежується. Форма приймає лише власний пристрій, навіть для staff. Нічийні пристрої недоступні для запису.

## Запуск (PowerShell)

Зупиніть сервер. Перед оновленням наявної навчальної БД зробіть резервну копію поза репозиторієм. Не видаляйте старі міграції. Якщо середовище вже існує, не створюйте його повторно.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py load_profile
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Якщо база вже заповнена, load_profile та createsuperuser не потрібні. В admin створіть двох навчальних користувачів A і B (наприклад student_a та student_b), активних, зі staff=True, без superuser та дозволів моделей. Адміністратор призначає owner для V18-A користувачу A, V18-B користувачу B, V18-C залишає NULL. Не призначайте власників автоматично. Вийдіть з admin і відкрийте http://127.0.0.1:8000/measurements/new/; увійдіть як A. Доступний лише V18-A. Для форми використайте 43 °C і дату/час, наприклад 2026-10-18 12:00. Ручне додавання змінює підсумки профілю; для звіту базові 10 записів фіксуйте до цього.

## Перевірки

```powershell
.\.venv\Scripts\python.exe -VV
.\.venv\Scripts\python.exe -m django --version
.\.venv\Scripts\python.exe -c "import sqlite3, ctypes; print(sqlite3.sqlite_version)"
.\.venv\Scripts\python.exe manage.py test monitoring -v 2
.\.venv\Scripts\python.exe -m unittest framework_examples.test_frameworks -v
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe -m pip freeze | Out-File -Encoding ascii requirements-lock.txt
```

requirements-reference.txt — список з навчального комплекту, не фактичний lock. Перевірте власний lock повторною установкою в чистій копії без старої БД: створіть .venv, встановіть -r requirements-lock.txt, виконайте migrate, check, makemigrations --check --dry-run та test. Запишіть версії, ОС, результати і $LASTEXITCODE після кожної команди. Збережіть код і міграції в Git, не додавайте БД, кеші, середовище або секрети.

## Діагностика (лише тимчасова копія)

У MeanExample змініть очікування 25.00 на 26.00, запустіть `manage.py test monitoring.tests.MeanExample -v 2` через Python середовища; зафіксуйте AssertionError і відновіть 25.00. Тимчасово змініть ім'я маршруту detail у monitoring/urls.py, запустіть `manage.py test monitoring.tests.DeviceTests.test_pages_and_methods -v 2`; зафіксуйте NoReverseMatch, відновіть ім'я та повторіть тести.

## Порівняльний API

```powershell
.\.venv\Scripts\python.exe -m uvicorn framework_examples.fastapi_app:app --host 127.0.0.1 --port 8001
```

Перевірте /devices, /devices/1, /devices/999, /devices/wrong, /docs, /openapi.json. Очікувано 200, 200, 404, 422, 200, 200. Flask для /devices/wrong повертає 404 через конвертер маршруту; FastAPI — 422 через перевірку типу параметра.

## Матриця вимог

| Вимога | Вхід | Очікування | Тест |
|---|---|---|---|
| Сторінки | GET /, невідомий ID | 200, 404 | test_pages_and_methods |
| Унікальність | дубль serial | IntegrityError | test_unique_serial |
| Власник | A, потім B для V18-A | 302 +1, 200 без запису | test_owner_and_other_user |
| Нічийний/невідомий | POST ID | 200 помилка device | test_unowned_and_unknown |
| GET | A | лише V18-A, без INSERT | test_get_only_owned |
| Порожній POST | {} | bound, помилки полів | test_empty_post |
| Анонім | GET/POST | 302 на вхід | test_anonymous |
| CSRF | без/із токеном | 403/302, чужий відхилено | test_csrf |
| Температура | 151, −80, 150 | помилка, допустимі межі | test_invalid_temperature, test_boundaries, test_database_constraint |
| Метод | PUT | 405 | test_put |
| Порядок | aware datetime | новіші першими | test_sorting |
| Поріг | 43, 42, 41 | позначка лише 43 | test_threshold_positive, test_threshold_negative |
| Агрегація/PROTECT | профіль, видалення | 37.5, 2 перевищення, захист | test_profile_aggregates, test_aggregation_and_protection |

Фактичні результати заповнюються після запуску. У цьому комплекті перевірено синтаксис, але Django-тести не виконано в середовищі підготовки.
