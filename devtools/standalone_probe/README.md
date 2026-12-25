# Standalone host experiment

Development-only work for [Sabueso #154](https://github.com/uibcdf/sabueso/issues/154),
coordinated with [MolSysViewer #276](https://github.com/uibcdf/molsysviewer/issues/276)
and [#368](https://github.com/uibcdf/molsysviewer/issues/368). This is not an
application release, supported consumer API, installer or final researcher UX.
Do not expose its services to a network or package its automation features.

The same React/TypeScript/Dockview build and separately running Python service
are used by thin Qt, Electron and Tauri windows. Python owns the original Card,
native exploration results and saved reading. The molecular iframe is the
provider's unmodified experimental `RemoteSessionService(render_on="client")`
client, with one public `molsysviewer.viewer.View` and its existing binary channel. No Mol*
scene, molecular parser or scientific protocol is reimplemented here. The
preview provider surface still needs owner acceptance before production use.

## Inputs and real checks

`prepare.py --output <new-directory>` creates an offline public TcTIM/1TCD
cohort using the existing structural-context example. It copies source notices,
checks the existing declared correspondence, verifies atom ordering through
MolSysMT and records input hashes. Water or coordinate-only groups acquire no
protein identity. This bounded source mapping does not establish arbitrary
structure correspondence. It creates no SourceAssertion or Evidence.

The shared `run_host.mjs` journey checks an actual drawn molecular model,
original source navigation and exact Back, native saved/reopened reading,
source annotation to molecular selection and actual molecular pointer picking
back to its captured context. It exercises twenty float/dock/hide/show cycles,
camera/selection and iframe lifetime, one keyboard layout action, an independent
View whose close preserves the first, and refusal of stale source mapping after
replacing/reindexing the model. Input and probe hashes are checked again afterward.
`--quick-calibration` runs zero repetition cycles and cannot qualify the twenty-cycle
check. Layout JSON length records serialization only; saved layout restoration,
separate native windows and application crash/restart recovery are not tested.

Qt and Electron use the same small renderer CDP adapter; full browser-context
automation was not supported by Qt. Tauri uses the optional embedded WebDriver
plugin for observation, a fixed all-frame browser diagnostic script, and XTest
input on the experiment's private Xvfb display. Its embedded driver's scripted
pointer events are not used as native picking evidence. This adds different
automation overhead; journey wall times are not a host-performance ranking.
The observer never fabricates molecular events or changes provider scene state.

All hosts record the browser-reported WebGL renderer and WebGPU adapter availability
without enabling experimental WebGPU flags. Browser support does not mean the
consumed MolSysViewer/Mol* uses WebGPU. Canvas checks and screenshots are separate
from hardware acceleration, native platform qualification or human acceptance.
Qt additionally captures its actual QWidget composition: a CDP screenshot alone
does not prove final Qt composition. Tauri's browser diagnostic samples pixels
until the first nonuniform draw, then stops pixel readbacks.
WebKitGTK can return fixed renderer/vendor labels; they do not identify hardware.

## Graphics profiles and synthetic scale controls

`--graphics-profile software` preserves the original experiment's default.
`default` clears the listed software/driver overrides in the owned child and
leaves renderer selection to the host. `angle-vulkan` explicitly requests
Chromium's ANGLE/Vulkan path with CPU window composition and an NVIDIA driver
filter, for Qt/Electron only. These are requests, not hardware certificates;
none enables unsafe WebGPU flags. Xvfb itself retains its separate software
setup. No desktop, driver, AppArmor or system setting is changed.

`--graphics-only` loads a tiny WebGL2 triangle instead of the scientific backend.
It records a different diagnostic kind and cannot qualify a molecular journey.
`--scale-only --scale-copies 16 --scale-structures 32` loads a synthetic cohort
through public MolSysMT and Viewer APIs. Allowed copy counts are 1/4/16 and
structure counts 1/8/32. The copies overlap and the conformations are identical:
there is no physical assembly or molecular-dynamics claim. Original Card/input
bytes remain fixed and the previous Card-to-scene correspondence is refused.
The original source/picking/save/return journey is a separate scope.

Scale preparation uses a single Python worker. A task-local observer wraps only
the owned channel's public `send` method, forwards messages/buffers unchanged and
counts the actual buffers against their `structural_arrays` descriptors. This
measures the API boundary, not network/GPU bytes or end-to-end zero-copy.
Public `movie.capture_baseline_async()` and `movie.seek_async()` provide the
primary-canvas draw barrier, including seeks to the last structure and back.
The frame-change callback alone is an authority-state notification. Draw-ack
round trips are not FPS, GPU execution time or physical display presentation.
The control also attempts local float/dock actions while the scale request is
pending; their recorded time includes automation overhead.

Wrap a trial with `gpu_observer.py --output <fresh-json> -- <command>`, inside
`run_bounded.py`. It matches NVIDIA graphics contexts only to discovered command
descendants using PID and creation time, refreshing the tree around queries.
Unmatched contexts are unattributed; they do not prove foreign activity. GPU
context presence alone does not establish which device rendered WebGL.
The observer stops only its own command tree above 2048 MB of summed per-GPU
framebuffer usage reported by `nvidia-smi pmon`, below a 20% selected-GPU memory
reserve, above 80 Celsius, or when observation fails. These are sampled controls,
not enforced reservations. CLI columns are specific to the observed driver;
this is not a general resource-management service. A lowered
`--framebuffer-stop-mb 1` is available only as a small safety-control experiment.
`pmon`'s reported MB are retained without guessing a byte conversion; the device
query's memory columns report MiB. Older exploratory @1 GPU records used a
misleading `_mib` key for the same raw `pmon` values and are not converted or
rewritten. Whole-device temperature/power remains unattributed on a shared host.

## Controlled development execution

Use the repository's shared Python 3.14 editable environment, verify the three
component import paths, and read the shared-resource policy before running.
The Node project has its own exact lockfile. Build with `npm ci`,
`npm run typecheck` and `npm run build` in this directory. These are development
prerequisites, not a public Sabueso installation route.

Select a fresh owned output root outside the probe tree, then prepare the inputs
and run **one** host at a time through `run_bounded.py`. For example, from the
repository root, after defining task-specific paths:

```bash
python devtools/standalone_probe/run_bounded.py \
  --output-root "$probe_results" --cpus 4 qt-trial -- \
  node devtools/standalone_probe/run_host.mjs \
  --host qt --python "$probe_python" \
  --inputs "$probe_inputs" --output "$probe_results/qt-trial"
```

Use `--host electron` for Electron. The runner owns its Xvfb display and child
processes and expects Linux; Windows and macOS are not qualified by this tool.
The local observer samples all discovered owned descendants, limits CPU affinity
to explicit small core counts, sets native pools to one thread, lowers priority, stops
above the selected summed-RSS ceiling (4 GiB by default) or below 16 GiB host available RAM, detects owned swap,
sets an elapsed ceiling and terminates only its own processes. Check load,
memory pressure, swap activity, scheduler applicability and other jobs first.
It is an observer, **not a resource reservation or enforced memory cgroup**;
short-lived descendants and transient peaks can escape sampling. Summed RSS can
double-count shared pages; it is not PSS or unique physical memory. Never treat
these limits as permission to ignore host pressure.

For opt-in Linux process-memory detail, put `--memory-details-seconds 5` or `15`
before the trial name. The default `0` keeps detailed sampling disabled. Reports
retain PID/creation-time identities and available RSS/USS/PSS fields, without
command lines or capabilities. Unavailable fields remain null; an incomplete
total is never reported as zero or a partial sum. Roles describe reported argv:
forked Qt workers can retain zygote arguments, so those rows do not establish
actual renderer-versus-zygote ownership. The Python service combines Knowledge
and Viewer, and browser samples combine iframe content; neither is provider-heap
attribution. PSS/USS are non-atomic OS samples and exclude GPU allocations.
Keep these slower snapshots separate from the 250 ms resource guard and record
their overhead/availability rather than inferring unique whole-machine RAM.
`tests/tools/test_owned_process_memory_offline.py` protects missing-field meaning,
reused-PID exclusion, role disclosure limits and a real current-process sample.

Normal Chromium/WebKit sandbox startup is a separate gate. A sandbox failure must
be retained as a failed default-profile observation. `--lab-no-sandbox` is an
explicit option for a trusted local calibration and is never an automatic fallback
or a deployable solution. Do not change global AppArmor, namespace policy, SUID
permissions or drivers to make this experiment pass. The optional
`--system-sandbox-helper` trial uses only an already protected root-owned helper;
requesting that profile does not prove the runtime accepted it.

For Tauri, build the Rust crate using `Cargo.lock`, one compiler job, the same
resource observer and native WebKitGTK/GTK prerequisites. The `webdriver` feature
enables a loopback automation server and must stay out of any production build.
This probe's remote-origin capability grants only that development plugin.
There are no scientific Rust kernels or Python embedding through PyO3 here.
The thin host loads the exact same Python service and web workspace.

```bash
cargo build --locked --manifest-path devtools/standalone_probe/tauri/Cargo.toml \
  --features webdriver --jobs 1
```

Run with `--host tauri --tauri-binary <built-probe>`. An optional
`--tauri-native-root <owned-extracted-sysroot>` selects locally extracted native
libraries/process helpers for that child only. No system package installation or
configuration change is performed by the runner. A locally provisioned sysroot
is a development profile, not evidence for an ordinary installed Linux desktop.
In Ubuntu's WebKitGTK release build, auxiliary-process paths remain compiled-in:
`WEBKIT_EXEC_PATH` is honored only in developer-mode builds. Local extraction can
therefore compile this host while failing runtime process startup. Do not patch
the browser binary or claim successful Tauri rendering from that build alone.
Do not infer Tauri results from a plain WebKit window or mocked browser API.

## Evidence, scope and cleanup

Each fresh result directory retains an observation JSON, screenshots, host logs,
backend cohort, original saved reading and public input manifests. The resource
observer retains its log and sampled process-tree data. The private bootstrap is
mode 0600 and removed on normal/error shutdown; raw profiles, logs and backend
cohort can contain local paths or endpoint material. Review and sanitize before
sharing. The committed report contains only public/synthetic inputs and sanitized
technical facts. Optional XR rejection is recorded, never hidden by granting
unneeded XR permission. Passing selected journey checks does not suppress those
browser errors or imply product qualification.

Owner: Sabueso #154. Retain useful observations, lockfiles and the input cohort
through the first reviewed host decision; reassess after a provider/engine change.
After the last needed run, remove only owned bootstrap/profile/cache/scratch paths
and confirm no owned descendants remain. Never delete caller outputs, other
sessions, worktrees or unrelated temporary directories. `node_modules`, `dist`,
Rust targets, downloaded packages and extracted native prerequisites are disposable
only after their final verification use. Keep retained evidence outside this source
directory so its before/after hash check remains meaningful.

The original host comparison uses at most four affinity slots and 4 GiB summed
RSS. A separately requested full-code receiving profile may explicitly select
`--cpus 8 --rss-gib 10` under the maintainer's workstation budget after resource
preflight. Defaults remain two CPU slots and 4 GiB; the 16 GiB host-available
floor and owned-swap/elapsed controls remain. This profile is not a reservation,
not a change to original measurements, and not permission for automatic or
unlimited pytest parallelism.
