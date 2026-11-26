import {useEffect,useRef,useState} from 'react';

type SaveBlocker='current_sources_closure'|'query_history_sources_closure';
export type WorkspaceState={state_ref:string;status:'empty'|'saved'|'unsaved';can_save:boolean;save_blocked:SaveBlocker|null;pending_query:boolean;reading_revision:string;resolution_revision:string};
type Api=(path:string,body?:unknown)=>Promise<any>;
const saveBlockMessages:Record<SaveBlocker,string>={
  current_sources_closure:'This Sources branch lacks details needed to save the workspace. Use Back to return to a reading you can save.',
  query_history_sources_closure:'An earlier query includes a Sources branch that cannot be saved. Return to that query and use Back.',
};
const saveMessages:Record<string,string>={
  preparing:'Preparing the workspace…',
  verifying:'Verifying the workspace…',
  writing:'Writing the verified workspace…',
  preparing_reopen:'Workspace written. Preparing faster reopening…',
  cancelling:'Cancelling the save. The current step is finishing…',
};

export function useWorkspaceSaveProgress(saving:boolean,api:Api){
  const [progress,setProgress]=useState<{phase:string|null;cancel_ref?:string}|null>(null);
  const read=useRef(api);
  read.current=api;
  useEffect(()=>{
    setProgress(null);
    if(!saving)return;
    let active=true;
    let timer:ReturnType<typeof setTimeout>;
    async function poll(){
      try{
        const result=await read.current('/api/workspace-save-progress');
        if(active)setProgress(result);
      }catch{
        // Saving has its own response and error handling.
      }finally{
        if(active)timer=setTimeout(()=>void poll(),500);
      }
    }
    void poll();
    return()=>{active=false;clearTimeout(timer);};
  },[saving]);
  return {
    message:saving?(progress?.phase&&saveMessages[progress.phase])||saveMessages.preparing:null,
    cancelRef:saving?progress?.cancel_ref:null,
  };
}

type Check={state:WorkspaceState|null;busy:boolean;error:string|null};
type Attempt={kind:'close';origin:HTMLElement|null}
  |{kind:'replace';reopening:boolean;resolve:(state:WorkspaceState|null)=>void;reject:(error:unknown)=>void};
let operations=0;
export async function workspaceOperation<T>(run:()=>Promise<T>):Promise<T>{
  operations++;try{return await run();}finally{operations--;window.dispatchEvent(new Event('sabueso-operation-finished'));}
}
declare global{interface Window{sabuesoRequestClose?:()=>string;sabuesoCloseStatus?:()=>string;}}

