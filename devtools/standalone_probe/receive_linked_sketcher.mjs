import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {selectExplorerFile} from './select_explorer_file.mjs';

const frame = '.linked-drawing > iframe';
const reading = '[data-reading-pane="primary"]';
const linkedIndex = '/api/sketcher/linked/index.html';
const btsModuleSha256 = '29612b5ec333222ccb57d46cfcfa414feea26578c3eb3d979f8964cdfebf8f4f';

export async function receiveLinkedSketcher(page, result, output, {linked, scoped, model, absent}) {
  result.scope = 'Actual Linux Qt Card/Deck with the installed 1BRS profile and the independent BTS handoff';
  function check(name, value) {
    result.checks[name] = Boolean(value);
    assert.ok(value, name);
  }
  const button = name => page.getByRole('button', {name, exact: true}).click();
  const state = () => page.evaluate(async () => (await fetch('/api/panel')).json());
  const status = url => page.evaluate(async url => (await fetch(url)).status, url);
  const pane = (value, options) => page.waitForFunction(
    ({reading, value}) => document.querySelector(reading)?.dataset.viewRef === value,
    {reading, value}, options,
  );
  async function navigate(action) {
    const {panel: before} = await state();
    await action();
    await page.waitForFunction(
      async ({reading, before}) => {
        const {panel} = await (await fetch('/api/panel')).json();
        return panel.revision !== before && document.querySelector(reading)?.dataset.viewRef === panel.view_ref;
      }, {reading, before: before.revision}, {timeout: 90000},
    );
    return (await state()).panel;
  }
  const open = ref => navigate(() => page.locator(
    `${reading} [data-item-ref="${ref}"] [data-reading-control="open"]`,
  ).click());
  async function showPreview() {
    await button('Open interaction preview');
    await page.waitForFunction(
      frame => !!document.querySelector(frame)?.contentWindow?.linkedExample?.target(), frame,
    );
  }

  // Derive coordinates in Qt's top-level viewport for real pointer input.
  async function nativeClick(selector, inViewer = false) {
    const point = await page.evaluate(async ({frame, selector, inViewer}) => {
      const outer = document.querySelector(frame);
      const child = outer.contentWindow;
      const inner = inViewer ? child.document.querySelector('#structure') : null;
      const target = (inner?.contentDocument ?? child.document).querySelector(selector);
      target.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
      outer.scrollIntoView({block: 'center', inline: 'nearest'});
      const targetRect = target.getBoundingClientRect();
      const relativeY = targetRect.y + targetRect.height / 2
        + (inner ? inner.getBoundingClientRect().y + inner.clientTop : 0);
      child.scrollBy({top: relativeY - outer.clientHeight / 2, behavior: 'instant'});
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const rect = target.getBoundingClientRect();
      const container = outer.getBoundingClientRect();
      const nested = inner?.getBoundingClientRect();
      const owner = target.ownerDocument;
      const left = Math.max(rect.left, 0);
      const right = Math.min(rect.right, owner.documentElement.clientWidth);
      const ty = rect.y + rect.height / 2;
      // A narrow dock may clip part of the viewer's native control.
      for (const fraction of [0.5, 0.2, 0.8]) {
        const tx = left + (right - left) * fraction;
        const cx = tx + (nested ? nested.x + inner.clientLeft : 0);
        const cy = ty + (nested ? nested.y + inner.clientTop : 0);
        const x = container.x + outer.clientLeft + cx, y = container.y + outer.clientTop + cy;
        if (document.elementFromPoint(x, y) === outer
            && (!inner || child.document.elementFromPoint(cx, cy) === inner)
            && target.contains(owner.elementFromPoint(tx, ty))) {
          return {x, y};
        }
      }
      throw Error(`Native target is obscured: ${selector}. Frame at ${container.x}, nested frame at ${nested?.x}, control at ${rect.x}–${rect.right} in ${owner.documentElement.clientWidth}px.`);
    }, {frame, selector, inViewer});
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
      await page.send('Input.dispatchMouseEvent', {type, ...point, button: 'left', clickCount: 1});
    }
  }

  const initial = await state();
  check('no_link_at_deck_root', !initial.panel.linked_drawing && await status(linkedIndex) === 404);
  if (absent) {
    check('linked_handoff_failure_reported', initial.linked_sketcher_notice?.includes('Linked 1BRS preview unavailable'));
  }
  const [btsEntry, exactEntry, repeatEntry] = initial.panel.items;
  const bts = await open(btsEntry.ref);
  await page.waitForFunction(() => !!document.querySelector('.drawing-canvas svg'));
  check('bts_uses_original_zip_module', await page.evaluate(async ({url, expected}) => {
    const bytes = await (await fetch(url)).arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return [...digest].map(n => n.toString(16).padStart(2, '0')).join('') === expected;
  }, {url:bts.drawing.module_url, expected:btsModuleSha256}));
  await navigate(() => button('Return to Deck'));
  const card = await open(exactEntry.ref);
  if (absent) {
    check('invalid_link_leaves_original_card_readable', card.title === 'Card overview' && !card.linked_drawing);
    return;
  }
  const binding = JSON.parse(readFileSync(linked));
  check('exact_original_binding', card.linked_drawing?.card_ref === binding.cardRef
    && card.linked_drawing.deck_occurrence === binding.deckOccurrence
    && card.linked_drawing.source_assertion_id === binding.sourceAssertionId);
  check('preview_waits_for_user', await page.evaluate(frame => !document.querySelector(frame), frame));
  await showPreview();
  const providerIndex = '/api/sketcher/linked/assets/share/molsyssketcher/dist/index.js';
  const installedManifest = JSON.parse(readFileSync(path.join(
    path.dirname(linked), 'assets/share/molsyssketcher/asset-manifest.json',
  )));
  const installed = installedManifest.files.find(row => row.path === 'dist/index.js').sha256;
  check('linked_uses_verified_installed_module', await page.evaluate(async ({providerIndex, installed}) => {
    const bytes = await (await fetch(providerIndex)).arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return [...digest].map(n => n.toString(16).padStart(2, '0')).join('') === installed;
  }, {providerIndex, installed}));

  const firstPoint = await page.evaluate(frame => {
    const outer = document.querySelector(frame);
    const child = outer.contentWindow;
    const scene = child.linkedExample;
    const row = scene.diagram.state.accepted.scene.incidences[0].row;
    outer.scrollIntoView({block:'start'});
    const root = child.document.querySelector('#diagram svg');
    const anchor = new DOMPoint(row.x + 24, row.y + row.height / 2);
    const before = anchor.matrixTransform(root.getScreenCTM());
    child.scrollTo(0, child.scrollY + before.y - 270);
    const point = anchor.matrixTransform(root.getScreenCTM());
    const rect = outer.getBoundingClientRect();
    window.linkedTest = scene;
    return {x: point.x + rect.x + outer.clientLeft, y: point.y + rect.y + outer.clientTop};
  }, frame);
  for (const type of ['mousePressed', 'mouseReleased']) {
    await page.send('Input.dispatchMouseEvent', {type, ...firstPoint, button:'left', clickCount:1});
  }
  await page.waitForFunction(() => window.linkedTest.applied[0] === 29);
  check('native_2d_pointer_maps_source_atom_431', await page.evaluate(() => {
    const host = window.linkedTest;
    return host.diagram.state.selection.member.atoms[0].sourceIndex === 431
      && host.viewer.currentActiveSelection.atom_indices[0] === 29 && host.nativeSelectionEvents === 0;
  }));
  const source = await navigate(() => button('Open retained 1BRS reference'));
  check('original_assertion_opens', source.text.includes(binding.sourceAssertionId) && source.text.includes('pdb:1BRS'));
  const back = await navigate(() => button('Back'));
  check('source_back_retains_model_and_selection', back.view_ref === card.view_ref && await page.evaluate(
    frame => document.querySelector(frame)?.contentWindow?.linkedExample === window.linkedTest
      && window.linkedTest.applied[0] === 29,
    frame,
  ));
  const camera = await page.evaluate(() => Array.from(window.linkedTest.viewer.getCameraSnapshot().target));
  await nativeClick('#focus-participant');
  await page.waitForFunction(camera => Array.from(window.linkedTest.viewer.getCameraSnapshot().target)
    .some((value, index) => Math.abs(value - camera[index]) > 1e-3), camera);
  check('focus_moves_camera_and_preserves_selection', await page.evaluate(() => window.linkedTest.applied[0] === 29));
  if (!(await page.evaluate(() => window.linkedTest.viewer.groupPanel.isExpanded()))) {
    await nativeClick('[data-molsysviewer-group-panel-toggle="true"]', true);
  }
  await nativeClick('[data-molsysviewer-group-item][data-group-name="THR 42"]', true);
  await page.waitForFunction(() => window.linkedTest.reverseResult?.status === 'mapped');
  check('native_3d_pointer_selects_original_role', await page.evaluate(() => {
    const host = window.linkedTest;
    return host.nativeSelectionEvents > 0 && host.diagram.state.selection.member.atoms[0].sourceIndex === 2400;
  }));
  await page.evaluate(() => window.linkedTest.viewer.setTrajectoryFrame(1));
  await page.waitForFunction(() => window.linkedTest.target()?.structureIndex === 1);
  check('frame_retires_2d_selection', await page.evaluate(frame => window.linkedTest.reverseResult === null
    && window.linkedTest.diagram.state.selection === null
    && document.querySelector(frame).contentDocument.querySelector('#focus-participant').disabled, frame));
  if (model) {
    const {molecular} = await state();
    check('independent_3d_dock_keeps_unbound_model', molecular?.status === 'experimental'
      && molecular.correspondence === 'not_established' && !!molecular.client_url);
  }
  await button('Close interaction preview');
  check('preview_close_unmounts_only_its_frame', await page.evaluate(({frame, model}) =>
    !document.querySelector(frame) && (!model || !!document.querySelector('[data-testid="molecular-frame"]')),
  {frame, model: Boolean(model)}));
  await showPreview();
  check('preview_restart_has_fresh_state', await page.evaluate(frame => {
    const host = document.querySelector(frame).contentWindow.linkedExample;
    return host !== window.linkedTest && host.diagram.state.selection === null;
  }, frame));
  await button('Save workspace');
  await page.waitForFunction(async () => {
    const state = await (await fetch('/api/panel')).json();
    return state.workspace_saved_file && state.workspace_state.status === 'saved';
  }, null, {timeout:90000});
  const saved = (await state()).workspace_saved_file;
  await selectExplorerFile(page, 'Open reading…', path.join(output, 'readings', saved));
  await page.waitForFunction(() => document.querySelector('#root > [role="status"]')?.textContent
    .includes('Original reading opened.'), null, {timeout:90000});
  const reopened = (await state()).panel;
  await pane(card.view_ref);
  check('workspace_picker_reopen_binds_exact_occurrence', reopened.mode === 'saved'
    && Boolean(reopened.indexed) === scoped && reopened.view_ref === card.view_ref
    && reopened.linked_drawing?.deck_occurrence === binding.deckOccurrence);
  check('workspace_reopen_retires_preview', await page.evaluate(frame => !document.querySelector(frame), frame));
  await showPreview();
  const reopenedSource = await navigate(() => button('Open retained 1BRS reference'));
  check('reopened_assertion_remains_exact', reopenedSource.view_ref === source.view_ref
    && Boolean(reopenedSource.indexed) === scoped);
  await navigate(() => button('Back'));
  await navigate(() => button('Return to Deck'));
  const repeat = await open(repeatEntry.ref);
  check('repeat_occurrence_declines_link', repeat.deck_context.current_card.card_ref === binding.cardRef
    && !repeat.linked_drawing && await status(linkedIndex) === 404);
}
