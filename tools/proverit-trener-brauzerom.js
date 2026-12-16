#!/usr/bin/env node
/* Браузерная приёмка бонуса 3. Нужен Playwright в проекте или путь в PROMPT_PROFESSOR_PLAYWRIGHT. */
'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const path = require('node:path');

function playwright() {
  try { return require('playwright'); } catch (error) {
    if (process.env.PROMPT_PROFESSOR_PLAYWRIGHT) return require(process.env.PROMPT_PROFESSOR_PLAYWRIGHT);
    throw new Error('Нужен Playwright: установите его или задайте PROMPT_PROFESSOR_PLAYWRIGHT.');
  }
}

const root = path.join(__dirname, '..');
const port = 8127;
const base = `http://127.0.0.1:${port}`;
let checks = 0;
function check(value, message) { assert.ok(value, message); checks += 1; }

async function waitServer() {
  for (let i = 0; i < 50; i += 1) {
    try {
      const response = await fetch(`${base}/bonus-trener/`);
      if (response.ok) return;
    } catch (error) {}
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  throw new Error('Локальный сервер не поднялся.');
}

async function runBrowser(engine, name) {
  const browser = await engine.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  const providerRequests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (/ai\.api\.cloud\.yandex\.net|api\.deepseek\.com/.test(request.url())) providerRequests.push(request.url());
  });
  try {
  await page.goto(`${base}/bonus-trener/`, { waitUntil: 'domcontentloaded' });
  check((await page.title()).includes('Как проверить и улучшить промпт'), 'заголовок урока');
  check(await page.locator('[data-quiz]').count() === 4, 'четыре статических задания');
  check(await page.locator('#chat-agent').count() === 1, 'второй подход — тренер в обычном чате');
  check(await page.locator('#p-b3-chat-prompt-trener [data-kopirovat]').count() === 1, 'копирование системного промпта как у Адизеса');
  check((await page.locator('#p-b3-chat-prompt-trener').textContent()).includes('Здравствуйте! Я — тренер по промптингу.'), 'точная первая реплика чат-тренера');
  check(await page.locator('#audit').count() === 1, 'результаты аудита конструктора');
  check(await page.locator('#arhitektura').count() === 1, 'раздел архитектуры для защиты');

  await page.locator('[data-quiz]').first().locator('[data-quiz-option="goal"]').click();
  check((await page.locator('[data-quiz-feedback]').first().textContent()).includes('Верно'), 'статическая проверка ответа');

  await page.getByRole('button', { name: 'Подставить слабый промпт' }).click();
  await page.getByRole('button', { name: 'Пример, не живая проверка' }).click();
  check(await page.locator('.trener__report').count() === 1, 'первый отчёт');
  check((await page.locator('.trener__report').first().textContent()).includes('Пример, не живая проверка'), 'подпись заглушки');
  check((await page.locator('.trener__report').first().textContent()).includes('Пока слово «тест»'), 'комментарий к конкретному запросу');
  check(await page.locator('.trener__avatar').first().textContent() === 'А', 'визуальный признак модели');

  await page.getByRole('button', { name: 'Подставить хороший промпт' }).click();
  await page.getByRole('button', { name: 'Пример, не живая проверка' }).click();
  check(await page.locator('.trener__report').count() === 2, 'первая проверка сохранена');
  check(await page.locator('[data-reflection]').isVisible(), 'поле объяснения правки');
  check((await page.locator('.trener__report').nth(1).textContent()).includes('Существенных правок не требуется'), 'хорошему промпту не навязана правка');

  await page.getByLabel('Преподаватель', { exact: true }).check();
  await page.getByLabel('DeepSeek', { exact: true }).check();
  await page.getByRole('button', { name: 'Подставить слабый промпт' }).click();
  await page.getByRole('button', { name: 'Пример, не живая проверка' }).click();
  check(await page.locator('.trener__report').count() === 3, 'отчёт преподавателя добавлен');
  check((await page.locator('.trener__report').nth(2).textContent()).includes('Уточняющий вопрос'), 'запрошен недостающий фрагмент');
  check((await page.locator('.trener__report').nth(2).textContent()).includes('DeepSeek'), 'модель указана в отчёте');

  let apiCalls = 0;
  page.on('request', request => { if (request.url().includes('/api/proverit-prompt')) apiCalls += 1; });
  await page.locator('#trener-prompt').fill('   ');
  await page.getByRole('button', { name: 'Проверить ещё раз' }).click();
  check((await page.locator('[data-error]').textContent()).includes('Введите промпт'), 'пустой ввод отклонён');
  check(apiCalls === 0, 'пустой ввод не ушёл в API');

  await page.locator('#trener-prompt').evaluate(node => { node.value = 'x'.repeat(4001); });
  await page.getByRole('button', { name: 'Проверить ещё раз' }).click();
  check((await page.locator('[data-error]').textContent()).includes('Сократите промпт'), 'длинный ввод отклонён');
  check(apiCalls === 0, 'длинный ввод не ушёл в API');

  const draft = 'Сделай тест';
  await page.locator('#trener-prompt').fill(draft);
  await page.getByRole('button', { name: 'Проверить ещё раз' }).click();
  await page.waitForFunction(() => document.querySelector('[data-error]').textContent.includes('Живой API не настроен'));
  check(await page.locator('#trener-prompt').inputValue() === draft, 'черновик сохранён после отказа API');
  check(await page.getByRole('button', { name: 'Проверить ещё раз' }).isEnabled(), 'повтор доступен');
  check(apiCalls === 1, 'живой вызов идёт только на сервер сайта');
  check(providerRequests.length === 0, 'браузер не обращается к провайдеру напрямую');

  await page.setViewportSize({ width: 375, height: 812 });
  check(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'нет горизонтальной прокрутки на телефоне');
  await page.getByRole('button', { name: 'Пример, не живая проверка' }).click();
  check(await page.locator('.trener__report').count() === 4, 'повтор работает в узком окне');

  for (const [route, text] of [['/lekciya-1/', 'Как устроен ИИ'], ['/konstruktor/', 'Конструктор'], ['/test/', 'Тест']]) {
    const response = await page.goto(base + route, { waitUntil: 'domcontentloaded' });
    check(response.status() === 200, `${route} отвечает 200`);
    check((await page.locator('body').textContent()).includes(text), `${route} сохранил содержимое`);
  }
  check(errors.length === 0, `нет ошибок JavaScript: ${errors.join('; ')}`);
  console.log(`${name}: ${checks} проверок, расхождений нет.`);
  } finally {
    await browser.close();
  }
}

(async () => {
  const { chromium, webkit } = playwright();
  const server = spawn('python3', ['tools/zapustit-trener.py', '--port', String(port)], {
    cwd: root,
    env: { ...process.env, YANDEX_AI_API_KEY: '', YANDEX_AI_FOLDER_ID: '', PROMPT_TRENER_DEMO_TOKEN: '' },
    stdio: 'ignore'
  });
  try {
    await waitServer();
    await runBrowser(chromium, 'Chromium');
    await runBrowser(webkit, 'WebKit');
  } finally {
    server.kill('SIGTERM');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
