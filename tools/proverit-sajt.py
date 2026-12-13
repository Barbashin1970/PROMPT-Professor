#!/usr/bin/env python3
"""Проверки-сторожа сайта курса. Запускать после сборки, перед публикацией:

    python3 tools/sobrat-sajt.py && python3 tools/proverit-sajt.py

Код выхода 0 — расхождений нет; иначе печатается каждое расхождение и код 1.
Что проверяется (проект сайта — docs/SAIT-PROEKT.md, §6):
  1. Внутренние ссылки и картинки ведут на существующие страницы и файлы; якоря — на существующие id.
  2. Внешние ссылки открываются в новом окне: target="_blank" и rel="noopener noreferrer".
  3. На странице нет повторяющихся id; у каждой карточки промпта есть заголовок.
  4. В собранных страницах нет незаполненных подстановок {{…}}; у каждой есть <title> и lang="ru".
  5. В конспектах нет пометок «ПРОВЕРИТЬ» — непроверенное не публикуется.
  6. Навыки: описание не длиннее 1024 байт, в архиве не больше 100 файлов, без PDF
     и без служебного: скрытых файлов и папок (.obsidian, .DS_Store), __MACOSX, __pycache__.
     Архив для Claude (files/navyki/claude/) есть у каждого навыка: папка навыка в корне,
     её имя равно name, в шапке только поля, которые принимает claude.ai.
  7. Тесты для самопроверки: среднего уровня — 6 модулей по 5 вопросов, 72 балла, порог 44;
     повышенной сложности — 10 модулей, 120 баллов, порог 72; ключ каждого вопроса есть
     среди вариантов; разделы конспекта, на которые ссылается тест, существуют; вопросы
     не повторяются; в тестах нет адреса для писем и полей имени; на сайте нет ссылок
     на прежнюю форму зачёта — зачёт сдаётся на сайте НГУ.
  8. Авторы промптов с пометкой на карточке названы в «Заимствованиях» на «О курсе».
  9. В скачиваемых .docx нет заглушек адреса и ссылок от корня сайта — в файле они никуда не ведут.
 10. Стили, скрипты и картинки с кэшем на год (vercel.json) подключены с отпечатком ?v=,
     и отпечаток совпадает с файлом — иначе правка не дойдёт до тех, у кого файл в кэше.
 11. PWA: на каждой странице — manifest и иконка для iPhone; иконки manifest и список
     сохранения sw.js ведут на существующие файлы со свежими отпечатками; видео sw.js не сохраняет.
 12. Парные video/video_drive или video/video_yandex дают одинаковое число частей и прямые
     ссылки; Яндекс не попадает в iframe; slajdy_url попадает на страницу урока.
 13. Урок о навыках, страница навыков и DOCX различают обычный чат и Perplexity Computer.
 14. Все 30 уточнений после записи видео сохранены в истории и удалены из Markdown, HTML и DOCX.
 15. Kimi Work, оплата МИР, Skills, плагины и предупреждение о Fully automatic есть в уроке и DOCX.
"""

import html as html_lib
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

KOREN = Path(__file__).resolve().parent.parent
SITE = KOREN / "site"
CONTENT = KOREN / "content"

oshibki = []


def oshibka(tekst):
    oshibki.append(tekst)


def cel_ssylki(stranica, href):
    """Путь к файлу на диске для внутренней ссылки; None — ссылка не на файл сайта."""
    chasti = urlsplit(href)
    if chasti.scheme or href.startswith(("mailto:", "tel:", "#")):
        return None, chasti.fragment
    put = unquote(chasti.path)
    if put.startswith("/"):
        cel = SITE / put.lstrip("/")
    else:
        cel = (stranica.parent / put).resolve()
    if cel.is_dir() or put.endswith("/"):
        cel = cel / "index.html"
    return cel, chasti.fragment


def idy_stranicy(put, kesh={}):
    if put not in kesh:
        kesh[put] = set(re.findall(r'\bid="([^"]+)"', put.read_text(encoding="utf-8")))
    return kesh[put]


