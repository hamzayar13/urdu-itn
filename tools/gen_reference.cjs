// Generates tests/data/reference_words.tsv: Urdu number words from two independent
// npm generators (to-words ur-PK, urdu-text-utils), used as an oracle for the parser.
//   npm install to-words urdu-text-utils && node tools/gen_reference.cjs > tests/data/reference_words.tsv
const { ToWords } = require('to-words');
const u = require('urdu-text-utils');
const tw = new ToWords({ localeCode: 'ur-PK' });

// Small deterministic PRNG so the fixture is reproducible.
let s = 20261219;
const rnd = () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;

const numbers = [];
for (let n = 0; n <= 2000; n++) numbers.push(n);
for (const e of [3, 4, 5, 6, 7, 8, 9, 10, 11]) {
  const lo = 10 ** (e - 1), hi = 10 ** e;
  for (let k = 0; k < 350; k++) numbers.push(Math.floor(lo + rnd() * (hi - lo)));
  numbers.push(lo, hi - 1);
}
for (const x of [10 ** 5, 10 ** 7, 10 ** 9, 10 ** 11]) numbers.push(x, x + 1, x - 1);

console.log('# n\tto-words(ur-PK)\turdu-text-utils');
for (const n of [...new Set(numbers)].sort((a, b) => a - b)) {
  if (n > Number.MAX_SAFE_INTEGER) continue;
  console.log([n, tw.convert(n), u.numberToUrduWords(n)].join('\t'));
}
