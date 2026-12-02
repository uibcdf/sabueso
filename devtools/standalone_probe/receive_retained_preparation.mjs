// Qualify request-bound receiving with MolSysSketcher's own validator in Node.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [requests, worker, python, modulePath] = process.argv.slice(2);
if (!modulePath || process.argv.length !== 6) {
  throw new Error('Expected requests.json, verified zipapp, Python and Sketcher index.js');
}
const {receiveMolecularPreparation} = await import(pathToFileURL(resolve(modulePath)).href);
assert.equal(typeof receiveMolecularPreparation, 'function', 'Sketcher must supply request-bound receiving');
const pins = JSON.parse(readFileSync(requests));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const archive = readFileSync(worker);
assert.equal(sha256(archive), pins.worker_sha256);

const output = mkdtempSync(join(tmpdir(), 'sabueso-sketcher-probe-'));
let results;
try {
  const staged = join(output, 'preparer.pyz');
  writeFileSync(staged, archive);
  results = {};
  for (const name of ['sulfate', 'revised_sulfate', 'pga']) {
    const {request} = pins[name];
    const result = spawnSync(python, ['-I', '-B', staged, '--stdio'], {
      cwd: output, input: JSON.stringify(request), timeout: 15000, maxBuffer: 512 * 1024,
    });
    if (result.error) throw result.error;
    assert.equal(result.status, 0, name);
    const body = JSON.parse(result.stdout);
    const {document} = receiveMolecularPreparation(body, request);
    assert.deepEqual(document.original, request.original);
    assert.deepEqual(document.context, request.context);
    results[name] = {body, request, sha256: sha256(result.stdout)};
  }
} finally {
  rmSync(output, {recursive: true});
}

const {body, request} = results.sulfate;
const rejections = {};
function refuses(label, value, scope = request) {
  assert.throws(() => receiveMolecularPreparation(value, scope), {name: 'SketcherError'}, label);
  rejections[label] = true;
}
assert.equal(request.original.data, results.revised_sulfate.request.original.data);
assert.notEqual(request.original.source.generation, results.revised_sulfate.request.original.source.generation);
refuses('different_card_with_same_source_text', body, results.revised_sulfate.request);
refuses('different_ligand', results.pga.body);

for (const [label, mutate] of Object.entries({
  wrong_document_id: value => {value.document.id += '-other';},
  wrong_source_assertion: value => {value.document.original.source.id += '-other';},
  wrong_source_generation: value => {value.document.original.source.generation += '-other';},
  wrong_source_text: value => {value.document.original.data += ' ';},
  wrong_context: value => {value.document.context.chemicalState += '-other';},
  wrong_depiction_generation: value => {value.document.depiction.generation += '-other';},
  dangling_bond: value => {value.document.bonds[0].atoms[0] = 'missing-atom';},
  nonfinite_coordinate: value => {value.document.depiction.atoms[0].x = Infinity;},
  wrong_export_type: value => {value.exports.mol = [];},
})) {
  const changed = structuredClone(body);
  mutate(changed);
  refuses(label, changed);
}

// This negative control measures the limit of structural validation. The
// application still needs the known provider runtime to vouch for the chemistry.
const unrelated = structuredClone(results.pga.body);
Object.assign(unrelated.document, {id: request.documentId, original: request.original, context: request.context});
assert.equal(receiveMolecularPreparation(unrelated, request).document.atoms.length, 9);
assert.deepEqual([body.document.atoms.length, body.document.bonds.length], [5, 4]);

const admitted = Object.fromEntries(Object.entries(results).map(([name, result]) => {
  const document = result.body.document;
  return [name, {
    card_ref: pins[name].card_ref,
    source_assertion_id: pins[name].source_assertion_id,
    source_generation: result.request.original.source.generation,
    response_sha256: result.sha256,
    atoms: document.atoms.length,
    bonds: document.bonds.length,
    provider: {name: document.provider.name, version: document.provider.version, route: document.provider.route},
  }];
}));
console.log(JSON.stringify({
  node: process.version,
  validator_index_sha256: sha256(readFileSync(modulePath)),
  worker_sha256: pins.worker_sha256,
  admitted,
  source_controls: pins.source_controls,
  rejections,
  well_formed_foreign_graph_with_echoed_identity_passes: true,
}, null, 2));
