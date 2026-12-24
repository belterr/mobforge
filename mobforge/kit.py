"""Pieces for larger creatures: a tighter texture packer, painting by model position, poses solved in Python (a forward
pass over the bones and a two-bone arm that reaches for a point), and scenes with several models.

Angles here are always the ones of the rest pose. Blockbench turns x and y rotation keys, and x position keys, the other way,
and `keys` is the only place that flips them.
"""
import json, math, os, uuid

from .model import BUILD, FACES, Model
from .pose import FRAME, KEY_SIGN, Track, is_hitbox


class Packed(Model):
    """The sheet packed shelf by shelf, each block on the lowest shelf it fits. A cube without a material takes no room."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.shelves, self.drawn = [], True

    def cube(self, bone, name, frm, to, material, rotation=None):
        self.drawn = bool(material)
        return super().cube(bone, name, frm, to, material, rotation)

    def place(self, w, h):
        if not self.drawn: return 0, 0
        if any(self.shelf) or w > self.width: return super().place(w, h)      # the preview copy's extra rows, or too wide
        fits = [s for s in self.shelves if s[1] >= h and s[2] + w <= self.width]
        if fits: s = min(fits, key=lambda s: s[1])
        else:
            y = sum(s[1] for s in self.shelves)
            if y + h > self.height: raise SystemExit(f'{self.name}: texture {self.width}x{self.height} is full')
            s = [y, h, 0]; self.shelves.append(s)
        s[2] += w
        return s[2] - w, s[0]

    def bbmodel(self, image):
        out = super().bbmodel(image)
        out['textures'][0]['render_sides'] = 'front'        # as the game draws it: a plane's two faces do not flicker in Blockbench
        return out

    def get(self, name): return next(c for c in self.cubes if c['name'] == name)

    def clone(self, bone, name, frm, to, source, faces):
        """A cube that reuses the pixels of `source`: faces maps its faces to the source's."""
        s = self.get(source)
        c = {'name': name, 'bone': bone, 'from': list(frm), 'to': list(to), 'flips': {}, 'rotation': None,
             'faces': {f: (s['faces'][faces[f]] if f in faces else None) for f in FACES}}
        self.cubes.append(c); self.bones[bone]['children'].append(('cube', name))

    def mirror(self, bone):
        """Copies a bone of one side, with everything below it, to the other side of the creature: `_r` becomes `_l` and back.
        Both sides share their pixels, so paint only one, before or after this."""
        def other(name):
            if name[-2:] not in ('_r', '_l'): raise SystemExit(f'{self.name}: mirror needs names that end in _r or _l, not {name}')
            return name[:-1] + 'lr'[name[-1] == 'l']
        def twin(name, parent):
            b = self.bones[name]; (x, y, z), (rx, ry, rz) = b['origin'], b['rotation']
            self.bone(other(name), (-x, y, z), parent, (rx, -ry, -rz))
            for kind, child in list(b['children']):
                if kind == 'bone': twin(child, other(name)); continue
                c = self.get(child); (x0, y0, z0), (x1, y1, z1) = c['from'], c['to']; swap = {'east': 'west', 'west': 'east'}
                flips = {}
                for f in c['faces']: fx, fy = c['flips'].get(f, (False, False)); flips[swap.get(f, f)] = (not fx, fy)
                axis, angle = c['rotation'] or ('x', 0)
                self.cubes.append({'name': other(child), 'bone': other(name), 'from': [-x1, y0, z0], 'to': [-x0, y1, z1], 'flips': flips,
                                   'faces': {f: c['faces'][swap.get(f, f)] for f in c['faces']}, 'rotation': (axis, angle if axis == 'x' else -angle) if angle else None})
                self.bones[other(name)]['children'].append(('cube', other(child)))
        twin(bone, self.bones[bone]['parent'])

    def spot(self, c, face, x, y):
        """The model position of a face's pixel, x and y counted as seen from outside."""
        (x0, y0, z0), (x1, y1, z1) = c['from'], c['to']
        return {'north': (x1 - 1 - x, y1 - 1 - y, z0), 'south': (x0 + x, y1 - 1 - y, z1), 'east': (x1, y1 - 1 - y, z1 - 1 - x),
                'west': (x0, y1 - 1 - y, z0 + x), 'up': (x0 + x, y1, z0 + y), 'down': (x0 + x, y0, z1 - 1 - y)}[face]

    def at(self, name, fn, faces=FACES):
        """Paints a cube by model position: fn(x, y, z, face, key now) -> key, '.' for a hole, None to keep."""
        c = self.get(name)
        for face in faces:
            if not c['faces'].get(face): continue
            u0, v0, u1, v1 = c['faces'][face]; fx, fy = c['flips'].get(face, (False, False))
            for y in range(v1 - v0):
                for x in range(u1 - u0):
                    now = self.pixels[(v1 - 1 - y) if fy else (v0 + y)][(u1 - 1 - x) if fx else (u0 + x)]
                    k = fn(*self.spot(c, face, x, y), face, now)
                    if k: self.set_pixel(c, face, x, y, k)


