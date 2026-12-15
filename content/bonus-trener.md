---
title: Бонусный урок 3. Как проверить и улучшить промпт
description: Практика для студентов и преподавателей: четыре критерия хорошего промпта, задания с разбором и ИИ-тренажёр с повторной проверкой.
nomer: бонус 3
slug: bonus-trener
slajdy:
video:
---

Хороший промпт проверяется не красивыми словами, а тем, можно ли по нему выполнить именно
вашу задачу. Разберём четыре признака, потренируемся на коротких примерах, а затем исправим
свой запрос и сравним две проверки. Урок общий для студентов и преподавателей.

## 1. Четыре критерия {#kriterii}

| Критерий | Что проверить | Признак пробела |
|---|---|---|
| **Цель** | Какой результат нужен и для какой учебной задачи | «Сделай тест», «Помоги с учёбой» — непонятно, что именно должно получиться |
| **Контекст** | Аудитория, тема, исходный текст и другие данные, без которых задачу не решить | Модель должна догадываться, для кого работа и на каком материале |
| **Ограничения** | Что можно и нельзя использовать, какой объём, чего делать не нужно | Нет границ: модель может выйти за исходный текст или выполнить работу за человека |
| **Формат ответа** | Список, таблица, число вопросов, структура результата | «Расскажи подробно» вместо явного и проверяемого формата |

