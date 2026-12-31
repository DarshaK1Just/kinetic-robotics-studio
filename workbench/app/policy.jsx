'use client';
import { useState } from 'react';

const width = 9,
  height = 6,
  start = width * (height - 1),
  goal = 8;
const normal = [10, 11, 13, 14, 16, 22, 24, 25, 28, 34, 37, 38, 39, 41];
const alternate = [3, 5, 10, 13, 15, 20, 23, 28, 30, 31, 34, 39, 43];
const moves = [
  [1, 0],
  [0, -1],
  [-1, 0],
  [0, 1],
];
const ascii = ['→', '↑', '←', '↓'];
const best = (values) => values.indexOf(Math.max(...values));
function step(s, a, map) {
  const [dx, dy] = moves[a],
    x = (s % width) + dx,
    y = Math.floor(s / width) + dy;
  const next = y * width + x;
  const collision = x < 0 || x >= width || y < 0 || y >= height || map.includes(next);
  return [collision ? s : next, collision ? -4 : next === goal ? 20 : -1, collision];
}
function run(q, map) {
  let s = start,
    collisions = 0,
    score = 0;
  const path = [s];
  for (let i = 0; i < 54 && s !== goal; i++) {
    const [next, reward, hit] = step(s, q ? best(q[s]) : 0, map);
    collisions += Number(hit);
    score += reward;
    s = next;
    path.push(s);
  }
  return { path, collisions, score, success: s === goal };
}
function train(map) {
  const q = Array.from({ length: width * height }, () => [0, 0, 0, 0]);
  let seed = 3489;
  const random = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  for (let episode = 0; episode < 480; episode++) {
    let s = start;
    const exploration = Math.max(0.05, 0.9 - episode / 450);
    for (let i = 0; i < 120 && s !== goal; i++) {
      const a = random() < exploration ? Math.floor(random() * 4) : best(q[s]);
      const [next, reward] = step(s, a, map);
      q[s][a] += 0.28 * (reward + 0.95 * Math.max(...q[next]) - q[s][a]);
      s = next;
    }
  }
  return q;
}
export default function LearningLab() {
  const [q, setQ] = useState(null),
    [changed, setChanged] = useState(false),
    [cursor, setCursor] = useState(0);
  const map = changed ? alternate : normal,
    result = run(q, map);
  return (
    <div className="panel policy">
      <div>
        <h2>Learn a warehouse route</h2>
        <p>
          Train a tabular policy for 480 episodes, replay it on the training map, then switch layouts to test
          what the robot actually learned.
        </p>
        <button
          className="primary"
          onClick={() => {
            setQ(train(map));
            setCursor(0);
          }}
        >
          Train policy
        </button>
        <label className="fault">
          <input
            type="checkbox"
            checked={changed}
            onChange={(e) => {
              setChanged(e.target.checked);
              setCursor(0);
            }}
          />{' '}
          Change aisle layout
        </label>
        <label>
          Replay step
          <input
            type="range"
            min="0"
            max={result.path.length - 1}
            value={cursor}
            onChange={(e) => setCursor(Number(e.target.value))}
          />
        </label>
        <p>
          <strong>{result.success ? 'Goal reached' : 'Goal missed'}</strong> · {result.collisions} collisions
          · reward {result.score}
        </p>
      </div>
      <div className="policyView">
        <div className="policyGrid">
          {Array.from({ length: 54 }, (_, i) => (
            <div
              key={i}
              className={
                map.includes(i)
                  ? 'block'
                  : i === result.path[cursor]
                    ? 'unit'
                    : i === goal
                      ? 'goal'
                      : result.path.slice(0, cursor + 1).includes(i)
                        ? 'visited'
                        : ''
              }
            >
              {q && !map.includes(i) && i !== goal ? ascii[best(q[i])] : i === goal ? 'Dock' : ''}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