# --- vectors, turns and poses --------------------------------------------------------------------------------------------
def add(a, b): return tuple(p + q for p, q in zip(a, b))
def sub(a, b): return tuple(p - q for p, q in zip(a, b))
def mul(a, k): return tuple(p * k for p in a)
def dot(a, b): return sum(p * q for p, q in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a): n = math.sqrt(dot(a, a)); return mul(a, 1 / n)
def lerp(a, b, k): return tuple(p + (q - p) * k for p, q in zip(a, b))
def mat(a, b): return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
def turn(m, v): return tuple(dot(r, v) for r in m)
def back(m, v): return tuple(sum(m[k][i] * v[k] for k in range(3)) for i in range(3))     # the inverse of a turn


def euler(rx, ry, rz):
    """The turn of a bone: x first, then y, then z."""
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (rx, ry, rz))
    return mat(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)), mat(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)), ((1, 0, 0), (0, cx, -sx), (0, sx, cx))))


def angles(m, near=(0, 0, 0)):
    """The x, y, z angles of a turn, of all that give it the ones closest to `near`."""
    y = math.asin(max(-1, min(1, -m[2][0]))); x, z = math.atan2(m[2][1], m[2][2]), math.atan2(m[1][0], m[0][0])
    found = []
    for a in ((x, y, z), (x + math.pi, math.pi - y, z + math.pi)):
        a = [math.degrees(v) for v in a]
        found.append(tuple(v + 360 * round((n - v) / 360) for v, n in zip(a, near)))
    return min(found, key=lambda a: sum(abs(p - q) for p, q in zip(a, near)))


def place(m, pose, bone):
    """(turn, shift) of a bone in the world. pose: {bone: (rotation added, position added)}."""
    b = m.bones[bone]; rot, pos = pose.get(bone, ((0, 0, 0), (0, 0, 0)))
    r = euler(*add(b['rotation'], rot)); t = sub(add(b['origin'], pos), turn(r, b['origin']))
    if not b['parent']: return r, t
    R, T = place(m, pose, b['parent'])
    return mat(R, r), add(turn(R, t), T)


def reach(shoulder, upper, lower, target, pole, near=(0, 0, 0), knee=False):
    """An arm that hangs straight down at rest: the angles of the upper arm and the bend of the elbow that bring the hand to
    `target`, the elbow pointing towards `pole`. All in the space of the bone that carries the shoulder.
    An elbow folds the limb forward. A knee folds it backward."""
    d = sub(target, shoulder); far = math.sqrt(dot(d, d)); way = mul(d, 1 / far)
    far = max(abs(upper - lower) + 1, min(upper + lower - 0.01, far))
    side = unit(sub(pole, mul(way, dot(pole, way))))
    c = (upper ** 2 + far ** 2 - lower ** 2) / (2 * upper * far)
    u = add(mul(way, c), mul(side, math.sqrt(max(0, 1 - c * c))))
    f = unit(sub(mul(way, far), mul(u, upper)))
    n = unit(sub(f, mul(u, dot(f, u))))
    fold = -1 if knee else 1
    y, z = mul(u, -1), mul(n, -fold); x = cross(y, z)
    return angles(tuple(zip(x, y, z)), near), fold * math.degrees(math.acos(max(-1, min(1, dot(f, u)))))


def ease(points, t):
    """The value at time t of (time, value[, ease]) points: a smooth step, 'in' to gather speed, 'out' to lose it, 'even'."""
    if t <= points[0][0]: return points[0][1]
    for a, b in zip(points, points[1:]):
        if t <= b[0]:
            k = (t - a[0]) / (b[0] - a[0]); how = b[2] if len(b) > 2 else 'smooth'
            k = {'smooth': k * k * (3 - 2 * k), 'in': k * k, 'out': 1 - (1 - k) ** 2, 'even': k}[how]
            return lerp(a[1], b[1], k)
    return points[-1][1]


def keys(channel, points, how='catmullrom'):
    """Track points written as Blockbench wants them."""
    fx, fy = {'rotation': (-1, -1), 'position': (-1, 1), 'scale': (1, 1)}[channel]
    return [(round(p[0], 3), (fx * p[1][0], fy * p[1][1], p[1][2]), p[2] if len(p) > 2 else how) for p in points]


