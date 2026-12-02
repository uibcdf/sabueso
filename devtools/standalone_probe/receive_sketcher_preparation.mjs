// Receive the private provider zipapp against actual Sabueso Qt readings.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import path from 'node:path';

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const workerSha256 = '7da6b4f45cff4ea20844a598a960610e3a8f62902921e6832a59b39d5e13764e';
const pane = '[data-reading-pane="primary"]';
const svg = `${pane} .drawing-canvas svg[data-molsyssketcher-view="molecular"]`;

export async function receiveSketcherPreparation(page, result, output, {python, archive}) {
  result.scope = 'Linux Qt Deck and original source, private MolSysSketcher worker, and the current public Sketcher module';
  const worker = path.resolve(archive);
  assert.equal(sha256(readFileSync(worker)), workerSha256);
  result.worker_sha256 = workerSha256;
  const state = async () => (await page.evaluate(async () => (await fetch('/api/panel')).json())).panel;
  const click = name => page.getByRole('button', {name, exact: true}).click();
  async function visit(action) {
    const before = await state();
    await action();
    await page.waitForFunction(async ({pane, revision}) => {
      const {panel} = await (await fetch('/api/panel')).json();
      return panel.revision !== revision && document.querySelector(pane)?.dataset.viewRef === panel.view_ref;
    }, {pane, revision: before.revision});
    return state();
  }
  function prepare(payload) {
    const child = spawnSync(python, ['-I', '-B', worker, '--stdio'], {
      cwd: output, input: JSON.stringify(payload), timeout: 15000, maxBuffer: 512 * 1024,
    });
    if (child.error) throw child.error;
    return {status: child.status, body: JSON.parse(child.stdout), digest: sha256(child.stdout)};
  }
  const openItem = entry => visit(() => page.locator(
    `${pane} [data-item-ref="${entry.ref}"] [data-reading-control="open"]`,
  ).click());
  function openField(panel, label) {
    const item = panel.items.find(candidate => candidate.label === label);
    assert.ok(item, label);
    return openItem(item);
  }
  const deck = await state();
  const repeated = deck.items.filter(item => item.label.includes('XBNHRNFODJOFRU'));
  assert.equal(repeated.length, 2);
  const first = await openItem(repeated[0]);
  await page.locator(svg).waitFor();
  assert.equal(first.drawing.deck_occurrence, repeated[0].ref);
  const {document, module_url} = first.drawing;
  const payload = {
    schemaVersion: 1, kind: 'molecular-preparation-request', documentId: document.id,
    original: document.original, context: document.context,
  };
  const answer = prepare(payload);
  assert.equal(answer.status, 0);
  assert.equal(answer.body.kind, 'molecular-preparation-result');
  assert.equal(answer.body.schemaVersion, 1);
  assert.deepEqual(answer.body.document, document);
  assert.deepEqual([document.atoms.length, document.bonds.length], [17, 18]);
  assert.equal(document.original.source.generation, first.drawing.source_capture_sha256);
  result.checks.worker_reproduces_exact_accepted_document = true;
  result.result_sha256 = answer.digest;
  result.provider = {name: document.provider.name, version: document.provider.version};

  const rendered = await page.evaluate(async ({module_url, document}) => {
    const {createMolecularSvgView} = await import(module_url);
    const host = window.document.createElement('div');
    window.document.body.append(host);
    const view = createMolecularSvgView(host, {instanceId: 'receiving-worker-result'});
    try {
      const outcome = await view.replace(document);
      return {status: outcome.status, bonds: host.querySelectorAll('[data-bond-id]').length,
        title: host.querySelector('svg title')?.textContent};
    } finally {
      view.dispose();
      host.remove();
    }
  }, {module_url, document: answer.body.document});
  assert.equal(rendered.status, 'accepted');
  assert.equal(rendered.bonds, 18);
  assert.match(rendered.title, /17 atoms/);
  result.checks.current_qt_module_accepts_and_draws_worker_result = true;

  const failed = prepare({...payload, original: {...payload.original, data: 'C1CCC'}});
  assert.equal(failed.status, 2);
  assert.deepEqual(failed.body, {status: 'failed', code: 'MSS-RDKIT-MALFORMED'});
  assert.equal((await state()).revision, first.revision);
  assert.equal(await page.locator(svg).evaluate(el => el.querySelectorAll('[data-bond-id]').length), 18);
  result.checks.malformed_worker_control_retains_original_reading = true;

  const restored = await visit(() => click('Return to Deck'));
  assert.equal(restored.view_ref, deck.view_ref);
  const second = await openItem(repeated[1]);
  await page.locator(svg).waitFor();
  assert.equal(second.drawing.deck_occurrence, repeated[1].ref);
  assert.notEqual(second.revision, first.revision);
  assert.notEqual(second.drawing.deck_occurrence, first.drawing.deck_occurrence);
  assert.equal(second.drawing.card_ref, first.drawing.card_ref);
  assert.equal(second.drawing.source_assertion_id, first.drawing.source_assertion_id);
  result.first_entry_position = first.deck_context.entry_position;
  result.second_entry_position = second.deck_context.entry_position;
  result.checks.same_card_has_distinct_occurrence_and_revision = true;

  const refused = await page.evaluate(async revision => (await fetch('/api/action', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name: 'drawing_source', revision}),
  })).status, first.revision);
  assert.equal(refused, 400);
  await page.locator(svg).focus();
  await page.send('Input.dispatchKeyEvent', {type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39});
  await page.keyboard.press('Enter');
  const assertion = await visit(() => click('Open original drawing source'));
  assert.equal(assertion.drawing.deck_occurrence, repeated[1].ref);
  assert.ok(assertion.text.includes(second.drawing.source_assertion_id));
  const value = await openField(assertion, 'asserted_value');
  const descriptors = await openField(value, 'descriptors');
  const smiles = await openField(descriptors, 'SMILES_stereo');
  assert.equal(smiles.full_text.text, document.original.data);
  assert.equal((await visit(() => click('Back'))).view_ref, descriptors.view_ref);
  assert.equal((await visit(() => click('Back'))).view_ref, value.view_ref);
  assert.equal((await visit(() => click('Back'))).view_ref, assertion.view_ref);
  const back = await visit(() => click('Back'));
  assert.equal(back.view_ref, second.view_ref);
  assert.equal(back.drawing.deck_occurrence, repeated[1].ref);
  result.checks.old_drawing_source_action_refuses_and_current_source_returns_exactly = true;
}
