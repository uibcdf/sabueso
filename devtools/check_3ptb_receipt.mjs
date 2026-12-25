// Supplement the archived #390 controller, which allows a missing frame control.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// Key the expected pose position by captured input bytes, independent of file name.
const positions = new Map([
  ['sha256:586897f24800862e6a6cfc42b8f9713d25b493b13d0b2b937596be0c8eed257c', 4],
  ['sha256:c4045ce5e9abf51f1dda70307ed76b46efd6b93f62069b3109e7d58bb8d7ac16', 1],
]);

const paths = process.argv.slice(2);
assert(paths.length, 'Supply at least one Qt 3PTB receipt');
for (const path of paths) {
  const receipt = JSON.parse(readFileSync(path, 'utf8'));
  const [first, reopened, ...rejections] = receipt.qtReviews;
  assert.equal(first.session, 'open');
  assert.equal(reopened.session, 'reopen');
  const digest = first.descriptor.initial_input_digest;
  assert(positions.has(digest), 'Expected an original 3PTB input');
  assert.equal(reopened.descriptor.initial_input_digest, digest);
  assert.equal(receipt.oldIframeRemoved, true);
  assert(first.descriptor.lifecycle_revision && reopened.descriptor.lifecycle_revision);
  assert.notEqual(first.descriptor.lifecycle_revision, reopened.descriptor.lifecycle_revision);
  assert.deepEqual(receipt.errors, []);
  assert.deepEqual(receipt.cspErrors ?? [], []);

  const position = positions.get(digest);
  for (const table of [receipt.firstTable, receipt.reopenedTable]) {
    const {state} = table;
    assert.equal(state.frame, 0, 'Expected an observed frame 0');
    assert.equal(state.rows.length, 5);
    assert.equal(state.active, 'pose_1');
    assert.equal(state.position, position);
    const pose = state.rows[position - 1];
    assert.equal(pose.id, 'pose_1');
    assert.equal(pose.active, true);
    assert.equal(pose.mapped, true);
  }
  assert.deepEqual(receipt.reopenedTable.state, receipt.firstTable.state);
  for (const rejected of rejections) assert.equal(rejected.livePreviewPreserved, true);
  console.log(`${path} passed with pose_1 at position ${position} and frame 0 on both opens`);
}
