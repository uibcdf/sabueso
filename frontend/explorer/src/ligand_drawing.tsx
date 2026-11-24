import {useEffect, useId, useRef, useState} from 'react';

export type Drawing = {
  module_url: string;
  document: {provider: {name: string; version: string}};
  card_ref: string;
  snapshot_id: string;
  deck_occurrence: string | null;
  source_assertion_id: string;
  source_capture_sha256: string;
};

type Inspection = {kind: 'atom' | 'bond'; semantic: {id: string}; depiction: {id: string}};
type MolecularView = {
  replace(input: unknown): Promise<{status: string}>;
  subscribeSelection(listener: (pick: unknown) => void): () => void;
  inspectSelection(pick: unknown): Inspection;
  fit(): void;
  zoomBy(factor: number): void;
  dispose(): void;
};
type SketcherModule = {
  createMolecularSvgView(host: HTMLElement, options: {instanceId: string}): MolecularView;
};

export function LigandDrawing({drawing, visible, busy, openSource}: {
  drawing: Drawing;
  visible: boolean;
  busy: boolean;
  openSource: () => void;
}) {
  // The host key owns this exact captured Card, Deck occurrence and document.
  const [input] = useState(drawing);
  const instanceId = useId();
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<MolecularView | null>(null);
  const [status, setStatus] = useState('loading');
  const [selection, setSelection] = useState<Inspection | null>(null);

  useEffect(() => {
    let retired = false;
    let unsubscribe: (() => void) | undefined;
    async function mount() {
      try {
        const module: SketcherModule = await import(input.module_url);
        if (retired || !host.current) return;
        const current = module.createMolecularSvgView(host.current, {instanceId});
        view.current = current;
        unsubscribe = current.subscribeSelection(pick => {
          if (retired) return;
          try {
            setSelection(pick === null ? null : current.inspectSelection(pick));
          } catch {
            setSelection(null);
          }
        });
        const result = await current.replace(input.document);
        if (!retired) setStatus(result.status);
      } catch {
        if (!retired) setStatus('failed');
      }
    }
    void mount();
    return () => {
      retired = true;
      unsubscribe?.();
      view.current?.dispose();
      view.current = null;
    };
  }, [input, instanceId]);

  const ready = status === 'accepted';
  return <section className="ligand-drawing" hidden={!visible} aria-label="Ligand drawing"
    data-source-assertion={input.source_assertion_id}>
    <h3>Ligand drawing</h3>
    <p className="quiet">Read-only · RCSB PDB Chemical Component Dictionary · {input.document.provider.name} {input.document.provider.version}</p>
    <div className="drawing-canvas" ref={host}/>
    <nav className="drawing-actions" aria-label="Ligand drawing controls">
      <button disabled={!ready} onClick={() => view.current?.zoomBy(1.25)}>Zoom in</button>
      <button disabled={!ready} onClick={() => view.current?.zoomBy(0.8)}>Zoom out</button>
      <button disabled={!ready} onClick={() => view.current?.fit()}>Fit drawing</button>
      <button disabled={busy || !selection} data-reading-control="drawing_source" onClick={openSource}>Open original drawing source</button>
    </nav>
    <p role="status" className="quiet drawing-selection">
      {status === 'loading' ? 'Loading the retained drawing…' : !ready ? 'Drawing unavailable for this retained reading.' :
        selection ? `Selected ${selection.kind} ${selection.semantic.id} · drawing ${selection.depiction.id}` : 'Choose an atom or bond to inspect its source.'}
    </p>
  </section>;
}