def proverit_stranicy():
    stranicy = sorted(SITE.rglob("*.html"))
    for stranica in stranicy:
        imya = stranica.relative_to(SITE).as_posix()
        html = stranica.read_text(encoding="utf-8")
        if "{{" in html:
            oshibka(f"{imya}: незаполненная подстановка {{{{…}}}}")
        if "<title>" not in html:
            oshibka(f"{imya}: нет <title>")
        if 'lang="ru"' not in html:
            oshibka(f"{imya}: нет lang=\"ru\"")
        # подвал с картой сайта — на каждой странице, включая рукописные (тест, конструктор):
        # на широком экране только он ведёт к страницам, которых нет в шапке
        if 'class="foot__karta"' not in html:
            oshibka(f"{imya}: в подвале нет карты сайта")
        povtory = [i for i, n in Counter(re.findall(r'\bid="([^"]+)"', html)).items() if n > 1]
        if povtory:
            oshibka(f"{imya}: повторяются id: {', '.join(povtory[:5])}")
        for kartochka in re.findall(r'<section class="prompt"[^>]*data-prompt>(.*?)</section>', html, re.S):
            if 'class="prompt__title"' not in kartochka:
                oshibka(f"{imya}: карточка промпта без заголовка")
        for src in re.findall(r'<img\s[^>]*src="([^"]+)"', html):
            if src.startswith(("http://", "https://", "data:")):
                continue
            cel, _ = cel_ssylki(stranica, src)
            if cel is not None and not cel.exists():
                oshibka(f"{imya}: картинки нет: {src}")
        for teg in re.findall(r"<a\s[^>]*>", html):
            href = re.search(r'href="([^"]*)"', teg)
            if not href:
                continue
            href = href.group(1)
            if href.startswith(("http://", "https://")):
                if 'target="_blank"' not in teg or "noopener" not in teg:
                    oshibka(f"{imya}: внешняя ссылка не в новом окне: {href[:70]}")
                continue
            cel, yakor = cel_ssylki(stranica, href)
            if cel is None:
                if yakor and yakor not in idy_stranicy(stranica):
                    oshibka(f"{imya}: якорь #{yakor} не найден на странице")
                continue
            if not cel.exists():
                oshibka(f"{imya}: ссылка ведёт в никуда: {href}")
            elif yakor and cel.suffix == ".html" and yakor not in idy_stranicy(cel):
                oshibka(f"{imya}: якорь не найден: {href}")
    return len(stranicy)


def proverit_konspekty():
    for put in sorted(CONTENT.rglob("*.md")):
        if "ПРОВЕРИТЬ" in put.read_text(encoding="utf-8"):
            oshibka(f"content/{put.relative_to(CONTENT).as_posix()}: осталась пометка «ПРОВЕРИТЬ»")


def proverit_navyki():
    arhivy = sorted((SITE / "files" / "navyki").glob("*.zip"))
    if not arhivy:
        oshibka("нет ни одного архива навыка в site/files/navyki")
    for arhiv in arhivy:
        with zipfile.ZipFile(arhiv) as z:
            imena = [i for i in z.namelist() if not i.endswith("/")]
            if len(imena) > 100:
                oshibka(f"{arhiv.name}: {len(imena)} файлов > 100 (предел архива навыка в Perplexity)")
            if any(i.lower().endswith(".pdf") for i in imena):
                oshibka(f"{arhiv.name}: внутри PDF")
            sluzhebnye = [i for i in imena if any(ch.startswith(".") or ch in {"__MACOSX", "__pycache__"}
                                                   for ch in i.split("/"))]
            if sluzhebnye:
                oshibka(f"{arhiv.name}: служебные файлы в архиве: {', '.join(sluzhebnye[:3])}")
            if "SKILL.md" not in imena:
                oshibka(f"{arhiv.name}: SKILL.md не в корне архива")
                continue
            tekst = z.read("SKILL.md").decode("utf-8")
            m = re.search(r'^description: "(.*?)"\s*$', tekst, re.M)
            if not m:
                oshibka(f"{arhiv.name}: не найдено поле description")
            elif len(m.group(1).encode("utf-8")) > 1024:
                oshibka(f"{arhiv.name}: description {len(m.group(1).encode('utf-8'))} байт > 1024")
    proverit_navyki_claude({a.stem for a in arhivy})
    return len(arhivy)


