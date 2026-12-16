/* Бонусный урок 3: статические упражнения и тренажёр промптов.
   Черновики, код демо и отчёты живут только в памяти открытой вкладки.
   Чистые проверки доступны в Node: require('./prompt-trener.js'). */
(function (global) {
  'use strict';

  const MAX_LENGTH = 4000;
  const API_URL = '/api/proverit-prompt/';
  const PRODUCTION_LESSON_URL = 'https://ai-in-the-education.vercel.app/bonus-trener/';
  const KRITERII = [
    ['goal', 'Цель'],
    ['context', 'Контекст'],
    ['constraints', 'Ограничения'],
    ['format', 'Формат ответа']
  ];
  const STATUSY = { enough: 'достаточно', clarify: 'уточнить', missing: 'отсутствует' };
  const MODELI = { alice: 'Алиса', deepseek: 'DeepSeek' };
  const ROLI = {
    student: {
      label: 'Студент',
      description: 'Задача студента: составить промпт для самопроверки по учебному тексту. ИИ улучшает запрос, но не делает учебную работу за студента.',
      weak: 'Сделай тест',
      strong: 'Для первокурсника составь 3 вопроса для самопроверки. Используй только текст: HTTP — протокол обмена сообщениями между клиентом и сервером. Не раскрывай ответы. Выведи нумерованный список.'
    },
    teacher: {
      label: 'Преподаватель',
      description: 'Задача преподавателя: составить промпт для подготовки задания и критериев по фрагменту материала. Решение о применении рекомендаций остаётся за преподавателем.',
      weak: 'Подготовь для 1 курса одно практическое задание и два критерия проверки. Используй только приложенный фрагмент статьи. Формат: таблица.',
      strong: 'Подготовь для студентов 1 курса одно практическое задание по фрагменту: «HTTP — протокол обмена сообщениями между клиентом и сервером». Добавь два критерия проверки. Используй только этот фрагмент. Выведи таблицу: задание, критерии.'
    }
  };

  function proveritVvod(tekst, maximum) {
    const max = maximum || MAX_LENGTH;
    if (!tekst || !tekst.trim()) return 'Введите промпт перед проверкой.';
    if (tekst.length > max) return `Сократите промпт до ${max} знаков. Сейчас: ${tekst.length}.`;
    return null;
  }

  function normalizovatOtchet(data, model) {
    if (!data || typeof data !== 'object' || !data.criteria) {
      throw new Error('Сервер вернул некорректный отчёт.');
    }
    const criteria = {};
    for (const [key] of KRITERII) {
      const item = data.criteria[key];
      if (!item || !STATUSY[item.status] || typeof item.reason !== 'string' || !item.reason.trim()) {
        throw new Error('Сервер вернул некорректный отчёт.');
      }
      criteria[key] = { status: item.status, reason: item.reason.trim() };
    }
    let advice = null;
    if (data.advice !== null && data.advice !== undefined) {
      if (!['recommendation', 'question'].includes(data.advice.kind) ||
          typeof data.advice.text !== 'string' || !data.advice.text.trim()) {
        throw new Error('Сервер вернул некорректную рекомендацию.');
      }
      advice = { kind: data.advice.kind, text: data.advice.text.trim() };
    }
    const comment = typeof data.comment === 'string' ? data.comment.trim() : '';
    return { criteria, advice, comment, model: MODELI[model] ? model : data.model };
  }

  function primerProverki(role, prompt, model) {
    const strong = prompt.trim() === ROLI[role].strong;
    if (strong) {
      return normalizovatOtchet({
        criteria: {
          goal: { status: 'enough', reason: 'Результат и учебная задача сформулированы конкретно.' },
          context: { status: 'enough', reason: 'Указаны аудитория и исходный фрагмент.' },
          constraints: { status: 'enough', reason: 'Заданы границы использования материала и запрет раскрывать лишнее.' },
          format: { status: 'enough', reason: 'Формат результата можно проверить.' }
        },
        advice: null,
        comment: 'В запросе уже сошлись аудитория, учебный фрагмент и понятный формат — здесь можно сравнить ответ модели со своим разбором без дополнительных правок.'
      }, model);
    }
    if (role === 'teacher') {
      return normalizovatOtchet({
        criteria: {
          goal: { status: 'enough', reason: 'Число заданий и критериев указано.' },
          context: { status: 'missing', reason: 'Упомянут фрагмент статьи, но сам фрагмент не передан.' },
          constraints: { status: 'enough', reason: 'Есть требование использовать только фрагмент.' },
          format: { status: 'enough', reason: 'Запрошена таблица.' }
        },
        advice: { kind: 'question', text: 'Добавьте фрагмент статьи, на основе которого нужно подготовить задание?' },
        comment: 'Структура будущего ответа задана, но ссылка на приложённый фрагмент сейчас ведёт в пустоту: именно его нужно добавить первым.'
      }, model);
    }
    return normalizovatOtchet({
      criteria: {
        goal: { status: 'clarify', reason: 'Не указано, для какой учебной задачи нужен тест.' },
        context: { status: 'missing', reason: 'Нет аудитории и учебного текста.' },
        constraints: { status: 'missing', reason: 'Не заданы источник, число вопросов и запрет раскрывать ответы.' },
        format: { status: 'missing', reason: 'Не указан вид результата.' }
      },
      advice: { kind: 'recommendation', text: 'Добавьте учебный фрагмент и аудиторию, затем задайте число вопросов и формат списка.' },
      comment: 'Пока слово «тест» не объясняет, что именно вы хотите проверить. Начнём с учебного фрагмента и аудитории — они дадут запросу опору.'
    }, model);
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function initQuiz() {
    document.querySelectorAll('[data-quiz]').forEach(function (quiz) {
      const expected = quiz.getAttribute('data-answer');
      const feedback = quiz.querySelector('[data-quiz-feedback]');
      quiz.querySelectorAll('[data-quiz-option]').forEach(function (button) {
        button.setAttribute('aria-pressed', 'false');
        button.addEventListener('click', function () {
          const selected = button.getAttribute('data-quiz-option');
          const correct = selected === expected;
          button.setAttribute('aria-pressed', 'true');
          button.classList.add(correct ? 'is-correct' : 'is-wrong');
          feedback.textContent = correct
            ? 'Верно. Теперь сравните с разбором ниже.'
            : 'Пока не совсем. Посмотрите, какие данные уже есть в запросе, и попробуйте ещё раз.';
          feedback.className = 'trener-quiz__feedback ' + (correct ? 'is-correct' : 'is-wrong');
          if (correct) {
            quiz.querySelectorAll('[data-quiz-option]').forEach(function (other) {
              other.disabled = true;
            });
          }
        });
      });
    });
  }

  function init(root) {
    if (!root) return;
    const textarea = root.querySelector('#trener-prompt');
    const counter = root.querySelector('[data-counter]');
    const errorNode = root.querySelector('[data-error]');
    const statusNode = root.querySelector('[data-status]');
    const reportsNode = document.querySelector('[data-reports]');
    const reflection = document.querySelector('[data-reflection]');
    const liveButton = root.querySelector('[data-live-check]');
    const staticButton = root.querySelector('[data-static-check]');
    const reports = [];

    function selected(name) {
      return root.querySelector(`input[name="${name}"]:checked`).value;
    }

    function updateCounter() {
      counter.textContent = `${textarea.value.length} / ${MAX_LENGTH} знаков`;
    }

    function showError(message, productionAlternative) {
      errorNode.replaceChildren(document.createTextNode(message));
      if (message && productionAlternative) {
        errorNode.appendChild(document.createTextNode(' '));
        const link = element('a', '', PRODUCTION_LESSON_URL);
        link.href = PRODUCTION_LESSON_URL;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        errorNode.appendChild(link);
      }
      errorNode.hidden = !message;
    }

    function updateRole() {
      root.querySelector('[data-role-description]').textContent = ROLI[selected('trener-role')].description;
    }

    function renderReports() {
      reportsNode.replaceChildren();
      reports.forEach(function (report, index) {
        const card = element('article', 'trener__report');
        const mode = report.mode === 'live' ? 'Живая проверка · языковая модель' : 'Пример, не живая проверка';
        const head = element('div', 'trener__report-head');
        head.appendChild(element('span', 'trener__avatar', report.model === 'alice' ? 'А' : 'DS'));
        head.appendChild(element('h3', 'trener__report-title', `Проверка ${index + 1}`));
        card.appendChild(head);
        const duration = report.durationMs ? ` · ${(report.durationMs / 1000).toFixed(1)} с` : '';
        card.appendChild(element('p', 'trener__report-meta',
          `${mode} · ${MODELI[report.model]} · ${ROLI[report.role].label}${duration}`));
        if (report.data.comment) {
          const comment = element('p', 'trener__comment');
          comment.appendChild(element('strong', '', `${MODELI[report.model]}: `));
          comment.appendChild(document.createTextNode(report.data.comment));
          card.appendChild(comment);
        }
        const grid = element('div', 'trener__criteria');
        for (const [key, label] of KRITERII) {
          const item = report.data.criteria[key];
          const criterion = element('section', `trener__criterion trener__criterion--${item.status}`);
          criterion.appendChild(element('h4', '', label));
          criterion.appendChild(element('p', 'trener__badge', STATUSY[item.status]));
          criterion.appendChild(element('p', '', item.reason));
          grid.appendChild(criterion);
        }
        card.appendChild(grid);
        if (report.data.advice) {
          const kind = report.data.advice.kind === 'question' ? 'Уточняющий вопрос' : 'Приоритетная рекомендация';
          const advice = element('p', 'trener__advice');
          advice.appendChild(element('strong', '', `${kind}: `));
          advice.appendChild(document.createTextNode(report.data.advice.text));
          card.appendChild(advice);
        } else {
          card.appendChild(element('p', 'trener__advice', 'Существенных правок не требуется.'));
        }
        const details = element('details', 'trener__source');
        details.appendChild(element('summary', '', 'Проверенный промпт'));
        details.appendChild(element('pre', '', report.prompt));
        card.appendChild(details);
        reportsNode.appendChild(card);
      });
      reflection.hidden = reports.length < 2;
      liveButton.textContent = reports.length ? 'Проверить ещё раз' : 'Проверить';
    }

    async function liveCheck(payload) {
      const controller = new AbortController();
      const timer = setTimeout(function () { controller.abort(); }, 35000);
      try {
        const response = await fetch(API_URL, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
          cache: 'no-store',
          signal: controller.signal
        });
        let data;
        try {
          data = await response.json();
        } catch (e) {
          const error = new Error('Сервер проверки вернул не JSON. На этом адресе живой API недоступен. Используйте локальный сервер, статический пример или второй ресурс:');
          error.productionAlternative = true;
          throw error;
        }
        if (!response.ok) throw new Error(data.error || `Ошибка проверки: HTTP ${response.status}.`);
        return data;
      } catch (error) {
        if (error.name === 'AbortError') {
          throw new Error('Модель не ответила за 35 секунд. Черновик сохранён — повторите проверку.');
        }
        if (error instanceof TypeError) {
          throw new Error('Нет связи с сервером проверки. Черновик сохранён — повторите попытку.');
        }
        throw error;
      } finally {
        clearTimeout(timer);
      }
    }

    async function run(isStatic) {
      const prompt = textarea.value;
      showError('');
      const invalid = proveritVvod(prompt, MAX_LENGTH);
      if (invalid) {
        showError(invalid);
        textarea.focus();
        return;
      }
      const role = selected('trener-role');
      const model = selected('trener-model');
      const started = performance.now();
      let progressTimer = 0;
      liveButton.disabled = true;
      staticButton.disabled = true;
      statusNode.textContent = isStatic
        ? 'Готовим явно подписанный пример…'
        : `${MODELI[model]} анализирует ваш запрос… 0 с`;
      if (!isStatic) {
        progressTimer = setInterval(function () {
          const seconds = Math.floor((performance.now() - started) / 1000);
          statusNode.textContent = `${MODELI[model]} анализирует ваш запрос… ${seconds} с`;
        }, 1000);
      }
      try {
        const raw = isStatic
          ? primerProverki(role, prompt, model)
          : await liveCheck({ role, model, prompt, demo_token: root.querySelector('[data-demo-token]').value });
        const durationMs = isStatic ? null : Math.round(performance.now() - started);
        reports.push({ prompt, role, model, data: normalizovatOtchet(raw, model), mode: isStatic ? 'example' : 'live', durationMs });
        renderReports();
        statusNode.textContent = isStatic
          ? 'Показан пример, не живая проверка.'
          : `Разбор ${MODELI[model]} готов за ${(durationMs / 1000).toFixed(1)} с. Сверьте ответ со своим разбором.`;
      } catch (error) {
        showError(error.message || 'Проверка не удалась. Черновик сохранён.', error.productionAlternative);
        statusNode.textContent = 'Черновик сохранён, можно повторить проверку.';
      } finally {
        clearInterval(progressTimer);
        liveButton.disabled = false;
        staticButton.disabled = false;
      }
    }

    root.querySelectorAll('input[name="trener-role"]').forEach(function (input) {
      input.addEventListener('change', updateRole);
    });
    root.querySelectorAll('[data-example]').forEach(function (button) {
      button.addEventListener('click', function () {
        textarea.value = ROLI[selected('trener-role')][button.getAttribute('data-example')];
        updateCounter();
        showError('');
        textarea.focus();
      });
    });
    textarea.addEventListener('input', updateCounter);
    root.addEventListener('submit', function (event) {
      event.preventDefault();
      run(false);
    });
    staticButton.addEventListener('click', function () { run(true); });
    updateRole();
    updateCounter();
  }

  const api = { MAX_LENGTH, API_URL, PRODUCTION_LESSON_URL, KRITERII, STATUSY, MODELI, ROLI, proveritVvod, normalizovatOtchet, primerProverki, init };
  global.PromptTrener = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', function () {
      initQuiz();
      init(document.querySelector('#prompt-trener'));
    });
  }
})(typeof window !== 'undefined' ? window : globalThis);
