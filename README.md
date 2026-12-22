# Corporate IS — лабораторные работы

Учебный проект курса «Разработка корпоративных информационных систем»:
мини-ИС на Django + PostgreSQL, которая к концу курса превращается в интернет-магазин
с REST API, каталогом, корзиной, заказами и SPA на React.

Лабораторная №1: рабочее окружение (Git + Docker Compose + PostgreSQL),
первое приложение Django с моделью, доступной в admin panel.

## Стек

| Компонент | Версия |
|---|---|
| Python | 3.13 |
| Django | 6.1.2 |
| PostgreSQL | 16 (в Docker) |
| psycopg2-binary | 2.9.13 |

## Как запустить

1. Скопировать переменные окружения и при необходимости поправить значения:

   ```bash
   cp .env.example .env
   ```

   `.env` в репозиторий не коммитится — в нём пароли.

2. Поднять базу данных:

   ```bash
   docker compose up -d
   docker compose ps
   ```

   Если порт 5432 занят другой базой, поменяйте в `.env`
   `POSTGRES_HOST_PORT` и `POSTGRES_PORT` на 5433.

3. Создать виртуальное окружение и поставить зависимости:

   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. Применить миграции и создать администратора:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. Запустить сервер разработки: <http://127.0.0.1:8000/admin/>.

   ```bash
   python manage.py runserver
   ```

6. Проверить, что данные лежат именно в Postgres:

   ```bash
   docker compose exec db psql -U corporate_is -d corporate_is -c "SELECT * FROM employees_employee;"
   ```

## Запуск в Docker (лабораторная №4)

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Стек: сервис `db` (`postgres:16`) с healthcheck `pg_isready` и сервис `web` — свой образ,
приложение внутри работает **не от root** (`uid=1000(appuser)`).
`web` стартует только после того, как база стала `healthy` (`depends_on: condition: service_healthy`),
код примонтирован с хоста, поэтому правки видны в контейнере без пересборки.

**Почему внутри compose база доступна по имени `db`, а не по `localhost`.**
У каждого контейнера своя сетевая среда: `localhost` внутри `web` — это сам контейнер приложения,
а не хост и не соседний контейнер. Compose создаёт общую сеть и регистрирует в ней DNS-имена
сервисов, поэтому в `docker-compose.yml` переменная `DATABASE_URL` переопределяется на
`postgres://...@db:5432/...`. Когда Django запущен на хосте в venv, он находится вне этой сети,
и там адрес базы — `localhost:5432` из проброшенного порта.

### Полезные команды

| Команда | Что делает |
|---|---|
| `docker compose ps` | статус сервисов; у `db` должен быть `healthy` |
| `docker compose logs -f web` | логи приложения |
| `docker compose exec web python manage.py test` | тесты внутри контейнера |
| `docker compose exec web python manage.py migrate` | миграции в контейнерной базе |
| `docker compose up -d --build` | пересборка (нужна после правки зависимостей) |
| `docker compose down` (`-v`) | остановить стек (с `-v` — вместе с томом данных) |

Сервис `web` перезапускается сам (`restart: unless-stopped`), но healthcheck у приложения
появится в лабораторной №7 вместе с эндпоинтом `/healthz/`: пока «контейнер запущен» не
означает «приложение отвечает».

Код в контейнер приходит монтированием (`.:/app`), поэтому файлы принадлежат учётной записи
хоста, а не `appuser`. Для чтения это не мешает, но при записи (например, загруженные файлы
или собранная статика) стоит помнить о правах — в лабораторной №7 такие вещи выносятся в том.

### git-flow и проверки перед коммитом

Ветки: `main` (релизы), `develop` (основная разработка, ветка по умолчанию), `feature/*`.
Изменения попадают в `develop` через Pull Request, в `main` — слиянием релизных и hotfix-веток.
Обе ветки защищены правилами репозитория: без Pull Request и одобрения туда не записать.

`pre-commit` + `ruff` проверяют код до коммита: один раз выполняется `pre-commit install`,
дальше хук запускается сам при каждом `git commit`. Проверить весь проект вручную:
`pre-commit run --all-files`. Настройки ruff — в `pyproject.toml`, версия хука совпадает
с версией в `requirements/dev.txt`, чтобы IDE и хук форматировали одинаково.

### Зависимости

`requirements/base.txt` — то, что нужно приложению; `requirements/dev.txt` добавляет инструменты
разработки (`django-debug-toolbar`, `ruff`, `pre-commit`). Образ собирается с аргументом
`REQUIREMENTS`, поэтому прод-образ можно собрать из `base.txt` без инструментов разработки.

## REST API (лабораторная №2)

Модели `Department` и `Employee` (связь `ForeignKey`, `related_name="employees"`)
отдаются через Django REST Framework: `ModelViewSet` + `DefaultRouter`, префикс `api/`.