# Поля шапки, которые принимают claude.ai, Skills API и package_skill.py.
POLYA_CLAUDE = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def proverit_navyki_claude(navyki):
    papka = SITE / "files" / "navyki" / "claude"
    est = {a.stem for a in papka.glob("*.zip")}
    for imya in sorted(navyki - est):
        oshibka(f"claude/{imya}.zip: нет архива для Claude — пересобрать сайт")
    for imya in sorted(est - navyki):
        oshibka(f"claude/{imya}.zip: лишний архив — навыка {imya} на сайте нет")
    for imya in sorted(est & navyki):
        with zipfile.ZipFile(papka / f"{imya}.zip") as z:
            imena = [i for i in z.namelist() if not i.endswith("/")]
            chuzhie = [i for i in imena if not i.startswith(f"{imya}/")]
            if chuzhie:
                oshibka(f"claude/{imya}.zip: файлы вне папки {imya}/: {', '.join(chuzhie[:3])} — "
                        f"claude.ai ждёт папку навыка в корне архива")
            if f"{imya}/SKILL.md" not in imena:
                oshibka(f"claude/{imya}.zip: нет {imya}/SKILL.md")
                continue
            shapka = re.match(r"^---\n(.*?)\n---\n", z.read(f"{imya}/SKILL.md").decode("utf-8"), re.S)
            if not shapka:
                oshibka(f"claude/{imya}.zip: в SKILL.md не читается шапка")
                continue
            polya = set(re.findall(r"(?m)^([A-Za-z][\w-]*):", shapka.group(1)))
            if polya - POLYA_CLAUDE:
                oshibka(f"claude/{imya}.zip: поля {', '.join(sorted(polya - POLYA_CLAUDE))} "
                        f"claude.ai не примет")
            name = re.search(r'(?m)^name:\s*"?([^"\n]*)"?\s*$', shapka.group(1))
            if not name or name.group(1) != imya:
                oshibka(f"claude/{imya}.zip: name не равно имени папки {imya}")
            opisanie = re.search(r'(?m)^description: "(.*?)"\s*$', shapka.group(1))
            if opisanie and ("<" in opisanie.group(1) or ">" in opisanie.group(1)):
                oshibka(f"claude/{imya}.zip: в description есть < или >")


# Тесты сайта: (файл вопросов, модулей, всего баллов, порог 60 %). Движок у обоих один.
TESTY = [("test-voprosy.js", 6, 72, 44), ("test-prodvinutyj.js", 10, 120, 72)]


