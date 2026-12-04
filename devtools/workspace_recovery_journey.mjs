// Receive the private recovery checkpoint through actual Linux Qt processes.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import fs from 'node:fs';
import net from 'node:net';
import path from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';
import {gunzipSync} from 'node:zlib';
import {connectNative} from './standalone_probe/cdp_driver.mjs';
import {launchOwned} from './standalone_probe/owned_process.mjs';

const [python, original, output] = process.argv.slice(2);
assert(python && original && output, 'Supply Python, the gzipped workspace, and a new output directory');
fs.mkdirSync(output);
const readings = path.join(output, 'readings');
fs.mkdirSync(readings);
const portable = path.join(readings, 'portable.json.gz');
fs.copyFileSync(original, portable, fs.constants.COPYFILE_EXCL);
const checkpoint = path.join(readings, '.sabueso-recovery', 'checkpoint.json.gz');
const hash = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const archive = JSON.parse(gunzipSync(fs.readFileSync(portable)));
const entry = archive.current.session;
const deckRef = archive.decks[entry.component].root_view_ref;
const cardRef = entry.card.history.at(-1).view_ref;
const expectedSource = entry.card.current;
const result = {archive_sha256: hash(portable), checks: {}, seconds: {}, page_errors: []};
const env = {
  ...process.env,
  LIBGL_ALWAYS_SOFTWARE: '1',
  LIBGL_DRIVERS_PATH: '/usr/lib/x86_64-linux-gnu/dri',
  QT_QPA_PLATFORM: 'offscreen',
  QTWEBENGINE_CHROMIUM_FLAGS: '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --disable-gpu-compositing --num-raster-threads=1',
};
const owned = [];
let browser, page;

async function until(label, predicate, seconds = 60) {
  const deadline = performance.now() + seconds * 1000;
  while (performance.now() < deadline) {
    const value = await predicate();
    if (value) return value;
    await delay(100);
  }
  throw new Error(`Timed out waiting for ${label}`);
}

function processInfo(pid) {
  try {
    const stat = fs.readFileSync(`/proc/${pid}/stat`, 'utf8');
    const values = stat.slice(stat.lastIndexOf(')') + 2).split(' ');
    return {state: values[0], started: values[19]};
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return null;
  }
}