export function useWorkspaceGuard(api:Api,accept:(result:any)=>void){
  const [check,setCheck]=useState<Check|null>(null),[saving,setSaving]=useState(false);
  const {message:saveProgress}=useWorkspaceSaveProgress(saving,api);
  const active=useRef<Attempt|null>(null),approved=useRef(false),inspecting=useRef(false),savingRef=useRef(false);
  const dialog=useRef<HTMLDialogElement|null>(null);
  const actions=useRef({api,accept});actions.current={api,accept};
  function clear(){
    active.current=null;approved.current=false;dialog.current?.close();setCheck(null);
  }
  function finish(state:WorkspaceState|null){
    const attempt=active.current;
    if(attempt?.kind==='close')approved.current=true;
    else if(attempt&&state){clear();attempt.resolve(state);}
  }
  async function inspect(){
    const attempt=active.current;
    if(!attempt||approved.current||inspecting.current||savingRef.current)return;
    if(operations)return;
    inspecting.current=true;
    try{
      const result=await actions.current.api('/api/workspace-state');
      if(active.current!==attempt||operations)return;
      const state:WorkspaceState=result.workspace_state;
      if(state.status!=='unsaved'&&(attempt.kind==='replace'||!state.pending_query))finish(state);
      else setCheck({state,busy:false,error:null});
    }catch(error){
      if(active.current!==attempt)return;
      const message='Cannot verify the saved workspace: '+String(error);
      if(attempt.kind==='close')setCheck({state:null,busy:false,error:message});
      else{clear();attempt.reject(new Error(message));}
    }finally{inspecting.current=false;if(active.current&&active.current!==attempt)void inspect();}
  }
  function cancel(){
    const attempt=active.current;clear();
    if(attempt?.kind==='replace')attempt.resolve(null);
    else if(attempt?.origin?.isConnected)attempt.origin.focus();
  }
  function confirmReplacement(reopening=false):Promise<WorkspaceState|null>{
    if(active.current)return Promise.resolve(null);
    return new Promise((resolve,reject)=>{
      active.current={kind:'replace',reopening,resolve,reject};void inspect();
    });
  }
  useEffect(()=>{
    window.sabuesoRequestClose=()=>{
      if(approved.current)return 'ready';
      if(active.current?.kind==='replace')return 'cancelled';
      if(!active.current){
        const origin=document.activeElement instanceof HTMLElement?document.activeElement:null;
        active.current={kind:'close',origin};setCheck({state:null,busy:true,error:null});void inspect();
      }
      return 'pending';
    };
    window.sabuesoCloseStatus=()=>approved.current?'ready':active.current?.kind==='close'?'pending':'cancelled';
    const finished=()=>{if(active.current)void inspect();};window.addEventListener('sabueso-operation-finished',finished);
    return()=>{delete window.sabuesoRequestClose;delete window.sabuesoCloseStatus;window.removeEventListener('sabueso-operation-finished',finished);};
  },[]);
  async function save(){
    const attempt=active.current;
    if(!attempt||!check?.state?.can_save||check.busy||savingRef.current)return;
    savingRef.current=true;setSaving(true);
    try{
      const state=check.state;
      const result=await actions.current.api('/api/workspace-save',{revision:state.reading_revision,resolution_revision:state.resolution_revision});
      if(active.current!==attempt)return;
      actions.current.accept(result);
      if(result.workspace_state?.status!=='saved')throw new Error('The current workspace was not confirmed saved.');
      finish(result.workspace_state);
    }catch(error){if(active.current===attempt)setCheck(previous=>previous&&({...previous,busy:false,error:'Workspace was not saved. Your reading remains open. '+String(error)}));}
    finally{savingRef.current=false;setSaving(false);}
  }
  useEffect(()=>{if(check&&!dialog.current?.open)dialog.current?.showModal();},[!!check]);
  const attempt=active.current;
  const replacing=attempt?.kind==='replace';
  const action=replacing?(attempt.reopening?'reopen':'open'):'close';
  const blocker=check?.state?.save_blocked;
  return {isActive:()=>active.current!==null,confirmReplacement,dialog:check?<dialog className="close-workspace" ref={dialog} aria-labelledby="close-workspace-title" onCancel={event=>{event.preventDefault();if(!savingRef.current)cancel();}}>
    <h2 id="close-workspace-title">{replacing?'Replace the current workspace?':'Close Sabueso?'}</h2>
    <p>{check.busy?'An operation is still running. Wait to save its completed reading, or cancel closing.'
      :blocker?'Cancel to keep your current reading. '+saveBlockMessages[blocker]
      :check.state?.status==='unsaved'?'Save the current readings and navigation as a workspace to keep them.':'Check your workspace before closing.'}</p>
    {check.state?.pending_query&&<p>{replacing?'A source query or unopened result remains available separately. Saving includes only the readings already opened.':'A source query or unopened result is pending. Closing discards it; saving includes only the readings already opened.'}</p>}
    <p>Workspace saving includes original readings, navigation and source-query history. Layout and molecular camera, selection and scene are separate.</p>
    {check.error&&<p role="alert">{check.error}</p>}
    {saveProgress&&<p role="status">{saveProgress}</p>}
    <div className="close-actions">
      <button autoFocus disabled={saving} onClick={cancel}>{action==='reopen'?'Cancel reopening':replacing?'Cancel opening':'Cancel closing'}</button>
      <button disabled={saving||check.busy} onClick={()=>finish(check.state)}>{action==='reopen'?'Reopen':replacing?'Open':'Close'} without saving</button>
      <button disabled={saving||check.busy||!check.state?.can_save} onClick={()=>void save()}>Save workspace and {action}</button>
    </div>
  </dialog>:null};
}

export function WorkspaceSaveStatus({state}:{state:WorkspaceState|null}){
  const blocker=state?.save_blocked;
  const summary=state?.status==='saved'?'Workspace saved':state?.status==='unsaved'?'Workspace has unsaved readings or navigation':state?.status==='empty'?'No workspace to save':'Workspace save state unavailable';
  return <span id="workspace-save-state" className="workspace-save-state" aria-live="polite"
    data-save-state={state?.status??'unknown'} data-save-blocked={blocker??undefined}>
    {summary}{blocker&&'. '+saveBlockMessages[blocker]}
  </span>;
}
