// Actual native close events and original-workspace protection in the Qt product.
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import crypto from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {setTimeout as delay} from 'node:timers/promises';
import {connectNative} from './standalone_probe/cdp_driver.mjs';
import {selectExplorerFile} from './standalone_probe/select_explorer_file.mjs';
import {receiveWorkspaceReplacement} from './standalone_probe/receive_workspace_replacement.mjs';
import {receiveWorkspaceReopen} from './standalone_probe/receive_workspace_reopen.mjs';
const args=process.argv.slice(2),option=name=>args[args.indexOf(name)+1];
const output=path.resolve(option('--output')),card=path.resolve(option('--card')),python=path.resolve(option('--python'));
const replacementDeck=args.includes('--replacement-deck')?path.resolve(option('--replacement-deck')):null;
fs.mkdirSync(output,{recursive:false});
const hash=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const inputHash=hash(card),deckHash=replacementDeck?hash(replacementDeck):null,children=[],logs=[],ownedProcesses=new Map();
const result={format:'sabueso.workspace_close_journey@1',scope:'Owned Linux Qt/software-rendered normal-close, save and failure controls; no crash recovery or native Windows/macOS acceptance',checks:{},errors:[]};
let browser,page;
async function until(fn,label,seconds=30){const end=Date.now()+seconds*1000;while(Date.now()<end){if(await fn())return;await delay(100);}throw new Error(`Timed out: ${label}`);}
function launch(command,parameters,name,env){const log=fs.openSync(path.join(output,`${name}.log`),'wx');logs.push(log);const child=spawn(command,parameters,{env,cwd:args.includes('--application-root')?option('--application-root'):undefined,stdio:['ignore',log,log,'pipe']});children.push(child);return child;}
const exited=child=>child.exitCode!==null||child.signalCode!==null;
function proc(pid){try{const fields=fs.readFileSync(`/proc/${pid}/stat`,'utf8').split(') ').at(-1).trim().split(/\s+/);return {start:fields[19],state:fields[0]};}catch{return null;}}
function track(pid){const state=proc(pid);if(!state)return;ownedProcesses.set(pid,state.start);try{for(const child of fs.readFileSync(`/proc/${pid}/task/${pid}/children`,'utf8').trim().split(/\s+/).filter(Boolean))track(Number(child));}catch{}}
const tracker=setInterval(()=>{for(const child of children)if(!exited(child))track(child.pid);},100);
try{
  const env={...process.env,LIBGL_ALWAYS_SOFTWARE:'1',LIBGL_DRIVERS_PATH:'/usr/lib/x86_64-linux-gnu/dri',QT_QPA_PLATFORM:'xcb',QTWEBENGINE_CHROMIUM_FLAGS:'--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --disable-gpu-compositing --num-raster-threads=1'};
  if(args.includes('--application-root'))env.PYTHONPATH=path.resolve(option('--application-root'));
  const xvfb=launch('Xvfb',['-displayfd','3','-screen','0','1280x900x24','-nolisten','tcp'],'xvfb',env);
  let display='';xvfb.stdio[3].on('data',chunk=>{display+=chunk.toString();});await until(()=>/^\d+\n/.test(display),'Xvfb');env.DISPLAY=`:${display.trim()}`;
  async function start(name,input,fixture=false){
    if(browser){await browser.close();browser=undefined;}
    const directory=path.join(output,name);fs.mkdirSync(directory);
    const server=net.createServer();await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const port=server.address().port;await new Promise(resolve=>server.close(resolve));
    let parameters=['-m','sabueso.explorer',...input,'--output-directory',path.join(directory,'readings'),'--debug-port',String(port),'--capture-directory',directory],service;
    if(fixture){
      const bootstrap=path.join(directory,'bootstrap.json');
      service=launch(python,[fileURLToPath(new URL('./explorer_fixture_service.py',import.meta.url)),'--bootstrap',bootstrap,'--output-directory',path.join(directory,'readings'),'--fixture-directory',path.resolve(option('--fixtures'))],`${name}-service`,env);
      await until(()=>fs.existsSync(bootstrap),'owned frozen-client bootstrap');
      parameters=['-c',"import json,sys;from pathlib import Path;from sabueso.explorer._qt import _window;_window(json.loads(Path(sys.argv[1]).read_text())['url'],int(sys.argv[2]),Path(sys.argv[3]))",bootstrap,String(port),directory];
    }
    const child=launch(python,parameters,name,env);
    await until(async()=>{if(exited(child))throw new Error(`${name} exited before rendering`);try{browser=await connectNative(`http://127.0.0.1:${port}`);return true;}catch{return false;}},`${name} Qt`);
    page=browser.contexts()[0].pages()[0];page.on('pageerror',error=>result.errors.push(String(error)));
    await page.waitForFunction(()=>!!document.querySelector('[data-save-state]')&&document.querySelector('[data-save-state]').dataset.saveState!=='unknown');
    if(input.includes('--reading'))await page.waitForFunction(()=>!!document.querySelector('[data-view-ref]'),null,{timeout:120000});
    return {child,service,directory,close:()=>fs.writeFileSync(path.join(directory,'close-request'),'Owned native close request\n')};
  }
  const current=()=>page.evaluate(async()=>await(await fetch('/api/panel')).json());
  const saved=()=>page.waitForFunction(()=>document.querySelector('[data-save-state]')?.dataset.saveState==='saved',null,{timeout:120000});
  const prompt=()=>page.waitForFunction(()=>!!document.querySelector('dialog[open]')&&!document.querySelector('dialog[open]').textContent.includes('An operation is still running'));
  const first=await start('guarded',['--card',card]);
  const original=await current();result.checks.new_capture_unsaved=original.workspace_state.status==='unsaved';
  await page.evaluate(()=>[...document.querySelectorAll('.actions button')].find(b=>b.textContent==='Overview').focus());
  first.close();await prompt();result.checks.native_close_offers_three_actions=await page.evaluate(()=>document.querySelector('dialog[open]')?.querySelectorAll('button').length===3);
  await page.screenshot({path:path.join(first.directory,'close-dialog.png')});
  await page.getByRole('button',{name:'Cancel closing',exact:true}).click();await page.waitForFunction(()=>!document.querySelector('dialog[open]'));
  result.checks.cancel_keeps_original_reading=(await current()).panel.view_ref===original.panel.view_ref&&!exited(first.child);
  result.checks.cancel_restores_keyboard_control=await page.evaluate(()=>document.activeElement?.textContent==='Overview');
  await page.getByRole('button',{name:'Save workspace',exact:true}).click();await saved();
  const savedName=(await current()).workspace_saved_file,savedPath=path.join(first.directory,'readings',savedName),savedHash=hash(savedPath);
  result.checks.full_save_clears_unsaved=true;
  await page.getByRole('button',{name:'Float reading',exact:true}).click();await page.getByRole('button',{name:'Reset layout',exact:true}).click();
  await page.evaluate(()=>document.querySelector('[data-view-ref]').scrollTop=200);
  result.checks.layout_and_scroll_leave_saved_state=(await current()).workspace_state.status==='saved';
  await page.locator('[data-topic="content"]').click();await page.waitForFunction(()=>document.querySelector('[data-save-state]')?.dataset.saveState==='unsaved');
  result.checks.navigation_marks_workspace_unsaved=true;
  await page.getByRole('button',{name:'Save reading',exact:true}).click();await page.waitForFunction(()=>document.querySelector('[role=status]').textContent.includes('Reading saved'));
  result.checks.reading_only_does_not_save_workspace=(await current()).workspace_state.status==='unsaved';
  const readings=path.join(first.directory,'readings'),preserved=path.join(first.directory,'readings-preserved');
  fs.renameSync(readings,preserved);fs.writeFileSync(readings,'Owned synthetic output obstruction\n');
  first.close();await prompt();await page.getByRole('button',{name:'Save workspace and close',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('dialog [role=alert]')?.textContent.includes('Workspace was not saved'));
  result.checks.failed_save_keeps_window_and_unsaved_state=!exited(first.child)&&(await current()).workspace_state.status==='unsaved';
  result.checks.previous_workspace_not_overwritten=hash(path.join(preserved,savedName))===savedHash;
  fs.unlinkSync(readings);fs.renameSync(preserved,readings);
  await page.getByRole('button',{name:'Save workspace and close',exact:true}).click();await until(()=>exited(first.child),'save then native close');
  result.checks.retry_saves_then_closes=first.child.exitCode===0;
  const files=fs.readdirSync(readings).filter(name=>name.startsWith('workspace-'));const last=files.find(name=>name!==savedName);if(!last)throw new Error('Close did not publish a new workspace');
  const finalPath=path.join(readings,last),finalHash=hash(finalPath);
  result.saved_workspace={path:finalPath,sha256:finalHash};
  const second=await start('original',['--reading',finalPath]);
  result.checks.original_workspace_opens_clean=(await current()).workspace_state.status==='saved';
  second.close();await until(()=>exited(second.child),'unchanged saved normal close');
  result.checks.unchanged_original_closes_without_choice=second.child.exitCode===0;
  result.checks.reopening_does_not_change_original=hash(finalPath)===finalHash;
  const third=await start('discard',['--card',card]);third.close();await prompt();
  await page.getByRole('button',{name:'Close without saving',exact:true}).click();await until(()=>exited(third.child),'explicit discard close');
  result.checks.discard_closes_without_new_file=third.child.exitCode===0&&!fs.existsSync(path.join(third.directory,'readings'));
  const fourth=await start('empty',[]);fourth.close();await until(()=>exited(fourth.child),'empty normal close');
  result.checks.empty_window_closes_without_choice=fourth.child.exitCode===0;
  const fifth=await start('lost-service',['--card',card]);const beforeFailure=await current();
  const owned=fs.readFileSync(`/proc/${fifth.child.pid}/task/${fifth.child.pid}/children`,'utf8').trim().split(/\s+/).filter(Boolean).map(Number).filter(pid=>fs.readFileSync(`/proc/${pid}/cmdline`,'utf8').includes('sabueso.explorer._service'));
  if(owned.length!==1)throw new Error('Cannot establish the exact owned service');process.kill(owned[0],'SIGTERM');await until(()=>!fs.existsSync(`/proc/${owned[0]}`),'owned service exit');
  fifth.close();await page.waitForFunction(()=>document.querySelector('dialog [role=alert]')?.textContent.includes('Cannot verify'));
  result.checks.service_loss_does_not_silently_close=!exited(fifth.child)&&await page.evaluate(ref=>document.querySelector('[data-view-ref]').dataset.viewRef===ref,beforeFailure.panel.view_ref);
  result.checks.save_disabled_without_service=await page.evaluate(()=>[...document.querySelectorAll('dialog button')].find(b=>b.textContent==='Save workspace and close').disabled);
  await page.getByRole('button',{name:'Cancel closing',exact:true}).click();await page.waitForFunction(()=>!document.querySelector('dialog[open]'));
  result.checks.cancel_after_service_loss_keeps_window=!exited(fifth.child);
  fifth.close();await page.waitForFunction(()=>!!document.querySelector('dialog [role=alert]'));await page.getByRole('button',{name:'Close without saving',exact:true}).click();await until(()=>exited(fifth.child),'explicit lost-service close');
  result.checks.explicit_close_after_service_loss=fifth.child.exitCode===0;
  const sixth=await start('forced',['--card',card]);sixth.close();await prompt();const stopped=performance.now();sixth.child.kill('SIGTERM');await until(()=>exited(sixth.child),'bounded forced shutdown',12);
  result.forced_shutdown_seconds=(performance.now()-stopped)/1000;result.checks.signal_does_not_wait_for_dialog=result.forced_shutdown_seconds<10&&sixth.child.exitCode===0;
  if(replacementDeck){
    result.scope='Owned Linux Qt/software-rendered window close and file-picker workspace replacement';
    const replacement=await start('replacement',['--card',card]);
    await receiveWorkspaceReplacement(page,result,replacement.directory,card,replacementDeck);
    replacement.child.kill('SIGTERM');await until(()=>exited(replacement.child),'replacement control shutdown',12);
  }
  if(args.includes('--reopen-guards')){
    result.scope='Owned Linux Qt/software-rendered window close and protected file-picker and in-place replacements';
    const reopen=await start('reopen',['--card',card]);
    await receiveWorkspaceReopen(page,result,reopen.directory);
    reopen.child.kill('SIGTERM');await until(()=>exited(reopen.child),'reopen control shutdown',12);
  }
  if(args.includes('--fixtures')){
    const pending=await start('pending-query',[],true),readings=path.join(pending.directory,'readings');
    const {root}=await page.send('DOM.getDocument');const {nodeId}=await page.send('DOM.querySelector',{nodeId:root.nodeId,selector:'input[type=file]'});await page.send('DOM.setFileInputFiles',{nodeId,files:[card]});
    await page.waitForFunction(()=>!!document.querySelector('[data-view-ref]'));
    const retained=(await current()).panel;
    await page.getByRole('button',{name:'New source query',exact:true}).click();await page.locator('#entry-query').focus();await page.send('Input.insertText',{text:'P52270'});
    fs.writeFileSync(path.join(readings,'pause-next-query'),'Owned synthetic latency fence\n');
    await page.getByRole('button',{name:'Query public sources',exact:true}).click();await until(()=>fs.existsSync(path.join(readings,'query-waiting')),'paused frozen-client request');
    pending.close();await prompt();
    result.checks.pending_query_warning=await page.evaluate(()=>document.querySelector('dialog[open]').textContent.includes('Closing discards it'));
    await page.getByRole('button',{name:'Cancel closing',exact:true}).click();await page.waitForFunction(()=>!document.querySelector('dialog[open]'));
    result.checks.cancel_keeps_pending_query=(await current()).workspace_state.pending_query===true;
    pending.close();await prompt();await page.getByRole('button',{name:'Save workspace and close',exact:true}).click();await until(()=>exited(pending.child),'save existing reading while query pending');
    const file=fs.readdirSync(readings).find(name=>name.startsWith('workspace-'));
    const wire=JSON.parse(gunzipSync(fs.readFileSync(path.join(readings,file))).toString('utf8'));
    result.checks.pending_result_not_adopted_into_save=wire.current.resolution===null&&wire.history.length===0&&Object.keys(wire.cards).length===1;
    result.checks.original_reading_saved_during_pending=wire.current.session.current.view_ref===retained.view_ref;
    result.checks.pending_window_closes_cleanly=pending.child.exitCode===0;
    fs.writeFileSync(path.join(readings,'release-query'),'Release owned frozen-client worker\n');
    pending.service.kill('SIGTERM');await until(()=>exited(pending.service),'owned pending fixture service exit',12);
  }
  if(replacementDeck&&args.includes('--fixtures')){
    const pending=await start('replacement-pending',[],true),readings=path.join(pending.directory,'readings');
    await selectExplorerFile(page,'Open Card…',card);
    await page.waitForFunction(()=>!!document.querySelector('[data-view-ref]'));
    const retained=(await current()).panel;
    await page.getByRole('button',{name:'New source query',exact:true}).click();
    await page.locator('#entry-query').focus();await page.send('Input.insertText',{text:'P52270'});
    fs.writeFileSync(path.join(readings,'pause-next-query'),'Owned synthetic latency fence\n');
    await page.getByRole('button',{name:'Query public sources',exact:true}).click();
    await until(()=>fs.existsSync(path.join(readings,'query-waiting')),'paused replacement fixture query');
    await selectExplorerFile(page,'Open Deck…',replacementDeck);
    await page.waitForFunction(()=>document.querySelector('dialog[open] h2')?.textContent==='Replace the current workspace?');
    fs.writeFileSync(path.join(readings,'release-query'),'Release owned frozen-client worker\n');
    await page.waitForFunction(()=>document.querySelector('[aria-label="Source query progress"] strong')?.textContent==='Source result ready');
    result.checks.ready_query_does_not_replace_reading_during_prompt=(await current()).panel.revision===retained.revision;
    await page.getByRole('button',{name:'Open without saving',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[role="status"]')?.textContent.includes('Deck opened.'));
    const opened=await current();
    result.checks.ready_query_remains_separate_after_replacement=opened.panel.workspace==='deck'&&opened.query_job.state==='ready';
    await page.getByRole('button',{name:'Open result',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[role="status"]')?.textContent.includes('Opened the retained source result.'));
    const adopted=await current();
    result.checks.retained_query_can_be_opened_explicitly=adopted.query_job.state==='opened'&&
      adopted.resolution.entity_ref==='sabueso:protein:uniprot:P52270'&&
      adopted.resolution.status==='resolved'&&adopted.resolution.has_card;
  }
  result.checks.input_unchanged=hash(card)===inputHash&&(!replacementDeck||hash(replacementDeck)===deckHash);result.checks.no_script_errors=result.errors.length===0;
  if(!Object.values(result.checks).every(Boolean))throw new Error('A selected close-protection check failed');
  result.state='passed';
}catch(error){result.state='failed';result.errors.push(String(error));try{result.failure=await page.evaluate(()=>({body:document.body.innerText,dialog:document.querySelector('dialog')?.outerHTML}));await page.screenshot({path:path.join(output,'failure.png')});}catch{}}
finally{
  if(browser)try{await browser.close();}catch{}
  for(const child of [...children].reverse()){if(exited(child))continue;track(child.pid);child.kill('SIGTERM');await Promise.race([new Promise(resolve=>child.once('exit',resolve)),delay(10000)]);if(!exited(child)){child.kill('SIGKILL');await Promise.race([new Promise(resolve=>child.once('exit',resolve)),delay(5000)]);}}
  clearInterval(tracker);
  const remaining=()=>[...ownedProcesses].filter(([pid,start])=>{const state=proc(pid);return state&&state.start===start&&state.state!=='Z';}).map(([pid])=>pid);
  const cleanupDeadline=Date.now()+5000;while(remaining().length&&Date.now()<cleanupDeadline)await delay(100);
  result.owned_processes_after_cleanup=remaining();result.checks.owned_descendants_retired=result.owned_processes_after_cleanup.length===0;
  result.child_exits=children.map(child=>({pid:child.pid,command:child.spawnargs,exit_code:child.exitCode,signal:child.signalCode}));
  if(!result.checks.owned_descendants_retired){result.state='failed';result.errors.push('Owned descendants did not retire within the cleanup window');}
  for(const log of logs)fs.closeSync(log);
  fs.writeFileSync(path.join(output,'receipt.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));if(result.state!=='passed')process.exitCode=1;
}