def proverit_nabor(imya_faila, modulei, ballov):
    istochnik = CONTENT / imya_faila
    gde = f"тест {imya_faila}"
    if not istochnik.exists():
        oshibka(f"нет content/{imya_faila}")
        return []
    kod = ("const vm=require('vm');const c={window:{}};"
           f"vm.runInNewContext(require('fs').readFileSync({json.dumps(str(istochnik))},'utf8'),c);"
           "process.stdout.write(JSON.stringify(c.window.TEST_MODULI));")
    rezultat = subprocess.run(["node", "-e", kod], capture_output=True, text=True)
    if rezultat.returncode != 0:
        oshibka(f"{imya_faila} не читается: {rezultat.stderr.strip()[:200]}")
        return []
    moduli = json.loads(rezultat.stdout)
    if len(moduli) != modulei:
        oshibka(f"{gde}: модулей {len(moduli)}, нужно {modulei}")
    vsego = 0
    for modul in moduli:
        voprosy = modul.get("voprosy", [])
        if len(voprosy) != 5:
            oshibka(f"{gde}, модуль {modul.get('id')}: вопросов {len(voprosy)}, нужно 5")
        for v in voprosy:
            vsego += v.get("points", 0)
            if v["type"] == "multiple_choice":
                bukvy = {o["letter"] for o in v["options"]}
                if v["correctAnswer"] not in bukvy:
                    oshibka(f"{gde}, вопрос {v['id']}: ключ {v['correctAnswer']} не среди вариантов")
            elif v["type"] == "matching":
                bukvy = {o["letter"] for o in v["rightOptions"]}
                kluchi = [i["correct"] for i in v["items"]]
                if not set(kluchi) <= bukvy or len(set(kluchi)) != len(kluchi):
                    oshibka(f"{gde}, вопрос {v['id']}: ключи сопоставления не совпадают с вариантами")
        razdel = modul.get("razdel", "")
        stranica, _, yakor = razdel.partition("#")
        cel = SITE / stranica.strip("/") / "index.html"
        if not cel.exists() or (yakor and yakor not in idy_stranicy(cel)):
            oshibka(f"{gde}, модуль {modul.get('id')}: раздел для повторения не найден: {razdel}")
    if vsego != ballov:
        oshibka(f"{gde}: всего баллов {vsego}, нужно {ballov}")
    # ядро движка проходит набор верными ответами и сверяет его с правилами теста
    dvizhok = SITE / "test" / "test.js"
    kod = ("const vm=require('vm'),fs=require('fs');const c={window:{}};"
           f"vm.runInNewContext(fs.readFileSync({json.dumps(str(istochnik))},'utf8'),c);"
           f"const Y=require({json.dumps(str(dvizhok))});const p=Y.prigotovitModuli(c.window.TEST_MODULI);"
           f"process.stdout.write(JSON.stringify(Y.proverkaTesta(p.moduli,p.zamechaniya,{modulei}).zamechaniya));")
    zam = subprocess.run(["node", "-e", kod], capture_output=True, text=True)
    for z in (json.loads(zam.stdout) if zam.returncode == 0 else [zam.stderr.strip()[:200]]):
        oshibka(f"{gde}: {z}")
    return moduli


def proverit_test():
    teksty = {}
    for imya_faila, modulei, ballov, porog_nuzhen in TESTY:
        moduli = proverit_nabor(imya_faila, modulei, ballov)
        teksty[imya_faila] = {v.get("text") for m in moduli for v in m.get("voprosy", [])}
        dvizhok = SITE / "test" / "test.js"
        porog = subprocess.run(["node", "-e", f"process.stdout.write(String(require({json.dumps(str(dvizhok))}).porogBallov({ballov})))"],
                               capture_output=True, text=True)
        if porog.stdout.strip() != str(porog_nuzhen):
            oshibka(f"тест {imya_faila}: порог {porog.stdout.strip() or '?'} из {ballov}, решено — от {porog_nuzhen} (60 %)")
    obshchie = teksty.get("test-voprosy.js", set()) & teksty.get("test-prodvinutyj.js", set())
    if obshchie:
        oshibka(f"продвинутый тест повторяет вопросы тренировочного: {len(obshchie)}")
    dvizhok = SITE / "test" / "test.js"
    stranicy_testov = [SITE / "test" / "index.html", SITE / "test" / "prodvinutyj" / "index.html"]
    kod_stranic = "".join(s.read_text(encoding="utf-8") for s in stranicy_testov if s.exists())
    if re.search(r"mailto:|@yandex\.ru|Отправить автору", dvizhok.read_text(encoding="utf-8") + kod_stranic):
        oshibka("тест: остался адрес или кнопка для писем автору — решено без писем")
    # На сайте результаты не собираются: полей имени и потока на страницах тестов нет
    if re.search(r'id="test-(familiya|imya|potok)"', kod_stranic):
        oshibka("тест: на странице остались поля имени или потока — решено без сбора результатов")
    # Зачёт сдаётся на сайте НГУ, тесты здесь — для самопроверки: ссылок на прежнюю форму
    # Google с ведомостью на сайте нет, чтобы не путать слушателей (решение 03.10.2026)
    for stranica in SITE.rglob("*.html"):
        tekst_stranicy = stranica.read_text(encoding="utf-8")
        if re.search(r"forms\.gle/|docs\.google\.com/forms|data-forma-zacheta|ведомост", tekst_stranicy):
            oshibka(f"{stranica.relative_to(SITE)}: ссылка на форму зачёта или «ведомость» — зачёт сдаётся на сайте НГУ")
    # О VPN на сайте не пишем (406-ФЗ; решение 30.09.2026): о доступе — «работает из России».
    # Подписи сервисов и конструктора приходят на страницу из скриптов — их смотрим тоже
    for fajl in [*SITE.rglob("*.html"), *SITE.rglob("*.js")]:
        if re.search(r"\bVPN\b|\bВПН\b", fajl.read_text(encoding="utf-8", errors="ignore"), re.I):
            oshibka(f"{fajl.relative_to(SITE)}: упомянут VPN — пишем «работает из России» или «недоступен из России»")
    # Выгрузка вопросов для системы НГУ собирается из тех же вопросов и не должна от них отставать
    for skript, chto in (("vygruzit-test.js", "выгрузка теста"),):
        sverka = subprocess.run(["node", str(KOREN / "tools" / skript), "--proverka"],
                                capture_output=True, text=True)
        if sverka.returncode != 0:
            for stroka in (sverka.stdout + sverka.stderr).strip().splitlines() or ["ошибка сверки"]:
                oshibka(f"{chto}: {stroka}")