| Метод | Адрес | Что делает |
|---|---|---|
| GET | `/api/employees/` | список сотрудников |
| GET | `/api/employees/<id>/` | один сотрудник |
| POST | `/api/employees/` | создать сотрудника |
| PATCH / PUT | `/api/employees/<id>/` | изменить сотрудника |
| DELETE | `/api/employees/<id>/` | удалить сотрудника |
| GET / POST | `/api/departments/` | список и создание отделов |
| GET / PATCH / DELETE | `/api/departments/<id>/` | один отдел, изменение, удаление |

Пример запроса и ответа:

```bash
curl -X POST http://127.0.0.1:8000/api/employees/ \
  -H "Content-Type: application/json" \
  -d '{"full_name": "Иванова Анна", "position": "Менеджер", "hired_at": "2026-09-15", "department": 1}'
```

```json
{"id": 4, "full_name": "Иванова Анна", "position": "Менеджер",
 "hired_at": "2026-09-15", "department": 1, "department_name": "Отдел продаж"}
```

Те же адреса открываются в браузере как browsable API: DRF рисует HTML-форму,
через которую запросы можно отправлять без curl.

## Настройки и окружение (лабораторная №3)

Настройки разделены на пакет `config/settings/`:

- `base.py` — общее; значения читаются через `django-environ`;
- `dev.py` — `DEBUG = True`, `ALLOWED_HOSTS = ["localhost", "127.0.0.1"]`;
- `prod.py` — домены из окружения, HTTPS-редирект, secure-cookies, HSTS, боевая почта.

Точки входа: `manage.py` → `config.settings.dev`, `config/wsgi.py` и `config/asgi.py` → `config.settings.prod`.
Разово окружение переопределяется флагом: `python manage.py check --deploy --settings=config.settings.prod`.

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | ключ подписи сессий и CSRF-токенов |
| `DATABASE_URL` | строка подключения к Postgres |
| `ALLOWED_HOSTS` | домены, на которых работает система в проде |
| `CSRF_TRUSTED_ORIGINS` | домены, с которых разрешены POST-запросы из браузера |
| `DB_CONN_MAX_AGE` | сколько секунд держать соединение с базой |
| `LOG_LEVEL` | уровень логирования приложения (`INFO` по умолчанию) |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD`, `EMAIL_USE_TLS` | почта на стенде |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST_PORT` | нужны docker compose, а не Django |

Список переменных с примерами — в `.env.example`; сам `.env` в репозиторий не попадает.
`python manage.py check --deploy --settings=config.settings.prod` проходит без предупреждений.

## Логирование и отладка SQL (лабораторная №3)

`LOGGING` настроен в `config/settings/base.py`: формат `время [уровень] логгер: сообщение`,
вывод в консоль (в контейнерах логи собирает инфраструктура, а не файлы), уровень своего
приложения берётся из переменной `LOG_LEVEL`, у логгеров стоит `propagate: False`, чтобы
сообщение не печаталось дважды.

Действия в API пишутся в лог (`employees/views.py`):

| Событие | Уровень | Пример записи |
|---|---|---|
| создание сотрудника | INFO | `2026-12-22 06:35:29,178 [INFO] employees.views: Создан сотрудник Логирование Тестович (id=15), пользователь: AnonymousUser` |
| удаление сотрудника | WARNING | `2026-12-22 06:35:29,252 [WARNING] employees.views: Удалён сотрудник Логирование Тестович (id=15), пользователь: AnonymousUser` |

С `LOG_LEVEL=WARNING` запись о создании пропадает, а предупреждение об удалении остаётся —
уровень меняется без правки кода. Пользователь в логе — `AnonymousUser`: аутентификации в API
пока нет.

`django-debug-toolbar` подключён только в `dev.py` (приложение, middleware и адреса `/__debug__/`
из `config/urls.py`). В `prod.py` панели нет.

### N+1 в списке сотрудников

Поле `department_name` в сериализаторе обращается к связанному отделу, поэтому без оптимизации
получается один запрос за списком плюс по одному запросу на каждого сотрудника. Замер на 13
сотрудниках (скрипт `tools/lab3-n1.py`, счётчик `connection.queries`):

| Вариант запроса | SQL-запросов |
|---|---|
| `Employee.objects.all()` | 14 |
| `Employee.objects.select_related("department")` | 1 |

`select_related` делает один запрос с JOIN и подходит для `ForeignKey` и `OneToOneField`.
Для обратных связей и `ManyToManyField` нужен `prefetch_related`: он выполняет второй запрос
`WHERE id IN (...)` и объединяет объекты на стороне Python. Для списка отделов с сотрудниками
каждого отдела, то есть обратной связи `Department.employees`, нужен именно `prefetch_related`.

## Своя модель пользователя (лабораторная №3)

> Учётные записи `admin` и `petrova` и их пароли — **учебные демонстрационные данные** локального
> стенда. На реальном сервере такие пароли недопустимы и меняются сразу после развёртывания.

`accounts.User` наследует `AbstractUser` и добавляет телефон и карточку сотрудника:

```python
phone = models.CharField("Телефон", max_length=20, blank=True)
employee = models.OneToOneField(
    "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="user"
)
```

Подключена через `AUTH_USER_MODEL = "accounts.User"`, зарегистрирована в админке
с сохранением штатной формы смены пароля и прав.