Это короткая рубрика для практики. Полная формула из восьми элементов остаётся в
[лекции 1](/lekciya-1/#formula). Одного красивого результата недостаточно: важно уметь назвать
недостаток запроса и объяснить свою правку.

## 2. Проверьте себя без нейросети {#uprazhneniya}

В каждом примере один критерий выражен слабее остальных. Выберите его и прочитайте разбор.
Эти задания работают без интернета и не связаны с баллами существующих тестов.

<section class="trener-quiz" data-quiz data-answer="goal">
<h3>1. Что прежде всего неясно в этом запросе?</h3>
<pre><code>Для первокурсника. Используй только приложённый текст.
Не раскрывай ответы. Выведи нумерованным списком. Сделай хорошо.</code></pre>
<div class="trener-quiz__options">
<button class="btn" type="button" data-quiz-option="goal">Цель</button>
<button class="btn" type="button" data-quiz-option="context">Контекст</button>
<button class="btn" type="button" data-quiz-option="constraints">Ограничения</button>
<button class="btn" type="button" data-quiz-option="format">Формат</button>
</div>
<p class="trener-quiz__feedback" data-quiz-feedback aria-live="polite"></p>
<details><summary>Разбор</summary><p>Есть аудитория, источник, запрет и формат, но нет результата: вопросы для самопроверки, конспект или объяснение — неизвестно. Лучше начать с конкретного действия: «Составь 3 вопроса для самопроверки».</p></details>
</section>

<section class="trener-quiz" data-quiz data-answer="context">
<h3>2. Какого элемента не хватает?</h3>
<pre><code>Составь 5 вопросов для самопроверки по учебному тексту.
Используй только него. Не раскрывай ответы. Выведи нумерованным списком.</code></pre>
<div class="trener-quiz__options">
<button class="btn" type="button" data-quiz-option="goal">Цель</button>
<button class="btn" type="button" data-quiz-option="context">Контекст</button>
<button class="btn" type="button" data-quiz-option="constraints">Ограничения</button>
<button class="btn" type="button" data-quiz-option="format">Формат</button>
</div>
<p class="trener-quiz__feedback" data-quiz-feedback aria-live="polite"></p>
<details><summary>Разбор</summary><p>Сам учебный текст не передан. Нельзя требовать «используй только текст» и одновременно оставлять модель без него. Добавьте фрагмент после инструкции.</p></details>
</section>

<section class="trener-quiz" data-quiz data-answer="constraints">
<h3>3. Что стоит уточнить?</h3>
<pre><code>Составь 3 вопроса для самопроверки первокурсника по тексту ниже.
Выведи нумерованным списком. Текст: «HTTP — протокол обмена
сообщениями между клиентом и сервером».</code></pre>
<div class="trener-quiz__options">
<button class="btn" type="button" data-quiz-option="goal">Цель</button>
<button class="btn" type="button" data-quiz-option="context">Контекст</button>
<button class="btn" type="button" data-quiz-option="constraints">Ограничения</button>
<button class="btn" type="button" data-quiz-option="format">Формат</button>
</div>
<p class="trener-quiz__feedback" data-quiz-feedback aria-live="polite"></p>
<details><summary>Разбор</summary><p>Цель, аудитория, текст и формат видны. Не заданы границы: можно ли использовать знания вне фрагмента и показывать ли ответы. Добавьте: «Используй только текст. Не раскрывай ответы».</p></details>
</section>

<section class="trener-quiz" data-quiz data-answer="format">
<h3>4. Какой критерий здесь не задан?</h3>
<pre><code>Составь 3 вопроса для самопроверки первокурсника.
Используй только текст: «HTTP — протокол обмена сообщениями
между клиентом и сервером». Не раскрывай ответы.</code></pre>
<div class="trener-quiz__options">
<button class="btn" type="button" data-quiz-option="goal">Цель</button>
<button class="btn" type="button" data-quiz-option="context">Контекст</button>
<button class="btn" type="button" data-quiz-option="constraints">Ограничения</button>
<button class="btn" type="button" data-quiz-option="format">Формат</button>
</div>
<p class="trener-quiz__feedback" data-quiz-feedback aria-live="polite"></p>
<details><summary>Разбор</summary><p>Не указан вид результата. Модель может выдать вопросы абзацем, таблицей или вместе с пояснениями. Добавьте: «Выведи нумерованный список».</p></details>
</section>

## 3. ИИ-тренажёр {#trener}

Выберите роль и модель, подставьте пример или вставьте свой промпт. Тренажёр **разбирает
запрос, но не выполняет его**: не пишет вопросы, задания и учебные тексты вместо вас.
Переключатель роли меняет только этот урок и не затрагивает остальной курс.

<div class="note">
<p class="note__title">Перед живой проверкой</p>
<p>Текст уйдёт выбранной внешней модели через сервер сайта. Не вставляйте персональные и закрытые данные. ИИ может ошибаться. Результат служит подсказкой и не является оценкой.</p>
</div>

<form class="trener" id="prompt-trener" data-max-length="4000" novalidate>
<fieldset class="trener__fieldset">
<legend>Кто проверяет промпт</legend>
<div class="trener__choices">
<label><input type="radio" name="trener-role" value="student" checked> Студент</label>
<label><input type="radio" name="trener-role" value="teacher"> Преподаватель</label>
</div>
</fieldset>
<fieldset class="trener__fieldset">
<legend>Модель для живой проверки</legend>
<div class="trener__choices">
<label><input type="radio" name="trener-model" value="alice" checked> Алиса</label>
<label><input type="radio" name="trener-model" value="deepseek"> DeepSeek</label>
</div>
</fieldset>
<p data-role-description></p>
<div class="btn-row">
<button class="btn" type="button" data-example="weak">Подставить слабый промпт</button>
<button class="btn" type="button" data-example="strong">Подставить хороший промпт</button>
</div>
<label class="trener__label" for="trener-prompt">Ваш промпт</label>
<textarea id="trener-prompt" name="prompt" rows="8" maxlength="4000" required aria-describedby="trener-counter trener-error"></textarea>
<div class="trener__meta"><span id="trener-counter" data-counter>0 / 4000 знаков</span><span>Черновик хранится только на этой вкладке</span></div>
<label class="trener__label" for="trener-demo-token">Код доступа к живому демо <span class="caption">(выдаёт ведущий)</span></label>
<input class="trener__input" id="trener-demo-token" name="demo_token" type="password" autocomplete="off" data-demo-token>
<p class="caption">Код не нужен для статического примера. Он не сохраняется и не является ключом модели.</p>
<div class="btn-row">
<button class="btn btn--primary" type="submit" data-live-check>Проверить</button>
<button class="btn" type="button" data-static-check>Пример, не живая проверка</button>
</div>
<p class="trener__error" id="trener-error" data-error role="alert" hidden></p>
<p class="trener__status" data-status aria-live="polite"></p>
</form>
<noscript><p class="note">Для тренажёра нужен JavaScript. Четыре упражнения выше и разборы к ним доступны без него.</p></noscript>
<div class="trener__reports" data-reports aria-live="polite"></div>
<div class="trener__reflection" data-reflection hidden>
<label class="trener__label" for="trener-reflection">Что вы изменили и почему?</label>
<textarea id="trener-reflection" rows="3" placeholder="Например: добавил учебный фрагмент, чтобы модель не выдумывала содержание"></textarea>
<p class="caption">Ответ остаётся в этой вкладке и в модель не отправляется.</p>
</div>
<script src="/assets/prompt-trener.js" defer></script>

## 4. Как читать результат {#resultat}

- **Достаточно** — в промпте уже есть данные по критерию. Не нужно добавлять текст ради длины.
- **Уточнить** — элемент назван, но неоднозначно или ему не хватает проверяемых деталей.
- **Отсутствует** — без этого элемента модель вынуждена догадываться.
- **Одна рекомендация** — сначала исправьте самый существенный пробел, затем проверьте снова.
- **Один вопрос** — если не переданы обязательные исходные данные, добавьте их сами. Тренажёр
  не должен выдумывать содержание.

При повторной проверке новая версия оценивается заново по той же рубрике. Статус может стать
лучше или хуже: неясная правка способна ухудшить исходный запрос. Оба отчёта остаются на
странице, а проверенный текст можно раскрыть под каждым отчётом.

## 5. Что взять дальше {#materialy}

Промпты, которые пригодятся и студенту, и преподавателю:

- [проверить свой ответ](/lekciya-1/#p-l1-proverka-otveta) и
  [проверить утверждение фактчекером](/lekciya-1/#p-l1-faktcheker);
- [сделать краткий конспект](/lekciya-1/#p-l1-konspekt);
- [провести диалог-проверку решения](/lekciya-2/#p-l2-dialog-proverka);
- [разобрать решение по шести шляпам](/lekciya-2/#p-l2-shest-shlyap);
- [найти материалы и план задачи без готового текста](/lekciya-3/#p-l3-poisk-dlya-studenta);
- [сравнить своё решение с другими подходами](/lekciya-3/#p-l3-alternativnye-resheniya);
- [составить картинку к слайду по формуле](/bonus-illyustracii/#p-b2-shablon).

На странице [«Навыки»](/navyki/) для совместной работы подходят «Шесть шляп мышления»,
«Исследователь литературы», «Редактор ИИ-штампов» и «Иллюстратор лекций». Редактор применяйте
к собственному черновику: переписывание готового ответа нейросети не заменяет вашу работу.
Источники всегда открывайте и читайте сами.

## Самостоятельная практика {#praktika}

1. Возьмите один свой промпт без персональных и закрытых данных.
2. Проверьте его сначала сами по четырём критериям и запишите найденный пробел.
3. Сравните свой разбор с ответом тренажёра. Отметьте совпадения и расхождения.
4. Исправьте одну главную проблему и повторите проверку.
5. Объясните вслух или в поле под отчётами: что изменилось и почему новая версия точнее.

Результат — не «идеальный промпт», а конкретная правка, которую вы можете объяснить.