def proverit_avtorov():
    """Автор с карточки промпта назван в «Заимствованиях» — той же ссылкой."""
    zaimstvovaniya = (SITE / "o-kurse" / "index.html").read_text(encoding="utf-8")
    zaimstvovaniya = zaimstvovaniya.split('id="licenzii"', 1)[-1]
    ssylki = set()
    for stranica in SITE.rglob("*.html"):
        ssylki |= set(re.findall(r'<p class="prompt__avtor">.*?<a href="([^"]+)"',
                                 stranica.read_text(encoding="utf-8")))
    for adres in sorted(ssylki):
        if f'href="{adres}"' not in zaimstvovaniya:
            oshibka(f"автор промптов {adres} не назван в «Заимствованиях» на «О курсе»")


def proverit_docx():
    """Ссылки в скачиваемых .docx — полные адреса: от корня сайта в файле ничего не открывается."""
    for fajl in sorted(SITE.rglob("*.docx")):
        with zipfile.ZipFile(fajl) as arhiv:
            tekst = "".join(arhiv.read(imya).decode("utf-8", "replace") for imya in arhiv.namelist()
                            if imya.startswith("word/") and imya.endswith((".xml", ".rels")))
        if "ТУТ-БУДЕТ" in tekst:
            oshibka(f"{fajl.relative_to(SITE)}: заглушка адреса сайта вместо адреса")
        if re.search(r'Target="/', tekst):
            oshibka(f"{fajl.relative_to(SITE)}: ссылка от корня сайта — в файле никуда не ведёт")


def proverit_versii():
    """У файлов с годовым кэшем в адресе отпечаток содержимого, и он свежий."""
    import hashlib
    konfig = json.loads((KOREN / "vercel.json").read_text(encoding="utf-8"))
    na_god = [p["source"] for p in konfig.get("headers", [])
              if any(h["key"].lower() == "cache-control" and "immutable" in h["value"] for h in p["headers"])]
    if not na_god:
        oshibka("vercel.json: нет правил кэша на год — каждый переход переспрашивает стили и скрипты")

    def pod_kesh_na_god(put):
        return any(put == s or (s.endswith("(.*)") and put.startswith(s[:-4])) for s in na_god)

    for stranica in SITE.rglob("*.html"):
        tekst = stranica.read_text(encoding="utf-8")
        for znachenie in re.findall(r'\b(?:src|href|srcset)="([^"]*)"', tekst):
            for kusok in re.split(r",\s*", znachenie):
                adres = kusok.strip().split(" ")[0]
                chasti = urlsplit(adres)
                if chasti.scheme or not chasti.path.startswith("/"):
                    continue
                # под кэшем на год отпечаток обязателен; у остальных (/files/) — если есть, свежий
                if not pod_kesh_na_god(chasti.path) and not chasti.query.startswith("v="):
                    continue
                fajl = SITE / unquote(chasti.path).lstrip("/")
                if not fajl.is_file():
                    continue  # битую ссылку ловит проверка ссылок
                nuzhen = hashlib.sha256(fajl.read_bytes()).hexdigest()[:8]
                if chasti.query != f"v={nuzhen}":
                    oshibka(f"{stranica.relative_to(SITE)}: {adres} — нужен отпечаток ?v={nuzhen}, "
                            "иначе после правки браузер покажет старый файл из кэша")


