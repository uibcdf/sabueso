import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const primary = '[data-reading-pane="primary"]';
const details = '.activity-details';
const quick = '[data-reading-control="open_activity_destination"]';

export async function receiveActivityReading(page, result, output, {python, env}) {
  result.scope = 'Saved public BTS publication, original assay, activity details and native X11 shortcuts in Linux Qt';
  const state = () => page.evaluate(async () => (await (await fetch('/api/panel')).json()).panel);
  const back = page.getByRole('button', {name: 'Back', exact: true});
  const viewIs = ref => page.waitForFunction(({primary, ref}) =>
    document.querySelector(primary)?.dataset.viewRef === ref, {primary, ref});
  async function visit(action, from) {
    await action();
    await page.waitForFunction(({primary, from}) =>
      document.querySelector(primary)?.dataset.viewRef !== from, {primary, from});
    return state();
  }
  const publication = await state();
  assert.equal(publication.mode, 'saved');
  assert.match(publication.title, /35189560/);
  const facts = () => page.locator(`${primary} .activity-source-facts`).evaluate(element => element.textContent);
  assert.match(await facts(), /Examination of multiple Trypanosoma cruzi targets/);
  assert.match(await facts(), /PubMed ID35189560/);
  assert.equal(await page.locator(details).evaluate(element => element.open), false);
  result.checks.reopened_publication_shows_the_retained_citation = true;
  await page.screenshot({path: path.join(output, 'activity-publication.png')});
  const context = await visit(() => back.click(), publication.view_ref);
  assert.match(context.title, /Activity 24815542/);
  const visibleDestinations = () => page.evaluate(({primary, quick}) =>
    [...document.querySelectorAll(`${primary} ${quick}`)].map(button => {
      const box = button.getBoundingClientRect();
      const target = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
      return {label: button.textContent, visible: button.contains(target)};
    }), {primary, quick});
  const expected = [{label: 'Open original assay', visible: true}, {label: 'Open full publication', visible: true}];
  assert.deepEqual(await visibleDestinations(), expected);
  assert.equal(await page.locator(details).evaluate(element => element.open), false);
  result.checks.first_view_prioritizes_assay_and_publication = true;
  await page.screenshot({path: path.join(output, 'activity-first-view.png')});

  const base = await page.evaluate(() => window.innerWidth);
  const nativeInput = fileURLToPath(new URL('./x11_input.py', import.meta.url));
  const sendNative = (kind, args = {}) => execFileSync(python, [nativeInput,
    JSON.stringify({display: env.DISPLAY, kind, ...args})], {env, timeout: 3000});
  const geometry = execFileSync('xwininfo', ['-name', 'Sabueso — Molecular knowledge explorer'], {env, encoding: 'utf8', timeout: 3000});
  const window = geometry.match(/Window id: (0x[0-9a-f]+)/)?.[1];
  assert.ok(window, 'The private X11 Sabueso window is available');
  sendNative('focus', {window});
  await page.waitForFunction(() => document.hasFocus());
  async function zoom(kind, factor) {
    sendNative(kind);
    try {
      await page.waitForFunction(({base, factor}) => Math.abs(base / window.innerWidth - factor) < 0.025,
        {base, factor}, {timeout: 4000});
    } catch (error) {
      throw new Error(`Native ${kind} did not reach ${factor}x`, {cause: error});
    }
  }
  const search = page.locator('#search');
  await search.focus();
  await zoom('zoom_in', 1.1);
  assert.equal(await search.evaluate(element => element.value), '');
  await page.locator(quick).focus();
  await zoom('zoom_in_plus', 1.2);
  await zoom('zoom_in', 1.3);
  assert.deepEqual(await visibleDestinations(), expected);
  await page.screenshot({path: path.join(output, 'activity-zoom.png')});
  await zoom('zoom_out', 1.2);
  for (let tenth = 13; tenth <= 20; tenth++) await zoom('zoom_in', tenth / 10);
  await page.locator(quick).evaluate(button => button.scrollIntoView({block: 'center'}));
  assert.equal((await visibleDestinations())[0].visible, true);
  assert.equal(await page.evaluate(() => document.querySelector('#root').scrollWidth <= window.innerWidth + 2), true);
  await zoom('zoom_reset', 1.0);
  await page.locator(quick).evaluate(button => button.scrollIntoView({block: 'nearest'}));
  await viewIs(context.view_ref);
  assert.equal((await state()).revision, context.revision);
  result.checks.native_ctrl_plus_minus_and_reset_preserve_reading = true;

  const assayLink = context.items.find(item => item.activity_destination === 'assay_context');
  const publicationLink = context.items.find(item => item.activity_destination === 'publication_context');
  const openDestination = ref => page.locator(`${primary} ${quick}[data-item-ref="${ref}"]`);
  await openDestination(assayLink.ref).focus();
  const assay = await visit(() => page.keyboard.press('Enter'), context.view_ref);
  assert.match(assay.text, /CHEMBL5138431/);
  assert.match(await facts(), /CHEMBL5138431/);
  assert.match(await facts(), /Inhibition of recombinant Trypanosoma cruzi TIM/);
  assert.equal(await page.locator(details).evaluate(element => element.open), false);
  await page.screenshot({path: path.join(output, 'activity-assay.png')});
  await back.click();
  await viewIs(context.view_ref);
  await page.waitForFunction(ref => document.activeElement?.getAttribute('data-item-ref') === ref, assayLink.ref);
  assert.equal(await page.locator(details).evaluate(element => element.open), false);
  result.checks.assay_opens_with_keyboard_and_back_restores_quick_action = true;

  await page.locator(`${details} > summary`).focus();
  await page.keyboard.press('Enter');
  await page.locator(`${details} > .original-reading > summary`).click();
  const originals = await page.locator(details).evaluate(element => ({
    open: element.open && element.querySelector('.original-reading').open,
    items: [...element.querySelectorAll('.items > [data-item-ref]')].map(row => row.dataset.itemRef),
    text: element.querySelector('[data-testid="reading-text"]').textContent,
  }));
  assert.equal(originals.open, true);
  assert.deepEqual(originals.items, context.items.map(item => item.ref));
  assert.match(originals.text, /Original molecule and target activity context/);
  const assertion = context.items.find(item => item.label.includes('Original source statement · ChEMBL · CHEMBL5138431'));
  const assertionControl = `${details} [data-item-ref="${assertion.ref}"] [data-reading-control="open"]`;
  await page.locator(assertionControl).focus();
  const source = await visit(() => page.keyboard.press('Enter'), context.view_ref);
  assert.equal(source.outcome.status, 'not_saved');
  await back.click();
  await viewIs(context.view_ref);
  await page.waitForFunction(selector => document.activeElement?.matches(selector), assertionControl);
  assert.equal(await page.locator(details).evaluate(element =>
    element.open && element.querySelector('.original-reading').open), true);
  result.checks.original_order_not_saved_result_and_disclosure_return_are_preserved = true;

  const restored = await visit(() => openDestination(publicationLink.ref).click(), context.view_ref);
  assert.equal(restored.view_ref, publication.view_ref);
  assert.equal(restored.deck_context.entry_position, publication.deck_context.entry_position);
  result.checks.publication_returns_to_same_deck_occurrence = true;
}
