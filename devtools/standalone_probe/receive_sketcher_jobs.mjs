// Linux Qt receiving for the application-owned private Sketcher worker.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {setTimeout as delay} from 'node:timers/promises';

const primary = '[data-reading-pane="primary"]';
const svg = `${primary} .drawing-canvas svg[data-molsyssketcher-view="molecular"]`;
const frame = '[data-testid="molecular-frame"]';

function readProc(path) {
  try {
    return readFileSync(path, 'utf8');
  } catch (error) {
    if (error.code !== 'ENOENT' && error.code !== 'ESRCH') throw error;
    return '';
  }
}

const children = pid => readProc(`/proc/${pid}/task/${pid}/children`).trim().split(/\s+/).filter(Boolean);
const command = pid => readProc(`/proc/${pid}/cmdline`).split('\0');
const processIdentity = pid => {
  const stat = readProc(`/proc/${pid}/stat`);
  return stat ? stat.slice(stat.lastIndexOf(')') + 2).split(' ')[19] : null;
};

function ownedWorker(application) {
  const service = children(application).find(pid => command(pid).includes('sabueso.explorer._service'));
  const worker = service && children(service).find(pid => {
    const argv = command(pid);
    return argv.includes('--stdio') && argv.some(arg =>
      /\/sabueso-sketcher-preparation-[^/]+\/preparer\.pyz$/.test(arg));
  });
  if (!worker) return null;
  const identity = processIdentity(worker);
  return identity ? {pid: Number(worker), identity} : null;
}

async function until(predicate, label, ms = 5000) {
  const deadline = performance.now() + ms;
  while (performance.now() < deadline) {
    const value = await predicate();
    if (value) return value;
    await delay(10);
  }
  throw new Error(`Timed out waiting for ${label}`);
}