# --- legs ----------------------------------------------------------------------------------------------------------------
def poses(tracks, loops):
    """The tracks of an animation as a function of time that gives the pose `place` takes. It leaves scale out."""
    read = {(bone, channel): Track([{'time': p[0], 'data_points': [dict(zip('xyz', p[1]))], 'interpolation': p[2] if len(p) > 2 else 'catmullrom'} for p in points], loops)
            for bone, channels in tracks.items() for channel, points in channels.items() if channel != 'scale'}
    def value(bone, channel, t):
        return tuple(read[bone, channel].at(t) * KEY_SIGN[channel]) if (bone, channel) in read else (0, 0, 0)
    return lambda t: {bone: (value(bone, 'rotation', t), value(bone, 'position', t)) for bone in tracks}


def lowest(m, pose, bone):
    """The height of the lowest corner of a bone's cubes and of the bones below it."""
    r, t = place(m, pose, bone); low = math.inf
    for kind, name in m.bones[bone]['children']:
        if kind == 'bone':
            if not is_hitbox(name): low = min(low, lowest(m, pose, name))
            continue
        c = m.get(name); o = m.bones[bone]['origin']; axis, angle = c['rotation'] or ('x', 0)
        own = euler(*(angle if a == axis else 0 for a in 'xyz'))
        for x in (c['from'][0], c['to'][0]):
            for y in (c['from'][1], c['to'][1]):
                for z in (c['from'][2], c['to'][2]): low = min(low, turn(r, add(turn(own, sub((x, y, z), o)), o))[1] + t[1])
    return low


def stand(m, length, tracks, legs, path=lambda leg, t: (0, 0, 0, 0), loop='loop'):
    """The tracks with the turns of the legs added, so every foot is where `path` says while the body moves, bows and crouches.
    legs: {leg: (upper bone, lower bone, foot bone or None, 'front' or 'back')}, the last being the way the knee points.
    path(leg, t) -> (x, y, z, toes): how far the foot is from its place at rest in x and z, the height of its lowest point,
    and how many degrees its toes point down. Give `length` and `loop` as to m.animation, and no tracks for the legs."""
    at = poses(tracks, loop == 'loop'); out = dict(tracks)
    for leg, (hip, shin, foot, knee) in legs.items():
        a, b = m.bones[hip]['origin'], m.bones[shin]['origin']
        end = m.bones[foot]['origin'] if foot else [b[0], 0, b[2]]
        if a[0] != b[0] or a[2] != b[2] or b[0] != end[0] or b[2] != end[2]:
            raise SystemExit(f'{m.name}: the pivots of leg {leg} must be in one vertical line')
        if {hip, shin, foot} & set(tracks): raise SystemExit(f'{m.name}: stand makes the tracks of leg {leg}, so leave them out')
        upper, lower = a[1] - b[1], b[1] - end[1]; carrier = m.bones[hip]['parent']; near = (0, 0, 0)
        sole = place(m, {}, foot)[0] if foot else None; rows = {bone: [] for bone in (hip, shin, foot) if bone}; worst = 0, 0
        for i in range(round(length / FRAME) + 1):
            t = min(round(i * FRAME, 2), length); pose = at(t); x, height, z, toes = path(leg, t); y = end[1] + height
            R, T = place(m, pose, carrier)
            for _ in range(6):          # a foot that tilts is lower than its pivot says, so measure it and correct the height
                target = back(R, sub((end[0] + x, y, end[2] + z), T))
                near, bend = reach(a, upper, lower, target, back(R, (0, 0, -1 if knee == 'front' else 1)), near, knee == 'front')
                short = math.dist(a, target) - upper - lower
                pose[hip] = sub(near, m.bones[hip]['rotation']), (0, 0, 0)
                pose[shin] = sub((bend, 0, 0), m.bones[shin]['rotation']), (0, 0, 0)
                if foot:
                    flat = angles(mat(tuple(zip(*place(m, pose, shin)[0])), mat(euler(-toes, 0, 0), sole)))
                    pose[foot] = sub(flat, m.bones[foot]['rotation']), (0, 0, 0)
                if short > 0: worst = max(worst, (short, t)); break
                y += height - lowest(m, pose, foot or shin)
            for bone in rows: rows[bone].append((t, pose[bone][0]))
        if worst[0] > 1: raise SystemExit(f'{m.name}: leg {leg} is {worst[0]:.1f} px too short for its foot at {worst[1]:g} s. Lower the body or lift the foot')
        out |= {bone: {'rotation': keys('rotation', points, 'linear')} for bone, points in rows.items()}
    return out


