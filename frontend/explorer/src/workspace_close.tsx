import {useEffect,useRef,useState} from 'react';

export type WorkspaceState={state_ref:string;status:'empty'|'saved'|'unsaved';can_save:boolean;pending_query:boolean;reading_revision:string;resolution_revision:string};
type Api=(path:string,body?:unknown)=>Promise<any>;
type Check={state:WorkspaceState|null;busy:boolean;error:string|null};
let operations=0;
export async function workspaceOperation<T>(run:()=>Promise<T>):Promise<T>{
  operations++;try{return await run();}finally{operations--;window.dispatchEvent(new Event('sabueso-operation-finished'));}
}
declare global{interface Window{sabuesoRequestClose?:()=>string;sabuesoCloseStatus?:()=>string;}}

export function useWorkspaceClose(api:Api,accept:(result:any)=>void){
  const [check,setCheck]=useState<Check|null>(null),[saving,setSaving]=useState(false);
  const active=useRef(false),approved=useRef(false),generation=useRef(0),inspecting=useRef(false),savingRef=useRef(false),origin=useRef<HTMLElement|null>(null);
  const actions=useRef({api,accept});actions.current={api,accept};
  function finish(){approved.current=true;}
  async function inspect(){
    if(!active.current||inspecting.current||savingRef.current)return;
    if(operations){setCheck({state:null,busy:true,error:null});return;}
    inspecting.current=true;const request=generation.current;
    try{
      const result=await actions.current.api('/api/workspace-state');
      if(!active.current||request!==generation.current)return;
      if(operations){setCheck({state:null,busy:true,error:null});return;}
      const state:WorkspaceState=result.workspace_state;
      if(state.status!=='unsaved'&&!state.pending_query)finish();
      else setCheck({state,busy:false,error:null});
    }catch(error){if(active.current&&request===generation.current)setCheck({state:null,busy:false,error:'Cannot verify the saved workspace: '+String(error)});}
    finally{inspecting.current=false;if(active.current&&request!==generation.current)void inspect();}
  }
  function cancel(){active.current=false;approved.current=false;generation.current++;dialog.current?.close();setCheck(null);origin.current?.isConnected&&origin.current.focus();}
  useEffect(()=>{
    window.sabuesoRequestClose=()=>{
      if(approved.current)return 'ready';
      if(!active.current){origin.current=document.activeElement instanceof HTMLElement?document.activeElement:null;active.current=true;generation.current++;setCheck({state:null,busy:true,error:null});void inspect();}
      return 'pending';
    };
    window.sabuesoCloseStatus=()=>approved.current?'ready':active.current?'pending':'cancelled';
    const finished=()=>{if(active.current)void inspect();};window.addEventListener('sabueso-operation-finished',finished);
    return()=>{delete window.sabuesoRequestClose;delete window.sabuesoCloseStatus;window.removeEventListener('sabueso-operation-finished',finished);};
  },[]);
  async function save(){
    if(!check?.state?.can_save||check.busy||savingRef.current)return;
    savingRef.current=true;setSaving(true);const request=generation.current;
    try{
      const state=check.state;
      const result=await actions.current.api('/api/workspace-save',{revision:state.reading_revision,resolution_revision:state.resolution_revision});
      if(!active.current||request!==generation.current)return;
      actions.current.accept(result);
      if(result.workspace_state?.status!=='saved')throw new Error('The current workspace was not confirmed saved.');
      finish();
    }catch(error){if(active.current&&request===generation.current)setCheck(previous=>previous&&({...previous,busy:false,error:'Workspace was not saved. Your reading remains open. '+String(error)}));}
    finally{savingRef.current=false;setSaving(false);}
  }
  const dialog=useRef<HTMLDialogElement|null>(null);
  useEffect(()=>{if(check&&!dialog.current?.open)dialog.current?.showModal();},[!!check]);
  return {isClosing:()=>active.current,dialog:check?<dialog className="close-workspace" ref={dialog} aria-labelledby="close-workspace-title" onCancel={event=>{event.preventDefault();if(!savingRef.current)cancel();}}>
    <h2 id="close-workspace-title">Close Sabueso?</h2>
    <p>{check.busy?'An operation is still running. Wait to save its completed reading, or cancel closing.':check.state?.status==='unsaved'?'The current readings or navigation have not been saved as a complete workspace.':'Check your workspace before closing.'}</p>
    {check.state?.pending_query&&<p>A source query or unopened result is pending. Closing discards it; saving includes only the readings already opened.</p>}
    <p>Workspace saving includes original readings, navigation and source-query history. Layout and molecular camera, selection and scene are separate.</p>
    {check.error&&<p role="alert">{check.error}</p>}
    {saving&&<p role="status">Saving the workspace before closing…</p>}
    <div className="close-actions"><button autoFocus disabled={saving} onClick={cancel}>Cancel closing</button><button disabled={saving} onClick={finish}>Close without saving</button><button disabled={saving||check.busy||!check.state?.can_save} onClick={()=>void save()}>Save workspace and close</button></div>
  </dialog>:null};
}

export function WorkspaceSaveStatus({state}:{state:WorkspaceState|null}){
  return <span className="workspace-save-state" aria-label="Workspace save state" data-save-state={state?.status??'unknown'}>{state?.status==='saved'?'Workspace saved':state?.status==='unsaved'?'Workspace has unsaved readings or navigation':state?.status==='empty'?'No workspace to save':'Workspace save state unavailable'}</span>;
}