**Почему переход на своего пользователя потребовал пересоздания базы.**
`AUTH_USER_MODEL` подменяет таблицу, на которую ссылаются миграции встроенных приложений:
`admin.0001_initial` создаёт `django_admin_log` со ссылкой на пользователя и зависит от
`accounts.0001_initial`. В базе, где миграции уже применены со стандартным `auth_user`,
`python manage.py migrate` падает с
`InconsistentMigrationHistory: Migration admin.0001_initial is applied before its dependency accounts.0001_initial`.
Django не станет перестраивать уже существующую схему, и в живом проекте с данными это
превратилось бы в ручную миграцию с переносом ссылок. Поэтому документация Django и советует
заводить свою модель пользователя до первого `migrate`. Здесь база была пересоздана
(`docker compose down -v`), данные сотрудников и отделов восстановлены из фикстуры,
выгруженной до пересоздания; суперпользователь заведён заново. В базе теперь `accounts_user`,
таблицы `auth_group` и `auth_permission` остались — права и группы по-прежнему из `auth`.

## Каталог магазина (лабораторная №5)

### Модели и целостность

| Модель | Что важно |
|---|---|
| `Category` | дерево любой глубины (`parent` → `self`, `on_delete=PROTECT`), `get_descendant_ids()` собирает подкатегории |
| `Product` | `DecimalField` для цен, `old_price` для скидки, `GeneratedField search_vector` (tsvector: название с весом A, описание с весом B, `config="russian"`) |
| `Review` | один отзыв от покупателя на товар (`UniqueConstraint`), оценка 1–5 (`CheckConstraint`) |

Индексы: GIN по `search_vector` и триграммный GIN по `name` (`gin_trgm_ops`).
Ограничения базы: цена больше нуля и старая цена больше текущей — попытка сохранить
нарушение возвращает `IntegrityError ... violates check constraint "product_old_price_gt_price"`,
правило держит сама база, а не форма.
Расширение `pg_trgm` ставится миграцией `0001_postgres_extensions`, которая идёт раньше
миграции моделей (иначе индекс `gin_trgm_ops` создать нельзя).

### Поиск и подсказки

- полнотекстовый поиск с русской морфологией: `Product.objects.search("ноутбуки")` находит
  «Ноутбук Lenovo», потому что словарь `russian` приводит слова к основе;
- подсказки при опечатках: `Product.objects.similar_to("наушнеки")` через `TrigramWordSimilarity`
  (порог 0.4 подобран на этом каталоге — при 0.3 подсказываются уже все смартфоны);
- синтаксис `websearch` понимает кавычки и минус-слова.

### Витрина

`/` — каталог: меню категорий, карточки со скидкой, фильтры (`q`, `category`, `price_min`,
`price_max`, `in_stock`, `on_sale`), сортировка и пагинация с сохранением фильтров в ссылке.
`/product/<slug>/` — карточка товара с отзывами; отзыв оставляет только вошедший покупатель
и только один на товар. Регистрация — `/accounts/signup/`, вход — `/accounts/login/`,
выход — POST-запросом (ссылка дала бы 405).

### API каталога

| Адрес | Что отдаёт |
|---|---|
| `/api/catalog/categories/` | все категории одним списком (без пагинации) |
| `/api/catalog/products/` | товары с теми же фильтрами, что у витрины (общий `ProductFilter`) |
| `/api/catalog/products/<slug>/reviews/` | GET — опубликованные отзывы, POST — только для вошедших |

Включена глобальная пагинация (`REST_FRAMEWORK["PAGE_SIZE"] = 12`), поэтому **ответ
`/api/employees/` изменился**: вместо простого массива теперь объект с `count`, `next`,
`previous` и `results`. Для клиентов, которые уже пользуются этим API, это ломающее
изменение: в реальном проекте его согласуют с потребителями и отражают в версии API.

### Тесты

12 тестов в `catalog/tests/`: морфология поиска, подсказки при опечатке, вложенные категории,
скрытие неактивных товаров, фильтры наличия и скидки, рейтинг только по опубликованным
отзывам, один отзыв на товар от покупателя, ограничение на старую цену, фильтры и права API
и `assertNumQueries(4)` для страницы каталога (страховка от N+1).

```bash
docker compose exec web python manage.py test catalog
```

### Наполнение каталога

```bash
docker compose exec web python manage.py seed_catalog --images
```

Команда создаёт 10 категорий и 30 товаров (фото рисуются Pillow), повторный запуск не
создаёт дублей и сообщает «новых 0».

## Структура

```
config/       настройки проекта (settings.py читает .env)
accounts/     своя модель пользователя, регистрация и вход
employees/    приложение «Сотрудники»: модели Employee и Department,
              admin, serializers.py, views.py (ViewSet'ы), urls.py (роутер)
catalog/      магазин: Category, Product, Review, поиск, фильтры, витрина и API
docker-compose.yml   сервис db (postgres:16)
requirements/        base.txt и dev.txt
templates/           общие шаблоны (если появятся); шаблоны магазина — в catalog/templates/
```
