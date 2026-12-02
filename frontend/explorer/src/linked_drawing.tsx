import React, {useLayoutEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';

export const linkedPreviewHost = 'linked-preview-host';

export type LinkedDrawingBinding = {
  url: string;
  card_ref: string;
  snapshot_id: string;
  deck_occurrence: string;
  source_assertion_id: string;
};

export function LinkedDrawing({binding, visible, busy, openSource, returnToDeck}: {
  binding: LinkedDrawingBinding;
  visible: boolean;
  busy: boolean;
  openSource: () => void;
  returnToDeck: () => void;
}) {
  const [open, setOpen] = useState(false);
  const openButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const restoreFocus = useRef(false);
  const host = open ? document.getElementById(linkedPreviewHost) : null;
  useLayoutEffect(() => {
    if (open && visible) closeButton.current?.focus();
    if (!open && visible && restoreFocus.current) {
      restoreFocus.current = false;
      openButton.current?.focus();
    }
  }, [open, visible]);

  const reference = <button data-reading-control="drawing_source" disabled={busy} onClick={openSource}>
    Open retained 1BRS reference
  </button>;
  return <>
    <section className="ligand-drawing" hidden={!visible}>
      <h3>Interactions and prepared structure</h3>
      <p className="quiet">Prepared 1BRS subset from MolSysMT. This preview has its own 3D model.</p>
      <div className="drawing-actions">
        <button ref={openButton} data-reading-control="open_linked_preview" aria-expanded={open}
          aria-controls={open ? 'linked-preview' : undefined} onClick={() => setOpen(true)}>
          Open interaction preview
        </button>
        {!open && reference}
      </div>
    </section>
    {host && createPortal(<section id="linked-preview" className="linked-preview" hidden={!visible}
      aria-label="1BRS interaction preview">
      <div className="linked-preview-actions">
        <button ref={closeButton} onClick={() => {
          restoreFocus.current = true;
          setOpen(false);
        }}>Close interaction preview</button>
        {reference}
        <button data-reading-control="return_to_deck" disabled={busy} onClick={returnToDeck}>Return to Deck</button>
      </div>
      <div className="linked-drawing">
        <iframe title="Linked interaction and structure" src={binding.url}/>
      </div>
    </section>, host)}
  </>;
}
