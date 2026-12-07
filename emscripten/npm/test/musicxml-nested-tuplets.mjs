import assert from 'node:assert/strict';
import fs from 'node:fs';
import createVerovioModule from '../dist/verovio-module.mjs';
import { VerovioToolkit } from '../dist/verovio.mjs';

const toolkit = new VerovioToolkit(await createVerovioModule());
const musicXml = fs.readFileSync(new URL('./musicxml-nested-tuplets.xml', import.meta.url), 'utf8');
assert.ok(toolkit.loadData(musicXml));

// Written onsets within measures 51–57 of accompaniment 1972, in MusicXML divisions.
// In m. 54 the two tuplets stop together before the eighth notes at 2016 and 2520.
const expectedOnsets = [
  [0, 504, 1008, 2520],
  [0, 756, 1008, 2016, 2352, 2436, 2520, 2604, 2688, 2744, 2800, 2856, 2912, 2968],
  [0, 756, 1008, 2016, 2352, 2436, 2520, 2604, 2688, 2736, 2784, 2832, 2880, 2928, 2976],
  [0, 756, 1008, 1344, 1428, 1512, 1596, 1680, 1728, 1776, 1824, 1872, 1920, 1968, 2016, 2520],
  [0, 504, 1008, 1512, 2016, 2520],
  [0, 504, 1008, 1512, 2016, 2352, 2688],
  [0, 336, 672, 1008, 1344, 1680, 2016, 2352, 2688],
];
const divisionsPerQuarter = 1008;
const divisionsPerMeasure = 3 * divisionsPerQuarter;
const timemap = toolkit.renderToTimemap({ includeMeasures: true, includeRests: true, useFractions: true });

const toDivisions = ({ qfrac: [numerator, denominator] }) => (numerator * divisionsPerQuarter) / denominator;
assert.deepEqual(
  timemap.filter((entry) => entry.measureOn).map(toDivisions),
  expectedOnsets.map((_, index) => index * divisionsPerMeasure),
);
const onsets = new Map(
  timemap.flatMap((entry) => [...(entry.on ?? []), ...(entry.restsOn ?? [])].map((id) => [id, toDivisions(entry)])),
);
expectedOnsets.forEach((expected, index) => {
  const measure = 51 + index;
  const measureStart = index * divisionsPerMeasure;
  expected.forEach((onset, noteIndex) => {
    const id = `m${measure}n${noteIndex + 1}`;
    assert.equal(onsets.get(id), measureStart + onset, `written onset of ${id}`);
  });
});
