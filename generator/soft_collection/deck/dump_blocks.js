// Dumps the day's blocks of the manual as JSON: the deck takes the trainer's words for the speaker notes from here.
const path = require('path');
const G = path.join(__dirname, '..');
const b1 = require(path.join(G, 'blocks_1.js'));
const b2 = require(path.join(G, 'blocks_2.js'));
const { lawBlock } = require(path.join(G, 'app_law.js'));
const b3 = require(path.join(G, 'blocks_3.js'));
const day = [...b1, b2.diagnosis, lawBlock, b2.lunch, b2.tone, b2.promise, b2.break2, ...b3].filter(b => !b.pause);
process.stdout.write(JSON.stringify(day));
