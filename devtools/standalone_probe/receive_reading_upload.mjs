import fs from 'node:fs';
import path from 'node:path';

export async function receiveReadingUpload(page, result, output, reading) {
  result.scope = 'Fresh Qt Open reading file picker with an original public Deck workspace';
  const state = () => page.evaluate(async () => (await fetch('/api/panel')).json());
  const click = name => page.getByRole('button', {name}).click();
  const status = (message, timeout = 10000) => page.waitForFunction(value =>
    document.querySelector('[role="status"]')?.textContent.includes(value), message, {timeout});
  const openReading = 'Open reading…';
  await page.waitForFunction(() => [...document.querySelectorAll('button')].some(button =>
    button.textContent.trim() === 'Open reading…' && !button.disabled));
  await page.send('Page.setInterceptFileChooserDialog', {enabled: true});

  async function choose(button, input) {
    await click(button);
    const {root} = await page.send('DOM.getDocument');
    const {nodeId} = await page.send('DOM.querySelector', {nodeId: root.nodeId, selector: 'input[type=file]'});
    await page.send('DOM.setFileInputFiles', {nodeId, files: [input]});
  }

  const start = await state();
  const limits = start.file_open_limits;
  const size = fs.statSync(reading).size;
  result.encoded_bytes = size;
  result.checks.fresh_picker_has_no_reading = start.panel === null;
  result.checks.input_exceeds_card_and_deck_limit = size > limits.card && size <= limits.reading;
  const openingStarted = performance.now();
  await choose(openReading, reading);
  await status('Original reading opened.', 120000);
  result.open_elapsed_s = (performance.now() - openingStarted) / 1000;
  const opened = await state();
  const repeated = opened.panel.items.filter(item => item.label.includes('P52270'));
  result.checks.original_workspace_is_saved_and_has_five_occurrences =
    opened.panel.workspace === 'deck' && opened.panel.mode === 'saved' &&
    opened.workspace_state.status === 'saved' && opened.panel.items.length === 5;
  result.checks.repeated_protein_occurrences_are_distinct =
    repeated.length === 2 && new Set(repeated.map(item => item.ref)).size === 2;
  await page.screenshot({path: path.join(output, 'reading-opened.png')});

  await click('Pin as reference');
  await status('Reference pinned for this session.');
  const pinned = await state();
  const malformed = path.join(output, 'malformed-control.json');
  const oversized = path.join(output, 'oversized-control.json');
  fs.writeFileSync(malformed, '{', {flag: 'wx'});
  fs.closeSync(fs.openSync(oversized, 'wx'));
  fs.truncateSync(oversized, limits.reading + 1);
  async function preservesWorkspace() {
    const after = await state();
    return after.panel.revision === pinned.panel.revision &&
      after.reference?.revision === pinned.reference.revision &&
      after.workspace_state.state_ref === pinned.workspace_state.state_ref;
  }
  try {
    await choose(openReading, malformed);
    await status('Cannot read this original saved reading.');
    result.checks.malformed_input_preserves_both_readings = await preservesWorkspace();
    await choose(openReading, oversized);
    await status('64 MiB opening limit');
    result.checks.oversized_reading_preserves_both_readings = await preservesWorkspace();
    await choose('Open Card…', reading);
    await status('16 MiB opening limit');
    result.checks.card_picker_keeps_its_smaller_limit = await preservesWorkspace();
  } finally {
    fs.unlinkSync(malformed);
    fs.unlinkSync(oversized);
  }
}
