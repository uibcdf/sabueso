export async function selectExplorerFile(page, button, input) {
  await page.send('Page.setInterceptFileChooserDialog', {enabled: true});
  await page.getByRole('button', {name: button, exact: true}).click();
  const {root} = await page.send('DOM.getDocument');
  const {nodeId} = await page.send('DOM.querySelector', {nodeId: root.nodeId, selector: 'input[type=file]'});
  await page.send('DOM.setFileInputFiles', {nodeId, files: [input]});
}

export async function replaceExplorerFile(page, button, input) {
  const before = await page.evaluate(async () => (await (await fetch('/api/workspace-state')).json()).workspace_state);
  await selectExplorerFile(page, button, input);
  if (before.status === 'unsaved') {
    await page.getByRole('button', {name: 'Open without saving', exact: true}).click();
  }
  return before;
}
