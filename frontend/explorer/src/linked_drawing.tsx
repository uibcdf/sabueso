import React, {useLayoutEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';

import {announceSketcherSelection, sketcherAnnouncement} from './sketcher_announcements';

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
  const frameRef = useRef<HTMLIFrameElement>(null);
  const restoreFocus = useRef(false);
  const host = open ? document.getElementById(linkedPreviewHost) : null;
  useLayoutEffect(() => {
    if (open && visible) closeButton.current?.focus();
    if (!open && visible && restoreFocus.current) {
      restoreFocus.current = false;
      openButton.current?.focus();
    }
  }, [open, visible]);

  useLayoutEffect(() => {
    const frame = frameRef.current;
    if (!open || !visible || !frame) return;
    const expected = new URL(binding.url, location.href).href;
    let source: Document | null = null;

    function forward(event: Event) {
      const message: unknown = (event as CustomEvent).detail;
      if (frame?.isConnected && frameRef.current === frame &&
          event.target === source && source === frame.contentDocument &&
          event.cancelable && !event.defaultPrevented && typeof message === 'string' &&
          announceSketcherSelection(message)) {
        event.preventDefault();
      }
    }

    function bind() {
      source?.removeEventListener(sketcherAnnouncement, forward);
      const current = frame?.contentDocument;
      source = current?.URL === expected ? current : null;
      source?.addEventListener(sketcherAnnouncement, forward);
    }

    frame.addEventListener('load', bind);
    bind();
    return () => {
      frame.removeEventListener('load', bind);
      source?.removeEventListener(sketcherAnnouncement, forward);
    };
  }, [binding.url, open, visible]);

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
        <iframe ref={frameRef} title="Linked interaction and structure" src={binding.url}/>
      </div>
    </section>, host)}
  </>;
}
