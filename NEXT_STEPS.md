# Следующие шаги (хэндофф)

Подробный план дальнейшей работы по проекту `vibe_recs`. Писалось для работы
с обычным чатом (без доступа к файлам и терминалу), поэтому все команды и пути —
явные, и указано, что именно куда вставлять и что потом запускать.

Как читать: раздел 0 — сделать прямо сейчас. Разделы 1–3 — задачи, по убыванию
важности. В конце — как эффективно работать с чатом и шпаргалка команд.

---

## 0. Статус

Фича русского языка слита в `main` и УЖЕ запушена на GitHub — этот пункт закрыт.
Единственное, что осталось отправить, — сам этот файл `NEXT_STEPS.md`:

```bash
git add NEXT_STEPS.md
git commit -m "Add a detailed next-steps handoff"
git push
```

---

## 1. Теги-синонимы (главная задача)

### В чём проблема
Один и тот же смысл записан по-разному в разных источниках: `russia` и `russian`,
`rape` (пользовательские теги) и `rape attempt` (ключевые слова TMDB). В тексте
фильма они дублируют друг друга и дают этому смыслу больше веса, чем нужно, —
значит вектор фильма чуть перекошен.

### Где это живёт
Текст фильма собирается в `src/vibe_recs/movie_texts.py`, функция `movie_text`:

```python
def movie_text(user_tags: list[str], tmdb_keywords: list[str]) -> str:
    """The movie's text from its tags and keywords."""
    # dict.fromkeys drops the tags that are in both lists and keeps the order.
    return ", ".join(dict.fromkeys(user_tags + tmdb_keywords))
```

`dict.fromkeys` уже убирает точные дубли. Нам нужно ДО этого привести синонимы к
одному написанию — тогда `russian`, приведённый к `russia`, станет точным дублем
и схлопнется автоматически.

### Как делать (рекомендую вариант А — ручной словарь)
Это понятно, предсказуемо и безопасно. Автоматическое объединение по близости
эмбеддингов (вариант Б) — умнее, но рискует склеить лишнее; к нему можно перейти
позже, если ручного словаря будет мало.

**Шаг 1.** В `movie_texts.py` добавить словарь синонимов и применить его в `movie_text`:

```python
# Разные написания одного смысла -> одно каноническое.
SYNONYMS = {
    "russian": "russia",
    "rape attempt": "rape",
    # ...дополнять по мере находок (см. NOTES.md, раздел Tags)
}


def movie_text(user_tags: list[str], tmdb_keywords: list[str]) -> str:
    """The movie's text from its tags and keywords."""
    tags = [SYNONYMS.get(tag, tag) for tag in user_tags + tmdb_keywords]
    # dict.fromkeys drops the tags that are in both lists and keeps the order.
    return ", ".join(dict.fromkeys(tags))
```

**Шаг 2.** Проверить ruff:

```bash
uvx ruff check src/vibe_recs/movie_texts.py
```

**Шаг 3.** ВАЖНО: раз текст фильмов изменился — надо ЗАНОВО построить эмбеддинги.
Без этого изменения ни на что не повлияют (поиск идёт по старым векторам):

```bash
uv run python scripts/embed_movies.py
```
Скрипт покажет прогресс-бар и в конце напечатает, сколько минут занял и куда
сохранил. Это CPU, на ~64k фильмов займёт несколько минут.

**Шаг 4.** Прогнать судью — убедиться, что качество не просело:

```bash
uv run python scripts/judge.py
```
Сравни среднее с тем, что записано в `NOTES.md` (раздел Quality, было ~1.07).
Если примерно так же или выше — хорошо.

**Шаг 5.** Проверить вручную парой запросов и закоммитить:

```bash
uv run vibe-recs "the matrix"
git add src/vibe_recs/movie_texts.py
git commit -m "Merge synonym tags before building a movie's text"
```
(данные эмбеддингов в `.gitignore` — в коммит не идут, это нормально)

### Как искать синонимы для словаря
Полезно посмотреть на самые частые теги/ключевые слова и глазами выцепить пары.
Можно попросить чат: «вот список тегов, сгруппируй вероятные синонимы». Выгрузить
список тегов можно так (вставь в чат результат):

```bash
uv run python -I -c "
from vibe_recs.movie_texts import frequent_user_tags, load_tmdb_keywords
from collections import Counter
c = Counter()
for tags in frequent_user_tags(): c.update(tags)
for kw in load_tmdb_keywords(): c.update(kw)
for tag, n in c.most_common(300): print(n, tag)
"
```

---

## 2. Английские названия в пояснениях `--wish` (из NOTES)

