import React, {useState} from 'react';

export type LinkedDrawingBinding = {
  url: string;
  card_ref: string;
  snapshot_id: string;
  deck_occurrence: string;
  source_assertion_id: string;
};

export function LinkedDrawing({binding, visible, busy, openSource}: {
  binding: LinkedDrawingBinding;
  visible: boolean;
  busy: boolean;
  openSource: () => void;
}) {
  const [open, setOpen] = useState(false);
  return <section className="ligand-drawing linked-drawing" hidden={!visible}>
    <h3>Interactions and prepared structure</h3>
    <p className="quiet">Prepared 1BRS subset from MolSysMT. This preview has its own 3D model.</p>
    <div className="drawing-actions">
      <button aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? 'Close interaction preview' : 'Open interaction preview'}
      </button>
      <button data-reading-control="drawing_source" disabled={busy} onClick={openSource}>
        Open retained 1BRS reference
      </button>
    </div>
    {open && <iframe title="Linked interaction and structure" src={binding.url}/>}
  </section>;
}
