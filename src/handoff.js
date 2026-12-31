/* An educational event log. No network access or robot commands. */
(function () {
  'use strict';
  function initial() {
    return {
      state: 'proposed',
      moves: 0,
      received: false,
      events: [
        'The order system requested one transfer of tote T42 from packing bench A to dispatch bay B.',
      ],
    };
  }
  const labels = {
    proposed: 'Waiting for authorization',
    authorized: 'Reserved for job 018',
    released: 'Awaiting evidence',
    review: 'Human review required',
    received: 'Receipt verified',
    expired: 'Reservation expired',
  };
  const options = {
    proposed: [['approve', 'Authorize once']],
    authorized: [
      ['release', 'Simulate transfer'],
      ['expire', 'Expire reservation'],
    ],
    expired: [
      ['release', 'Try expired job'],
      ['approve', 'Renew reservation'],
    ],
    released: [
      ['confirm', 'Confirm T42 + load'],
      ['mismatch', 'Scan T43'],
      ['timeout', 'Lose scan'],
      ['retry', 'Retry job'],
    ],
    review: [
      ['retry', 'Retry job'],
      ['reconcile', 'Verify T42 in bay B'],
    ],
    received: [['retry', 'Replay job']],
  };
  function apply(job, event) {
    const record = (state, note, patch = {}) => ({
      ...job,
      ...patch,
      state,
      events: [...job.events, note],
    });
    if (event === 'retry' || (event === 'release' && job.moves)) {
      return record(
        job.state,
        'Duplicate suppressed. The transfer is already recorded. No second movement is authorized.',
      );
    }
    if (event === 'approve' && ['proposed', 'expired'].includes(job.state))
      return record(
        'authorized',
        'Site operator authorized T42 for bay B. The bay is reserved for this job only.',
      );
    if (event === 'expire' && job.state === 'authorized')
      return record('expired', 'Reservation timed out before pickup. Site approval is needed again.');
    if (event === 'release' && job.state === 'authorized')
      return record(
        'released',
        'Robot reported one release at bay B. Wait for the receiving scanner and the bay load sensor.',
        { moves: 1 },
      );
    if (event === 'timeout' && job.state === 'released')
      return record(
        'review',
        'Delivery scan missing. Hold dispatch and check the bay before any retry.',
      );
    if (event === 'mismatch' && job.state === 'released')
      return record(
        'review',
        'Scanner returned T43. Hold dispatch and reconcile both tote locations with a supervisor.',
      );
    if (event === 'confirm' && job.state === 'released')
      return record(
        'received',
        'T42 scan and bay B load sensor agree. Receipt recorded once. Carrier release is a separate approval.',
        { received: true },
      );
    if (event === 'reconcile' && job.state === 'review')
      return record(
        'received',
        'Supervisor reconciled tote locations and confirmed T42 against the bay sensor. Receipt recorded after review.',
        { received: true },
      );
    return record(job.state, 'Action denied. No valid permission or matching evidence for this step.');
  }
  const api = { initial, apply, options, labels };
  if (typeof module === 'object') module.exports = api;
  if (typeof window !== 'undefined') window.KineticHandoff = api;
})();