def proverit_pwa():
    """Manifest, иконки и список сохранения service worker — живые и свежие."""
    import hashlib

    def fajl_i_svezhest(adres, gde):
        chasti = urlsplit(adres)
        put = unquote(chasti.path)
        fajl = SITE / (put.lstrip("/") + "index.html" if put.endswith("/") else put.lstrip("/"))
        if not fajl.is_file():
            oshibka(f"{gde}: нет файла для {adres}")
        elif chasti.query.startswith("v="):
            nuzhen = hashlib.sha256(fajl.read_bytes()).hexdigest()[:8]
            if chasti.query != f"v={nuzhen}":
                oshibka(f"{gde}: {adres} — отпечаток устарел, нужен ?v={nuzhen}")

    manifest = SITE / "manifest.webmanifest"
    if not manifest.is_file():
        oshibka("PWA: нет manifest.webmanifest")
    else:
        dannye = json.loads(manifest.read_text(encoding="utf-8"))
        for pole in ("name", "short_name", "start_url", "display", "icons"):
            if not dannye.get(pole):
                oshibka(f"manifest.webmanifest: нет поля {pole}")
        razmery = {i.get("sizes") for i in dannye.get("icons", [])}
        if not {"192x192", "512x512"} <= razmery:
            oshibka("manifest.webmanifest: нужны иконки 192x192 и 512x512 — без них курс не поставить на экран")
        for ikonka in dannye.get("icons", []):
            fajl_i_svezhest(ikonka["src"], "manifest.webmanifest")

    sw = SITE / "sw.js"
    if not sw.is_file():
        oshibka("PWA: нет sw.js")
    else:
        kod = sw.read_text(encoding="utf-8")
        spisok = re.search(r"const PREDZAGRUZKA = (\[.*?\]);", kod, re.S)
        if "__VERSIYA__" in kod or not spisok:
            oshibka("sw.js: сборщик не подставил версию или список сохранения")
        else:
            for adres in json.loads(spisok.group(1)):
                fajl_i_svezhest(adres, "sw.js")
                if re.search(r"\.(mp4|m4v|webm|mov|mp3|m4a|wav)(\?|$)", adres, re.I):
                    oshibka(f"sw.js: в списке сохранения видео или аудио — {adres}; решено видео не сохранять")
        if "function etoVideo" not in kod:
            oshibka("sw.js: пропало исключение для видео — решено видео не сохранять")

    for stranica in SITE.rglob("*.html"):
        if stranica.name == "404.html" and stranica.parent != SITE:
            continue
        tekst = stranica.read_text(encoding="utf-8")
        for priznak, chto in (('rel="manifest" href="/manifest.webmanifest"', "ссылки на manifest"),
                              ('rel="apple-touch-icon"', "иконки для iPhone")):
            if priznak not in tekst:
                oshibka(f"{stranica.relative_to(SITE)}: нет {chto} — курс не поставить на экран «Домой»")


def proverit_kimi_work():
    """Kimi Work и подтверждённая оплата МИР описаны в уроке и его DOCX."""
    priznaki = ("Kimi Work", "картой МИР", "Skills", "плагин", "Fully automatic")
    tekst = (CONTENT / "bonus-navyki.md").read_text(encoding="utf-8")
    if "оплата российской картой — не выяснено" in tekst:
        oshibka("bonus-navyki.md: осталась устаревшая неизвестность оплаты Kimi")
    if any(priznak not in tekst for priznak in priznaki):
        oshibka("bonus-navyki.md: неполные сведения о Kimi Work, оплате, Skills или разрешениях")
    html = (SITE / "bonus-navyki" / "index.html").read_text(encoding="utf-8")
    if any(priznak not in html for priznak in priznaki):
        oshibka("bonus-navyki: неполные сведения о Kimi Work на странице")
    konspekt = SITE / "files" / "konspekt-bonus-navyki.docx"
    if konspekt.is_file():
        with zipfile.ZipFile(konspekt) as z:
            dokument = z.read("word/document.xml").decode("utf-8")
        if any(priznak not in dokument for priznak in priznaki):
            oshibka("konspekt-bonus-navyki.docx: неполные сведения о Kimi Work")


