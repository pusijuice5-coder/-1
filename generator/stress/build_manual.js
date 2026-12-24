// Builds the trainer's manual in the layout of the old one.
// usage: node build_manual.js <out.docx>
const fs = require('fs');
const { manual, check, D } = require('./manuallib.js');

const blocks = [...require('./manual_blocks_1.js'), ...require('./manual_blocks_2.js'), ...require('./manual_blocks_3.js')];

const { errors, total } = check(blocks);
const DAY = 330;                                  // 10:00–17:00 without the lunch hour and two breaks of 15 minutes
if (total !== DAY) errors.push(`the blocks take ${total} minutes, the day has ${DAY}`);
if (blocks[0].start !== '10:00' || blocks[blocks.length - 1].end !== '17:00') errors.push('the day must run from 10:00 to 17:00');
if (errors.length) { console.error('manual: the time check failed\n  ' + errors.join('\n  ')); process.exit(2); }

const legends = [
  { title: 'Аналогия дня: автомобиль (вместо «Светофора»)', rows: [
    ['Газ', 'Мобилизация – реакция тела на трудную задачу. Нажимается сам. Блоки 5 и 6.'],
    ['Тормоз', 'Приёмы, которые останавливают разгон в момент стресса. Блок 7.'],
    ['Бак', 'Запас сил. Заправка одна и та же до и после трудного дня. Блок 8.'],
    ['Руль', 'Работа с причиной: тревожный прогноз и настоящая нагрузка. Блок 9.'],
    ['Приборная панель', 'Сигналы: число напряжения от 0 до 10 – «спидометр»; лампочка «Нужен сервис» – пора к специалисту.'],
    ['Аварийка', 'Стресс у того, кто рядом: как заметить и поддержать. Блок 10.'],
  ], after: [
    'Аналогию тренер вводит в блоке 6 (шаг 4) и держит до конца дня. Блоки 7–10 идут по циклу Колба: проблематизация → анализ → концепция → отработка.',
    'Красным и в квадратных скобках – то, что нужно вписать: страницы тетради, даты, ответственные.',
  ] },
];

const doc = manual({ title: 'Тренинг: «Стресс-менеджмент»', blocks, withProgramme: true, legends });
D.Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(process.argv[2], buf);
  const work = blocks.filter(b => !b.pause);
  console.log(`manual: ${work.length} blocks, ${total} minutes, steps ${work.reduce((s, b) => s + b.flow.filter(p => p[0] === 'step').length, 0)}; time check OK`);
});
