import {createContext, useContext, useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {DockviewReact, themeLight, type DockviewApi, type DockviewReadyEvent, type SerializedDockview} from 'dockview-react';
import 'dockview-react/dist/styles/dockview.css';
import './style.css';
import {ReadingHeading,ReadingTrail} from './reading_navigation';
import {ReadingPositionMemory,useReadingPosition,type ReadingIntent} from './reading_position';
import {useWorkspaceGuard,useWorkspaceSaveProgress,WorkspaceSaveStatus,workspaceOperation,type WorkspaceState} from './workspace_close';
import {withoutReference} from './reference_layout';
import {comparisonLayout} from './comparison_layout';
import {LigandDrawing, type Drawing} from './ligand_drawing';
import {LinkedDrawing, linkedPreviewHost, type LinkedDrawingBinding} from './linked_drawing';

type PreviewCell={column:string;text:string;state:string;reason:string|null;filterable:boolean;quantity:null|{field:string;unit:string;record:unknown}};
type Preview={cells:PreviewCell[];cell_count:number;complete:boolean;measurement_relation?:string};
type Overview={profile:string;fields:{path:string;label:string;state:string;text:string;can_open:boolean;support_state:string;sources:{state:string;text:string}[]}[]};
type ActivitySource={heading:string;fields:{label:string;text:string}[]};
type PublicationAssay={ref:string;label:string;state:string};
type CardComparison={first:string;second:string;rule:string};
type Graph={rule:string;scope:string;edges:{item_ref:string;subject_ref:string;predicate:string;object_ref:string;source?:string;channel?:string;identity_basis?:string;support_state?:string}[]};
type AssociationScope={rule:string;scope:string;matched_occurrences:number;selection_rows:number;input_occurrences:number;context_count:number;exclusion_count:number;outcome:{status:string;reason:string|null};contexts:{card_ref:string;nature:string;stored_occurrences:number;matched_occurrences:number}[];contexts_complete:boolean};
type ReadingItem={ref:string;label:string;kind:string;open_label?:string;activity_destination?:'assay_context'|'publication_context';related_label?:string;display_label?:string|null;membership_preview?:{state:string;scope:string;text:string;complete:boolean}|null;preview?:Preview;query_record?:{reference:string;role:string;kind:string;query:string}|null;comparison_candidate?:boolean};
type DeckChoice=Pick<ReadingItem,'ref'|'label'|'kind'|'display_label'>;
type DeckComparisonPicker={first:DeckChoice|null;choose:(item:ReadingItem)=>void};
type Panel={workspace?:'deck'|'tile';indexed?:boolean;can_pin_reference?:boolean;deck_context?:{scope:'entry_occurrence';entry_position:number;current_card?:{card_ref:string}};revision:string;title:string;text:string;mode:string;profile:string;result_ref:string;view_ref:string;drawing?:Drawing;linked_drawing?:LinkedDrawingBinding;drawingEpoch?:number;
  topics:{name:string;description:string;availability?:string}[];items:ReadingItem[];orientation?:Overview|null;ligand_card?:{state:'available'|keyof typeof ligandCardStatus}|null;graph?:Graph|null;association_scope?:AssociationScope|null;grain?:string|null;trail?:{index:number;title:string}[];
  can_compare?:boolean;knowledge_comparison?:CardComparison|null;
  pdb_entry?:string;pdb_entry_sources?:boolean;pdb_entry_open?:boolean;
  can_save_deck_journey?:boolean;
  tile_summary?:Pick<ActivitySource,'fields'>|null;
  activity_source?:ActivitySource|null;publication_assays?:PublicationAssay[]|null;can_open_assay_molecule?:boolean;offset:number;count:number;has_previous:boolean;has_next:boolean;can_back:boolean;can_save:boolean;can_related:boolean;can_explain?:boolean;
  full_text:null|{kind?:'text'|'sequence';text:string;offset:number;count:number;has_previous:boolean;has_next:boolean};saved_file:string|null;outcome:{status:string;reason?:string}};
type QueryJob={ref:string;kind:string;query:string;state:'running'|'ready'|'failed'|'cancelled'|'opened';phase:string;error:string|null;worker_running:boolean;protein_source?:string;original_revision:string;original_resolution_revision:string};
type Resolution={revision:string;kind:string;query:string;status:string;entity_ref:string|null;has_card:boolean;choices:{ref:string;entity_ref:string}[];choice_details?:Record<string,{title:string;context:string[]}>;source_access?:{count:number;outcome_counts?:Record<string,number>;rows:{source:string;operation:string;outcome:string;access:string;source_version:string}[];scope:string};original_text:string};
type Molecular={status:string;lifecycle_revision:string;can_close:boolean;can_reopen:boolean;error:string|null;initial_file_name:string;initial_entry_name?:string|null;initial_input_digest:string;client_url:string|null;correspondence:'not_established';initial_renderer_ready:boolean|null;initial_structure_received:boolean|null;active_selection_indices:number[]|null};
type Presentation={layout:null|{format:string;renderer:string;workspace:SerializedDockview};error:string|null};
type ReadingOpening={
  ref:string;
  state:'working'|'finished'|'discarded';
  phase:'decoding'|'verifying'|'preparing_reopen';
};
const openingMessages:Record<ReadingOpening['phase'],string>={
  decoding:'Reading the original file…',
  verifying:'Verifying the original reading…',
  preparing_reopen:'Preparing faster reopening…',
};
type FileMode='card'|'deck'|'reading';
type FileOpenLimits=Record<FileMode,number>;
type Recovery={status:'offered'|'writing'|'ready'|'earlier'|'idle'|'unavailable';error:string|null};
const recoveryMessages:Record<Recovery['status'],string>={
  offered:'A recovery checkpoint from a previous session is available.',
  writing:'Preparing a verified recovery checkpoint…',
  ready:'Recovery checkpoint ready for the current reading.',
  earlier:'The recovery checkpoint is from an earlier reading position.',
  idle:'Waiting to make a recovery checkpoint.',
  unavailable:'Recovery is unavailable.',
};
const fileFilters:Record<FileMode,string>={
  card:'.json,application/json',
  deck:'.jsonl',
  reading:'.json,.gz,.zst,application/json',
};
const MolecularContext=createContext<Molecular|null>(null);
type Session={panel:Panel;busy:boolean;act:(name:string,extra?:Record<string,unknown>)=>Promise<void>;queryBusy:boolean;queryRecord:(ref:string)=>Promise<void>;position:ReadingPositionMemory;reference?:boolean;deckPicker?:DeckComparisonPicker|null};
const Context=createContext<Session|null>(null);
const ReferenceContext=createContext<Session|null>(null);
function useSession(){return useContext(Context)!;}
async function readResponse(response:Response){
  if(!response.ok){let message=await response.text();try{message=JSON.parse(message).error??message;}catch{}throw new Error(message);}
  return response.json();
}
async function request(path:string,body?:unknown){
  const send=async()=>{
  const response=await fetch(path,{credentials:'same-origin',cache:'no-store',
    ...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
  return readResponse(response);};
  return body===undefined?send():workspaceOperation(send);
}
function preview(text:string){
  const lines=text.split('\n');
  if(lines.at(-1)==='Full values: rows(), native_payload. Start: explorer.topics().' && lines.at(-2)?.startsWith('items()[i]'))return lines.slice(0,-2).join('\n');
  return text;
}
function ValueCell({cell,itemRef,relation}:{cell:PreviewCell;itemRef:string;relation?:string}){
  const {busy,act,reference}=useSession();return <div className={relation?'value-cell featured-measurement':'value-cell'} data-column={cell.column} data-item-ref={relation?itemRef:undefined}><span className="cell-label">{cell.column.replaceAll('_',' ')}</span>
    <span className="cell-value">{relation&&relation+' '}{cell.text}</span><span className="cell-state" title={cell.reason??undefined}>{cell.state.replaceAll('_',' ')}</span>
    {cell.quantity&&!relation&&<span className="unit-label">{cell.quantity.unit}</span>}
    {cell.filterable&&!reference&&<button className="cell-filter" data-reading-control="filter_cell" disabled={busy} title={'Keep rows with the same '+cell.column} onClick={()=>void act('filter_cell',{item_ref:itemRef,column:cell.column})}>Keep same value</button>}
    {cell.reason&&<span className="cell-reason">{cell.reason}</span>}</div>;
}
function SourceGraph({graph}:{graph:Graph}){
  const {busy,act}=useSession();return <section className="relationship-graph" aria-label="Retained relationship graph"><h3>Retained relationships</h3><p className="quiet">{graph.scope}. Each connection opens its original retained record.</p>
    {graph.edges.map(edge=><div className="graph-edge" key={edge.item_ref}><span className="graph-node">{edge.subject_ref}</span><button data-reading-control="open" data-item-ref={edge.item_ref} disabled={busy} onClick={()=>void act('open',{item_ref:edge.item_ref})}><span aria-hidden="true">→ </span>{edge.predicate.replaceAll('_',' ')}<span aria-hidden="true"> →</span></button><span className="graph-node">{edge.object_ref}</span>{edge.source!==undefined&&<p className="graph-basis">{edge.source} · {edge.channel} · identity: {edge.identity_basis} · support: {edge.support_state}</p>}</div>)}</section>;
}
function AssociationSummary({scope}:{scope:AssociationScope}){return <section className="association-summary" aria-label="Original disease association scope"><h3>Associations in your retained inputs</h3><p>Captured scope: {scope.outcome.status.replaceAll('_',' ')} · {scope.matched_occurrences} matched original occurrences · {scope.context_count} context Cards · {scope.exclusion_count} excluded or unmatched occurrences. Current selection: {scope.selection_rows} rows, including input-context rows.</p><p>{scope.scope}</p><details><summary>Original input contexts ({scope.input_occurrences} input occurrences)</summary>{scope.contexts.map((context,index)=><p key={index}>{context.nature} · {context.card_ref}<br/>{context.matched_occurrences} matched of {context.stored_occurrences} stored occurrences</p>)}{!scope.contexts_complete&&<p>Showing the first eight contexts. Sources / questions opens the complete captured input scope.</p>}</details><p className="quiet">Open a statement, inspect Support, or follow Sources / questions to its original supplied Card. Source scores retain their own meanings; associations do not establish causality, target validity or efficacy. Missing supplied context is not global absence.</p></section>;}
const ligandCardStatus = {
  ambiguous:'Conflicting source support or competing Card captures.',
  context_not_supplied:'A Card for the declared ligand was not supplied.',
  component_support_unavailable:'No captured PDB CCD statement links this component to a molecule.',
  structure_support_unavailable:'The captured structure source does not resolve this instance.',
};
function Reading(){
  const {panel,busy,act,queryBusy,queryRecord,position,reference,deckPicker}=useSession(),[display,setDisplay]=useState<'cards'|'table'|'graph'>('cards');
  const readingRef=useReadingPosition(panel,position);
  const [expanded,setExpanded]=useState(true);
  const data=panel.orientation,primary=data?.fields[0],mode=display==='graph'&&!panel.graph?'cards':display;
  function featuredMeasurement(item:Panel['items'][number]){
    if(mode==='cards'&&item.preview?.measurement_relation){
      return item.preview.cells.find(cell=>cell.column==='measurement'&&cell.state==='present'&&cell.quantity);
    }
  }
  const singleItem=panel.items.length===1?panel.items[0]:null;
  const leadMeasurement=singleItem?featuredMeasurement(singleItem):undefined;
  const activityDestinations=panel.items.filter(item=>item.activity_destination&&item.open_label);
  const quickDestinations=activityDestinations.filter(item=>!activityDestinations
    .some(other=>other!==item&&other.activity_destination===item.activity_destination));
  const compactActivity=activityDestinations.length>0;
  const activitySource=panel.activity_source;
  const foldDetails=compactActivity||!!activitySource;
  const foldHistory=foldDetails||!!singleItem?.preview?.measurement_relation;
  const originalReadingOpen=!foldDetails&&!data&&(!panel.items.length||!!panel.full_text);
  const trail=<ReadingTrail key={'trail-'+panel.view_ref} points={panel.trail??[]} busy={busy}
    select={index=>void act('back_to',{history_index:index})}/>;
  const content=<>
    <details className="original-reading" data-reading-disclosure="original_scope"
      data-reading-default-open={originalReadingOpen?'true':undefined} open={originalReadingOpen}><summary data-reading-control="original_scope">Original reading and scope</summary><pre className="reading-text" data-testid="reading-text">{preview(panel.text)}</pre></details>
    {panel.full_text&&<section aria-label="Complete retained text"><h3>{panel.full_text.kind==='sequence'?'Retained primary sequence':'Complete retained text'}</h3>
      {panel.full_text.kind==='sequence'?<><p className="quiet">Positions below index the retained sequence text. They are not mapped structure or isoform coordinates.</p><div className="sequence-strip" data-testid="sequence-strip">{Array.from({length:Math.ceil(panel.full_text.text.length/60)},(_,i)=><div className="sequence-line" key={i}><span>{panel.full_text!.offset+i*60+1}</span><code>{panel.full_text!.text.slice(i*60,i*60+60).match(/.{1,10}/g)?.join(' ')}</code></div>)}</div></>:<pre className="reading-text" data-testid="full-text">{panel.full_text.text}</pre>}
      <nav className="pagination" aria-label="Complete text pages"><button data-reading-control="previous_text" disabled={busy||!panel.full_text.has_previous} onClick={()=>void act('text_page',{offset:panel.full_text!.offset-4096})}>Previous text</button>
      <span>{panel.full_text.count} characters · starting at {panel.full_text.offset}</span><button data-reading-control="next_text" disabled={busy||!panel.full_text.has_next} onClick={()=>void act('text_page',{offset:panel.full_text!.offset+4096})}>Next text</button></nav></section>}
    {panel.items.some(item=>item.preview)&&<div className="display-controls" role="group" aria-label="Reading presentation"><button data-reading-control="cards" disabled={busy} aria-pressed={mode==='cards'} onClick={()=>setDisplay('cards')}>Cards</button><button data-reading-control="table" disabled={busy} aria-pressed={mode==='table'} onClick={()=>setDisplay('table')}>Table</button>{panel.graph&&<button data-reading-control="graph" disabled={busy} aria-pressed={mode==='graph'} onClick={()=>setDisplay('graph')}>Relationship graph</button>}<button data-reading-control="values" disabled={busy} aria-pressed={expanded} onClick={()=>setExpanded(!expanded)}>{expanded?'Compact values':'Show values'}</button></div>}
    {panel.grain&&<p className="quiet">{panel.grain}</p>}
    {panel.pdb_entry&&<button disabled={busy} onClick={()=>void act('pdb_entry')}>Open PDB entry {panel.pdb_entry.split(':').at(-1)}</button>}
    {panel.pdb_entry_sources&&<button disabled={busy} onClick={()=>void act('pdb_source')}>View entry source statements</button>}
    {mode==='graph'&&panel.graph?<SourceGraph graph={panel.graph}/>:panel.items.length>0&&<section aria-label="Explore this reading" className={'items '+(mode==='table'?'table-items':'')}>
      {panel.items.map(item=>{
        const featured=featuredMeasurement(item);
        const chosen=deckPicker?.first?.ref===item.ref;
        const selecting=deckPicker&&item.comparison_candidate;
        const openLabel=selecting?(chosen?'Clear first Card':deckPicker.first?'Compare with this Card':'Choose first Card'):item.open_label??'Open';
        const cannotChoose=!!deckPicker&&(!selecting||(!chosen&&deckPicker.first?.label===item.label));
        return <div className="item" key={item.ref} data-item-ref={item.ref}>
        <div className="item-body"><span className="kind">{item.kind.replaceAll('_',' ')}</span><strong>{item.display_label??item.label}</strong>{item.display_label&&<details className="original-reference"><summary>Exact original reference</summary><code>{item.label}</code></details>}{item.membership_preview&&<details className="membership-preview"><summary>Why included? · {item.membership_preview.state.replaceAll('_',' ')}</summary><p>{item.membership_preview.scope}</p><pre>{item.membership_preview.text}</pre>{!item.membership_preview.complete&&<p>Preview limited to 2048 characters. Original membership and metadata retains the complete basis.</p>}</details>}
          {featured&&featured!==leadMeasurement&&<ValueCell cell={featured} itemRef={item.ref} relation={item.preview?.measurement_relation}/>}
          {item.preview&&(expanded||mode==='table')&&<><div className="cell-grid">{item.preview.cells.filter(cell=>cell!==featured).map(cell=><ValueCell key={cell.column} cell={cell} itemRef={item.ref}/>)}</div>{!item.preview.complete&&<p className="quiet">Showing {item.preview.cells.length} of {item.preview.cell_count} fields. Open the item for its complete retained content.</p>}</>}
        </div><div className="item-actions">
          <button className={item.open_label||selecting?'specific-action':undefined} data-reading-control="open" disabled={busy||cannotChoose}
            onClick={()=>selecting?deckPicker.choose(item):void act('open',{item_ref:item.ref})}>{openLabel}</button>
          <button className={item.related_label?'specific-action':undefined} data-reading-control="related" disabled={busy||!panel.can_related} onClick={()=>void act('related',{item_ref:item.ref})}>{item.related_label??'Sources / questions'}</button>
          {!reference&&item.query_record&&<button data-reading-control="query_record" disabled={busy||queryBusy} title={'Query a fresh record for '+item.query_record.reference+'; keep this original reading'} onClick={()=>void queryRecord(item.ref)}>Query referenced record</button>}
          {!reference&&panel.can_explain&&<button data-reading-control="explain" disabled={busy} data-action="explain" onClick={()=>void act('explain',{item_ref:item.ref})}>Support</button>}
        </div>
      </div>;
      })}</section>}
    <nav className="pagination" aria-label="Reading pages"><button data-reading-control="previous_page" disabled={busy||!panel.has_previous} onClick={()=>void(panel.workspace==='deck'?act('deck_previous'):act('page',{offset:panel.offset-40}))}>Previous page</button>
      <span>{panel.count?`${panel.offset+1}–${panel.offset+panel.items.length} of ${panel.count} items`:'No retained items in this reading'}</span><button data-reading-control="next_page" disabled={busy||!panel.has_next} onClick={()=>void(panel.workspace==='deck'?act('deck_next'):act('page',{offset:panel.offset+40}))}>Next page</button></nav>
  </>;
  return <article ref={readingRef} className="reading" data-reading-pane={reference?'reference':'primary'} data-view-ref={panel.view_ref} data-result-ref={panel.result_ref} data-reading-control="reading" tabIndex={-1} aria-label={reference?'Reference reading':'Knowledge reading'}>
    {panel.deck_context&&<p className="deck-entry" data-testid="deck-entry">Deck entry: occurrence {panel.deck_context.entry_position+1}. Return to Deck keeps your original selection.</p>}
    <div className="eyebrow">{panel.mode==='saved'?'Original saved reading':'Captured knowledge'}</div>
    {!foldHistory&&trail}
    <ReadingHeading key={'heading-'+panel.view_ref} title={primary?.state==='retained'?primary.text:panel.title}
      shortTitle={compactActivity?'Activity sources':activitySource?.heading}/>
    {panel.ligand_card&&(panel.ligand_card.state==='available'
      ?<button className="specific-action" data-reading-control="ligand_card" disabled={busy} onClick={()=>void act('ligand_card')}>Open ligand Card</button>
      :<p className="quiet">{ligandCardStatus[panel.ligand_card.state]}</p>)}
    {panel.drawing&&<LigandDrawing key={JSON.stringify([panel.drawingEpoch,panel.mode,panel.drawing.card_ref,panel.drawing.snapshot_id,panel.drawing.deck_occurrence])}
      drawing={panel.drawing} revision={panel.revision} visible={!!panel.orientation} busy={busy}
      request={request} openSource={()=>void act('drawing_source')}/>}
    {!reference&&panel.linked_drawing&&<LinkedDrawing
      key={JSON.stringify([panel.drawingEpoch,panel.linked_drawing.card_ref,panel.linked_drawing.snapshot_id,panel.linked_drawing.deck_occurrence])}
      binding={panel.linked_drawing} visible={!!data} busy={busy} openSource={()=>void act('drawing_source')}
      returnToDeck={()=>void act('deck')}/>}
    {singleItem&&leadMeasurement&&<ValueCell cell={leadMeasurement} itemRef={singleItem.ref} relation={singleItem.preview?.measurement_relation}/>}
    {panel.association_scope&&<AssociationSummary scope={panel.association_scope}/>}
    {data&&<section className="overview-fields" aria-label="Original entity overview">{data.fields.map(field=><div className="overview-field" key={field.path}>
      <span className="cell-label">{field.label}</span><strong>{field.state.startsWith('retained')?field.text:field.state.replaceAll('_',' ')}</strong><span className="cell-state">{field.state.replaceAll('_',' ')}</span>
      <span className="quiet">{field.sources.length?field.sources.map(source=>source.text).join(' · '):field.support_state.replaceAll('_',' ')}</span>
      <button data-reading-control="orientation_field" data-reading-field={field.path} disabled={busy||!field.can_open} onClick={()=>void act('orientation_field',{path:field.path})}>Inspect original field</button></div>)}</section>}
    {quickDestinations.length>0&&
      <div className="activity-destinations" role="group" aria-label="Activity sources">
        {quickDestinations.map(item=><button key={item.ref} data-item-ref={item.ref}
          data-reading-control="open_activity_destination" disabled={busy}
          onClick={()=>void act('open',{item_ref:item.ref})}>{item.open_label}</button>)}
      </div>}
    {activitySource&&<dl className="activity-source-facts">
      {activitySource.fields.map(field=><div key={field.label}>
        <dt>{field.label}</dt><dd>{field.text}</dd>
      </div>)}
    </dl>}
    {panel.tile_summary&&<dl className="activity-source-facts">
      {panel.tile_summary.fields.map(field=><div key={field.label}>
        <dt>{field.label}</dt><dd>{field.text}</dd>
      </div>)}
    </dl>}
    {panel.publication_assays&&<div className="activity-destinations" role="group" aria-label="Assays in this activity reading">
      {panel.publication_assays.length===0&&<p className="quiet">This activity reading has no retained assay link.</p>}
      {panel.publication_assays.map(assay=>assay.state==='available'?
        <button key={assay.ref} data-item-ref={assay.ref} data-reading-control="publication_assay" disabled={busy}
          onClick={()=>void act('publication_assay',{item_ref:assay.ref})}>{assay.label}</button>:
        <p key={assay.ref} className="quiet">{assay.label} · {assay.state==='not_saved'?'Detail outside the saved reading':assay.state==='ambiguous'?'Ambiguous retained context':'Detail unavailable in the retained activity'}</p>)}
    </div>}
    {panel.can_open_assay_molecule&&<button className="specific-action" data-reading-control="assay_molecule"
      disabled={busy} onClick={()=>void act('assay_molecule')}>Open retained molecule Card</button>}
    {panel.knowledge_comparison&&<ComparisonCaptures comparison={panel.knowledge_comparison}/>}
    {foldDetails?
      <details className="activity-details" data-reading-disclosure="activity_details">
        <summary data-reading-control="activity_details">
          {compactActivity?'Activity details':'Original details'} ({panel.count} {panel.count===1?'item':'items'})
        </summary>
        {content}
      </details>:content}
    {foldHistory&&!!panel.trail?.length&&<details className="activity-history" data-reading-disclosure="activity_history">
      <summary data-reading-control="activity_history">Reading history</summary>
      {trail}
    </details>}
  </article>;
}

function ComparisonCaptures({comparison}:{comparison:CardComparison}){
  const label=(pin:string)=>pin.split('@')[0].replace(/^sabueso:protein:/,'');
  return <section aria-label="Compared Card captures">
    <dl className="activity-source-facts">
      <div><dt>First capture</dt><dd>{label(comparison.first)}</dd></div>
      <div><dt>Second capture</dt><dd>{label(comparison.second)}</dd></div>
      <div><dt>Comparison rule</dt><dd>{comparison.rule}</dd></div>
    </dl>
    <details className="original-reference" data-reading-disclosure="comparison_inputs">
      <summary data-reading-control="comparison_inputs">Exact capture pins</summary>
      <p>First capture <code>{comparison.first}</code></p>
      <p>Second capture <code>{comparison.second}</code></p>
    </details>
  </section>;
}
function Orientation(){
  const {panel}=useSession();
  return <article className="reading orientation" aria-label="Reading context">
    <h2>Current scope</h2><p>{panel.profile.replaceAll('_',' ')} · {panel.mode==='saved'?'original saved context':'captured Card context'}</p>
    <h3>Molecular representation</h3><MolecularSummary/>
    {panel.saved_file&&<p>Last saved reading: <strong>{panel.saved_file}</strong></p>}
    <details className="reading-help"><summary>Reading help</summary>
      <p>Choose a topic, open an item, or inspect the statements behind it. Back returns to your previous reading.</p>
      <p>These views read retained knowledge. Opening a topic does not refresh sources.</p>
      <p>Missing or unqueried information does not establish a negative scientific result.</p>
    </details>
  </article>;
}
function MolecularSummary(){const model=useContext(MolecularContext);return model?<><p>Initial model input: {model.initial_file_name}{model.initial_entry_name&&<> · {model.initial_entry_name}</>}</p><p>Correspondence with this Card: not established.</p>{model.status==='closed'&&<p>Model runtime closed. Reopen initial model starts a fresh view from the captured input; camera, selection and scene are not restored.</p>}{model.error&&<p role="alert">Molecular preview unavailable: {model.error}</p>}</>:<p>No molecular model is linked in this application session. Your Card remains fully readable.</p>;}
function MolecularView({standalone=false}:{standalone?:boolean}){
  const model=useContext(MolecularContext);
  return <section className="molecular-panel">
    <div className="molecular-caption">
      <strong>Experimental molecular preview</strong>
      {!standalone&&<span>Correspondence with the current Card: not established.</span>}
      {model&&<span>{model.initial_file_name}{model.initial_entry_name&&<> · {model.initial_entry_name}</>} · {Array.isArray(model.active_selection_indices)?model.active_selection_indices.length+' selected atoms':'Selection not reported'}</span>}
      {standalone&&model?.error&&<span role="alert">{model.error}</span>}
    </div>
    {model?.client_url?<iframe title="Live local molecular model" data-testid="molecular-frame" allow="xr-spatial-tracking" src={model.client_url}/>:
      (!standalone||!model?.error)&&<p>{model?.status==='closed'?'Model runtime closed. Use Reopen initial model to start a fresh view.':model?.status==='opening'?'Opening the captured initial model…':'Molecular preview unavailable.'}</p>}
  </section>;
}
function MolecularControls({model,busy,action}:{model:Molecular|null;busy:boolean;action:(reopen?:boolean)=>Promise<void>}){
  return <>
    {model?.can_close&&<button disabled={busy} onClick={()=>void action()}>Close model</button>}
    {model?.can_reopen&&<button disabled={busy} title="Start a fresh view of the captured initial input; no camera, selection or scene recovery" onClick={()=>void action(true)}>Reopen initial model</button>}
  </>;
}
function ReferenceReading(){
  const session=useContext(ReferenceContext);
  if(!session)return null;
  const {panel,busy,act}=session;
  const sources=panel.topics.find(topic=>topic.name==='sources');
  return <div className="reference-panel" aria-label="Reference panel">
    <nav className="reference-actions" aria-label="Reference navigation">
      <button disabled={busy||!panel.can_back} onClick={()=>void act('back')}>Reference Back</button>
      {sources&&<button disabled={busy} onClick={()=>void act('topic',{topic:'sources'})}>Reference sources</button>}
      {panel.deck_context&&<button disabled={busy} onClick={()=>void act('deck')}>Reference Deck</button>}
      {panel.workspace==='deck'&&<button disabled={busy} onClick={()=>void act('metadata')}>Reference Deck metadata</button>}
    </nav>
    <Context.Provider value={session}><Reading/></Context.Provider>
  </div>;
}
const components={reading:Reading,orientation:Orientation,molecular:()=> <MolecularView/>,reference:ReferenceReading};
const tabComponents={reference:()=> <span className="reference-tab">Reference</span>};

function addReference(api:DockviewApi){
  if(api.getPanel('reference'))return;
  const reading=api.getPanel('reading');
  const anchor=reading??api.getPanel('orientation')??api.getPanel('molecular');
  api.addPanel({id:'reference',component:'reference',title:'Reference',tabComponent:'reference',renderer:'always',
    ...(anchor?{position:{referencePanel:anchor,direction:'right'}}:{})});
}
function Workspace({panel,busy,act,queryBusy,queryRecord,position,deckPicker,reference,manageReference,molecular,molecularBusy,molecularAction,presentation,saveLayout,notice}:{panel:Panel;busy:boolean;act:Session['act'];queryBusy:boolean;queryRecord:Session['queryRecord'];position:ReadingPositionMemory;deckPicker:DeckComparisonPicker|null;reference:Session|null;manageReference:(name:'pin'|'close')=>Promise<void>;molecular:Molecular|null;molecularBusy:boolean;molecularAction:(reopen?:boolean)=>Promise<void>;presentation:Presentation;saveLayout:(layout:SerializedDockview)=>Promise<void>;notice:(message:string)=>void}){
  const dock=useRef<DockviewApi|null>(null);
  const dockElement=useRef<HTMLDivElement>(null);
  const layoutFrame=useRef(0);
  const [normalLayout,setNormalLayout]=useState<SerializedDockview|null>(null);
  const comparing=normalLayout!==null;
  const hasReference=!!reference;
  useEffect(()=>{
    const api=dock.current;
    if(!api)return;
    if(hasReference)addReference(api);
    else if(normalLayout){
      switchLayout(api,withoutReference(normalLayout));
      setNormalLayout(null);
    }else{
      const view=api.getPanel('reference');
      if(view)api.removePanel(view);
    }
  },[hasReference,normalLayout]);
  useEffect(()=>()=>cancelAnimationFrame(layoutFrame.current),[]);

  function switchLayout(api:DockviewApi,layout:SerializedDockview){
    const focus=document.activeElement;
    const panes=Array.from(dockElement.current!.querySelectorAll<HTMLElement>('[data-reading-pane]'), element=>({
      element, top:element.scrollTop, left:element.scrollLeft, view:element.dataset.viewRef,
    }));
    cancelAnimationFrame(layoutFrame.current);
    api.fromJSON(layout,{reuseExistingPanels:true});
    // Let the retained panels resize before restoring their scroll offsets.
    layoutFrame.current=requestAnimationFrame(()=>{
      for(const {element,top,left,view} of panes){
        if(element.isConnected&&element.dataset.viewRef===view)element.scrollTo(left,top);
      }
      if(document.activeElement===document.body&&focus instanceof HTMLElement&&focus.isConnected&&focus.getClientRects().length){
        focus.focus({preventScroll:true});
      }
    });
  }
  function toggleComparison(){
    const api=dock.current;
    if(!api)return;
    if(normalLayout){
      switchLayout(api,normalLayout);
      setNormalLayout(null);
      return;
    }
    if(!api.getPanel('reading')||!api.getPanel('reference')){
      notice('Reset layout to show Knowledge and Reference before comparing.');
      return;
    }
    const current=api.toJSON();
    switchLayout(api,comparisonLayout(current));
    setNormalLayout(current);
  }
  function ready(event:DockviewReadyEvent,restore=true){dock.current=event.api;
    if(restore&&presentation.layout){const state=presentation.layout.workspace;
      if(state.panels.molecular&&!molecular?.client_url)notice('The saved layout needs a molecular panel that is unavailable. Opened the default reading layout; no model was loaded.');
      else try{event.api.fromJSON(state);if(reference)addReference(event.api);notice('Presentation layout restored. Knowledge and model state are opened separately.');return;}catch{event.api.clear();notice('The saved presentation could not be restored. Opened the default layout.');}}
    else if(restore&&presentation.error)notice('Saved presentation unavailable: '+presentation.error+' Opened the default layout.');
    event.api.addPanel({id:'reading',component:'reading',title:'Knowledge',renderer:'always'});
    if(molecular?.client_url){event.api.addPanel({id:'molecular',component:'molecular',title:'Molecular model',renderer:'always',position:{referencePanel:'reading',direction:'left'},initialWidth:470});event.api.addPanel({id:'orientation',component:'orientation',title:'Context',position:{referencePanel:'reading',direction:'below'},initialHeight:210});}
    else if(reference)event.api.addPanel({id:'orientation',component:'orientation',title:'Context',position:{referencePanel:'reading',direction:'below'},initialHeight:170});
    else event.api.addPanel({id:'orientation',component:'orientation',title:'Context',position:{referencePanel:'reading',direction:'right'},initialWidth:300});
    if(reference)addReference(event.api);}
  function floating(){const a=dock.current;if(!a)return;const p=a.getPanel('reading')??a.addPanel({id:'reading',component:'reading',title:'Knowledge',renderer:'always'});a.addFloatingGroup(p,{width:720,height:550,position:{left:90,top:90}});}
  function showModel(){const a=dock.current;if(!a||!molecular?.client_url)return;let p=a.getPanel('molecular');if(!p){p=a.addPanel({id:'molecular',component:'molecular',title:'Molecular model',renderer:'always',position:{referencePanel:'reading',direction:'left'},initialWidth:470});const r=a.getPanel('reading'),c=a.getPanel('orientation');if(r&&c)c.api.moveTo({group:r.api.group,position:'bottom'});}p.api.setActive();}
  function floatModel(){showModel();const a=dock.current,p=a?.getPanel('molecular');if(a&&p)a.addFloatingGroup(p,{width:720,height:580,position:{left:45,top:45}});}
  function floatReference(){const a=dock.current,p=a?.getPanel('reference');if(a&&p)a.addFloatingGroup(p,{width:650,height:520,position:{left:100,top:90}});}
  function reset(){const a=dock.current;if(!a)return;const m=a.getPanel('molecular');if(m){const root=a.addGroup({direction:'left'});m.api.moveTo({group:root,position:'center'});const r=a.getPanel('reading')??a.addPanel({id:'reading',component:'reading',title:'Knowledge',renderer:'always'});r.api.moveTo({group:m.api.group,position:'right'});const c=a.getPanel('orientation')??a.addPanel({id:'orientation',component:'orientation',title:'Context'});c.api.moveTo({group:r.api.group,position:'bottom'});a.getPanel('reference')?.api.moveTo({group:r.api.group,position:'right'});}else{a.clear();ready({api:a} as DockviewReadyEvent,false);}}

  return <MolecularContext.Provider value={molecular}><Context.Provider value={{panel,busy,act,queryBusy,queryRecord,position,deckPicker}}><ReferenceContext.Provider value={reference}>
    <div className="workspace-tools">
      <span>{comparing?'Side-by-side readings':'Arrange your workspace'}</span>
      <button disabled={busy} title={comparing?'Save the usual workspace arrangement':'Save the workspace arrangement'}
        onClick={()=>{if(dock.current)void saveLayout(withoutReference(normalLayout??dock.current.toJSON()));}}>Save layout</button>
      {molecular?.client_url&&<>
        <button disabled={comparing} onClick={showModel}>Show model</button>
        <button disabled={comparing||molecularBusy} onClick={floatModel}>Float model</button>
      </>}
      <MolecularControls model={molecular} busy={molecularBusy} action={molecularAction}/>
      <button disabled={comparing} onClick={floating}>Float reading</button>
      <button disabled={comparing} onClick={reset}>Reset layout</button>
      <button disabled={busy||(panel.indexed&&!panel.can_pin_reference)} title="Keep a reference for this session" onClick={()=>void manageReference('pin')}>{reference?'Replace reference with current reading':'Pin as reference'}</button>
      {reference&&<>
        <button onClick={toggleComparison}>{comparing?'Exit comparison':'Compare readings'}</button>
        <button disabled={comparing} onClick={floatReference}>Float reference</button>
        <button disabled={busy} onClick={()=>void manageReference('close')}>Close reference</button>
      </>}
    </div>
    <div ref={dockElement} className="dockview-theme-light dock"><DockviewReact theme={themeLight} components={components} tabComponents={tabComponents} disableDnd={comparing} onReady={ready}/></div>
  </ReferenceContext.Provider></Context.Provider></MolecularContext.Provider>;
}
function ResolutionReport({result,busy,choose}:{result:Resolution;busy:boolean;choose:(ref:string)=>Promise<void>}){
  return <section className="resolution-report" aria-label="Source query result"><strong>{result.status.replaceAll('_',' ')}</strong> · {result.query}
    {(result as Resolution&{mode?:string}).mode==='saved'&&<p className="quiet">Original saved source-query report. No source was queried by reopening it.</p>}{result.entity_ref&&<p>{result.entity_ref}</p>}
    {!result.has_card&&<p>{result.kind==='pdb'&&result.status==='resolved'?'This is a PDB structure record. Choose a source-declared protein below to query its Card.':'This query did not produce a Card. Any reading below is the previous retained context.'}</p>}
    {result.status==='obsolete'&&<p>This terminology record is obsolete. A declared replacement or consideration can be queried separately; the original term and its meaning are not rewritten.</p>}
    {result.status==='ambiguous'&&<p>No candidate has been selected. A follow-up starts a separate source query and keeps this original ambiguity report. It does not merge candidates or settle their identity.</p>}
    {!!result.choices.length&&<div className="source-choices" aria-label="Explicit source follow-up queries">{result.choices.slice(0,32).map(item=><div className="source-choice" key={item.ref}>
      <strong>{result.choice_details?.[item.ref]?.title??'Source-declared follow-up'}</strong>
      {result.choice_details?.[item.ref]?.context.map((text,index)=><p key={index}>{text}</p>)}
      <button disabled={busy} onClick={()=>void choose(item.ref)}>Query {item.entity_ref}</button>
    </div>)}</div>}
    {result.choices.length>32&&<p>Showing the first 32 supported follow-up queries. The complete original report below retains all candidates and their bases.</p>}
    {result.source_access?.outcome_counts&&<p className="source-outcomes" aria-label="Original source access outcomes">Source access: {Object.entries(result.source_access.outcome_counts).slice(0,8).map(([outcome,count])=>`${outcome.replaceAll('_',' ')}: ${count}`).join(' · ')}. Access observations; coverage and quality retain scientific scope.</p>}
    {!!result.source_access?.rows.length&&<details className="source-access"><summary>Observed source access ({result.source_access.count})</summary><p>{result.source_access.scope}. These are the original query observations, including after reopening; browsing makes no source request.</p><ul>{result.source_access.rows.map((row,index)=><li key={index}><strong>{row.source}</strong>: {row.outcome} · {row.operation} · {row.access} · version {row.source_version}</li>)}</ul>{result.source_access.count>16&&<p>Showing the first 16 observations. All retained records remain in the complete original report below.</p>}</details>}
    <details><summary>Original resolution, source decisions and acquisition trace</summary><pre>{result.original_text}</pre></details>
  </section>;
}
function App(){
  const [panel,setPanel]=useState<Panel|null>(null),[ready,setReady]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState('Opening your workspace…'),[query,setQuery]=useState('');
  const [deckComparison,setDeckComparison]=useState<{viewRef:string;first:DeckChoice|null}|null>(null);
  const file=useRef<HTMLInputElement>(null);
  const fileSelection=useRef<{mode:FileMode;origin:HTMLElement|null}>({mode:'card',origin:null});
  const replacingReading=useRef(false);
  const fileOpenLimits=useRef<FileOpenLimits|null>(null);
  const [position]=useState(()=>new ReadingPositionMemory());
  const [reference,setReference]=useState<Panel|null>(null);
  const [referencePosition]=useState(()=>new ReadingPositionMemory());
  const referenceUpdate=useRef(0);
  const drawingEpoch=useRef(0);
  function showPanel(next:Panel|null,intent:ReadingIntent='reset',origin?:Element|null){
    if(intent==='reset')drawingEpoch.current++;
    setDeckComparison(current=>intent!=='reset'&&next?.can_compare&&current?.viewRef===next.view_ref?current:null);
    position.prepare(next,intent,origin);
    setPanel(next?.drawing||next?.linked_drawing ? {...next,drawingEpoch:drawingEpoch.current} : next);
  }
  function showReference(next:Panel|null,intent:ReadingIntent='reset',origin?:Element|null){
    referenceUpdate.current++;
    referencePosition.prepare(next,intent,origin);
    setReference(next);
  }
  const [molecular,setMolecular]=useState<Molecular|null>(null),[molecularBusy,setMolecularBusy]=useState(false);
  const [job,setJob]=useState<QueryJob|null>(null),attemptedJobs=useRef(new Set<string>());
  const [workspaceSaved,setWorkspaceSaved]=useState<string|null>(null);
  const [workspaceState,setWorkspaceState]=useState<WorkspaceState|null>(null);
  const [recovery,setRecovery]=useState<Recovery|null>(null);
  const [readingOpening,setReadingOpening]=useState<ReadingOpening|null>(null);
  async function api(path:string,body?:unknown){const result=await request(path,body);if(result.workspace_state)setWorkspaceState(result.workspace_state);if(result.recovery)setRecovery(result.recovery);return result;}
  const guard=useWorkspaceGuard(api,result=>applyWorkspace(result,'stay'));
  const [savingWorkspace,setSavingWorkspace]=useState(false);
  const {message:saveProgress,cancelRef:saveCancelRef}=useWorkspaceSaveProgress(savingWorkspace,request);
  const queryActive=!!job?.worker_running||job?.state==='running';
  const queryWatch=!!job&&(job.worker_running||job.state==='running'||job.state==='ready');
  const [presentation,setPresentation]=useState<Presentation>({layout:null,error:null});
  const [resolution,setResolution]=useState<Resolution|null>(null),[entryKind,setEntryKind]=useState('uniprot'),[proteinSource,setProteinSource]=useState('identity'),[identifier,setIdentifier]=useState(''),[entryOpen,setEntryOpen]=useState(false),[canReturnQuery,setCanReturnQuery]=useState(false);
  useEffect(()=>{let active=true;async function start(){try{
    const token=new URLSearchParams(location.hash.slice(1)).get('token');history.replaceState(null,'',location.pathname);
    if(token)await api('/auth',{token});
    const result=await api('/api/panel');if(active){fileOpenLimits.current=result.file_open_limits;setPresentation(result.presentation??{layout:null,error:null});setJob(result.query_job??null);applyWorkspace(result);showReference(result.reference??null);setReady(true);
      if(result.reading_open)void adoptInitialReading(result.reading_open,result.linked_sketcher_notice);
      else setMessage(result.linked_sketcher_notice??(!result.panel&&result.molecular
        ?result.molecular.error?'Error opening the molecular preview.':'Opened local molecular preview.'
        :'Ready to explore retained knowledge.'));
    }
  }catch(error){if(active)setMessage(String(error));}}void start();return()=>{active=false;};},[]);
  useEffect(()=>{if(!molecular||molecularBusy)return;let stopped=false,pending=false;const poll=async()=>{if(pending||stopped)return;pending=true;try{const result=await api('/api/molecular');if(!stopped)setMolecular(result.molecular);}catch{}finally{pending=false;}};const timer=setInterval(()=>void poll(),1000);return()=>{stopped=true;clearInterval(timer);};},[!!molecular,molecularBusy]);
  useEffect(()=>{
    if(!recovery||busy)return;
    let active=true;
    let timer:ReturnType<typeof setTimeout>;
    async function poll(){
      try{const result=await request('/api/recovery');if(active)setRecovery(result.recovery);}
      catch{/* The normal service status handles disconnection. */}
      finally{if(active)timer=setTimeout(()=>void poll(),1000);}
    }
    timer=setTimeout(()=>void poll(),1000);
    return()=>{active=false;clearTimeout(timer);};
  },[!!recovery,busy]);
  async function molecularAction(reopen=false){if(!molecular||molecularBusy)return;setMolecularBusy(true);try{const result=await api(reopen?'/api/molecular-reopen':'/api/molecular-close',{lifecycle_revision:molecular.lifecycle_revision});setMolecular(result.molecular);setMessage(result.molecular.error??(reopen?'Initial model reopened as a fresh view. Camera, selection and scene were not restored.':'Model runtime closed. Your retained Knowledge remains available.'));}catch(error){setMessage(String(error));}finally{setMolecularBusy(false);}}
  function applyReading(result:any,intent:ReadingIntent='reset',origin?:Element|null){setWorkspaceState(result.workspace_state??null);showPanel(result.panel,intent,origin);setMolecular(result.molecular??null);setResolution(result.resolution??null);setCanReturnQuery(result.can_return_query??false);}
  function applyWorkspace(result:any,intent:ReadingIntent='reset',origin?:Element|null){
    applyReading(result,intent,origin);
    setWorkspaceSaved(result.workspace_saved_file??null);
  }
  useEffect(()=>{if(!job||!queryWatch)return;let stopped=false,pending=false;
    async function poll(){if(pending||stopped)return;pending=true;try{const response=await api('/api/query');const current:QueryJob|null=response.query_job;if(!current||stopped)return;setJob(current);
      if(current.state==='ready'&&!guard.isActive()&&!replacingReading.current&&!attemptedJobs.current.has(current.ref)){attemptedJobs.current.add(current.ref);
        try{const result=await api('/api/query-open',{job_ref:current.ref,revision:current.original_revision,resolution_revision:current.original_resolution_revision});if(!stopped){applyReading(result);setJob(result.query_job);setEntryOpen(false);setMessage(result.resolution?.has_card?'Card acquired. Further browsing reads this capture without refreshing sources.':'Source query finished. Inspect its original outcome.');}}
        catch{if(!stopped)setMessage('Source result ready. Your reading changed; choose Open result when you want to inspect it.');}}
      else if(current.state==='failed'&&!replacingReading.current&&!stopped)setMessage(current.error??'Source query failed. Your previous reading remains available.');
    }catch(error){if(!stopped)setMessage(String(error));}finally{pending=false;}}
    const timer=setInterval(()=>void poll(),500);void poll();return()=>{stopped=true;clearInterval(timer);};
  },[job?.ref,queryWatch]);
  async function cancelQuery(){if(!job)return;try{const result=await api('/api/query-cancel',{job_ref:job.ref});setJob(result.query_job);setMessage(result.query_job.worker_running?'Result discarded. An active source request may finish; browsing remains available.':'Query result discarded.');}catch(error){setMessage(String(error));}}
  async function openQueryResult(){if(!job||busy)return;const origin=document.activeElement;position.captureCurrent();setBusy(true);try{const result=await api('/api/query-open',{job_ref:job.ref,revision:panel?.revision??'',resolution_revision:resolution?.revision??''});applyReading(result,'reset',origin);setJob(result.query_job);setEntryOpen(false);setMessage('Opened the retained source result. No new source query was made.');}catch(error){setMessage(String(error));}finally{setBusy(false);}}
  async function saveWorkspace(){if(busy||savingWorkspace||!workspaceState?.can_save)return;setSavingWorkspace(true);
    try{
      const result=await request('/api/workspace-save-background',{
        revision:workspaceState.reading_revision,resolution_revision:workspaceState.resolution_revision,state_ref:workspaceState.state_ref,
      });
      if(result.cancelled){setMessage('Workspace save cancelled. Your current reading remains available.');return;}
      setWorkspaceSaved(result.workspace_saved_file);
      setWorkspaceState(current=>current&&current.state_ref===result.saved_workspace_revision?{...current,status:'saved'}:current);
      setMessage('Workspace saved: original readings, Card/Deck navigation and source-query history at the start of saving. Pending queries, layout and molecular scene are separate.');
    }catch(error){setMessage(String(error));}finally{setSavingWorkspace(false);}}
  async function cancelWorkspaceSave(){
    if(!saveCancelRef)return;
    try{await request('/api/workspace-save-cancel',{ref:saveCancelRef});}catch(error){setMessage(String(error));}
  }
  async function saveLayout(workspace:SerializedDockview){if(busy)return;setBusy(true);try{const result=await api('/api/layout',{format:'sabueso.presentation_layout@1',renderer:'dockview@8.9.0',workspace});setPresentation(result);setMessage('Presentation layout saved. This does not save Knowledge, query history or the molecular scene.');}catch(error){setMessage(String(error));}finally{setBusy(false);}}
  async function actReference(name:string,extra:Record<string,unknown>={}){
    if(busy||!panel||(!reference&&name!=='pin'))return;
    const update=referenceUpdate.current, origin=document.activeElement;
    referencePosition.captureCurrent();
    setBusy(true);
    if(name==='pin')setMessage('Opening the reference reading…');
    const body=name==='pin'
      ? {name,revision:panel.revision,reference_revision:reference?.revision??''}
      : {name,revision:reference!.revision,...extra};
    try{
      const result=await api('/api/reference',body);
      if(update!==referenceUpdate.current)return;
      const intent=name==='pin'?'reset':['back','back_to','deck'].includes(name)?'return':'visit';
      showReference(result.reference,intent,origin);
      if(name==='pin')setMessage('Reference pinned for this session.');
      else if(name==='close')setMessage('Reference closed.');
    }catch(error){setMessage(String(error));}finally{setBusy(false);}
  }
  const [indexedPending,setIndexedPending]=useState(false);
  async function cancelIndexed(){if(!panel||!indexedPending)return;try{await api('/api/cancel-indexed',{revision:panel.revision});}catch(error){setMessage(String(error));}}
  async function act(name:string,extra:Record<string,unknown>={}){if(!panel||busy)return;const origin=document.activeElement;position.captureCurrent();setBusy(true);setIndexedPending(!!panel.indexed);setMessage(panel.indexed?'Verifying the requested reading…':'Opening the requested reading…');
    try{const result=await api('/api/action',{name,revision:panel.revision,...extra});if(result.indexed_cancelled){setMessage('Indexed navigation cancelled.');return;}showPanel(result.panel,['back','back_to','deck'].includes(name)?'return':name==='save'?'stay':'visit',origin);setMolecular(result.molecular??null);setResolution(result.resolution??null);setCanReturnQuery(result.can_return_query??false);setMessage(name==='save'?(panel.workspace==='deck'?'Deck reading saved: original members, metadata, selection and Back history. Layout, source queries and molecular scene are not included.':panel.deck_context!==undefined?'Card reading and captured Cards saved. Deck membership, selection and layout are not saved in this file.':'Reading saved. Reopen it to inspect the original capture.'):'Ready.');}
    catch(error){setMessage(String(error));try{const current=await api('/api/panel');showPanel(current.panel,'stay');setResolution(current.resolution??null);setCanReturnQuery(current.can_return_query??false);}catch{setMessage('The reading service is unavailable. Reopen the application to continue.');}}
    finally{setIndexedPending(false);setBusy(false);}}
  const deckPicker:DeckComparisonPicker|null=panel?.can_compare&&deckComparison?.viewRef===panel.view_ref?{
    first:deckComparison.first,
    choose:item=>{
      if(!item.comparison_candidate)return;
      const first=deckComparison.first;
      if(!first||item.ref===first.ref){
        setDeckComparison({...deckComparison,first:first?null:{ref:item.ref,label:item.label,kind:item.kind,display_label:item.display_label}});
      }else if(item.label!==first.label){
        void act('compare_cards',{first_ref:first.ref,second_ref:item.ref});
      }
    },
  }:null;
  function chooseFile(mode:FileMode,origin:HTMLElement){
    const input=file.current;
    if(!input)return;
    fileSelection.current={mode,origin};
    input.accept=fileFilters[mode];
    input.click();
  }
  async function replaceReading(origin:HTMLElement|null,receive:(state:WorkspaceState,release:()=>void)=>Promise<any>,opening:string,success:string,{reopening=false,intent='reset'}:{reopening?:boolean;intent?:ReadingIntent}={}){
    if(replacingReading.current)return;
    replacingReading.current=true;position.captureCurrent();setBusy(true);
    let opened=false,exclusive=true;
    try{
      const state=await guard.confirmReplacement(reopening);
      if(!state){setMessage(`${reopening?'Reopening':'Opening'} cancelled. Your current reading remains available.`);return;}
      setMessage(opening);
      const result=await receive(state,()=>{exclusive=false;setBusy(false);});
      if(result===null){setMessage('Opening cancelled.');return;}
      opened=true;
      if(intent!=='reset')drawingEpoch.current++;
      showReference(null);applyWorkspace(result,intent,origin);setMessage(success);
    }catch(error){setMessage(String(error));}
    finally{
      replacingReading.current=false;if(exclusive)setBusy(false);
      if(!opened&&origin?.isConnected)requestAnimationFrame(()=>{
        if(document.activeElement===document.body||document.activeElement===origin)origin.focus({preventScroll:true});
      });
    }
  }
  async function adoptInitialReading(initial:ReadingOpening,notice:string|null){
    replacingReading.current=true;
    setMessage('Opening the original reading…');
    try{
      const result=await finishReadingOpening(initial);
      if(result===null){setMessage('Opening cancelled.');return;}
      showReference(null);
      applyWorkspace(result);
      setMessage(notice??'Original reading opened. Choose where to explore.');
    }catch(error){setMessage(String(error));}
    finally{replacingReading.current=false;}
  }
  async function finishReadingOpening(initial:ReadingOpening){
    let progress:ReadingOpening|null=initial;
    const ref=initial.ref;
    setReadingOpening(initial);
    try{
      while(progress?.ref===ref && progress.state!=='finished'){
        await new Promise(resolve=>setTimeout(resolve,200));
        progress=(await request('/api/reading-open')).reading_open;
        if(progress?.ref===ref)setReadingOpening(progress);
      }
      return progress?.ref===ref ? await api('/api/reading-open-finish',{ref}) : null;
    }catch(error){
      // A failed acknowledgement or poll must release any still-owned job.
      try{await request('/api/reading-open-cancel',{ref});}catch{}
      throw error;
    }finally{setReadingOpening(null);}
  }
  async function cancelReadingOpening(){
    if(readingOpening?.state!=='working')return;
    try{await request('/api/reading-open-cancel',{ref:readingOpening.ref});}
    catch(error){setMessage(String(error));}
  }
  function openFile(selected:File){
    const {mode,origin}=fileSelection.current;
    const limit=fileOpenLimits.current?.[mode];
    if(limit!==undefined&&selected.size>limit){setMessage(`Error: This input exceeds the ${limit/1024**2} MiB opening limit.`);return;}
    const label=mode==='deck'?'Deck':mode==='reading'?'Original reading':'Card';
    return replaceReading(origin,async(state,release)=>{
      const endpoint=mode==='reading'?'reading-open':mode;
      const response=await workspaceOperation(async()=>readResponse(await fetch(`/api/${endpoint}`,{
        method:'POST',credentials:'same-origin',
        headers:{
          'Content-Type':'application/json',
          'X-Sabueso-Revision':state.reading_revision,
          'X-Sabueso-Resolution':state.resolution_revision,
          'X-Sabueso-Workspace':state.state_ref,
        },
        body:selected,
      })));
      if(mode!=='reading')return response;
      release();
      return finishReadingOpening(response.reading_open);
    },`Opening ${label.toLowerCase()}…`,`${label} opened. Choose where to explore.`);
  }
  function reopenWorkspace(origin:HTMLElement){
    const savedFile=workspaceSaved;
    if(!savedFile)return;
    return replaceReading(origin,state=>api('/api/workspace-reopen',{
      revision:state.reading_revision,resolution_revision:state.resolution_revision,saved_file:savedFile,
    }),'Reopening the original workspace…','Original workspace reopened. No sources queried; layout and molecular model are separate.',{reopening:true});
  }
  function openRecovery(origin:HTMLElement){
    return replaceReading(origin,state=>api('/api/recovery-open',{
      revision:state.reading_revision,resolution_revision:state.resolution_revision,state_ref:state.state_ref,
    }),'Opening the verified recovery checkpoint…','Workspace recovered. Use Save workspace to keep a portable file.');
  }
  async function discardRecovery(){
    setBusy(true);
    try{await api('/api/recovery-discard',{});setMessage('Recovery checkpoint discarded.');}
    catch(error){setMessage(String(error));}
    finally{setBusy(false);}
  }
  function reopenSaved(origin:HTMLElement){
    if(!panel?.saved_file)return;
    const revision=panel.revision;
    return replaceReading(origin,state=>{
      if(state.reading_revision!==revision)throw new Error('The reading changed. Choose Reopen saved again.');
      return api('/api/action',{name:'reopen',revision});
    },'Reopening the saved reading…','Original saved reading reopened.',{reopening:true,intent:'visit'});
  }
  async function acquire(choice_ref?:string){if(!ready||busy||queryActive)return;setBusy(true);setMessage('Starting the requested public-source query…');
    try{const revisions={revision:panel?.revision??'',resolution_revision:resolution?.revision??''};
      const result=await api(choice_ref?'/api/query-choice':'/api/query-start',choice_ref?{...revisions,choice_ref}:{...revisions,kind:entryKind,query:identifier,...(entryKind==='uniprot'?{protein_source:proteinSource}:{})});
      setJob(result.query_job);setEntryOpen(false);setMessage('Querying sources in the background. Your current reading remains available.');
    }catch(error){setMessage(String(error));}finally{setBusy(false);}}
  async function queryRecord(item_ref:string){if(!ready||busy||queryActive||!panel)return;setBusy(true);
    try{const result=await api('/api/query-link',{item_ref,revision:panel.revision,resolution_revision:resolution?.revision??''});setJob(result.query_job);setEntryOpen(false);setMessage('Querying the referenced source record as a new capture. This original reading remains available; no identity is merged.');}
    catch(error){setMessage(String(error));}finally{setBusy(false);}}
  async function returnQuery(){if(busy)return;setBusy(true);try{const result=await api('/api/resolve-back',{revision:panel?.revision??'',resolution_revision:resolution?.revision??''});if(!result.panel)showReference(null);showPanel(result.panel);setMolecular(result.molecular??null);setResolution(result.resolution);setCanReturnQuery(result.can_return_query);setMessage('Returned to the exact retained query and reading. No source was queried.');}catch(error){setMessage(String(error));}finally{setBusy(false);}}
  const entry=<form className="entry-form" aria-label="Query public sources" onSubmit={e=>{e.preventDefault();void acquire();}}>
    <label htmlFor="entry-kind">Start from</label><select id="entry-kind" value={entryKind} disabled={busy||queryActive} onChange={e=>setEntryKind(e.target.value)}><option value="uniprot">UniProt accession</option><option value="pdb">PDB entry</option><option value="smiles">SMILES</option><option value="disease">Disease identifier</option></select>
    <label htmlFor="entry-query">{entryKind==='smiles'?'Public molecular structure (SMILES)':'Identifier'}</label><input id="entry-query" maxLength={8192} value={identifier} disabled={busy||queryActive} onChange={e=>setIdentifier(e.target.value)} placeholder={{uniprot:'P52270',pdb:'1TCD',smiles:'CCO',disease:'MONDO:0014221'}[entryKind]}/>
    {entryKind==='uniprot'&&<><label htmlFor="protein-source">Query scope</label><select id="protein-source" value={proteinSource} disabled={busy||queryActive} onChange={e=>setProteinSource(e.target.value)}><option value="identity">Identity and UniProt annotations</option><option value="interpro">Also ask InterPro for source-mapped sites</option><option value="alphafold">Also ask AlphaFold DB for predicted-model records</option></select><p className="quiet">{proteinSource==='identity'?'No additional source requested.':proteinSource==='interpro'?'Queries UniProt and the InterPro site-residue endpoint for this protein. Positions are as stated by InterPro; no alignment or 3D correspondence is inferred.':'Queries UniProt and the AlphaFold prediction API for this protein. Model records are predictions; coordinates are not downloaded or displayed automatically.'} A new capture opens when ready; Return to previous query restores your original reading.</p></>}
    <button className="primary" disabled={!ready||busy||queryActive||!identifier.trim()}>Query public sources</button>
    <p className="quiet">{entryKind==='smiles'?'The entered SMILES is sent to PubChem for source-stated identity. UniChem expansion is disabled for this initial query.':entryKind==='disease'?'The disease identifier is sent to MONDO. Disease-name search is not offered yet.':entryKind==='pdb'?'The entry identifier is sent to RCSB PDB. Related proteins are offered for a separate query.':'The accession is sent to UniProt.'} Uses identity@1 with only the additional protein source explicitly selected above. Browsing never refreshes sources.</p>
  </form>;
  return <><header>
    <div className="brand"><span className="brand-mark">S</span><div><h1>Sabueso</h1><p>Molecular knowledge explorer</p></div></div>
    {canReturnQuery&&<button disabled={busy} onClick={()=>void returnQuery()}>Return to previous query</button>}
    <button disabled={!ready||busy} aria-expanded={!!(panel||molecular)&&entryOpen} onClick={()=>setEntryOpen(!entryOpen)}>
      {(panel||molecular)&&entryOpen?'Hide source query':'New source query'}
    </button>
    <button disabled={!ready||busy||!!readingOpening||savingWorkspace} onClick={event=>chooseFile('card',event.currentTarget)}>Open Card…</button>
    <button disabled={!ready||busy||!!readingOpening||savingWorkspace} onClick={event=>chooseFile('deck',event.currentTarget)}>Open Deck…</button>
    <button disabled={!ready||busy||!!readingOpening||savingWorkspace} onClick={event=>chooseFile('reading',event.currentTarget)}>Open reading…</button>
    <button disabled={!ready||busy||!!readingOpening||savingWorkspace||!workspaceState?.can_save} aria-describedby={workspaceState?.save_blocked?'workspace-save-state':undefined} onClick={()=>void saveWorkspace()}>Save workspace</button>
    {saveCancelRef&&<button onClick={()=>void cancelWorkspaceSave()}>Cancel workspace save</button>}
    {workspaceSaved&&<button disabled={busy||!!readingOpening||savingWorkspace} onClick={event=>void reopenWorkspace(event.currentTarget)}>Reopen workspace</button>}
    <input ref={file} type="file" hidden onChange={event=>{
      const selected=event.currentTarget.files?.[0];
      event.currentTarget.value='';
      if(selected)void openFile(selected);
    }}/>
    {indexedPending&&<button onClick={()=>void cancelIndexed()}>Cancel indexed navigation</button>}
  </header>
    <div role="status" className={!saveProgress&&message.startsWith('Error')?'status error':'status'} aria-live="polite">{saveProgress??message}</div>
    <WorkspaceSaveStatus state={workspaceState}/>{guard.dialog}
    {recovery&&(recovery.status!=='idle'||workspaceState?.status==='unsaved')&&<section className="query-progress" aria-label="Workspace recovery" data-recovery-state={recovery.status}>
      <div><strong role="status">{recoveryMessages[recovery.status]}</strong>{recovery.error&&<span role="alert">{recovery.error}</span>}</div>
      {recovery.status==='offered'&&<>
        <button disabled={busy||savingWorkspace||!!readingOpening} onClick={event=>void openRecovery(event.currentTarget)}>Recover workspace</button>
        <button disabled={busy||savingWorkspace||!!readingOpening} onClick={()=>void discardRecovery()}>Discard checkpoint</button>
      </>}
    </section>}
    {readingOpening&&<section className="query-progress" aria-label="Original reading opening"><div aria-live="polite">
      <strong>{readingOpening.state==='discarded'?'Opening cancelled. Verification is finishing.':openingMessages[readingOpening.phase]}</strong>
    </div>{readingOpening.state==='working'&&<button onClick={()=>void cancelReadingOpening()}>Cancel opening</button>}</section>}
    {job&&job.state!=='opened'&&<section className="query-progress" aria-label="Source query progress"><div><strong>{job.state==='running'?'Querying public sources':job.state==='ready'?'Source result ready':job.state==='cancelled'?'Result discarded':'Source query failed'}</strong><span>{job.query}{job.protein_source&&job.protein_source!=='identity'?` · additional source: ${job.protein_source}`:''}</span><span>{job.worker_running?'A provider request is still running. Your current reading remains available.':job.state==='ready'?'Ready to open the retained answer.':job.error??'No pending result will replace your reading.'}</span></div>
      {(job.state==='running'||job.state==='ready')&&<button onClick={()=>void cancelQuery()}>Cancel query</button>}{job.state==='ready'&&<button disabled={busy} onClick={()=>void openQueryResult()}>Open result</button>}</section>}
    {entryOpen&&(panel||molecular)&&<section className="query-drawer">{entry}</section>}{resolution&&<ResolutionReport result={resolution} busy={busy||queryActive} choose={ref=>acquire(ref)}/>}
    {!panel&&molecular?<main className="standalone-model">
      <MolecularContext.Provider value={molecular}>
        <nav className="workspace-tools" aria-label="Molecular preview">
          <MolecularControls model={molecular} busy={molecularBusy} action={molecularAction}/>
        </nav>
        <MolecularView standalone/>
      </MolecularContext.Provider>
    </main>:!panel?<main className="welcome"><div className="eyebrow">Start an exploration</div><h2>What would you like to learn?</h2>
      <p>Choose an identifier to query public sources, or open a local Card or Deck to explore retained knowledge.</p>{entry}
      <button className="primary" disabled={!ready||busy||!!readingOpening||savingWorkspace} onClick={event=>chooseFile('card',event.currentTarget)}>Open a Card JSON file</button><p className="quiet">Opening files and browsing topics makes no source queries. No account required.</p></main>:
    <main className={panel.workspace==='tile'?'application tile-application':'application'}>{panel.workspace!=='tile'&&<aside><div className="eyebrow">{panel.profile.replaceAll('_',' ')} knowledge</div><h2>{panel.workspace==='deck'?'Choose a member':'Choose a topic'}</h2>
      {!panel.pdb_entry_open&&<form onSubmit={e=>{e.preventDefault();void act('search',{text:query});}}><label htmlFor="search">{panel.workspace==='deck'?'Filter member identifiers or natures':'Search retained content'}</label><div className="search"><input id="search" maxLength={512} value={query} onChange={e=>setQuery(e.target.value)} placeholder="A name, annotation, or term"/><button disabled={busy||!query.trim()}>Search</button></div></form>}
      <nav className="topics" aria-label="Card topics">{panel.workspace==='deck'&&!panel.pdb_entry_open&&<><button onClick={()=>void act('metadata')} disabled={busy}>Original membership and metadata</button><button onClick={()=>void act('sort',{column:'label',descending:false})} disabled={busy}>Order by identifier</button><button onClick={()=>void act('sort',{column:'kind',descending:false})} disabled={busy}>Order by nature</button><button onClick={()=>void act('sort',{column:'label',descending:true})} disabled={busy}>Reverse identifier order</button></>}{panel.topics.map(topic=><button key={topic.name} disabled={busy} onClick={()=>void act('topic',{topic:topic.name})} data-topic={topic.name}>
        <strong>{topic.name.replaceAll('_',' ')}</strong><span>{topic.description}</span>{topic.availability==='not_saved'&&<em>Not saved in this original reading</em>}</button>)}</nav></aside>}
      <section className="main-reading" aria-label="Knowledge workspace"><nav className="actions" aria-label="Reading navigation"><button disabled={busy||!panel.can_back} onClick={()=>void act('back')}>Back</button><button disabled={busy} onClick={()=>void act('overview')}>Overview</button><span/>{panel.deck_context!==undefined&&<button disabled={busy} onClick={()=>void act('deck')}>Return to Deck</button>}
        {panel.can_compare&&<button disabled={busy} aria-pressed={!!deckPicker}
          onClick={()=>setDeckComparison(deckPicker?null:{viewRef:panel.view_ref,first:null})}>{deckPicker?'Cancel Card comparison':'Compare captured Cards'}</button>}
        {panel.can_save_deck_journey&&<button disabled={busy||!!readingOpening||savingWorkspace} onClick={()=>void act('save_deck_journey')}>Save Deck journey</button>}
        {panel.workspace!=='tile'&&<><button disabled={busy||!!readingOpening||savingWorkspace||!panel.can_save} onClick={()=>void act('save')}>{panel.workspace==='deck'?'Save Deck reading':'Save reading'}</button><button disabled={busy||!!readingOpening||savingWorkspace||!panel.saved_file} onClick={event=>void reopenSaved(event.currentTarget)}>Reopen saved</button></>}</nav>
        {deckPicker&&<p className="quiet" aria-live="polite">{deckPicker.first
          ?`First capture: ${deckPicker.first.display_label??deckPicker.first.label} · ${deckPicker.first.kind}. Choose a different captured protein Card.`
          :'Choose the first captured protein Card.'}</p>}
        <Workspace panel={panel} busy={busy} act={act} position={position} queryBusy={queryActive} queryRecord={queryRecord} deckPicker={deckPicker}
          reference={reference&&{panel:reference,busy,act:actReference,position:referencePosition,reference:true,queryBusy:queryActive,queryRecord}}
          manageReference={actReference} molecular={molecular} molecularBusy={molecularBusy} molecularAction={molecularAction} presentation={presentation} saveLayout={saveLayout} notice={setMessage}/></section>
      <div id={linkedPreviewHost}/>
    </main>}</>;
}
createRoot(document.getElementById('root')!).render(<App/>);