def proverit_perenos_utochnenij():
    """Служебные уточнения сохранены в истории и удалены из уроков во всех форматах."""
    put_istoriya = KOREN / "docs" / "ISTORIYA-IZMENENIJ.md"
    if not put_istoriya.is_file():
        oshibka("нет docs/ISTORIYA-IZMENENIJ.md — уточнения после записи видео потеряны")
        return
    istoriya = put_istoriya.read_text(encoding="utf-8")
    if len(re.findall(r"(?m)^- \*\*", istoriya)) != 30:
        oshibka("история изменений: ожидалось 30 перенесённых пунктов уточнений")
    for slug in ("lekciya-1", "lekciya-2", "lekciya-3"):
        zaglavie = "Что уточнено после записи видео"
        if zaglavie in (CONTENT / f"{slug}.md").read_text(encoding="utf-8"):
            oshibka(f"content/{slug}.md: раздел «{zaglavie}» не перенесён в историю")
        html = (SITE / slug / "index.html").read_text(encoding="utf-8")
        if zaglavie in html or 'id="utochneniya"' in html:
            oshibka(f"{slug}: на странице остался раздел или якорь «{zaglavie}»")
        konspekt = SITE / "files" / f"konspekt-{slug}.docx"
        if konspekt.is_file():
            with zipfile.ZipFile(konspekt) as z:
                dokument = z.read("word/document.xml").decode("utf-8")
            if zaglavie in dokument:
                oshibka(f"konspekt-{slug}.docx: раздел «{zaglavie}» не удалён")


def proverit_rezhim_computer():
    """Инструкция о запуске навыков Perplexity в Computer есть во всех форматах."""
    for imya in ("bonus-navyki.md", "navyki.md"):
        tekst = (CONTENT / imya).read_text(encoding="utf-8")
        if "Computer" not in tekst or "обычный чат" not in tekst.lower():
            oshibka(f"content/{imya}: нет различия обычного чата и Computer")
    for imya in ("bonus-navyki", "navyki"):
        html = (SITE / imya / "index.html").read_text(encoding="utf-8")
        if "Computer" not in html or "обычный чат" not in html.lower():
            oshibka(f"{imya}: нет инструкции о Computer на странице")
    konspekt = SITE / "files" / "konspekt-bonus-navyki.docx"
    if konspekt.is_file():
        with zipfile.ZipFile(konspekt) as z:
            dokument = z.read("word/document.xml").decode("utf-8")
        if "Обычный чат не знает" not in dokument or "Computer" not in dokument:
            oshibka("konspekt-bonus-navyki.docx: нет различия обычного чата и Computer")