export async function receiveSketcherJobs(page, result, {application, missing, refused, model}) {
  result.scope = 'Linux Qt product: supervised MolSysSketcher preparation for retained BTS';
  const state = () => page.evaluate(async () => (await fetch('/api/panel')).json());
  const click = name => page.getByRole('button', {name, exact: true}).click();
  const prepState = name => page.waitForFunction(name =>
    document.querySelector('[data-preparation-state]')?.dataset.preparationState === name, name);
  async function visit(action) {
    const before = (await state()).panel.revision;
    await action();
    await page.waitForFunction(async ({primary, before}) => {
      const {panel} = await (await fetch('/api/panel')).json();
      return panel.revision !== before && document.querySelector(primary)?.dataset.viewRef === panel.view_ref;
    }, {primary, before});
    return (await state()).panel;
  }
  let jobPath;
  page.on('request', request => {
    const pathname = new URL(request.url()).pathname;
    if (/^\/api\/sketcher\/prepare\/[0-9a-f]{32}$/.test(pathname)) jobPath = pathname;
  });
  const job = path => page.evaluate(async path => (await fetch(path)).json(), path);
  async function holdPreparation() {
    const prior = jobPath;
    const clicked = click('Prepare drawing');
    const worker = await until(() => ownedWorker(application), 'the exact owned provider process');
    assert.equal(processIdentity(worker.pid), worker.identity);
    process.kill(worker.pid, 'SIGSTOP');
    await clicked;
    const path = await until(() => jobPath !== prior && jobPath, 'the preparation job');
    assert.equal((await job(path)).state, 'running');
    return {...worker, path};
  }
  async function reaped(worker) {
    await until(() => processIdentity(worker.pid) !== worker.identity, 'the worker to be reaped');
  }

  const deck = (await state()).panel;
  const entries = deck.items.filter(item => item.label.includes('XBNHRNFODJOFRU'));
  assert.equal(entries.length, 2);
  const open = item => visit(() => page.locator(
    `${primary} [data-item-ref="${item.ref}"] [data-reading-control="open"]`,
  ).click());
  const first = await open(entries[0]);
  await page.locator(svg).waitFor();
  async function selectAndZoom() {
    await page.locator(svg).focus();
    await page.send('Input.dispatchKeyEvent', {type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39});
    await page.keyboard.press('Enter');
    await click('Zoom in');
    const current = await page.locator(svg).evaluate(root => {
      root.dataset.receiving = 'retained';
      return {camera: root.getAttribute('viewBox'), selection: document.querySelector('.drawing-selection').textContent};
    });
    assert.match(current.selection, /^Selected atom /);
    return current;
  }
  const before = await selectAndZoom();
  async function originalDrawingRetained() {
    return page.locator(svg).evaluate(root => ({
      present: root.dataset.receiving === 'retained',
      camera: root.getAttribute('viewBox'),
      selection: document.querySelector('.drawing-selection').textContent,
    }));
  }

  if (missing || refused) {
    await prepState('unavailable');
    assert.match(first.drawing.preparation.error, refused ? /verified/ : /unavailable/);
    assert.equal(await page.evaluate(() => [...document.querySelectorAll('button')]
      .some(button => button.textContent === 'Prepare drawing')), false);
    assert.deepEqual(await originalDrawingRetained(), {...before, present: true});
    const source = await visit(() => click('Open original drawing source'));
    assert.ok(source.text.includes(first.drawing.source_assertion_id));
    assert.equal((await visit(() => click('Back'))).view_ref, first.view_ref);
    const check = refused ? 'unapproved_companion_preserves_the_drawing_and_source'
      : 'missing_companion_preserves_the_drawing_and_source';
    result.checks[check] = true;
    return;
  }

  let modelBefore;
  if (model) {
    if (!await page.evaluate(frame => Boolean(document.querySelector(frame)), frame)) await click('Show model');
    modelBefore = await until(async () => {
      const {molecular} = await state();
      return molecular?.initial_renderer_ready && molecular.initial_structure_received &&
        molecular.camera_snapshot?.radius > 0 && molecular;
    }, 'the live independent model', 15000);
    await page.locator(frame).evaluate(iframe => {iframe.dataset.receiving = 'retained';});
  }
  const cancelled = await holdPreparation();
  await click('Cancel preparation');
  await prepState('cancelled');
  await reaped(cancelled);
  assert.equal((await state()).panel.revision, first.revision);
  assert.deepEqual(await originalDrawingRetained(), {...before, present: true});
  result.checks.cancel_reaps_provider_and_keeps_reading_and_drawing = true;

  const timed = await holdPreparation();
  await prepState('failed');
  await reaped(timed);
  const timedResult = await job(timed.path);
  assert.equal(timedResult.code, 'timeout');
  assert.equal(timedResult.document, null);
  assert.deepEqual(await originalDrawingRetained(), {...before, present: true});
  result.checks.timeout_reaps_provider_and_keeps_selection_and_camera = true;

  const stale = await holdPreparation();
  await visit(() => click('Return to Deck'));
  const second = await open(entries[1]);
  assert.notEqual(second.drawing.deck_occurrence, first.drawing.deck_occurrence);
  await reaped(stale);
  const staleResult = await job(stale.path);
  assert.equal(staleResult.state, 'cancelled');
  assert.equal(staleResult.document, null);
  result.checks.leaving_first_occurrence_retires_its_preparation = true;

  await page.locator(svg).waitFor();
  await click('Prepare drawing');
  await prepState('ready');
  assert.deepEqual((await job(jobPath)).document, second.drawing.document);
  assert.equal((await state()).panel.revision, second.revision);
  assert.equal(await page.locator(svg).evaluate(root => root.querySelectorAll('[data-bond-id]').length), 18);
  result.checks.retried_preparation_draws_exact_bts_in_the_repeated_occurrence = true;

  if (modelBefore) {
    const {molecular} = await state();
    assert.equal(molecular.lifecycle_revision, modelBefore.lifecycle_revision);
    assert.equal(molecular.client_url, modelBefore.client_url);
    assert.equal(molecular.client_registrations, modelBefore.client_registrations);
    assert.equal(molecular.correspondence, 'not_established');
    assert.ok(await page.locator(frame).evaluate(iframe => iframe.dataset.receiving === 'retained'));
    result.checks.independent_molecular_dock_stays_live = true;
  }
}