def stride(length, step, lift, phases, ground=0.6, toes=30):
    """A path for `stand`: each foot moves back `step` px on the ground, for this part of the cycle, and swings ahead `lift` px high.
    phases: {leg: the part of the cycle, 0 to 1, at which it is ahead of the others}. The feet do not slide if the creature
    moves step / (ground * length) px per second."""
    def path(leg, t):
        k = (t / length + phases[leg]) % 1
        if k < ground: return 0, 0, step * (k / ground - 0.5), 0
        k = (k - ground) / (1 - ground); high = math.sin(math.pi * k)
        return 0, lift * high, step * (0.5 - k * k * (3 - 2 * k)), toes * high * (1 - k)
    return path


# --- previews --------------------------------------------------------------------------------------------------------
def scene(name, parts, travel=None):
    """A viewing-only .bbmodel with several models together. parts: (bbmodel, prefix, (x, z), {its animation: (the scene's, delay)}[, yaw]).
    travel: {animation: {'position' or 'rotation': points}} moves the first part's root, as the plugin moves the creature in the game."""
    out = None
    for data, prefix, (dx, dz), played, *yaw in parts:
        data = json.loads(json.dumps(data)); new = lambda u: str(uuid.uuid5(uuid.NAMESPACE_URL, prefix + u))
        for e in data['elements']:
            e['uuid'] = new(e['uuid'])
            for key in ('from', 'to', 'origin'): e[key] = [e[key][0] + dx, e[key][1], e[key][2] + dz]
        def walk(g):
            g['uuid'] = new(g['uuid']); g['name'] = prefix + g['name']; g['origin'] = [g['origin'][0] + dx, g['origin'][1], g['origin'][2] + dz]
            g['children'] = [new(c) if isinstance(c, str) else walk(c) for c in g['children']]
            return g
        data['outliner'] = [walk(g) for g in data['outliner']]
        if yaw: next(g for g in data['outliner'] if g['name'] == prefix + 'root')['rotation'] = [0, yaw[0], 0]
        anims = []
        for a in data['animations']:
            if a['name'] not in played: continue
            a['name'], delay = played[a['name']]
            for an in a['animators'].values():
                an['name'] = prefix + an['name']
                for k in an['keyframes']: k['time'] = round(k['time'] + delay, 4); k['uuid'] = new(k['uuid'])
            a['animators'] = {new(u): an for u, an in a['animators'].items()}; anims.append(a)
        if out is None: out = data; out['name'] = name; out['animations'] = anims; sheets = {data['textures'][0]['name']: 0}; continue
        tex = data['textures'][0]
        if tex['name'] not in sheets: sheets[tex['name']] = len(out['textures']); tex['id'] = str(sheets[tex['name']]); out['textures'].append(tex)
        for e in data['elements']:
            for f in e['faces'].values():
                if f['texture'] is not None: f['texture'] = sheets[tex['name']]
        out['elements'] += data['elements']; out['outliner'] += data['outliner']
        for a in anims:
            own = next((b for b in out['animations'] if b['name'] == a['name']), None)
            if own: own['animators'].update(a['animators'])
            else: out['animations'].append(a)
    # a part shows only in the animations it plays, and there only once its delay has passed
    for data, prefix, _, played, *_ in parts:
        shown = dict(played.values())
        if not data['animations']: continue
        for a in out['animations']:
            if shown.get(a['name']) == 0: continue
            steps = [(0, 0)] + ([(shown[a['name']], 1)] if a['name'] in shown else [])
            for g in out['outliner']:
                if g['name'] != prefix + 'root': continue
                a['animators'][g['uuid']] = {'name': g['name'], 'type': 'bone', 'keyframes': [
                    {'channel': 'scale', 'data_points': [{'x': str(v), 'y': str(v), 'z': str(v)}], 'uuid': str(uuid.uuid4()), 'time': t, 'color': -1, 'interpolation': 'step'} for t, v in steps]}
    for a in out['animations']:
        if a['name'] not in (travel or {}): continue
        g = next(g for g in out['outliner'] if g['name'] == parts[0][1] + 'root')
        a['animators'][g['uuid']] = {'name': g['name'], 'type': 'bone', 'keyframes': [
            {'channel': c, 'data_points': [dict(zip('xyz', map(str, v)))], 'uuid': str(uuid.uuid4()), 'time': t, 'color': -1, 'interpolation': how} for c, points in travel[a['name']].items() for t, v, how in keys(c, points, 'linear')]}
    folder = os.path.join(BUILD, name); os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name + '.bbmodel'), 'w', encoding='utf-8') as file: json.dump(out, file, indent=1)
