#!/usr/bin/env node
'use strict';

const path = require('node:path');
const k = require(path.join(__dirname, '..', 'site', 'konstruktor', 'konstruktor.js'));

const MATERIAL = 'HTTP — протокол обмена сообщениями между клиентом и сервером. Клиент отправляет запрос, сервер возвращает ответ.';
const FORMATY = {
  test: 'test', plan: 'tekst', konspekt: 'spisok', adapt: 'tekst', keis: 'tablica',
  proverka: 'tablica', obzor: 'tablica', freim: 'tablica', karta: 'tekst',
  pismo: 'tekst', programma: 'tablica'
};

function bazovye(zad) {
  const state = {
    ...k.primer(),
    zad,
    disc: 'информатике',
    tema: 'HTTP и обмен сообщениями',
    aud: 'k12',
    spec: '',
    fmt: FORMATY[zad],
    mat: MATERIAL,
    ogr: ['istochniki', 'yazyk']
  };
  if (zad === 'test') state.ogr.push('klyuch');
  if (zad === 'adapt') state.spec = 'экономики';
  if (zad === 'proverka') {
    state.krit = '1. Объяснена роль клиента и сервера. 2. Нет фактических ошибок.';
    state.mat = 'Работа студента: HTTP нужен для обмена сообщениями. Клиент отправляет запрос, а сервер отвечает.';
  }
  if (zad === 'karta') {
    state.mat = 'Карта смыслов. Рациональный: студент объясняет, как клиент и сервер обмениваются сообщениями. Эмоциональный: интерес к устройству привычных сайтов. Ценностный: точное и ответственное использование сетевых технологий.';
  }
  return state;
}

function sozdatNabor() {
  const variants = [];
  for (const zad of Object.keys(k.ZADACHI)) {
    if (zad === 'adapt') {
      for (const adapt of Object.keys(k.ADAPTACII)) variants.push({ zad, adapt });
    } else if (zad === 'freim') {
      for (const freim of Object.keys(k.FREIMVORKI)) variants.push({ zad, freim });
    } else if (zad === 'pismo') {
      for (const zhanr of Object.keys(k.ZHANRY)) variants.push({ zad, zhanr });
    } else {
      variants.push({ zad });
    }
  }
  return variants.map(variant => {
    const state = { ...bazovye(variant.zad), ...variant };
    const prompt = k.sobrat(state).zadachnyi;
    const suffix = variant.adapt || variant.freim || variant.zhanr || 'base';
    return {
      id: `${variant.zad}:${suffix}`,
      name: k.ZADACHI[variant.zad].nazvanie,
      variant: suffix,
      prompt,
      chars: prompt.length
    };
  });
}

if (require.main === module) {
  const cases = sozdatNabor();
  if (process.argv.includes('--dry-run')) {
    console.log(`Шаблонов: ${cases.length}`);
    for (const item of cases) console.log(`${item.id}\t${item.chars} знаков`);
  } else {
    process.stdout.write(JSON.stringify(cases, null, 2));
  }
}

module.exports = { sozdatNabor };
