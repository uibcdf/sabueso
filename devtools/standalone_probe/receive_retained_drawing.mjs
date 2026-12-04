import assert from 'node:assert/strict';
import { join } from 'node:path';

const pane = '[data-reading-pane="primary"]';
const svg = `${pane} .drawing-canvas svg[data-molsyssketcher-view="molecular"]`;

export async function receiveRetained(page, result, output) {
  result.scope = 'Linux Qt with the admitted staged native renderer and exact public PGA and SO4 Card occurrences';
  const state = async () => (await page.evaluate(async () => (await fetch('/api/panel')).json())).panel;
  const click = name => page.getByRole('button', {name, exact: true}).click();
  const visible = () => page.locator(svg).waitFor();
  const drawing = () => page.locator(svg).evaluate(el => ({
    title: el.querySelector('title').textContent,
    bonds: el.querySelectorAll('[data-bond-id]').length,
    viewBox: el.getAttribute('viewBox'),
    selection: document.querySelector('.drawing-selection').textContent,
  }));
  async function visit(action) {
    const {revision} = await state();
    await action();
    await page.waitForFunction(async ({pane, revision}) => {
      const {panel} = await (await fetch('/api/panel')).json();
      return panel.revision !== revision && document.querySelector(pane)?.dataset.viewRef === panel.view_ref;
    }, {pane, revision});
    return state();
  }
  const open = ref => visit(() => page.locator(
    `${pane} [data-item-ref="${ref}"] [data-reading-control="open"]`,
  ).click());
  let jobPath;
  page.on('request', request => {
    const path = new URL(request.url()).pathname;
    if (/^\/api\/sketcher\/prepare\/[0-9a-f]{32}$/.test(path)) jobPath = path;
  });
  async function prepare(panel, atoms, bonds) {
    const prior = jobPath;
    await click('Prepare drawing');
    await page.waitForFunction(() => document.querySelector('[data-preparation-state]')?.dataset.preparationState === 'ready');
    assert.ok(jobPath);
    assert.notEqual(prior, jobPath);
    const current = await page.evaluate(async path => (await fetch(path)).json(), jobPath);
    assert.equal(current.state, 'ready');
    const document = current.result?.document ?? current.document;
    assert.deepEqual([document.atoms.length, document.bonds.length], [atoms, bonds]);
    if (panel.drawing.document) {
      assert.deepEqual(document.original, panel.drawing.document.original);
    } else {
      assert.equal(document.original.source.id, panel.drawing.source_assertion_id);
      assert.equal(document.original.source.generation, panel.drawing.source_generation);
    }
    assert.equal((await state()).revision, panel.revision);
    await visible();
    const rendered = await drawing();
    assert.equal(rendered.bonds, bonds);
    assert.match(rendered.title, new RegExp(`\\b${atoms} atoms\\b`));
    return document;
  }
  const deck = await state();
  result.controls = {};
  for (const [code, identifier, atoms, bonds] of [
    ['pga','ASCFNMCAHFUBCO',9,8], ['so4','QAOWNCQODCNURD',5,4],
  ]) {
    const entries = deck.items.filter(item => item.label.includes(identifier));
    assert.equal(entries.length, 2);
    const first = await open(entries[0].ref);
    if (code === 'pga') {
      await visible();
      assert.equal((await drawing()).bonds, bonds);
    } else {
      await page.waitForFunction(() => document.body.textContent.includes('Choose Prepare drawing to depict the retained declaration.'));
      assert.equal(await page.evaluate(svg => !!document.querySelector(svg), svg), false);
      await page.screenshot({path: join(output, 'so4-before-preparation.png')});
    }
    result.checks[code+'_initial_drawing_state'] = true;
    const prepared = await prepare(first, atoms, bonds);
    result.checks[code+'_prepares_original_declaration'] = true;
    const before = await drawing();
    await page.locator(svg).focus();
    for (const type of ['keyDown','keyUp']) {
      await page.send('Input.dispatchKeyEvent', {type, key:'ArrowRight', code:'ArrowRight', windowsVirtualKeyCode:39});
    }
    await page.keyboard.press('Enter');
    await click('Zoom in');
    const selected = await drawing();
    assert.match(selected.selection, /^Selected atom /);
    assert.notEqual(selected.viewBox, before.viewBox);
    result.checks[code+'_keyboard_selection_and_zoom'] = true;
    await page.locator(svg).evaluate(el => el.scrollIntoView({block:'center'}));
    await page.screenshot({path: join(output, code+'-drawing.png')});
    const source = await visit(() => click('Open original drawing source'));
    assert.ok(source.text.includes(first.drawing.source_assertion_id));
    const back = await visit(() => click('Back'));
    assert.equal(back.view_ref, first.view_ref);
    assert.equal(back.drawing.deck_occurrence, first.drawing.deck_occurrence);
    await visible();
    assert.deepEqual(await drawing(), selected);
    result.checks[code+'_exact_source_and_back_keep_selection_and_zoom'] = true;
    assert.equal((await visit(() => click('Return to Deck'))).view_ref, deck.view_ref);
    const second = await open(entries[1].ref);
    assert.notEqual(second.drawing.deck_occurrence, first.drawing.deck_occurrence);
    assert.equal(second.drawing.source_assertion_id, first.drawing.source_assertion_id);
    if (code === 'so4') {
      await page.waitForFunction(() => document.body.textContent.includes('Choose Prepare drawing to depict the retained declaration.'));
      assert.equal(await page.evaluate(svg => !!document.querySelector(svg), svg), false);
    }
    assert.deepEqual(await prepare(second, atoms, bonds), prepared);
    result.checks[code+'_second_occurrence_prepares_independently'] = true;
    result.controls[code] = {source: first.drawing.source_assertion_id, atoms, bonds,
      occurrences: [first.drawing.deck_occurrence, second.drawing.deck_occurrence]};
    if (code === 'pga') await visit(() => click('Return to Deck'));
  }
}
