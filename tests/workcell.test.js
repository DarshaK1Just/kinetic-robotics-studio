const { test } = require('node:test');
const assert = require('node:assert/strict');
const { pose } = require('../src/workcell.js');
const near = (x, y) => assert.ok(Math.abs(x - y) < 1e-9, x + ' differs from ' + y);
test('tool contacts the supported load and both conveyor centres', () => {
  for (const reverse of [false, true]) {
    const from = pose(0.17, reverse),
      to = pose(0.83, reverse);
    near(from.x, reverse ? 1.65 : -1.65);
    near(to.x, -from.x);
    for (const p of [from, to]) {
      near(p.z, 1);
      near(p.box, 0.88);
      near(p.y - 0.62, p.box);
    }
    near(pose(1, reverse).x, pose(0, !reverse).x);
    near(pose(1, reverse).y, pose(0, !reverse).y);
  }
});
test('inverse kinematics closes across both trips without penetrating rollers', () => {
  for (const reverse of [false, true])
    for (let i = 0; i <= 1000; i++) {
      const p = pose(i / 1000, reverse),
        end = p.upper + p.elbow;
      const r = 1.65 * Math.cos(p.upper) + 1.55 * Math.cos(end);
      near(p.y, 1.12 + 1.65 * Math.sin(p.upper) + 1.55 * Math.sin(end));
      near(p.x, r * Math.cos(p.angle));
      near(p.z, r * Math.sin(p.angle) - 0.8);
      assert.ok(p.box >= 0.88 - 1e-9);
      if (p.gripped) near(p.y - 0.62, p.box);
      else near(p.box, 0.88);
      if (Math.abs(p.x) < 1.64) assert.ok(p.box > 1.8);
    }
});
