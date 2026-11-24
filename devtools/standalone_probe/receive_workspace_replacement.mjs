import fs from 'node:fs';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';
import {selectExplorerFile} from './select_explorer_file.mjs';

export async function receiveWorkspaceReplacement(page, result, directory, card, deck) {
  const click = name => page.getByRole('button', {name, exact: true}).click();
  const state = () => page.evaluate(async () => (await (await fetch('/api/panel')).json()));
  const status = message => page.waitForFunction(value =>
    document.querySelector('body > #root > [role="status"]')?.textContent.includes(value), message);
  const prompt = () => page.waitForFunction(() =>
    document.querySelector('dialog[open] h2')?.textContent === 'Replace the current workspace?');
  const choose = async (button, file) => {
    await selectExplorerFile(page, button, file);
    await prompt();
  };
  await page.evaluate(() => {
    const input = document.querySelector('input[type="file"]');
    input.dataset.filters = '[]';
    input.addEventListener('click', () => {
      input.dataset.filters = JSON.stringify([...JSON.parse(input.dataset.filters), input.accept]);
    });
  });
  const initial = await state();
  await page.locator('[data-topic="content"]').click();
  await page.waitForFunction(ref => document.querySelector('[data-view-ref]').dataset.viewRef !== ref, initial.panel.view_ref);
  await click('Pin as reference');
  await status('Reference pinned');
  const original = await state();
  async function keepsOriginal() {
    const next = await state();
    return JSON.stringify(next.panel) === JSON.stringify(original.panel) &&
      JSON.stringify(next.reference) === JSON.stringify(original.reference) &&
      next.workspace_state.state_ref === original.workspace_state.state_ref &&
      next.workspace_state.status === 'unsaved';
  }
  result.checks.replacement_starts_with_history_and_reference =
    original.panel.can_back && original.panel.trail.length > 0 && original.reference !== null;

  await choose('Open Card…', card);
  await page.screenshot({path: path.join(directory, 'replacement-dialog.png')});
  await click('Cancel opening');
  await status('Opening cancelled');
  await page.waitForFunction(() => document.activeElement?.textContent === 'Open Card…');
  result.checks.cancel_card_keeps_reading_history_reference_and_focus = await keepsOriginal();

  await choose('Open Deck…', deck);
  const escape = {key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27, nativeVirtualKeyCode: 27};
  await page.send('Input.dispatchKeyEvent', {type: 'rawKeyDown', ...escape});
  await page.send('Input.dispatchKeyEvent', {type: 'keyUp', ...escape});
  await status('Opening cancelled');
  await page.waitForFunction(() => document.activeElement?.textContent === 'Open Deck…');
  result.checks.escape_cancels_deck_with_exact_state = await keepsOriginal();

  const malformed = path.join(directory, 'malformed-control.json');
  fs.writeFileSync(malformed, '{', {flag: 'wx'});
  try {
    await choose('Open reading…', malformed);
    await click('Open without saving');
    await status('Cannot read this original saved reading.');
    result.checks.malformed_reading_keeps_reading_history_reference = await keepsOriginal();
  } finally {
    fs.unlinkSync(malformed);
  }

  const readings = path.join(directory, 'readings');
  fs.mkdirSync(readings, {recursive: true});
  const held = path.join(directory, 'readings-held');
  fs.renameSync(readings, held);
  fs.writeFileSync(readings, 'Owned synthetic output obstruction\n', {flag: 'wx'});
  try {
    await choose('Open Deck…', deck);
    await click('Save workspace and open');
    await page.waitForFunction(() => document.querySelector('dialog[open] [role="alert"]')?.textContent.includes('Workspace was not saved'));
    result.checks.failed_save_keeps_original_and_offers_retry =
      await keepsOriginal() && fs.readdirSync(held).length === 0;
  } finally {
    fs.unlinkSync(readings);
    fs.renameSync(held, readings);
  }
  await click('Save workspace and open');
  await status('Deck opened.');
  const opened = await state();
  const files = fs.readdirSync(readings).filter(name => name.startsWith('workspace-'));
  if (files.length !== 1) throw new Error('Expected exactly one complete workspace saved before opening the Deck');
  const saved = path.join(readings, files[0]);
  const savedBytes = fs.readFileSync(saved);
  const wire = JSON.parse(gunzipSync(savedBytes).toString('utf8'));
  result.checks.save_then_open_keeps_original_history_on_disk =
    wire.current.session.current.view_ref === original.panel.view_ref && wire.current.session.history.length > 0;
  result.checks.successful_replacement_clears_reference =
    opened.panel.workspace === 'deck' && opened.reference === null;

  await choose('Open reading…', saved);
  await click('Open without saving');
  await status('Original reading opened.');
  const restored = await state();
  result.checks.discard_opens_exact_saved_reading_without_another_save =
    restored.panel.mode === 'saved' && restored.panel.view_ref === original.panel.view_ref &&
    JSON.stringify(restored.panel.trail) === JSON.stringify(original.panel.trail) &&
    restored.workspace_state.status === 'saved' && fs.readdirSync(readings).length === 1 &&
    savedBytes.equals(fs.readFileSync(saved));

  await selectExplorerFile(page, 'Open Card…', card);
  await status('Card opened.');
  result.checks.clean_workspace_can_be_replaced_without_a_prompt =
    (await state()).panel.view_ref === initial.panel.view_ref &&
    await page.evaluate(() => !document.querySelector('dialog[open]'));
  result.checks.file_types_are_set_before_the_native_picker_opens = await page.evaluate(() => {
      const filters = JSON.parse(document.querySelector('input[type="file"]').dataset.filters);
      return filters.length === 6 && filters[0].includes('.json') && filters[1] === '.jsonl' &&
        filters[2].includes('.gz') && filters[2].includes('.zst') && filters[3] === '.jsonl' &&
        filters[4].includes('.gz') && filters[5].includes('.json');
    });
}
