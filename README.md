# ИИ в учебном процессе — сайт курса

Курс повышения квалификации для преподавателей НГУ, Центр искусственного интеллекта НГУ,
версия 2026 года. Автор курса — Олег Барбашин.

Сайт без регистрации: три лекции и три бонусных урока — про навыки, нейроиллюстрации и проверку промптов, библиотека промптов,
конструктор промптов, навыки для скачивания и два теста для самопроверки — среднего уровня и повышенной
сложности; зачёт сдаётся на сайте НГУ. Нейросети и источники
открываются в новой вкладке, промпты копируются одной кнопкой.

## Что где лежит

| Папка | Что внутри |
|---|---|
| `content/` | тексты сайта в Markdown: конспекты лекций и бонусных уроков, словарь, «О курсе», «Самостоятельная практика и зачёт», образцы; `servisy.json` — нейросети и инструменты; `test-voprosy.js` — вопросы тренировочного теста (они же — в зачётной форме), `test-prodvinutyj.js` — продвинутого; `kartinki/` — картинки уроков, обложка главной, фото и логотип НГУ для «О курсе» |
| `api/` | серверный endpoint бонусного урока 3: Алиса и DeepSeek через Yandex AI Studio; ключи только в окружении сервера |
| `skills/` | исходники навыков: `SKILL.md` и справочники; сборщик пакует каждый навык в два zip — `site/files/navyki/` (`SKILL.md` в корне: Perplexity, любой чат) и `site/files/navyki/claude/` (папка навыка в корне, шапка без `when_to_use`: claude.ai) |
| `tools/` | `sobrat-sajt.py` — сборка сайта; `proverit-sajt.py` — проверка перед публикацией; `proverit-publikaciyu.py` — проверка опубликованного сайта; `shablon-stranicy.html` — шаблон страницы; `zamer-tokenov.py` — замер токенов для лекции 1; `sobrat-qr.py` → `site/assets/qr-sajt.svg` — QR-код адреса сайта для подвала главной и для видео; `sobrat-google-formu.js` → `google-forma/Kod.gs` — форма Google с ведомостью, с 03.10.2026 не используется: зачёт — на сайте НГУ; `vygruzit-test.js` → `docs/TEST-ZACHET-VOPROSY-I-OTVETY.md` — вопросы зачёта с ответами для системы НГУ (и продвинутый тест — для проверки); `shablon-sw.js` — service worker (PWA), сборщик подставляет версию и список сохранения; `sobrat-ikonki.js` — иконки PWA из значка |
| `site/` | готовый сайт — его и публикует Vercel |
| `docs/` | разбор курса, проект сайта, фактчек, бэклог, история уточнений после записи видео, чек-лист слайдов, программа на 16 ч, материалы 2025 года |
| `vhod/`, `art-master/` | переданные автором исходные материалы; на сайт не публикуются |

В `site/` большая часть файлов собирается из `content/` и `skills/` — их правят
в исходниках. Написаны вручную и правятся прямо в `site/`: `assets/sajt.css`,
`assets/sajt.js`, `assets/ikonka.svg`, `test/index.html`, `test/prodvinutyj/index.html`,
`test/test.js` (движок обоих тестов), `konstruktor/index.html`, `konstruktor/konstruktor.js`.
Подвал и поток в рукописных страницах сборщик заменяет из шаблона
и констант `tools/sobrat-sajt.py` — править их нужно там.

Видео урока задаётся в шапке его Markdown: `video:` — части через ` | `; резервные копии —
`video_yandex:` на Яндекс Диске или `video_drive:` на Google Диске в том же порядке.
RuTube и Google Диск встраиваются, Яндекс Диск открывается прямой ссылкой в новой вкладке:
его плеер на страницу курса не встраивается. `slajdy_url:` — внешняя презентация,
`slajdy:` — локальный PDF. Видео не скачивается и не сохраняется в PWA.

Сборщик сам пишет `sw.js` (из `tools/shablon-sw.js`) и `manifest.webmanifest` — руками
их не правят. Иконки `assets/ikonka-*.png` делает `node tools/sobrat-ikonki.js` из
`ikonka.svg` — только при смене значка. Стили, скрипты и картинки подключаются с отпечатком
`?v=…` и кэшируются на год: **после правки `sajt.css`, `sajt.js` или картинки — пересборка**,
иначе у слушателей останется старый файл. Сторож напомнит.

## Сборка и проверка

Нужны Python 3.12 с пакетом `markdown` (3.5), Node.js — для проверки теста,
pandoc — для конспектов `.docx`.

```bash
python3 tools/sobrat-sajt.py      # собрать site/
python3 tools/proverit-sajt.py    # ссылки, якоря, навыки, тест — «Расхождений нет»
python3 -m http.server 8080 --directory site   # посмотреть: http://127.0.0.1:8080/
```

### Бонусный урок 3 с живым API

