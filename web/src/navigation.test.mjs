import test from 'node:test';
import assert from 'node:assert/strict';
import { angleDelta, blocked, distanceToSegmentSquared, findRoute, findSafePoint, htmlToWorld,
  moveWithCollisions, navigationConfig, roomAt, segmentClear, styleIndex, worldToHtml } from './navigation.js';

function fixture(colliders = []) {
  return navigationConfig({ units: { meters_per_foot: .25 },
    styles: [{ id: 'one', index: 0 }, { id: 'two', index: 1 }, { id: 'three', index: 2 }],
    navigation: { frame: 'html_feet', camera: { eye: 5.4, collision_radius: .75 },
      bounds: [-20, 20, -20, 20], colliders,
      rooms: [{ id: 'living', label: 'Living', footprints: [[-10, 0, -5, 5]] },
        { id: 'hall', label: 'Hall', footprints: [[0, 10, -5, 0], [0, 10, 0, 5]] }] } });
}
const wall = { bounds: [0, .1, -3, 3], style_mask: 7, source_index: 0 };

test('camera-only axis conversion is reversible and uses supplied authoritative units', () => {
  assert.deepEqual(htmlToWorld([4, 6, 8], .25), [2, 1.5, -1]);
  assert.deepEqual(worldToHtml([2, 1.5, -1], .25), [4, 6, 8]);
});

test('missing units, unclassified masks and invalid bounds fail closed', () => {
  assert.throws(() => navigationConfig({ navigation: {} }), /units\/frame/);
  assert.throws(() => fixture([{ ...wall, style_mask: 0 }]), /style mask/);
  assert.throws(() => fixture([{ ...wall, bounds: [1, 0, 0, 2] }]), /rectangle/);
  assert.throws(() => styleIndex(fixture(), 'missing'), /Unknown staging/);
  assert.equal(styleIndex(fixture(), 'two'), 1);
});

test('source rectangular radius and strict boundary behavior are unchanged', () => {
  const nav = fixture([wall]);
  assert.equal(blocked(-.74, 0, nav, 0), true);
  assert.equal(blocked(-.75, 0, nav, 0), false);
  assert.equal(blocked(-1, 0, nav, 0), false);
  assert.equal(blocked(-21, 0, nav, 0), true);
});

test('wall A and variant furniture collision masks select exact original styles', () => {
  const nav = fixture([{ ...wall, style_mask: 1 }, { bounds: [5, 6, -3, 3], style_mask: 2, source_index: 1 }]);
  assert.equal(blocked(0, 0, nav, 0), true);
  assert.equal(blocked(0, 0, nav, 1), false);
  assert.equal(blocked(5, 0, nav, 1), true);
  assert.equal(blocked(5, 0, nav, 2), false);
});

test('large movement cannot tunnel through a thin wall and still slides along it', () => {
  const nav = fixture([wall]);
  const result = moveWithCollisions({ x: -2, z: -1 }, 5, 1, nav, 0);
  assert.ok(result.x <= -.75);
  assert.ok(Math.abs(result.z) < 1e-9);
  assert.equal(blocked(result.x, result.z, nav, 0), false);
});

test('dynamic leaf collision follows its current segment and thickness', () => {
  const nav = fixture();
  const closed = [{ a: [0, -2], b: [0, 2], halfThickness: .05 }];
  const open = [{ a: [0, -2], b: [4, -2], halfThickness: .05 }];
  assert.equal(blocked(.79, 0, nav, 0, closed), true);
  assert.equal(blocked(.81, 0, nav, 0, closed), false);
  assert.equal(blocked(0, 0, nav, 0, open), false);
  assert.equal(distanceToSegmentSquared(3, 0, [0, 0], [0, 0]), 9);
});

test('a leaf closing onto a player permits escape but never deeper penetration', () => {
  const nav = fixture(), door = [{ a: [0, -2], b: [0, 2], halfThickness: .05 }];
  const escape = moveWithCollisions({ x: .2, z: 0 }, 1, 0, nav, 0, door);
  assert.ok(escape.x > 1);
  const deeper = moveWithCollisions({ x: .2, z: 0 }, -.4, 0, nav, 0, door);
  assert.equal(deeper.x, .2);
  const entering = moveWithCollisions({ x: 1, z: 0 }, -2, 0, nav, 0, door);
  assert.ok(entering.x >= .8 - 1e-9);
  const staticNav = fixture([{ bounds: [.5, .6, -3, 3], style_mask: 7 }]);
  assert.equal(moveWithCollisions({ x: .2, z: 0 }, 1, 0, staticNav, 0, door).x, .2);
});

test('room matching includes the recorded hall extension, with stable outside state', () => {
  const rooms = fixture().rooms;
  assert.equal(roomAt({ x: 5, z: -2 }, rooms).id, 'hall');
  assert.equal(roomAt({ x: 5, z: 2 }, rooms).id, 'hall');
  assert.equal(roomAt({ x: 15, z: 15 }, rooms).id, 'outside');
});

test('blocked camera destinations relocate to free space within the selected room', () => {
  const nav = fixture([wall]), footprint = [[-5, -.8, -2, 2]];
  const result = findSafePoint({ x: 0, z: 0 }, nav, 0, [], footprint);
  assert.ok(result.x <= -.8);
  assert.equal(blocked(result.x, result.z, nav, 0), false);
  assert.equal(findSafePoint({ x: 0, z: 0 }, fixture([{ bounds: [-20, 20, -20, 20], style_mask: 7 }]), 0), null);
});

test('room routes go around source obstacles and never shortcut through walls', () => {
  const nav = fixture([wall]), start = { x: -3, z: 0 }, goal = { x: 3, z: 0 };
  assert.equal(segmentClear(start, goal, nav, 0), false);
  const route = findRoute(start, goal, nav, 0);
  assert.ok(route && route.length >= 3);
  assert.deepEqual(route[0], start); assert.deepEqual(route.at(-1), goal);
  for (let i = 1; i < route.length; i++) assert.equal(segmentClear(route[i - 1], route[i], nav, 0), true);
});

test('analytic route segments cannot tunnel through tiny corners and preserve boundary tangency', () => {
  const nav = fixture([wall]);
  assert.equal(segmentClear({ x: -2, z: 0 }, { x: 2, z: 0 }, nav, 0), false);
  assert.equal(segmentClear({ x: -.75, z: -5 }, { x: -.75, z: 5 }, nav, 0), true);
  assert.equal(segmentClear({ x: -.749, z: -5 }, { x: -.749, z: 5 }, nav, 0), false);
});

test('analytic route segment checks intersecting and parallel moving door capsules', () => {
  const nav = fixture(), doors = [{ a: [0, -2], b: [0, 2], halfThickness: .05 }];
  assert.equal(segmentClear({ x: -4, z: 0 }, { x: 4, z: 0 }, nav, 0, doors), false);
  assert.equal(segmentClear({ x: .79, z: -5 }, { x: .79, z: 5 }, nav, 0, doors), false);
  assert.equal(segmentClear({ x: .81, z: -5 }, { x: .81, z: 5 }, nav, 0, doors), true);
});

test('no route is returned through a closed doorway or beyond the search budget', () => {
  const nav = fixture([{ ...wall, bounds: [0, .1, -20, 20] }]);
  assert.equal(findRoute({ x: -3, z: 0 }, { x: 3, z: 0 }, nav, 0, [], 500), null);
});

test('orientation transitions follow the shorter arc across the yaw wrap', () => {
  assert.ok(Math.abs(angleDelta(Math.PI - .1, -Math.PI + .1) - .2) < 1e-12);
});
