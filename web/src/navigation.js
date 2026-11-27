/** Original horizontal navigation in HTML feet; only camera poses convert units. */
export function htmlToWorld([x, y, z], metersPerFoot) {
  return [z * metersPerFoot, y * metersPerFoot, -x * metersPerFoot];
}

export function worldToHtml([x, y, z], metersPerFoot) {
  return [-z / metersPerFoot, y / metersPerFoot, x / metersPerFoot];
}

export function navigationConfig(metadata) {
  const nav = metadata.navigation, metersPerFoot = metadata.units?.meters_per_foot;
  if (!(metersPerFoot > 0) || nav?.frame !== 'html_feet') throw new Error('Missing authoritative navigation units/frame.');
  if (!(nav.camera?.eye > 0) || !(nav.camera?.collision_radius > 0)) throw new Error('Missing source eye height/collision radius.');
  if (!Array.isArray(nav.bounds) || nav.bounds.length !== 4 || !nav.bounds.every(Number.isFinite)) throw new Error('Missing source movement bounds.');
  if (!Array.isArray(nav.rooms) || !Array.isArray(nav.colliders)) throw new Error('Missing source rooms/colliders.');
  for (const collider of nav.colliders) {
    const b = collider.bounds;
    if (!b || b.length !== 4 || !b.every(Number.isFinite) || b[0] > b[1] || b[2] > b[3] ||
        !Number.isInteger(collider.style_mask) || collider.style_mask < 1 || collider.style_mask > 7) {
      throw new Error('Invalid source collision rectangle or style mask.');
    }
  }
  return { ...nav, metersPerFoot, styles: metadata.styles };
}

export function styleIndex(nav, value) {
  const style = nav.styles.find(item => item.id === value || item.index === value);
  if (!style) throw new Error(`Unknown staging style: ${value}`);
  return style.index;
}

export function angleDelta(from, to) {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

export function distanceToSegmentSquared(x, z, a, b) {
  const dx = b[0] - a[0], dz = b[1] - a[1], length = dx * dx + dz * dz;
  const t = length ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / length)) : 0;
  return (x - a[0] - t * dx) ** 2 + (z - a[1] - t * dz) ** 2;
}

export function blocked(x, z, nav, style, doors = []) {
  const radius = nav.camera.collision_radius, [x0, x1, z0, z1] = nav.bounds;
  if (!Number.isFinite(x) || !Number.isFinite(z) || x < x0 || x > x1 || z < z0 || z > z1) return true;
  for (const collider of nav.colliders) {
    if (!(collider.style_mask & (1 << style))) continue;
    const b = collider.bounds;
    if (x > b[0] - radius && x < b[1] + radius && z > b[2] - radius && z < b[3] + radius) return true;
  }
  for (const door of doors) {
    if (door.enabled === false) continue;
    const reach = radius + Math.max(0, door.halfThickness || 0);
    if (distanceToSegmentSquared(x, z, door.a, door.b) < reach * reach) return true;
  }
  return false;
}

export function segmentClear(start, end, nav, style, doors = []) {
  if (blocked(start.x, start.z, nav, style, doors) || blocked(end.x, end.z, nav, style, doors)) return false;
  const dx = end.x - start.x, dz = end.z - start.z, radius = nav.camera.collision_radius;
  for (const collider of nav.colliders) {
    if (!(collider.style_mask & (1 << style))) continue;
    const b = collider.bounds;
    let enter = 0, leave = 1, crosses = true;
    for (const [origin, delta, min, max] of [[start.x, dx, b[0] - radius, b[1] + radius],
      [start.z, dz, b[2] - radius, b[3] + radius]]) {
      if (Math.abs(delta) < 1e-12) {
        if (origin <= min || origin >= max) { crosses = false; break; }
      } else {
        const a = (min - origin) / delta, c = (max - origin) / delta;
        enter = Math.max(enter, Math.min(a, c)); leave = Math.min(leave, Math.max(a, c));
        if (enter >= leave) { crosses = false; break; }
      }
    }
    if (crosses && leave > 0 && enter < 1) return false;
  }
  for (const door of doors) {
    if (door.enabled === false) continue;
    const reach = radius + Math.max(0, door.halfThickness || 0);
    const sx = door.b[0] - door.a[0], sz = door.b[1] - door.a[1], determinant = dx * sz - dz * sx;
    if (Math.abs(determinant) > 1e-12) {
      const ax = door.a[0] - start.x, az = door.a[1] - start.z;
      const t = (ax * sz - az * sx) / determinant, u = (ax * dz - az * dx) / determinant;
      if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return false;
    }
    const closest = Math.min(distanceToSegmentSquared(start.x, start.z, door.a, door.b),
      distanceToSegmentSquared(end.x, end.z, door.a, door.b),
      distanceToSegmentSquared(...door.a, [start.x, start.z], [end.x, end.z]),
      distanceToSegmentSquared(...door.b, [start.x, start.z], [end.x, end.z]));
    if (closest < reach * reach) return false;
  }
  return true;
}

