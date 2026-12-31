const { test } = require('node:test');
const assert = require('node:assert/strict');
const { initial, apply } = require('../src/handoff.js');
const run = (...events) => events.reduce(apply, initial());
test('missing and expired authorizations prevent movement', () => {
  assert.equal(run('release').moves, 0);
  assert.equal(run('approve', 'expire', 'release').moves, 0);
  assert.equal(run('approve', 'expire', 'approve', 'release').moves, 1);
});
test('a retry cannot substitute for evidence, even after a reported release', () => {
  for (const fault of ['timeout', 'mismatch']) {
    const job = run('approve', 'release', fault, 'retry', 'release', 'confirm');
    assert.equal(job.state, 'review');
    assert.equal(job.moves, 1);
    assert.equal(job.received, false);
    const resolved = apply(job, 'reconcile');
    assert.equal(resolved.received, true);
    assert.equal(resolved.moves, 1);
  }
});
test('confirmed jobs do not reopen on duplicate events', () => {
  const result = run('approve', 'release', 'confirm', 'retry', 'approve', 'release');
  assert.equal(result.moves, 1);
  assert.equal(result.received, true);
  assert.equal(result.state, 'received');
});
