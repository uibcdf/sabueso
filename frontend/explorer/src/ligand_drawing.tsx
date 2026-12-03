import {useEffect, useId, useLayoutEffect, useRef, useState} from 'react';

import {announceSketcherSelection} from './sketcher_announcements';

type DrawingDocument = {provider: {name: string; version: string}};

export type Drawing = {
  module_url: string;
  document: DrawingDocument | null;
  card_ref: string;
  snapshot_id: string;
  deck_occurrence: string | null;
  source_assertion_id: string;
  preparation?: {error: string | null};
};

type Request = (path: string, body?: unknown) => Promise<PreparationJob>;
type PreparationJob = {
  job_ref: string;
  state: 'running' | 'ready' | 'failed' | 'cancelled';
  code: string | null;
  message: string | null;
  document: DrawingDocument | null;
  request?: unknown;
  result?: unknown;
};
type PreparationRun = {path: string | null; cancelled: boolean; applying: boolean};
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
  createMolecularInspector?(host: HTMLElement, view: MolecularView, options: {
    search: boolean;
    announceSelection: (message: string) => boolean;
  }): {dispose(): void};
  receiveMolecularPreparation?(result: unknown, request: unknown): {document: DrawingDocument};
};

function DrawingPreparation({revision, busy, request, apply}: {
  revision: string;
  busy: boolean;
  request: Request;
  apply: (job: PreparationJob, requested: unknown) => Promise<{status: string} | undefined>;
}) {
  const active = useRef<PreparationRun | null>(null);
  const readingBusy = useRef(busy);
  readingBusy.current = busy;
  const [status, setStatus] = useState<{state: string; message: string} | null>(null);
  const running = status?.state === 'running' || status?.state === 'cancelling';

  function stop(run: PreparationRun) {
    run.cancelled = true;
    if (run.path) void request(run.path + '/cancel', {}).catch(() => {
      // The status check or retirement of this reading settles the local attempt.
    });
  }
  useEffect(() => () => {
    const run = active.current;
    active.current = null;
    if (run) stop(run);
  }, []);

  async function prepare() {
    if (active.current) return;
    const run: PreparationRun = {path: null, cancelled: false, applying: false};
    active.current = run;
    setStatus({state: 'running', message: 'Preparing the retained drawing…'});
    try {
      const started = await request('/api/sketcher/prepare', {revision});
      run.path = '/api/sketcher/prepare/' + started.job_ref;
      if (active.current !== run || run.cancelled) stop(run);
      while (active.current === run) {
        const job = await request(run.path);
        if (active.current !== run) return;
        if (job.state === 'running' || (job.state === 'ready' && readingBusy.current && !run.cancelled)) {
          await new Promise(resolve => setTimeout(resolve, 150));
          continue;
        }
        if (run.cancelled || job.state === 'cancelled') {
          setStatus({state: 'cancelled', message: 'Drawing preparation cancelled.'});
        } else if (job.state === 'failed') {
          const code = job.code?.startsWith('MSS-RDKIT-') ? ` (${job.code})` : '';
          setStatus({state: 'failed', message: (job.message ?? 'Drawing preparation failed.') + code});
        } else {
          run.applying = true;
          const accepted = await apply(job, started.request);
          if (active.current !== run) return;
          if (accepted?.status !== 'accepted') throw new Error('The prepared drawing was refused.');
          setStatus({state: 'ready', message: 'Drawing prepared from the retained source.'});
        }
        return;
      }
    } catch (error) {
      if (active.current === run) {
        const message = error instanceof Error ? error.message : 'Drawing preparation failed.';
        setStatus({state: 'failed', message});
      }
    } finally {
      if (active.current === run) active.current = null;
    }
  }

  function cancel() {
    const run = active.current;
    if (!run || run.applying) return;
    stop(run);
    setStatus({state: 'cancelling', message: 'Cancelling drawing preparation…'});
  }
  return <div aria-label="Drawing preparation">
    <button disabled={busy || running} onClick={() => void prepare()}>Prepare drawing</button>
    {running && <button disabled={status?.state === 'cancelling'} onClick={cancel}>Cancel preparation</button>}
    {status && <p role="status" className="quiet" data-preparation-state={status.state}>{status.message}</p>}
  </div>;
}

