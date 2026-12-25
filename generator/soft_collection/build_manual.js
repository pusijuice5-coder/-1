// Builds the trainer's manual «Soft Collection: общение с должниками» in the layout of the «Стресс-менеджмент» manual.
// usage: node build_manual.js <out.docx>
const fs = require('fs');
const { manual, check, D } = require('./manuallib.js');
const b2 = require('./blocks_2.js');
const { lawBlock, law, lawSheet } = require('./app_law.js');
const { types, ladder } = require('./app_tools.js');
const { scripts } = require('./app_scripts.js');
const { products } = require('./app_products.js');
const { materials } = require('./app_materials.js');
const { checklist } = require('./app_checklist.js');

const blocks = [
  ...require('./blocks_1.js'),                    // 1–4 and the first break
  b2.diagnosis,                                   // 5
  ...(lawBlock ? [lawBlock] : []),                // 6
  b2.lunch,
  b2.tone,                                        // 7
  b2.promise,                                     // 8
  b2.break2,
  ...require('./blocks_3.js'),                    // 9–10
];

const { errors, total } = check(blocks);
const DAY = 330;                                  // 10:00–17:00 without the lunch hour and two breaks of 15 minutes
if (total !== DAY) errors.push(`the blocks take ${total} minutes, the day has ${DAY}`);
if (blocks[0].start !== '10:00' || blocks[blocks.length - 1].end !== '17:00') errors.push('the day must run from 10:00 to 17:00');
if (errors.length && !process.env.DRAFT) { console.error('manual: the time check failed\n  ' + errors.join('\n  ')); process.exit(2); }

const passport = { title: 'Паспорт тренинга', rows: [
  ['Участники', 'Операторы Soft Collection: звонят частным клиентам с просроченной задолженностью по кредитам. Группа – до 15 человек.'],
  ['Главная мысль', 'Один скрипт на всех должников не работает: сначала определи, кто на линии, – потом выбирай тон.'],
  ['Навыки на выходе', '**1. Различать должников:** за первые минуты разговора определять тип клиента по двум вопросам – может ли он платить и хочет ли он платить. **2. Запрашивать долг:** называть долг, предъявлять требование на нужной ступени тона – по-доброму или требовательно, но по правилам – и доводить разговор до обещания платежа: сумма, дата, способ.'],
  ['Формат', 'Один день, 10:00–17:00: 5,5 часа работы, обед 1 час, два перерыва по 15 минут. Практика – больше половины времени.'],
  ['Материалы', '«Памятка оператора» (приложения 1–5) – каждому участнику; листы упражнений и карточки (приложение 6); презентация; флипчарт, стикеры двух цветов, маркеры, таймер.'],
] };

const legends = [
  { title: 'Аналогия дня: приём у врача', rows: [
    ['Диагноз', 'Кто на линии: матрица «Может – Хочет», четыре типа должников. Блок 5.'],
    ['«Не навреди»', 'Закон и правила: что оператору можно и чего нельзя, какие последствия можно называть. Блок 6.'],
    ['Назначение', 'Тон под диагноз: три ступени – напоминание, договорённость, требование; формула требования. Блок 7.'],
    ['Рецепт', 'Обещание платежа: сумма, дата, способ; ответы на отговорки. Блок 8.'],
    ['Приём целиком', 'Звонок от приветствия до обещания: шесть шагов, отработка в тройках. Блок 9.'],
  ], after: [
    'Аналогию тренер вводит в начале блока 5 и держит до конца дня: врач не выписывает всем один рецепт, не ругает пациента за болезнь и не жалеет его вместо лечения.',
    'Блоки 4–8 идут по циклу Колба: **опыт** (упражнение-проблематизация) → **анализ** (вопросы тренера) → **концепция** (модель) → **отработка** (практика). Блок 3 даёт общий опыт дня, блок 9 – отработку всех навыков вместе.',
    'Красным и в квадратных скобках – то, что нужно уточнить в банке до тренинга; полный список – в приложении 7. В круглых скобках в скриптах – то, что оператор подставляет из системы. Все суммы, имена и случаи в упражнениях – учебные.',
  ] },
];

const doc = manual({ title: 'Тренинг: «Soft Collection: общение с должниками»', blocks, withProgramme: true, passport, legends,
  appendices: [types, ladder, scripts, law, products, materials(lawSheet), checklist] });
D.Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(process.argv[2], buf);
  const work = blocks.filter(b => !b.pause);
  console.log(`manual: ${work.length} blocks, ${total} minutes, steps ${work.reduce((s, b) => s + b.flow.filter(p => p[0] === 'step').length, 0)}; time check ${errors.length ? 'FAILED (draft): ' + errors.join('; ') : 'OK'}`);
});
