import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';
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
  async function nativeClick(selector, inViewer = false, hoverOnly = false) {
    let point;
    const locate = async ({frame, selector, inViewer}) => {
      const outer = document.querySelector(frame);
      const child = outer.contentWindow;
      const inner = inViewer ? child.document.querySelector('#structure') : null;
      const owner = inner?.contentDocument ?? child.document;
      const target = owner.querySelector(selector);
      if (!target) return null;
      target.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'});
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      // Expanding Viewer Studio can animate or replace the group control.
      if (!target.isConnected) return null;
      const rect = target.getBoundingClientRect();
      const container = outer.getBoundingClientRect();
      const nested = inner?.getBoundingClientRect();
      const left = Math.max(rect.left, 0);
      const right = Math.min(rect.right, owner.documentElement.clientWidth);
      if (right <= left) return null;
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
      return null;
    };
    const deadline = performance.now() + 5000;
    do {
      point = await page.evaluate(locate, {frame, selector, inViewer});
      if (!point) await delay(50);
    } while (!point && performance.now() < deadline);
    assert.ok(point, `Native target is obscured: ${selector}`);
    await page.send('Input.dispatchMouseEvent', {type: 'mouseMoved', ...point});
    if (hoverOnly) return;
    for (const type of ['mousePressed', 'mouseReleased']) {
      await page.send('Input.dispatchMouseEvent', {type, ...point, button: 'left', clickCount: 1});
    }
  }

  async function selectOriginalParticipant() {
    const point = await page.evaluate(frame => {
      const outer = document.querySelector(frame);
      const child = outer.contentWindow;
      const scene = child.linkedExample;
      const row = scene.diagram.state.accepted.scene.incidences[0].row;
      outer.scrollIntoView({block:'start'});
      const root = child.document.querySelector('#diagram svg');
      const anchor = new DOMPoint(row.x + 24, row.y + row.height / 2);
      const before = anchor.matrixTransform(root.getScreenCTM());
      child.scrollTo(0, child.scrollY + before.y - 270);
      const target = anchor.matrixTransform(root.getScreenCTM());
      const rect = outer.getBoundingClientRect();
      window.linkedTest = scene;
      return {x: target.x + rect.x + outer.clientLeft, y: target.y + rect.y + outer.clientTop};
    }, frame);
    for (const type of ['mousePressed', 'mouseReleased']) {
      await page.send('Input.dispatchMouseEvent', {type, ...point, button:'left', clickCount:1});
    }
    await page.waitForFunction(() => {
      const host = window.linkedTest;
      return host.diagram.state.selection?.member?.atoms?.[0]?.sourceIndex === 431
        && host.viewer.currentActiveSelection?.atom_indices?.[0] === 29
        && host.applied[0] === 29;
    });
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
  const matchesOriginalBinding = drawing => drawing?.card_ref === binding.cardRef
    && drawing.deck_occurrence === binding.deckOccurrence
    && drawing.source_assertion_id === binding.sourceAssertionId;
  check('exact_original_binding', matchesOriginalBinding(card.linked_drawing)
    && card.linked_drawing.snapshot_id);
  check('preview_waits_for_user', await page.evaluate(frame => !document.querySelector(frame), frame));
  await showPreview();
  check('preview_uses_the_workspace_width_and_keeps_save_accessible', await page.evaluate(() => {
    const viewport = document.querySelector('.linked-preview').getBoundingClientRect();
    const workspace = document.querySelector('.application').getBoundingClientRect();
    const save = [...document.querySelectorAll('header button')].find(button => button.textContent === 'Save workspace');
    const box = save.getBoundingClientRect();
    return Math.abs(viewport.width - workspace.width) <= 2 && !save.disabled
      && save.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
  }));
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

  await selectOriginalParticipant();
  check('native_2d_pointer_maps_source_atom_431', await page.evaluate(() => {
    const host = window.linkedTest;
    return host.diagram.state.selection.member.atoms[0].sourceIndex === 431
      && host.viewer.currentActiveSelection.atom_indices[0] === 29 && host.nativeSelectionEvents === 0;
  }));
  await page.screenshot({path: path.join(output, 'linked-drawing.png')});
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
  const studio = '[data-molsysviewer-group-panel-toggle="true"]';
  const layout = await page.evaluate(() => window.linkedTest.viewer.getPanelModeStyle());
  const opener = layout === 'split' ? '.molsysviewer-controls button[title="Panel mode (N / W)"]' : studio;
  if (layout === 'split') {
    const controlsHidden = ({frame, hidden}) => {
      const owner = document.querySelector(frame).contentDocument.querySelector('#structure').contentDocument;
      const overlay = owner.querySelector('#viewer .molsysviewer-controls');
      return overlay?.getAttribute('aria-hidden') === String(hidden);
    };
    await page.waitForFunction(controlsHidden, {frame, hidden: true});
    await nativeClick('[data-molsysviewer-controls-hotspot="true"]', true, true);
    await page.waitForFunction(controlsHidden, {frame, hidden: false});
    const controls = await page.evaluate(({frame, opener}) => {
      const owner = document.querySelector(frame).contentDocument.querySelector('#structure').contentDocument;
      const viewport = owner.querySelector('#viewer');
      const native = owner.querySelector(opener);
      const buttons = [...native.parentElement.querySelectorAll('button')]
        .filter(button => button.getBoundingClientRect().width > 0);
      const rightmost = Math.max(...buttons.map(button => button.getBoundingClientRect().right));
      return { top: native.getBoundingClientRect().top, rightGap: viewport.clientWidth - rightmost,
        canvasAtTop: viewport.querySelector('canvas').getBoundingClientRect().top === 0,
        nativeTitles: buttons.map(button => button.title), hasAddedBar: !!owner.querySelector('#open-studio, .viewer-controls') };
    }, {frame, opener});
    result.canvas_controls = controls;
    check('native_viewer_controls_reveal_in_the_top_right', controls.top === 12 && controls.rightGap === 12
      && controls.nativeTitles.includes('Fullscreen') && controls.nativeTitles.includes('Help (H)'));
    check('canvas_uses_original_host_without_a_studio_bar', controls.canvasAtTop && !controls.hasAddedBar);
    await page.screenshot({path: path.join(output, 'native-canvas-controls.png')});
  }
  if (!(await page.evaluate(() => window.linkedTest.viewer.groupPanel.isExpanded()))) await nativeClick(opener, true);
  await page.waitForFunction(() => window.linkedTest.viewer.groupPanel.isExpanded());
  if (layout === 'split') {
    await page.waitForFunction(() => {
      const viewer = window.linkedTest.viewer;
      return viewer.sharedShell?.dockedInset > 0 && viewer.canvasInsetAnimFrame === null;
    });
  }
  const studioGeometry = await page.evaluate(async ({frame, studio}) => {
    const owner = document.querySelector(frame).contentDocument.querySelector('#structure').contentDocument;
    const toggle = owner.querySelector(studio);
    await Promise.all(toggle.parentElement.getAnimations().map(animation => animation.finished));
    const rect = toggle.getBoundingClientRect();
    const canvas = owner.querySelector('#viewer canvas').getBoundingClientRect();
    return {viewportWidth: owner.documentElement.clientWidth, left: rect.left, right: rect.right,
      closeTitle: toggle.title, canvasWidth: canvas.width, canvasLeft: canvas.left};
  }, {frame, studio});
  result.studio_geometry = {layout, ...studioGeometry};
  if (layout === 'split') {
    check('shared_studio_with_visible_canvas', studioGeometry.closeTitle === 'Close (Esc)'
      && studioGeometry.canvasWidth >= 160
      && studioGeometry.right <= studioGeometry.canvasLeft + 1);
  }
  check('expanded_studio_toggle_fits_inside_3d_view', studioGeometry.left >= 0
    && studioGeometry.right <= studioGeometry.viewportWidth);
  await nativeClick('[data-molsysviewer-group-item][data-group-name="THR 42"]', true);
  await page.waitForFunction(() => window.linkedTest.reverseResult?.status === 'mapped');
  check('native_3d_pointer_selects_original_role', await page.evaluate(() => {
    const host = window.linkedTest;
    return host.nativeSelectionEvents > 0 && host.diagram.state.selection.member.atoms[0].sourceIndex === 2400;
  }));
  await page.screenshot({path: path.join(output, 'linked-native-selection.png')});
  await nativeClick(studio, true);
  await page.waitForFunction(() => !window.linkedTest.viewer.groupPanel.isExpanded());
  check('native_pointer_can_collapse_studio_and_keep_the_link', await page.evaluate(() =>
    window.linkedTest.reverseResult?.status === 'mapped'));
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
  check('preview_close_restores_focus_to_the_card', await page.evaluate(() =>
    document.activeElement?.dataset.readingControl === 'open_linked_preview'));
  await showPreview();
  check('preview_restart_has_fresh_state', await page.evaluate(frame => {
    const host = document.querySelector(frame).contentWindow.linkedExample;
    return host !== window.linkedTest && host.diagram.state.selection === null;
  }, frame));
  await selectOriginalParticipant();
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
    && matchesOriginalBinding(reopened.linked_drawing)
    && reopened.linked_drawing.snapshot_id === card.linked_drawing.snapshot_id);
  check('workspace_reopen_retires_preview', await page.evaluate(frame => !document.querySelector(frame), frame));
  await showPreview();
  check('workspace_reopen_starts_with_empty_2d_and_3d_selection', await page.evaluate(frame => {
    const host = document.querySelector(frame).contentWindow.linkedExample;
    return host !== window.linkedTest && host.diagram.state.selection === null
      && host.applied.length === 0 && !host.viewer.currentActiveSelection?.atom_indices?.length;
  }, frame));
  const reopenedSource = await navigate(() => button('Open retained 1BRS reference'));
  check('reopened_assertion_remains_exact', reopenedSource.view_ref === source.view_ref
    && Boolean(reopenedSource.indexed) === scoped);
  await navigate(() => button('Back'));
  await navigate(() => page.locator('.linked-preview [data-reading-control="return_to_deck"]').click());
  check('return_to_deck_releases_the_open_preview', await page.evaluate(frame => !document.querySelector(frame), frame));
  const repeat = await open(repeatEntry.ref);
  check('repeat_occurrence_declines_link', repeat.deck_context.current_card.card_ref === binding.cardRef
    && !repeat.linked_drawing && await status(linkedIndex) === 404);
}
