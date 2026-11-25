import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import path from 'node:path';

export async function receiveLinkedSketcher(page, result, output, bindingPath) {
  const binding=JSON.parse(readFileSync(bindingPath));
  const linked=JSON.parse(readFileSync(path.join(path.dirname(bindingPath),'linked.json')));
  const assets=JSON.parse(readFileSync(path.join(path.dirname(bindingPath),'assets/share/molsyssketcher/asset-manifest.json')));
  result.scope='Actual Sabueso Qt Deck with one exact Card/occurrence and installed MolSysSketcher assets embedded by the local owner-review patch';
  const check=(name,value)=>{result.checks[name]=!!value;assert.ok(value,name);};
  const reading='[data-reading-pane="primary"]';
  const frame='.linked-drawing iframe';
  const button=name=>page.getByRole('button',{name,exact:true}).click();
  const state=()=>page.evaluate(async()=>await(await fetch('/api/panel')).json());
  async function open(ref) {
    const before=(await state()).panel.view_ref;
    await page.locator(`${reading} [data-item-ref="${ref}"] [data-reading-control="open"]`).click();
    await page.waitForFunction(({reading,before})=>document.querySelector(reading)?.dataset.viewRef!==before,{reading,before});
    return (await state()).panel;
  }
  const settle=()=>page.waitForFunction(frame=>!!document.querySelector(frame)?.contentWindow?.linkedExample?.target(),frame);
  const initial=(await state()).panel;
  const url='/api/sketcher/linked/index.html';
  check('linked_assets_unavailable_at_deck_root',await page.evaluate(async url=>(await fetch(url)).status===404,url));
  const bts=await open(initial.items[0].ref);
  check('original_bts_still_available',!!bts.drawing&&!bts.linked_drawing);
  await page.waitForFunction(()=>!!document.querySelector('.drawing-canvas svg'));
  const moduleSha=assets.files.find(file=>file.path==='dist/index.js').sha256;
  check('molecular_card_receives_same_installed_esm',await page.evaluate(async ({url,sha})=>{
    const response=await fetch(url);
    const digest=await crypto.subtle.digest('SHA-256',await response.arrayBuffer());
    return response.ok&&[...new Uint8Array(digest)].map(x=>x.toString(16).padStart(2,'0')).join('')===sha;
  },{url:bts.drawing.module_url,sha:moduleSha}));
  const bond=await page.locator('.drawing-canvas svg g[data-bond-id]').evaluate(group=>{
    group.ownerSVGElement.scrollIntoView({block:'nearest'});
    const line=group.querySelector('line');
    const point=line.getPointAtLength(line.getTotalLength()/2).matrixTransform(line.getScreenCTM());
    return {x:point.x,y:point.y,id:group.dataset.bondId};
  });
  for(const type of ['mousePressed','mouseReleased'])
    await page.send('Input.dispatchMouseEvent',{type,x:bond.x,y:bond.y,button:'left',clickCount:1});
  check('installed_bts_pointer_selects_exact_bond',await page.evaluate(id=>
    document.querySelector('.drawing-selection').textContent.includes(`Selected bond ${id} ·`),bond.id));
  await button('Return to Deck');
  await page.waitForFunction(()=>document.querySelector('.items')?.children.length===3);
  const card=await open(initial.items[1].ref);
  const exact=card.linked_drawing;
  result.binding=exact;
  check('bound_to_exact_original_card_snapshot_and_occurrence',exact.card_ref===binding.cardRef&&exact.deck_occurrence===binding.deckOccurrence&&exact.source_assertion_id===binding.sourceAssertionId&&!!exact.snapshot_id);
  await settle();
  check('authenticated_own_route_and_installed_esm_bytes',await page.evaluate(async ({url,sha})=>{
    const denied=await fetch(url,{credentials:'omit'});
    const unknown=await fetch('/api/sketcher/linked/server.mjs');
    const response=await fetch('/api/sketcher/linked/assets/share/molsyssketcher/dist/index.js');
    const hash=await crypto.subtle.digest('SHA-256',await response.arrayBuffer());
    return denied.status===403&&unknown.status===404&&response.ok&&[...new Uint8Array(hash)].map(x=>x.toString(16).padStart(2,'0')).join('')===sha;
  },{url,sha:moduleSha}));
  const point=await page.evaluate(frame=>{
    const element=document.querySelector(frame);
    element.scrollIntoView({block:'start'});
    const host=element.contentWindow.linkedExample;
    const svg=element.contentDocument.querySelector('#diagram svg');
    const row=host.diagram.state.accepted.scene.incidences[0];
    const center=new DOMPoint(row.row.x+24,row.row.y+row.row.height/2);
    const initial=center.matrixTransform(svg.getScreenCTM());
    const child=element.contentWindow;
    child.scrollTo(0, child.scrollY+initial.y-340);
    const p=center.matrixTransform(svg.getScreenCTM());
    const rect=element.getBoundingClientRect();
    if(document.elementFromPoint(p.x+rect.left,p.y+rect.top)!==element)
      throw Error('Native diagram pick lies outside the visible Card iframe');
    const manager=host.viewer.plugin.managers.interactivity.lociSelects;
    const select=manager.select.bind(manager);
    window.linkedTest={host,selectionCalls:0};
    manager.select=(...args)=>{window.linkedTest.selectionCalls++;return select(...args);};
    return {x:p.x+rect.left,y:p.y+rect.top,source:row.member.atoms[0].sourceIndex};
  },frame);
  const expected=linked.binding.atoms.find(row=>row.sourceIndex===point.source).viewerIndex;
  for(const type of ['mousePressed','mouseReleased'])
    await page.send('Input.dispatchMouseEvent',{type,x:point.x,y:point.y,button:'left',clickCount:1});
  result.pointer=point;
  await page.waitForFunction(expected=>window.linkedTest.host.applied[0]===expected,expected,{timeout:12000});
  check('actual_pointer_selects_exact_live_atom_without_echo',await page.evaluate(expected=>{
    const {host,selectionCalls}=window.linkedTest;
    return host.viewer.getStructureData().elementCount===48&&host.viewer.currentActiveSelection.atom_indices[0]===expected&&selectionCalls>0&&host.nativeSelectionEvents===0;
  },expected));
  result.mapping={sourceIndex:point.source,viewerIndex:expected};
  await page.screenshot({path:path.join(output,'linked-card.png')});
  await button('Open retained 1BRS reference');
  await page.waitForFunction(({reading,ref})=>document.querySelector(reading)?.dataset.viewRef!==ref,{reading,ref:card.view_ref});
  const source=await state();
  check('native_source_opens_on_same_occurrence',source.panel.text.includes(binding.sourceAssertionId)&&source.panel.text.includes('pdb:1BRS')&&source.panel.linked_drawing.deck_occurrence===binding.deckOccurrence);
  check('stale_source_action_rejected',await page.evaluate(async revision=>(await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'drawing_source',revision})})).status===400,card.revision));
  await button('Back');
  await page.waitForFunction(({reading,ref})=>document.querySelector(reading)?.dataset.viewRef===ref,{reading,ref:card.view_ref});
  check('back_preserves_both_live_views_and_selection',await page.evaluate(({frame,expected})=>{
    const element=document.querySelector(frame);
    return !element.parentElement.hidden&&element.contentWindow.linkedExample===window.linkedTest.host&&window.linkedTest.host.applied[0]===expected;
  },{frame,expected}));
  await button('Save workspace');
  await page.waitForFunction(()=>document.querySelector('[role="status"]').textContent.includes('Workspace saved:'),null,{timeout:90000});
  await button('Reopen workspace');
  await page.waitForFunction(()=>document.querySelector('[role="status"]').textContent.includes('Original workspace reopened.'),null,{timeout:90000});
  await settle();
  const reopened=(await state()).panel;
  check('reopen_preserves_original_reading_and_starts_fresh_visuals',reopened.mode==='saved'&&reopened.view_ref===card.view_ref&&reopened.linked_drawing.deck_occurrence===binding.deckOccurrence&&await page.evaluate(frame=>{
    const host=document.querySelector(frame).contentWindow.linkedExample;
    return host!==window.linkedTest.host&&host.applied.length===0;
  },frame));
  await button('Return to Deck');
  await page.waitForFunction(()=>document.querySelector('.items')?.children.length===3);
  const repeat=await open(initial.items[2].ref);
  check('same_card_other_occurrence_refuses_link',repeat.deck_context.current_card.card_ref===binding.cardRef&&!repeat.linked_drawing&&await page.evaluate(async ({frame,url})=>!document.querySelector(frame)&&(await fetch(url)).status===404,{frame,url}));
  result.deckSha256=createHash('sha256').update(readFileSync(path.join(path.dirname(output),'control-deck.jsonl'))).digest('hex');
}
