import fs from 'node:fs';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';

export async function receiveWorkspaceReopen(page, result, directory) {
  const click = name => page.getByRole('button', {name, exact: true}).click();
  const state = () => page.evaluate(async () => (await (await fetch('/api/panel')).json()));
  const status = message => page.waitForFunction(value =>
    document.querySelector('#root > [role="status"]')?.textContent.includes(value), message);
  const prompt = async button => {
    await click(button);
    await page.waitForFunction(() => [...document.querySelectorAll('dialog[open] button')]
      .some(button => button.textContent === 'Reopen without saving'));
  };
  async function cancel(button) {
    await prompt(button);
    await click('Cancel reopening');
    await status('Reopening cancelled');
    await page.waitForFunction(name => document.activeElement?.textContent === name, button);
  }
  async function refusesMissing(button, file, diagnostic) {
    const held = file + '.held';
    fs.renameSync(file, held);
    try {
      await prompt(button);
      await click('Reopen without saving');
      await status(diagnostic);
    } finally {
      fs.renameSync(held, file);
    }
  }
  async function preserves(before) {
    const after = await state();
    return ['panel', 'reference', 'workspace_state', 'workspace_saved_file'].every(
      key => JSON.stringify(after[key]) === JSON.stringify(before[key]));
  }
  const readings = path.join(directory, 'readings');
  const workspaceView = file => JSON.parse(gunzipSync(fs.readFileSync(file)).toString('utf8'))
    .current.session.current.view_ref;
  const root = (await state()).panel;
  await click('Save reading');
  await status('Reading saved.');
  const originalPath = path.join(readings, (await state()).panel.saved_file);
  const originalBytes = fs.readFileSync(originalPath);
  await page.locator('[data-topic="content"]').click();
  await page.waitForFunction(ref => document.querySelector('[data-view-ref]')?.dataset.viewRef !== ref, root.view_ref);
  await click('Pin as reference');
  await status('Reference pinned');
  const changed = await state();

  await cancel('Reopen saved');
  result.checks.cancel_native_reopen_retains_exact_state_and_focus = await preserves(changed);
  await refusesMissing('Reopen saved', originalPath, 'Cannot read saved exploration:');
  result.checks.missing_native_reading_preserves_history_and_reference = await preserves(changed);

  await prompt('Reopen saved');
  await click('Save workspace and reopen');
  await status('Original saved reading reopened.');
  const native = await state();
  const firstWorkspace = path.join(readings, native.workspace_saved_file);
  const firstBytes = fs.readFileSync(firstWorkspace);
  result.checks.saving_before_native_reopen_keeps_both_readings =
    native.panel.view_ref === root.view_ref && native.panel.mode === 'saved' &&
    native.reference === null && workspaceView(firstWorkspace) === changed.panel.view_ref &&
    originalBytes.equals(fs.readFileSync(originalPath));

  await click('Pin as reference');
  await status('Reference pinned');
  const beforeWorkspace = await state();
  await cancel('Reopen workspace');
  result.checks.cancel_workspace_reopen_retains_exact_state_and_focus = await preserves(beforeWorkspace);
  await refusesMissing('Reopen workspace', firstWorkspace, 'Cannot read original workspace:');
  result.checks.missing_workspace_preserves_history_and_reference = await preserves(beforeWorkspace);

  await prompt('Reopen workspace');
  await page.screenshot({path: path.join(directory, 'reopen-workspace-dialog.png')});
  await click('Save workspace and reopen');
  await status('Original workspace reopened.');
  const reopened = await state();
  const latest = path.join(readings, reopened.workspace_saved_file);
  result.checks.save_and_reopen_uses_the_workspace_selected_before_saving =
    reopened.panel.view_ref === changed.panel.view_ref && reopened.panel.mode === 'saved' &&
    reopened.workspace_state.status === 'saved' && reopened.reference === null && latest !== firstWorkspace &&
    workspaceView(latest) === beforeWorkspace.panel.view_ref && firstBytes.equals(fs.readFileSync(firstWorkspace));

  await click('Reopen workspace');
  await page.waitForFunction(async previous => {
    const current = (await (await fetch('/api/workspace-state')).json()).workspace_state;
    return current.status === 'saved' && current.state_ref !== previous;
  }, reopened.workspace_state.state_ref);
  const restored = await state();
  result.checks.new_save_is_accessible_from_clean_reopen_without_prompt =
    restored.panel.view_ref === beforeWorkspace.panel.view_ref &&
    restored.workspace_saved_file === reopened.workspace_saved_file &&
    await page.evaluate(() => !document.querySelector('dialog[open]'));
}