function serviceIdentity(parent) {
  const children = fs.readFileSync(`/proc/${parent}/task/${parent}/children`, 'utf8').trim().split(/\s+/);
  for (const pid of children) {
    if (!pid) continue;
    try {
      const command = fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8').split('\0');
      if (command.includes('sabueso.explorer._service')) return {pid, ...processInfo(pid)};
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
  return null;
}

async function start(name, input = []) {
  if (browser) await browser.close().catch(() => {});
  browser = undefined;
  const directory = path.join(output, name);
  fs.mkdirSync(directory);
  const server = net.createServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const port = server.address().port;
  await new Promise(resolve => server.close(resolve));
  const launch = launchOwned(python, [
    '-m', 'sabueso.explorer', ...input, '--experimental-recovery',
    '--output-directory', readings, '--debug-port', String(port), '--capture-directory', directory,
  ], {name, logPath: path.join(directory, 'application.log'), env});
  const done = once(launch.child, 'exit');
  owned.push({...launch, done});
  browser = await until(`${name} Qt renderer`, async () => {
    launch.assertRunning('start');
    return connectNative(`http://127.0.0.1:${port}`).catch(() => null);
  });
  page = browser.contexts()[0].pages()[0];
  page.on('pageerror', error => result.page_errors.push(String(error)));
  return {...launch, done, directory};
}

const state = () => page.evaluate(async () => {
  const response = await fetch('/api/panel');
  return response.ok ? response.json() : null;
});
const button = name => page.getByRole('button', {name, exact: true});

async function reading(ref) {
  await until(`rendered reading ${ref}`, () => page.evaluate(expected =>
    document.querySelector('[data-view-ref]')?.dataset.viewRef === expected, ref));
  return (await state()).panel;
}

const semantic = panel => Object.fromEntries([
  'view_ref', 'result_ref', 'offset', 'count', 'items', 'full_text', 'deck_context', 'outcome',
].map(name => [name, panel[name] ?? null]));

async function back(ref) {
  await button('Back').click();
  return reading(ref);
}

try {
  const first = await start('before-crash', ['--reading', portable]);
  const sources = await reading(expectedSource.view_ref);
  assert.equal(sources.offset, expectedSource.offset);
  assert.equal(sources.deck_context.entry_position, entry.entry_position);
  assert.equal((await state()).workspace_state.status, 'saved');
  assert(!fs.existsSync(checkpoint));
  result.checks.initial_saved_workspace_needs_no_checkpoint = true;

  const saveStarted = performance.now();
  await page.locator('[data-item-ref="' + sources.items[0].ref + '"] .item-actions button:nth-child(1)').click();
  const detail = await until('open unsaved assertion', async () => {
    const panel = (await state())?.panel;
    return panel?.view_ref !== sources.view_ref && panel;
  });
  assert.equal((await state()).workspace_state.status, 'unsaved');
  await until('verified recovery checkpoint', () => page.evaluate(() =>
    document.querySelector('[data-recovery-state]')?.dataset.recoveryState === 'ready'), 110);
  result.seconds.checkpoint_after_navigation = (performance.now() - saveStarted) / 1000;
  result.checkpoint_sha256 = hash(checkpoint);
  const backend = await until('owned reading backend identity', () => serviceIdentity(first.child.pid));
  first.child.kill('SIGKILL');
  assert.deepEqual(await first.done, [null, 'SIGKILL']);
  await until('reading backend retiring on host pipe EOF', () => {
    const info = processInfo(backend.pid);
    return !info || info.started !== backend.started || info.state === 'Z';
  }, 15);
  assert.equal(hash(checkpoint), result.checkpoint_sha256);
  result.checks.abrupt_host_exit_retires_backend_and_preserves_checkpoint = true;

  const second = await start('after-crash');
  await until('recovery offered after restart', () => page.evaluate(() =>
    document.querySelector('[data-recovery-state]')?.dataset.recoveryState === 'offered'));
  assert.equal((await state()).workspace_state.status, 'empty');
  const reopenStarted = performance.now();
  await button('Recover workspace').click();
  const recovered = await reading(detail.view_ref);
  result.seconds.recover_after_choice = (performance.now() - reopenStarted) / 1000;
  assert.deepEqual(semantic(recovered), semantic(detail));
  assert.equal((await state()).workspace_state.status, 'unsaved');
  assert.equal((await state()).workspace_saved_file, null);
  assert.equal(recovered.deck_context.entry_position, entry.entry_position);
  assert.deepEqual(semantic(await back(expectedSource.view_ref)), semantic(sources));
  assert.equal((await back(cardRef)).deck_context.entry_position, entry.entry_position);
  assert.equal((await back(deckRef)).workspace, 'deck');
  result.checks.unsaved_assertion_native_scope_occurrence_page_and_back_recovered = true;

  fs.writeFileSync(path.join(second.directory, 'close-request'), 'Owned native close request\n', {flag:'wx'});
  await until('normal close prompt', () => page.evaluate(() => !!document.querySelector('dialog[open]')));
  await button('Close without saving').click();
  assert.deepEqual(await second.done, [0, null]);
  assert(!fs.existsSync(checkpoint));
  assert.equal(hash(portable), result.archive_sha256);
  assert.deepEqual(fs.readdirSync(readings).filter(name => name.endsWith('.json.gz')), ['portable.json.gz']);
  assert.deepEqual(result.page_errors, []);
  result.checks.normal_discard_retires_checkpoint_and_preserves_portable_file = true;
  result.outcome = 'passed';
} catch (error) {
  result.outcome = 'failed';
  result.error = String(error.stack ?? error);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close().catch(() => {});
  for (const launch of owned.reverse()) {
    if (launch.child.exitCode === null && launch.child.signalCode === null) {
      launch.child.kill('SIGTERM');
      if (!await Promise.race([launch.done.then(() => true), delay(9000, false, {ref:false})])) {
        launch.child.kill('SIGKILL');
        await launch.done;
      }
    }
  }
  result.logs = owned.map(launch => launch.closeLog());
  fs.writeFileSync(path.join(output, 'receipt.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify(result));
}
