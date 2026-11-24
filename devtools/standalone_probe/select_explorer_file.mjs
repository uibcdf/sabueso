export async function selectExplorerFile(page, button, input) {
  await page.send('Page.setInterceptFileChooserDialog', {enabled: true});
  await page.getByRole('button', {name: button, exact: true}).click();
  const {root} = await page.send('DOM.getDocument');
  const {nodeId} = await page.send('DOM.querySelector', {nodeId: root.nodeId, selector: 'input[type=file]'});
  await page.send('DOM.setFileInputFiles', {nodeId, files: [input]});
}

const workspaceState = page => page.evaluate(async () => (await (await fetch('/api/workspace-state')).json()).workspace_state);

async function discardUnsavedWorkspace(page, label) {
  await page.waitForFunction(name =>
    [...document.querySelectorAll('dialog[open] button')].some(button => button.textContent === name && !button.disabled), label);
  await page.getByRole('button', {name: label, exact: true}).click();
}

export async function replaceExplorerFile(page, button, input) {
  const before = await workspaceState(page);
  await selectExplorerFile(page, button, input);
  if (before.status === 'unsaved') {
    await discardUnsavedWorkspace(page, 'Open without saving');
  }
  return before;
}

export async function reopenExplorerReading(page) {
  const before = await workspaceState(page);
  await page.getByRole('button', {name: 'Reopen saved', exact: true}).click();
  if (before.status === 'unsaved') {
    await discardUnsavedWorkspace(page, 'Reopen without saving');
  }
}