def proverit_video():
    """Парные видео попали на страницы; Яндекс — только ссылкой, без неработающего iframe."""
    for put in sorted(CONTENT.glob("*.md")):
        tekst = put.read_text(encoding="utf-8")
        shapka = re.match(r"^---\n(.*?)\n---\n", tekst, re.S)
        if not shapka:
            continue
        meta = dict(re.findall(r"(?m)^([A-Za-z_]+):\s*(.*)$", shapka.group(1)))
        rutube = [s.strip() for s in meta.get("video", "").split("|") if s.strip()]
        yandex = [s.strip() for s in meta.get("video_yandex", "").split("|") if s.strip()]
        drive = [s.strip() for s in meta.get("video_drive", "").split("|") if s.strip()]
        diski = yandex or drive
        tip = "video_yandex" if yandex else "video_drive"
        if not diski:
            continue
        slug = meta.get("slug", put.stem)
        stranica = SITE / slug / "index.html"
        if not stranica.is_file():
            oshibka(f"{slug}: нет страницы для проверки видео")
            continue
        html = stranica.read_text(encoding="utf-8")
        if len(rutube) != len(diski):
            oshibka(f"{slug}: video и {tip} содержат разное число частей")
            continue
        if html.count("data-video-vybor") != len(rutube):
            oshibka(f"{slug}: ожидалось {len(rutube)} блоков выбора площадки")
        for nomer, (osnovnoe, disk) in enumerate(zip(rutube, diski), 1):
            id_rutube = re.search(r"rutube\.ru/video/([0-9a-f]{32})", osnovnoe)
            if yandex:
                id_disk = re.search(r"(?:disk\.yandex\.ru|yadi\.sk)/i/([\w-]+)", disk)
            else:
                id_disk = re.search(r"drive\.google\.com/file/d/([\w-]+)", disk)
            if not id_rutube or not id_disk:
                oshibka(f"{slug}, часть {nomer}: не читается ссылка RuTube или резервной площадки")
                continue
            vstroennye = [f"https://rutube.ru/play/embed/{id_rutube.group(1)}"]
            if not yandex:
                vstroennye.append(f"https://drive.google.com/file/d/{id_disk.group(1)}/preview")
            for adres in vstroennye:
                if adres not in html:
                    oshibka(f"{slug}, часть {nomer}: нет встроенного адреса {adres}")
            if html.count(id_rutube.group(1)) < 2 or html.count(id_disk.group(1)) < 2:
                oshibka(f"{slug}, часть {nomer}: нет прямой ссылки на одну из площадок")
        if yandex and re.search(r'<iframe[^>]+src="[^"]*(?:disk\.yandex|yadi\.sk)', html):
            oshibka(f"{slug}: Яндекс Диск попал в iframe — он должен открываться в новой вкладке")
        slajdy_url = meta.get("slajdy_url", "")
        if slajdy_url and html_lib.escape(slajdy_url) not in html:
            oshibka(f"{slug}: нет ссылки на внешнюю презентацию")


def proverit_qr():
    """Два QR-кода в подвале главной ведут на ADRES_SAJTA и ADRES_VTOROJ сборщика."""
    sborshchik = (KOREN / "tools" / "sobrat-sajt.py").read_text(encoding="utf-8")
    glavnaya = (SITE / "index.html").read_text(encoding="utf-8")
    for konstanta, imya in (("ADRES_SAJTA", "qr-sajt.svg"), ("ADRES_VTOROJ", "qr-sajt-vtoroj.svg")):
        adres = re.search(rf'^{konstanta} = "([^"]+)"', sborshchik, re.M)
        qr = SITE / "assets" / imya
        if not qr.is_file():
            oshibka(f"нет site/assets/{imya} — python3 tools/sobrat-qr.py")
            continue
        v_qr = re.search(r"<title>([^<]+)</title>", qr.read_text(encoding="utf-8"))
        if not adres or not v_qr or v_qr.group(1).rstrip("/") != adres.group(1).rstrip("/"):
            oshibka(f"{imya} ведёт на {v_qr.group(1) if v_qr else '?'}, а {konstanta} — "
                    f"{adres.group(1) if adres else '?'}: python3 tools/sobrat-qr.py")
        if f"/assets/{imya}" not in glavnaya:
            oshibka(f"главная: в подвале нет QR-кода {imya}")


def main():
    n = proverit_stranicy()
    proverit_konspekty()
    k = proverit_navyki()
    proverit_test()
    proverit_avtorov()
    proverit_docx()
    proverit_versii()
    proverit_pwa()
    proverit_kimi_work()
    proverit_perenos_utochnenij()
    proverit_rezhim_computer()
    proverit_video()
    proverit_qr()
    print(f"Проверено страниц: {n}, архивов навыков: {k}.")
    if oshibki:
        print(f"Расхождений: {len(oshibki)}")
        for o in oshibki:
            print("  ✗ " + o)
        return 1
    print("Расхождений нет.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