export function moveWithCollisions(position, dx, dz, nav, style, doors = []) {
  // Preserve the original axis-by-axis sliding, subdividing large steps so a
  // stalled frame or fast keyboard movement cannot cross a thin source wall.
  const result = { x: position.x, z: position.z };
  const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / Math.min(.2, nav.camera.collision_radius * .4)));
  const canMove = (x, z) => {
    if (blocked(x, z, nav, style)) return false; // Original static rules never relax.
    for (const door of doors) {
      if (door.enabled === false) continue;
      const reach = nav.camera.collision_radius + Math.max(0, door.halfThickness || 0);
      const next = distanceToSegmentSquared(x, z, door.a, door.b);
      if (next >= reach * reach) continue;
      const current = distanceToSegmentSquared(result.x, result.z, door.a, door.b);
      // A leaf may close onto the player. Permit escape/parallel sliding from
      // that existing overlap, while preventing motion deeper into the leaf.
      if (current >= reach * reach || next + 1e-9 < current) return false;
    }
    return true;
  };
  for (let i = 0; i < steps; i++) {
    if (canMove(result.x + dx / steps, result.z)) result.x += dx / steps;
    if (canMove(result.x, result.z + dz / steps)) result.z += dz / steps;
  }
  return result;
}

function insideFootprints(point, footprints) {
  return !footprints || footprints.some(([x0, x1, z0, z1]) =>
    point.x >= x0 && point.x <= x1 && point.z >= z0 && point.z <= z1);
}

export function roomAt(position, rooms) {
  return rooms.find(room => insideFootprints(position, room.footprints)) || { id: 'outside', label: 'Outside' };
}

export function findSafePoint(point, nav, style, doors = [], footprints = null) {
  const valid = p => insideFootprints(p, footprints) && !blocked(p.x, p.z, nav, style, doors);
  if (valid(point)) return { x: point.x, z: point.z };
  const step = .25;
  for (let ring = 1; ring <= 48; ring++) {
    const candidates = [];
    for (let n = -ring; n <= ring; n++) {
      candidates.push({ x: point.x + n * step, z: point.z - ring * step },
        { x: point.x + n * step, z: point.z + ring * step });
      if (Math.abs(n) !== ring) candidates.push({ x: point.x - ring * step, z: point.z + n * step },
        { x: point.x + ring * step, z: point.z + n * step });
    }
    candidates.sort((a, b) => Math.hypot(a.x - point.x, a.z - point.z) - Math.hypot(b.x - point.x, b.z - point.z));
    const result = candidates.find(valid);
    if (result) return result;
  }
  return null;
}

class Heap {
  items = [];
  push(value) {
    let i = this.items.push(value) - 1;
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (this.items[parent].f <= value.f) break;
      this.items[i] = this.items[parent]; i = parent;
    }
    this.items[i] = value;
  }
  pop() {
    const first = this.items[0], last = this.items.pop();
    if (this.items.length) {
      let i = 0;
      while (true) {
        let child = i * 2 + 1;
        if (child >= this.items.length) break;
        if (child + 1 < this.items.length && this.items[child + 1].f < this.items[child].f) child++;
        if (this.items[child].f >= last.f) break;
        this.items[i] = this.items[child]; i = child;
      }
      this.items[i] = last;
    }
    return first;
  }
}

export function findRoute(start, goal, nav, style, doors = [], maxExpanded = 12000) {
  // Tour routes keep a tiny additional clearance so interpolation cannot graze
  // an exact expanded-rectangle corner. Manual walking retains the source radius.
  nav = { ...nav, camera: { ...nav.camera, collision_radius: nav.camera.collision_radius + .02 } };
  if (blocked(start.x, start.z, nav, style, doors) || blocked(goal.x, goal.z, nav, style, doors)) return null;
  if (segmentClear(start, goal, nav, style, doors)) return [{ ...start }, { ...goal }];
  const step = .5, key = (x, z) => `${x},${z}`;
  const origin = { x: start.x, z: start.z, gx: 0, gz: 0, g: 0, parent: null };
  origin.f = Math.hypot(goal.x - start.x, goal.z - start.z);
  const open = new Heap(), best = new Map([[key(0, 0), 0]]);
  open.push(origin);
  const offsets = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  let expanded = 0, found = null;
  while (open.items.length && expanded++ < maxExpanded) {
    const current = open.pop();
    if (current.g !== best.get(key(current.gx, current.gz))) continue;
    if (Math.hypot(current.x - goal.x, current.z - goal.z) <= step * 1.5 && segmentClear(current, goal, nav, style, doors)) {
      found = current; break;
    }
    for (const [ox, oz] of offsets) {
      const gx = current.gx + ox, gz = current.gz + oz, id = key(gx, gz);
      const next = { x: start.x + gx * step, z: start.z + gz * step };
      const g = current.g + Math.hypot(ox, oz) * step;
      if (g >= (best.get(id) ?? Infinity) || !segmentClear(current, next, nav, style, doors)) continue;
      best.set(id, g);
      open.push({ ...next, gx, gz, g, f: g + Math.hypot(goal.x - next.x, goal.z - next.z), parent: current });
    }
  }
  if (!found) return null;
  const raw = [{ ...goal }];
  while (found) { raw.push({ x: found.x, z: found.z }); found = found.parent; }
  raw.reverse();
  const result = [raw[0]];
  let from = 0;
  while (from < raw.length - 1) {
    let to = raw.length - 1;
    while (to > from + 1 && !segmentClear(raw[from], raw[to], nav, style, doors)) to--;
    result.push(raw[to]); from = to;
  }
  return result;
}

// The same pure module is a small optional worker entry point. A long route
// search must never stall the phone's render or touch-input thread.
if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) {
  globalThis.addEventListener('message', ({ data }) => {
    const { token, start, goal, nav, style, doors } = data;
    try { globalThis.postMessage({ token, path: findRoute(start, goal, nav, style, doors) }); }
    catch { globalThis.postMessage({ token, path: null }); }
  });
}