### Проблема
Когда запрос на русском, LLM пишет пояснение («почему подходит») по-русски, но
НАЗВАНИЯ других фильмов в тексте называет по-английски — ответ получается
полуанглийским.

### Почему так
В `src/vibe_recs/cli.py`, функция `recommend_for_wish`, кандидаты для LLM
собираются с АНГЛИЙСКИМИ названиями:

```python
candidates = [Candidate(mid, by_id.title[mid], texts[mid]) for mid in found.index]
```
LLM видит английские названия и ими же оперирует в тексте.

### Как чинить
Передавать LLM русские названия, когда запрос русский. В `recommend_for_wish`
уже есть параметр `ru_titles` и готовый помощник `title_of`. Собрать кандидатов
с русским названием (с откатом на английское):

```python
candidates = [
    Candidate(mid, title_of(mid, by_id.title[mid], ru_titles), texts[mid])
    for mid in found.index
]
```
Тогда LLM увидит русские названия и будет писать их по-русски. Проверить:

```bash
uv run vibe-recs "криминальное чтиво" --wish "хочу поспокойнее"
git add src/vibe_recs/cli.py
git commit -m "Show candidates to the LLM under their Russian titles"
```
Нюанс: у ~41% фильмов русского названия нет — для них останется английское, это ок.

---

## 3. Странные слова в русских ответах LLM (из NOTES)

### Проблема
LLM использует кальки и неуклюжие слова («сорорити», «соседях-фратерах») и не
подхватывает формулировку пожелания (просила «утёрли нос стервам» — она упорно
писала «оттирать»).

### Где чинить
Промпт в `src/vibe_recs/wishes.py`, константа `SYSTEM_PROMPT`. Это чистая работа с
текстом промпта — идеальная задача для обычного чата: покажи ему текущий
`SYSTEM_PROMPT` и попроси доработать.

Что добавить в правила промпта (смысл, не дословно):
- переиспользуй слова самого пользователя из пожелания, не придумывай синонимы;
- пиши естественным простым русским, избегай калек и транслитераций
  (не «сорорити», а «женское студенческое братство» и т.п.).

После правки промпта переэмбеддинг НЕ нужен (векторы не меняются) — только
проверить вживую:

```bash
uv run vibe-recs "джентльмены" --wish "утёрли нос стервам"
git add src/vibe_recs/wishes.py
git commit -m "Ask the LLM for plainer Russian that echoes the wish"
```

---

## 4. Регистрация и отметки о просмотренных фильмах

### Сначала — честная развилка в дизайне
Сейчас `vibe_recs` — это однопользовательский CLI: нет базы, нет аккаунтов.
«Регистрация» и «отметки о просмотренных» — это два РАЗНЫХ по весу желания:

- **Отметки о просмотренных** полезны даже одному пользователю (чтобы не советовать
  уже просмотренное) и делаются легко — можно прямо сейчас.
- **Регистрация** (несколько аккаунтов, вход) имеет смысл только когда пользователей
  МНОГО, а для этого CLI превращается в бота или веб-приложение. Это большой шаг.

Поэтому идём поэтапно: сперва А (просмотренные), потом, если захочешь многопользовательский
режим, — Б (регистрация). Схему базы сразу делаем «на вырост» (с `user_id`), чтобы
этап Б не ломал этап А.

### Этап А — отметки о просмотренных (можно уже сейчас)

**Хранилище: SQLite** (встроен в Python, модуль `sqlite3`, ничего ставить не надо).
Файл базы положим в `data/vibe_recs.db` — папка `data/` уже в `.gitignore`, в гит не уедет.

**Шаг 1.** Новый модуль `src/vibe_recs/storage.py`:

```python
"""Какие фильмы пользователь отметил просмотренными (data/vibe_recs.db)."""

import sqlite3

from vibe_recs.config import get_settings


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_settings().data_dir / "vibe_recs.db")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS watched ("
        " user_id INTEGER NOT NULL,"
        " movie_id INTEGER NOT NULL,"
        " PRIMARY KEY (user_id, movie_id))"
    )
    return conn


def mark_watched(movie_id: int, user_id: int = 1) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO watched (user_id, movie_id) VALUES (?, ?)",
            (user_id, movie_id),
        )


def watched_ids(user_id: int = 1) -> set[int]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT movie_id FROM watched WHERE user_id = ?", (user_id,)
        ).fetchall()
    return {row[0] for row in rows}
```
`user_id` с умолчанием `1` — пока один пользователь, но схема уже готова к многим.

**Шаг 2.** В `src/vibe_recs/cli.py`:

1. Добавить флаг отметки (в `argparse`, рядом с `--wish`):
   ```python
   parser.add_argument("--seen", action="store_true",
                       help="mark the named movie as watched")
   ```