Статические задания и кнопка «Пример, не живая проверка» работают на любом статическом
сервере. Для живой проверки Алисой или DeepSeek используется один Yandex AI Studio.
Создайте `.env` по образцу `.env.example`, заполните ключ и каталог Yandex Cloud и задайте
свой код доступа к демо. До первого вызова установите бюджетное ограничение в Yandex Cloud.
Файл `.env` исключён из Git.

```bash
python3 tools/sobrat-sajt.py
python3 tools/zapustit-trener.py   # http://127.0.0.1:8080/bonus-trener/
```

Без всех трёх переменных живой endpoint отвечает 503, а урок и статический резерв продолжают
работать. GitHub Pages сам API не выполняет: при сборке Pages `tools/dlya-pages.py` направляет
`prompt-trener.js` на production API Vercel. Сервер разрешает CORS только для
`https://barbashin1970.github.io`; код демо проверяется на Vercel, а секреты задаются только в
его Environment Variables. Защищённый SSO Preview для cross-origin вызовов не используется.

Проверки тренажёра без обращения к внешней модели:

```bash
node tools/proverit-trener.js
python3 tools/proverit-trener.py
# если Playwright установлен вне проекта, передайте путь к нему:
PROMPT_PROFESSOR_PLAYWRIGHT=/полный/путь/к/playwright node tools/proverit-trener-brauzerom.js
```

Живой аудит 18 содержательных шаблонов конструктора на двух моделях — 36 платных вызовов.
Нужен локальный `.env`; результаты сохраняются после каждого вызова и позволяют возобновить прогон:

```bash
node tools/sobrat-proverku-konstruktora.js --dry-run  # набор и длина без вызовов
python3 tools/proverit-konstruktor-zhivim.py --limit 36
python3 tools/sobrat-statistiku-konstruktora.py      # Markdown-статистика по JSON
```

Поправили вопросы теста (`content/test-voprosy.js`) — пересоберите и то, что собирается
из них вне сайта; сторож напомнит, если забыли:

```bash
node tools/vygruzit-test.js          # вопросы с ответами для системы НГУ → docs/
node tools/sobrat-google-formu.js    # сценарий формы; затем в Apps Script — sobratTest
```

## Публикация: GitHub → Vercel

1. Соберите и проверьте сайт (выше) и закоммитьте изменения вместе с `site/`.
2. В Vercel: **Add New → Project**, импорт этого репозитория. Framework Preset — **Other**,
   Build Command и Install Command — пусто: сборки на Vercel нет, публикуется готовая
   папка `site/` (это задаёт `vercel.json`).
3. После публикации проверьте сайт ответами сервера — живые страницы обязаны отвечать 200,
   исходники и внутренние документы — 404:

   ```bash
   python3 tools/proverit-publikaciyu.py https://<проект>.vercel.app
   ```

Дальше каждый `git push` в основную ветку публикует сайт заново.

На хостинг уходит только `site/`: `vercel.json` задаёт папку вывода, `.vercelignore`
не выгружает исходники и внутренние документы.

## Два адреса: GitHub Pages и Vercel

Репозиторий публичный — его можно брать за образец своего курса. Основной адрес сайта —
**https://barbashin1970.github.io/PROMPT-Professor/** (путь различает регистр), второй —
**https://ai-in-the-education.vercel.app/**; содержимое одно. Адреса — константы
`ADRES_SAJTA` и `ADRES_VTOROJ` в `tools/sobrat-sajt.py`; два QR-кода для подвала главной —
`python3 tools/sobrat-qr.py`.

Pages раздаёт репозиторий в подпапке, а сайт ссылается от корня (`/lekciya-1/`), поэтому
workflow `.github/workflows/pages.yml` на каждый `push` с изменениями `site/` собирает копию
с адресами под `/PROMPT-Professor/` — `tools/dlya-pages.py` — и публикует её. Сам `site/`
не меняется. Включить один раз: **Settings → Pages → Build and deployment → Source:
GitHub Actions**. Проверить локально:

```bash
python3 tools/dlya-pages.py --osnova /PROMPT-Professor --vyhod /tmp/pages/PROMPT-Professor
python3 -m http.server 8093 --directory /tmp/pages   # http://127.0.0.1:8093/PROMPT-Professor/
```

В репозиторий не попадает `vhod/` (переданные исходники и непубличные материалы — только
локально, `.gitignore`).

## Лицензия

Материалы курса можно брать бесплатно, в том числе для платных курсов: тексты, промпты,
навыки и документы — **CC BY 4.0** (с указанием источника), код — **MIT**. Подробно и что
под другими условиями — [`LICENSE-CONTENT.md`](LICENSE-CONTENT.md) и [`LICENSE`](LICENSE).

## Как работаем

- Порядок — ски-кодинг: сначала разбор (`docs/LEKCII-RAZBOR.md`), потом правка, потом
  документы и проверки; отложенное — в `docs/BEKLOG.md`.
- Факты в конспектах — только с источником в тексте; что проверено и как —
  `docs/FAKTCHEK-2026-09-28.md`.
- Заимствования и лицензии — на странице «О курсе» сайта.