export function LigandDrawing({drawing, revision, visible, busy, openSource, request}: {
  drawing: Drawing;
  revision: string;
  visible: boolean;
  busy: boolean;
  openSource: () => void;
  request: Request;
}) {
  // The host key owns this exact captured Card, Deck occurrence and document.
  const [input] = useState(drawing);
  const instanceId = useId();
  const host = useRef<HTMLDivElement>(null);
  const inspectorHost = useRef<HTMLDivElement>(null);
  const view = useRef<MolecularView | null>(null);
  const renderer = useRef<SketcherModule | null>(null);
  const [document, setDocument] = useState(input.document);
  const [status, setStatus] = useState('loading');
  const [selection, setSelection] = useState<Inspection | null>(null);
  const [inspectorAvailable, setInspectorAvailable] = useState(false);

  useEffect(() => {
    let retired = false;
    let unsubscribe: (() => void) | undefined;
    async function mount() {
      try {
        const module: SketcherModule = await import(input.module_url);
        if (retired || !host.current) return;
        if (!input.document && !module.receiveMolecularPreparation) {
          throw new Error('Request-bound preparation is unavailable.');
        }
        const current = module.createMolecularSvgView(host.current, {instanceId});
        view.current = current;
        renderer.current = module;
        setInspectorAvailable(typeof module.createMolecularInspector === 'function');
        unsubscribe = current.subscribeSelection(pick => {
          if (retired) return;
          try {
            setSelection(pick === null ? null : current.inspectSelection(pick));
          } catch {
            setSelection(null);
          }
        });
        if (input.document) {
          const result = await current.replace(input.document);
          if (!retired) setStatus(result.status);
        } else {
          setStatus('unprepared');
        }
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
      renderer.current = null;
    };
  }, [input, instanceId]);

  useLayoutEffect(() => {
    const target = inspectorHost.current;
    const current = view.current;
    const module = renderer.current;
    if (!visible || !inspectorAvailable || !target || !current || !module?.createMolecularInspector) return;
    try {
      const inspector = module.createMolecularInspector(target, current, {
        search: true,
        announceSelection: message => target.isConnected &&
          getComputedStyle(target).visibility === 'visible' && announceSketcherSelection(message),
      });
      return () => inspector.dispose();
    } catch {
      setInspectorAvailable(false);
    }
  }, [visible, inspectorAvailable]);

  const ready = status === 'accepted';
  async function apply(job: PreparationJob, requested: unknown) {
    const current = view.current;
    if (!current) return undefined;
    const candidate = input.document ? job.document : renderer.current
      ?.receiveMolecularPreparation?.(job.result, requested).document;
    if (!candidate) throw new Error('The prepared drawing was refused.');
    const result = await current.replace(candidate);
    if (view.current === current && result.status === 'accepted') {
      setDocument(candidate);
      setStatus(result.status);
    }
    return result;
  }
  return <section className="ligand-drawing" hidden={!visible} aria-label="Ligand drawing"
    data-source-assertion={input.source_assertion_id}>
    <h3>Ligand drawing</h3>
    <p className="quiet">Read-only · RCSB PDB Chemical Component Dictionary{document &&
      ` · ${document.provider.name} ${document.provider.version}`}</p>
    <div className="drawing-canvas" ref={host}/>
    <nav className="drawing-actions" aria-label="Ligand drawing controls">
      <button disabled={!ready} onClick={() => view.current?.zoomBy(1.25)}>Zoom in</button>
      <button disabled={!ready} onClick={() => view.current?.zoomBy(0.8)}>Zoom out</button>
      <button disabled={!ready} onClick={() => view.current?.fit()}>Fit drawing</button>
      <button disabled={busy || (!!input.document && !selection)} data-reading-control="drawing_source" onClick={openSource}>Open original drawing source</button>
    </nav>
    <p role="status" hidden={ready && inspectorAvailable} className="quiet drawing-selection">
      {status === 'loading' ? 'Loading the drawing tools…' : status === 'unprepared' ? 'Choose Prepare drawing to depict the retained declaration.' :
        !ready ? 'Drawing unavailable for this retained reading.' :
        selection ? `Selected ${selection.kind} ${selection.semantic.id} · drawing ${selection.depiction.id}` : 'Choose an atom or bond to inspect its source.'}
    </p>
    <div ref={inspectorHost}/>
    {visible && drawing.preparation && (drawing.preparation.error
      ? <p role="status" className="quiet" data-preparation-state="unavailable">{drawing.preparation.error}</p>
      : <DrawingPreparation key={revision} revision={revision} busy={busy || (!ready && status !== 'unprepared')}
        request={request} apply={apply}/>)}
  </section>;
}
