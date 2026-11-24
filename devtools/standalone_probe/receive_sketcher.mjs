import path from 'node:path';

export async function receiveSketcher(page, result, output) {
  result.scope = 'Actual Sabueso Qt Deck with pinned protein and local source-linked BTS drawing';
  const primary = '[data-reading-pane="primary"]';
  const drawing = `${primary} .ligand-drawing`;
  const svg = `${drawing} svg[data-molsyssketcher-view="molecular"]`;
  const click = name => page.getByRole('button', {name,exact:true}).click();
  const state = () => page.evaluate(async () => (await fetch('/api/panel')).json());
  async function visibleDrawing() {
    await page.waitForFunction(selector => document.querySelector(selector)?.getBoundingClientRect().height > 0, svg);
  }
  async function openMember(item, prior) {
    await page.locator(`${primary} [data-item-ref="${item.ref}"] [data-reading-control="open"]`).click();
    await page.waitForFunction(({selector,prior}) => document.querySelector(selector)?.dataset.viewRef !== prior, {selector:primary,prior});
  }
  const initial = await state();
  const protein = initial.panel.items.find(item => item.label.includes('P52270'));
  const bts = initial.panel.items.find(item => item.label.includes('XBNHRNFODJOFRU'));
  await openMember(protein, initial.panel.view_ref);
  result.checks.protein_receives_no_ligand_drawing = !(await state()).panel.drawing;
  await click('Pin as reference');
  await page.waitForFunction(() => !!document.querySelector('[data-reading-pane="reference"]'));
  const pinned = (await state()).reference;
  await click('Return to Deck');
  await page.waitForFunction(({selector,ref}) => document.querySelector(selector)?.dataset.viewRef === ref, {selector:primary,ref:initial.panel.view_ref});
  await openMember(bts, initial.panel.view_ref);
  await visibleDrawing();
  await click('Compare readings');
  await page.waitForFunction(selector => document.querySelector(selector)?.getBoundingClientRect().width > 350, svg);
  const ligand = (await state()).panel;
  result.binding = {
    card:ligand.drawing.card_ref, view:ligand.view_ref, member:ligand.drawing.deck_occurrence,
    source:ligand.drawing.source_assertion_id, source_sha256:ligand.drawing.source_capture_sha256,
  };
  result.checks.exact_original_card_and_deck_occurrence =
    ligand.drawing.card_ref === bts.label && ligand.drawing.deck_occurrence === bts.ref &&
    ligand.deck_context.entry_position === 1;
  result.checks.provider_renders_declared_bonds = await page.locator(svg).evaluate(root =>
    root.querySelectorAll('[data-bond-id]').length === 18 && root.querySelector('title')?.textContent.includes('17 atoms'));
  result.checks.module_uses_existing_authenticated_service = await page.evaluate(async url => {
    const denied = await fetch(url,{credentials:'omit'});
    const other = await fetch('/api/sketcher/module/server.mjs');
    return denied.status === 403 && other.status === 404;
  },ligand.drawing.module_url);

  const hit = await page.locator(`${svg} g[data-bond-id]`).evaluate(group => {
    group.ownerSVGElement.scrollIntoView({block:'nearest'});
    const line = group.querySelector('line');
    const p = line.getPointAtLength(line.getTotalLength()/2).matrixTransform(line.getScreenCTM());
    return {x:p.x,y:p.y,id:group.dataset.bondId};
  });
  for(const type of ['mousePressed','mouseReleased']) await page.send('Input.dispatchMouseEvent',{type,x:hit.x,y:hit.y,button:'left',clickCount:1});
  result.checks.pointer_selects_exact_bond = await page.locator(`${drawing} .drawing-selection`).evaluate(p => p.textContent.startsWith('Selected bond ')) &&
    await page.evaluate(({drawing,id}) => document.querySelector(`${drawing} .drawing-selection`)?.textContent.includes(`bond ${id} ·`), {drawing,id:hit.id});
  await page.locator(svg).focus();
  await page.send('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowRight',code:'ArrowRight',windowsVirtualKeyCode:39,nativeVirtualKeyCode:39});
  await page.keyboard.press('Enter');
  result.checks.keyboard_selects_atom = await page.locator(`${drawing} .drawing-selection`).evaluate(p => p.textContent.startsWith('Selected atom '));
  await page.screenshot({path:path.join(output,'bts-drawing.png')});
  await click('Zoom in');
  const snapshot = await page.evaluate(({drawing,svg}) => {
    const root=document.querySelector(svg);
    root.dataset.receiving='original';
    return {selection:document.querySelector(`${drawing} .drawing-selection`).textContent, camera:root.getAttribute('viewBox')};
  }, {drawing,svg});

  await click('Open original drawing source');
  await page.waitForFunction(({selector,prior}) => document.querySelector(selector)?.dataset.viewRef !== prior, {selector:primary,prior:ligand.view_ref});
  const source = await state();
  result.checks.source_is_native_retained_statement = source.panel.text.includes(ligand.drawing.source_assertion_id) &&
    source.panel.text.includes('pdb.ligand:BTS') && source.panel.drawing.deck_occurrence === bts.ref &&
    await page.locator(drawing).evaluate(element => element.hidden);
  result.checks.source_navigation_keeps_pinned_reference = source.reference.view_ref === pinned.view_ref && source.reference.revision === pinned.revision;
  result.checks.old_drawing_action_is_refused = await page.evaluate(async revision => {
    const response = await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'drawing_source',revision})});
    return response.status === 400;
  }, ligand.revision);
  await click('Back');
  await visibleDrawing();
  result.checks.back_keeps_exact_reading = (await state()).panel.view_ref === ligand.view_ref &&
    await page.evaluate(() => document.activeElement.dataset.readingControl === 'drawing_source');
  result.checks.back_keeps_drawing_selection_and_camera = await page.evaluate(({drawing,svg,snapshot}) => {
    const root=document.querySelector(svg);
    return root?.dataset.receiving === 'original' && root.getAttribute('viewBox') === snapshot.camera &&
      document.querySelector(`${drawing} .drawing-selection`).textContent === snapshot.selection;
  }, {drawing,svg,snapshot});

  await click('Save workspace');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Workspace saved:'), null, {timeout:120000});
  await click('Reopen workspace');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Original workspace reopened.'), null, {timeout:120000});
  await visibleDrawing();
  const reopened = await state();
  result.checks.reopened_exact_bts_with_fresh_drawing = reopened.panel.mode === 'saved' && reopened.panel.view_ref === ligand.view_ref &&
    reopened.panel.drawing.card_ref === ligand.drawing.card_ref && reopened.panel.drawing.deck_occurrence === bts.ref && reopened.reference === null &&
    await page.locator(svg).evaluate(root => !root.dataset.receiving) &&
    await page.locator(`${drawing} [data-reading-control="drawing_source"]`).evaluate(button => button.disabled);
  await click('Return to Deck');
  await page.waitForFunction(selector => !document.querySelector(selector),drawing);
  result.checks.leaving_occurrence_retires_drawing = !(await state()).panel.drawing;
}
