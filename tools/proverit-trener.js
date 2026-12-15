#!/usr/bin/env node
/* Чистые проверки логики бонусного урока 3, без сети и браузера. */
'use strict';

const assert = require('node:assert/strict');
const path = require('node:path');
const t = require(path.join(__dirname, '..', 'site', 'assets', 'prompt-trener.js'));

let checks = 0;
function check(fn) { fn(); checks += 1; }

check(() => assert.match(t.proveritVvod(''), /Введите/));
check(() => assert.match(t.proveritVvod('   '), /Введите/));
check(() => assert.equal(t.proveritVvod('Сделай тест'), null));
check(() => assert.match(t.proveritVvod('x'.repeat(t.MAX_LENGTH + 1)), /Сократите/));
check(() => assert.equal(t.proveritVvod('x'.repeat(t.MAX_LENGTH)), null));

const weak = t.primerProverki('student', t.ROLI.student.weak, 'alice');
check(() => assert.equal(Object.keys(weak.criteria).length, 4));
check(() => assert.equal(weak.criteria.context.status, 'missing'));
check(() => assert.equal(weak.advice.kind, 'recommendation'));

const strong = t.primerProverki('student', t.ROLI.student.strong, 'deepseek');
check(() => assert.ok(Object.values(strong.criteria).every(x => x.status === 'enough')));
check(() => assert.equal(strong.advice, null));

const teacher = t.primerProverki('teacher', t.ROLI.teacher.weak, 'alice');
check(() => assert.equal(teacher.criteria.context.status, 'missing'));
check(() => assert.equal(teacher.advice.kind, 'question'));

check(() => assert.throws(() => t.normalizovatOtchet({ criteria: {} }, 'alice'), /некорректный отчёт/));
check(() => assert.equal(t.normalizovatOtchet(strong, 'deepseek').model, 'deepseek'));
check(() => assert.equal(t.API_URL, '/api/proverit-prompt/'));
check(() => assert.match(t.PRODUCTION_LESSON_URL, /^https:\/\/ai-in-the-education\.vercel\.app\/bonus-trener\/$/));

console.log(`Логика тренажёра: ${checks} проверок, расхождений нет.`);
