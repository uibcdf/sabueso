// Bounded public Deck and optional Viewer receiving in the native Qt product.
import path from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';

export async function receiveReference(page, result, output, model) {
  result.scope = 'Qt reference panel with public TcTIM and BTS, two occurrences of TcTIM, original source, activity, layout and saved workspace';
  result.resource_phases = [];
  const primary = '[data-reading-pane="primary"]';
  const reference = '[data-reading-pane="reference"]';
  const click = name => page.getByRole('button', {name}).click();
  const state = () => page.evaluate(async () => (await fetch('/api/panel')).json());
  const viewIs = (selector, view) => page.waitForFunction(
    ({selector, view}) => document.querySelector(selector)?.dataset.viewRef === view, {selector, view}
  );
  const nextView = (selector, previous) => page.waitForFunction(
    ({selector, previous}) => {
      const view = document.querySelector(selector)?.dataset.viewRef;
      return !!view && view !== previous;
    }, {selector, previous}
  );
  async function openItem(selector, item, before, action = 'open', label = null, keyboard = false) {
    if (!item) throw new Error('Expected a retained scientific item');
    const button = page.locator(action === 'open' && item.activity_destination
      ? `${selector} [data-item-ref="${item.ref}"][data-reading-control="open_activity_destination"]`
      : `${selector} [data-item-ref="${item.ref}"] .item-actions [data-reading-control="${action}"]`);
    if (label && await button.evaluate(element => element?.textContent) !== label) {
      throw new Error(`Missing visible "${label}" action on "${item.label}"`);
    }
    if (keyboard) {
      await button.focus();
      await page.keyboard.press('Enter');
    } else await button.click();
    await nextView(selector, before);
    return state();
  }
  async function observe(name) {
    const start = Date.now() / 1000;
    await delay(1500);
    result.resource_phases.push({name, start_wall_s: start, end_wall_s: Date.now() / 1000});
  }
  const comparison = page.getByRole('button', {name:'Compare readings', exact:true});
  const leaveComparison = page.getByRole('button', {name:'Exit comparison', exact:true});
  const frameSelector = '[data-testid="molecular-frame"]';
  const paneGeometry = () => page.evaluate(selectors => selectors.map(selector => {
    const pane = document.querySelector(selector);
    const {x,y,width,height} = pane.getBoundingClientRect();
    return {x,y,width,height,top:pane.scrollTop};
  }), [primary, reference]);
  if (model) {
    await page.waitForFunction(async () => {
      const {molecular} = await (await fetch('/api/molecular')).json();
      return molecular?.initial_renderer_ready && molecular?.initial_structure_received;
    }, null, {timeout: 60000});
    await page.locator('[data-testid="molecular-frame"]').evaluate(frame => {
      frame.dataset.referenceReception = 'retained';
    });
  }
  const initial = await state();
  const matches = initial.panel.items.filter(item => item.label.includes('P52270'));
  if (matches.length !== 2) throw new Error('Expected two retained TcTIM occurrences');
  const first = await openItem(primary, matches[0], initial.panel.view_ref);
  await page.locator('[data-topic="sources"]').click();
  await nextView(primary, first.panel.view_ref);
  const sources = await state();
  await observe('primary_baseline');
  await click('Pin as reference');
  await viewIs(reference, sources.panel.view_ref);
  await observe('pinned');

  await click('Return to Deck');
  await viewIs(primary, initial.panel.view_ref);
  const second = await openItem(primary, matches[1], initial.panel.view_ref);
  result.checks.repeated_occurrences_are_distinct =
    (await state()).reference.deck_context.entry_position === first.panel.deck_context.entry_position &&
    second.panel.deck_context.entry_position !== first.panel.deck_context.entry_position;

  const refItem = sources.panel.items.at(Math.min(8, sources.panel.items.length - 1));
  const control = page.locator(`${reference} [data-item-ref="${refItem.ref}"] [data-reading-control="open"]`);
  await control.focus();
  const scroll = await page.locator(reference).evaluate(pane => pane.scrollTop);
  await page.keyboard.press('Enter');
  await nextView(reference, sources.panel.view_ref);
  const statement = await state();
  result.checks.reference_opens_original_source = statement.reference.text.includes('asserted_value');
  result.checks.reference_navigation_keeps_primary = statement.panel.revision === second.panel.revision;
  await click('Reference Back');
  await viewIs(reference, sources.panel.view_ref);
  await page.waitForFunction(() => !!document.activeElement?.closest('[data-reading-pane="reference"]'));
  result.checks.reference_restores_scroll_and_item_focus = await page.evaluate(
    ({ref, scroll}) => {
      const pane = document.querySelector('[data-reading-pane="reference"]');
      return scroll > 0 && Math.abs(pane.scrollTop - scroll) <= 2 &&
        document.activeElement.closest('[data-item-ref]')?.dataset.itemRef === ref;
    }, {ref: refItem.ref, scroll}
  );

  await page.locator('#search').focus();
  await page.send('Input.insertText', {text: 'BTS'});
  await page.keyboard.press('Enter');
  await nextView(primary, second.panel.view_ref);
  const search = await state();
  const entity = search.panel.items.find(item => item.label === 'pdb.ligand:BTS');
  const links = await openItem(primary, entity, search.panel.view_ref, 'related', 'Ligand context', true);
  const ligand = await openItem(primary, links.panel.items.find(item => item.label === 'Entity · pdb.ligand:BTS'), links.panel.view_ref, 'open', 'Open retained ligand');
  result.checks.named_ligand_actions_keep_exact_occurrence =
    ligand.panel.profile === 'small_molecule' &&
    ligand.panel.deck_context.entry_position === second.panel.deck_context.entry_position &&
    ligand.reference.view_ref === sources.panel.view_ref;
  await page.locator('[data-topic="activity_context"]').click();
  await nextView(primary, ligand.panel.view_ref);
  const activity = await state();
  const groups = await openItem(primary, activity.panel.items[0], activity.panel.view_ref);
  const records = await openItem(primary, groups.panel.items[0], groups.panel.view_ref);
  result.checks.primary_ligand_activity_with_reference_visible =
    ligand.panel.profile === 'small_molecule' &&
    records.panel.items[0].preview.cells.some(cell => cell.quantity?.unit === 'nanomolar') &&
    records.reference.view_ref === sources.panel.view_ref;
  const record = records.panel.items.find(item => item.label === 'Activity 24815542');
  const originalValue = record.preview.cells.find(cell => cell.column === 'measurement');
  const itemSelector = `${primary} .item[data-item-ref="${record.ref}"]`;
  const measurementIsVisible = () => page.evaluate(
    ({primary, itemSelector, expected}) => {
      const pane = document.querySelector(primary);
      const item = document.querySelector(itemSelector);
      const featured = pane?.querySelector('.featured-measurement');
      const details = item?.querySelector('.cell-grid');
      if (!featured || !details) return false;
      const box = featured.getBoundingClientRect(), viewport = pane.getBoundingClientRect();
      return featured.querySelector('.cell-value').textContent === expected &&
        pane.querySelectorAll('[data-column="measurement"]').length === 1 &&
        box.top >= viewport.top && box.bottom <= viewport.bottom &&
        box.top < details.getBoundingClientRect().top;
    }, {primary, itemSelector, expected: `${record.preview.measurement_relation} ${originalValue.text}`}
  );
  if (!model) result.checks.activity_quantity_unit_and_relation_visible_above_details = await measurementIsVisible();
  const compact = page.locator(`${primary} [data-reading-control="values"]`);
  await compact.click();
  result.checks.compact_cards_keep_measurement = await page.evaluate(
    ({primary, itemSelector}) => !!document.querySelector(`${primary} .featured-measurement`) &&
      !document.querySelector(`${itemSelector} .cell-grid`), {primary, itemSelector});
  await page.locator(`${primary} [data-reading-control="table"]`).click();
  result.checks.table_keeps_original_measurement_and_columns = await page.evaluate(
    ({selector, columns, value}) =>
      JSON.stringify([...document.querySelectorAll(`${selector} .cell-grid .value-cell`)].map(cell => cell.dataset.column)) === JSON.stringify(columns) &&
      document.querySelector(`${selector} .cell-grid [data-column="measurement"] .cell-value`)?.textContent === value,
    {selector:itemSelector, columns:record.preview.cells.map(cell=>cell.column), value:originalValue.text}
  );
  await page.locator(`${primary} [data-reading-control="cards"]`).click();
  await compact.click();
  await page.screenshot({path: path.join(output, 'parallel-readings.png')});

  await click('Save layout');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Presentation layout saved.'));
  const normal = await state();
  await page.evaluate(({primary,reference,frameSelector}) => {
    for (const selector of [primary, reference]) {
      const pane = document.querySelector(selector);
      pane.dataset.compareReception = 'retained';
      pane.scrollTop = 80;
    }
    const frame = document.querySelector(frameSelector);
    if (frame) {
      frame.compareWindow = frame.contentWindow;
      frame.addEventListener('load', () => { frame.dataset.comparisonReloaded = 'true'; });
    }
  }, {primary, reference, frameSelector});
  const before = await paneGeometry();
  await comparison.focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(primary => document.querySelector(primary)?.getBoundingClientRect().width > 400, primary);
  await page.screenshot({path: path.join(output, 'compare-readings.png')});
  const compared = await paneGeometry();
  if (model) result.checks.activity_quantity_unit_and_relation_visible_in_comparison = await measurementIsVisible();
  result.comparison_geometry = {before, compared};
  result.checks.comparison_gives_both_readings_space = compared.every(pane => pane.width > 400) &&
    Math.abs(compared[0].width - compared[1].width) < 6 &&
    compared[0].x + compared[0].width <= compared[1].x + 2;
  result.checks.comparison_keeps_exact_reading_instances = await page.evaluate(() =>
    document.querySelectorAll('[data-reading-pane][data-compare-reception="retained"]').length === 2 &&
    document.activeElement.textContent === 'Exit comparison');

  await page.locator('[role="tab"][data-tab-panel-id="orientation"]').click();
  await page.waitForFunction(() => document.querySelector('.orientation')?.getBoundingClientRect().width > 400);
  await page.locator('[role="tab"][data-tab-panel-id="reference"]').click();
  await click('Save layout');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Presentation layout saved.'));
  const savedDuringComparison = await state();
  result.checks.comparison_saves_usual_layout_and_keeps_readings =
    JSON.stringify(savedDuringComparison.presentation.layout) === JSON.stringify(normal.presentation.layout) &&
    savedDuringComparison.panel.revision === normal.panel.revision &&
    savedDuringComparison.reference.revision === normal.reference.revision;
  await leaveComparison.focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(({primary,width}) => Math.abs(document.querySelector(primary)?.getBoundingClientRect().width - width) <= 2,
    {primary,width:before[0].width});
  const after = await paneGeometry();
  result.comparison_geometry.after = after;
  result.checks.comparison_restores_geometry_scroll_and_keyboard_focus =
    before.every((pane,index) => pane.top > 0 && Object.keys(pane).every(key => Math.abs(pane[key]-after[index][key]) <= 2)) &&
    await page.evaluate(() => document.activeElement.textContent === 'Compare readings');
  if (model) {
    result.checks.comparison_preserves_live_molecular_frame = await page.evaluate(selector => {
      const frame = document.querySelector(selector);
      return frame?.compareWindow === frame?.contentWindow && !frame?.dataset.comparisonReloaded;
    }, frameSelector);
  }

  const context = await openItem(primary, record, records.panel.view_ref, 'related', 'Activity sources');
  const assay = context.panel.items.find(item => item.label === 'Retained original target assay context');
  const assayReading = await openItem(primary, assay, context.panel.view_ref, 'open', 'Open original assay');
  result.checks.named_assay_action_opens_exact_original =
    assayReading.panel.text.includes('CHEMBL5138431') && assayReading.reference.view_ref === sources.panel.view_ref;
  await click('Back');
  await viewIs(primary, context.panel.view_ref);
  const publication = context.panel.items.find(item => item.label.startsWith('Full original target publication context') && item.label.includes('35189560'));
  const paper = await openItem(primary, publication, context.panel.view_ref, 'open', 'Open full publication', true);
  result.checks.named_publication_action_opens_exact_original =
    paper.panel.text.includes('35189560') && paper.reference.view_ref === sources.panel.view_ref;
  await click('Back');
  await viewIs(primary, context.panel.view_ref);
  await click('Back');
  await viewIs(primary, records.panel.view_ref);
  const returned = await state();
  result.checks.named_actions_return_to_exact_activity_and_reference =
    returned.panel.view_ref === records.panel.view_ref &&
    returned.reference.revision === records.reference.revision;

  await click('Float reference');
  await page.waitForFunction(() => !!document.querySelector('.dv-groupview-floating .reference-tab'));
  await comparison.click();
  await page.waitForFunction(() => !document.querySelector('.dv-groupview-floating'));
  await leaveComparison.click();
  await page.waitForFunction(() => !!document.querySelector('.dv-groupview-floating .reference-tab'));
  result.checks.comparison_restores_floating_reference = true;
  await click('Save layout');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Presentation layout saved.'));
  const layout = (await state()).presentation.layout.workspace;
  result.checks.floating_reference_excluded_from_saved_layout =
    !layout.panels.reference && !layout.floatingGroups?.length && !!(await state()).reference;
  await click('Reset layout');
  await page.waitForFunction(() => !document.querySelector('.dv-groupview-floating'));
  await viewIs(reference, sources.panel.view_ref);
  result.checks.reset_keeps_both_readings = (await state()).panel.revision === returned.panel.revision;
  await click('Save layout');
  await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Presentation layout saved.'));
  result.checks.docked_reference_excluded_from_saved_layout =
    !(await state()).presentation.layout.workspace.panels.reference;

  await click('Reference Deck');
  await viewIs(reference, initial.panel.view_ref);
  result.checks.reference_returns_to_exact_deck = (await state()).panel.revision === returned.panel.revision;
  for (let run = 0; run < 3; run++) {
    const revision = (await state()).reference.revision;
    await click('Replace reference with current reading');
    await page.waitForFunction(async revision => {
      const {reference} = await (await fetch('/api/panel')).json();
      return reference?.revision !== revision;
    }, revision);
    await viewIs(reference, records.panel.view_ref);
  }
  await observe('after_repeated_replacements');
  await comparison.click();
  await click('Close reference');
  await page.waitForFunction(() => !document.querySelector('[data-reading-pane="reference"]') &&
    document.querySelector('.workspace-tools button')?.title === 'Save the workspace arrangement' &&
    !!document.querySelector('[data-reading-pane="primary"]'));
  result.checks.closing_reference_exits_comparison = true;
  await observe('closed');
  result.checks.close_releases_reference = (await state()).reference === null && (await state()).panel.revision === returned.panel.revision;

  if (model) {
    // Save an exact Deck return point within the existing native size ceiling.
    // The activity route above exercises reading, including larger live views.
    await click('Pin as reference');
    await viewIs(reference, records.panel.view_ref);
    await click('Return to Deck');
    await viewIs(primary, initial.panel.view_ref);
    await click('Save workspace');
    await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Workspace saved:'), null, {timeout: 120000});
    result.checks.workspace_save_keeps_temporary_reference = (await state()).reference.view_ref === records.panel.view_ref;
    await click('Reopen workspace');
    await page.waitForFunction(() => document.querySelector('[role="status"]').textContent.includes('Original workspace reopened.'), null, {timeout: 120000});
    result.checks.reopen_clears_reference_and_restores_original_primary =
      (await state()).reference === null && (await state()).panel.mode === 'saved' && (await state()).panel.view_ref === initial.panel.view_ref;
    result.checks.live_molecular_view_survives_reference_and_layout_changes = await page.evaluate(
      () => document.querySelector('[data-testid="molecular-frame"]')?.dataset.referenceReception === 'retained'
    );
    result.checks.provider_registration_unchanged =
      (await state()).molecular.client_registrations === initial.molecular.client_registrations;
  } else {
    // Recreate the rendered workspace using the saved Dockview projection.
    await page.evaluate(() => { document.documentElement.dataset.previousRenderer = 'true'; });
    await page.send('Page.reload');
    const deadline = Date.now() + 30000;
    let restored;
    while (Date.now() < deadline && !restored) {
      try {
        restored = await page.evaluate(() => {
          if (document.documentElement.dataset.previousRenderer ||
              !document.querySelector('[data-reading-pane="primary"]')) return null;
          const status = document.querySelector('[role="status"]')?.textContent;
          return status?.includes('layout') ? status : null;
        });
      } catch (error) {
        // The old renderer execution context is destroyed during reload.
        if (!String(error).includes('context')) throw error;
      }
      if (!restored) await delay(100);
    }
    result.checks.saved_layout_restores_in_fresh_renderer =
      !!restored?.includes('Presentation layout restored') &&
      (await state()).reference === null;
  }
}