2. После того как найден единственный `movie`, если стоит `--seen` — записать и выйти:
   ```python
   if args.seen:
       mark_watched(int(movie.movieId))
       print(f"Marked as watched: {movie.title}")
       return
   ```
3. **Исключать просмотренное из выдачи.** Это главное ради чего всё затевается.
   Важно: берём БОЛЬШЕ, чем надо, потом выкидываем просмотренное, потом обрезаем до `top`:
   ```python
   seen = watched_ids()
   similar = similar_movies(embeddings, int(movie.movieId), args.top + len(seen))
   similar = similar[~similar.index.isin(seen)].head(args.top)
   ```
   Аналогично в `recommend_for_wish`: из 50 кандидатов убрать просмотренные перед
   отправкой в LLM (`found = found[~found.index.isin(seen)]`).

Не забыть импорт: `from vibe_recs.storage import mark_watched, watched_ids`.

**Шаг 3.** Проверить и закоммитить:
```bash
uv run vibe-recs "the matrix" --seen      # отметить просмотренным
uv run vibe-recs "the matrix"             # матрицы в выдаче больше не будет
uvx ruff check src/
git add src/vibe_recs/storage.py src/vibe_recs/cli.py
git commit -m "Remember watched movies and keep them out of recommendations"
```

### Этап Б — регистрация (многопользовательский режим)

Тут снова развилка: **где живут пользователи?** У CLI нет естественного места для
аккаунтов. Настоящая регистрация появляется только при одном из вариантов:

1. **Телеграм-бот** (рядом ведь лежит `tarot_bot` — инфраструктура знакомая).
   Каждый пользователь УЖЕ опознан по своему Telegram `chat_id` — «регистрация»
   получается бесплатно, пароли вообще не нужны. `watched` хранится по `chat_id`
   (это и есть наш `user_id`). Это самый простой путь к многопользовательскости.
2. **Веб-приложение** (например FastAPI). Тогда нужна настоящая аутентификация с
   логином/паролем.

**Рекомендация:** если нужен мультиюзер — идти через телеграм-бота. Регистрация
становится автоматической (по `chat_id`), возни с паролями ноль, и это ложится на
уже существующий опыт с `tarot_bot`.

**⚠️ Важно про безопасность (если всё же пароли):** НИКОГДА не хранить пароли в
открытом виде. Только хеширование проверенной библиотекой (`passlib`/`bcrypt`) или
готовый механизм фреймворка. Свою «крипту» не писать. Регистрацию/вход лучше брать
из проверенного решения, а не изобретать — это классическое место для дыр.

### Как это связано с рекомендациями
`watched_ids(user_id)` подключается в двух местах (см. этап А, шаг 2.3): исключение
просмотренного из обычной выдачи и из кандидатов для `--wish`. На будущее список
просмотренного можно использовать и для УЛУЧШЕНИЯ рекомендаций (советовать по
среднему «вайбу» того, что человек уже смотрел) — но это отдельная большая идея.

## Как эффективно работать с обычным чатом

У чата нет доступа к твоим файлам и терминалу, поэтому:
- **Давай ему контекст сама.** Открой нужный файл в PyCharm, скопируй целиком
  или нужную функцию и вставь в чат со словами «вот текущий код, хочу вот такое».
- **Проси код куском, применяй в PyCharm руками** (copy-paste), потом сама
  запускай команды из этого файла.
- **Ошибки вставляй целиком** — текст ошибки из терминала в чат.
- Полезные файлы для контекста по этим задачам:
  `src/vibe_recs/movie_texts.py`, `src/vibe_recs/cli.py`,
  `src/vibe_recs/wishes.py`, и `NOTES.md` (там вся предыстория решений).

## Шпаргалка команд

```bash
# запустить рекомендации
uv run vibe-recs "the matrix"
uv run vibe-recs "криминальное чтиво"
uv run vibe-recs "джентльмены" --wish "хочу стильный криминал"

# линтер (ВАЖНО: через uvx, не uv run)
uvx ruff check src/

# пересобрать эмбеддинги (после изменения текста фильмов)
uv run python scripts/embed_movies.py

# проверка качества судьёй
uv run python scripts/judge.py

# git
git status -sb
git add <файлы>
git commit -m "..."
git push
```

## Что уже сделано (чтобы не потерять нить)
- ml-32m, поиск только по эмбеддингам (без генома) — релиз v0.1.0.
- Русский язык: ввод (поиск по русскому названию) + вывод (русские названия с годом).
- Починен баг с уточнением фильма по году для названий с артиклем.
- Открытые идеи записаны в `NOTES.md`.
