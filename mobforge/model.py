"""A creature model declared in Python: bones, cubes, every texture pixel and the animations, written as a .bbmodel.

Coordinates are model pixels, with the feet at y = 0 and the front to the north (-z). A material is a dict of palette keys
per face ('up', 'down', 'north', 'south', 'east', 'west', 'side' for the four sides, 'all'). Painting counts pixels as
seen from outside the face.
"""
import base64, json, os, struct, uuid, zlib

from .check import check
from .pose import is_hitbox

BUILD = os.path.join(os.getcwd(), 'build')
FACES = ('north', 'east', 'south', 'west', 'up', 'down')


def face_size(face, w, h, d):
    return {'north': (w, h), 'south': (w, h), 'east': (d, h), 'west': (d, h), 'up': (w, d), 'down': (w, d)}[face]


def key_of(material, face):
    side = material.get('side') if face not in ('up', 'down') else None
    return material.get(face) or side or material.get('all')


class Model:
    def __init__(self, name, palette, width=64, height=64, box=False, translucent=False):
        """box: box UV, as the Blockbench Minecraft style guide asks of entity textures (see box_cube)."""
        self.name, self.palette, self.width, self.height, self.box = name, palette, width, height, box
        self.translucent = translucent   # palette colours may carry alpha (#RRGGBBAA): a see-through creature
        self.bones, self.order, self.cubes, self.animations = {}, [], [], []
        self.pixels = [[None] * width for _ in range(height)]
        self.shelf = [0, 0, 0]   # x, y, height of the current shelf of the packer

    def uid(self, key): return str(uuid.uuid5(uuid.NAMESPACE_URL, f'mobforge:{self.name}:{key}'))

    # --- structure ---------------------------------------------------------------------------------------------------
    def bone(self, name, origin, parent=None, rotation=None):
        """A bone (group). Its origin is the pivot its animations turn about; rotation is its rest pose."""
        self.bones[name] = {'name': name, 'origin': list(origin), 'rotation': list(rotation or (0, 0, 0)), 'parent': parent, 'children': []}
        if parent: self.bones[parent]['children'].append(('bone', name))
        else: self.order.append(name)
        return name

    def cube(self, bone, name, frm, to, material, rotation=None):
        """A cube in a bone. rotation: (axis, angle) about the bone's origin, angle on a 22.5 degree step."""
        w, h, d = (to[i] - frm[i] for i in range(3))
        if self.box: return self.box_cube(bone, name, frm, to, material, rotation, w, h, d)
        faces = {}
        for face in FACES:
            fw, fh = face_size(face, w, h, d)
            if fw <= 0 or fh <= 0: faces[face] = None; continue
            key = key_of(material, face)
            if key is None: faces[face] = None; continue
            u, v = self.place(fw, fh)
            for y in range(fh):
                for x in range(fw): self.pixels[v + y][u + x] = key
            faces[face] = [u, v, u + fw, v + fh]
        c = {'name': name, 'bone': bone, 'from': list(frm), 'to': list(to), 'faces': faces, 'flips': {}, 'rotation': rotation}
        self.cubes.append(c); self.bones[bone]['children'].append(('cube', name))
        return name

    def box_cube(self, bone, name, frm, to, material, rotation, w, h, d):
        """Box UV: one block of 2(d + w) x (d + h) per cube at its uv_offset, faces where Blockbench puts them:
        east (u, v+d, d x h), north (u+d, v+d), west (u+d+w, v+d), south (u+2d+w, v+d), up (u+d, v, w x d, drawn flipped on
        both axes), down (u+d+w, v, w x d, flipped across). Faces stored here unflipped; flips are applied on writing pixels
        and in the .bbmodel, so painting stays 'as seen from outside'."""
        u, v = self.place(max(1, 2 * (d + w)), max(1, d + h))
        rects = {'east': (u, v + d, d, h), 'north': (u + d, v + d, w, h), 'west': (u + d + w, v + d, d, h), 'south': (u + 2 * d + w, v + d, w, h),
                 'up': (u + d, v, w, d), 'down': (u + d + w, v, w, d)}
        faces, flips = {}, {'up': (True, True), 'down': (True, False)}
        for face in FACES:
            ru, rv, fw, fh = rects[face]
            key = key_of(material, face)
            faces[face] = [ru, rv, ru + fw, rv + fh] if fw > 0 and fh > 0 and key else None
            if faces[face] is None: continue
            for y in range(fh):
                for x in range(fw): self.pixels[rv + y][ru + x] = key
        c = {'name': name, 'bone': bone, 'from': list(frm), 'to': list(to), 'faces': faces, 'flips': flips, 'rotation': rotation, 'uv_offset': [u, v]}
        self.cubes.append(c); self.bones[bone]['children'].append(('cube', name))
        return name

    def set_pixel(self, c, face, x, y, key):
        """Writes a pixel of a face given as seen from outside it, honouring the face's flips."""
        if key == '.': key = None   # a cut-out pixel: fully transparent (planes with holes, per the style guide)
        u0, v0, u1, v1 = c['faces'][face]
        fx, fy = c['flips'].get(face, (False, False))
        tx = (u1 - 1 - x) if fx else (u0 + x)
        ty = (v1 - 1 - y) if fy else (v0 + y)
        self.pixels[ty][tx] = key

    def place(self, w, h):
        if w > self.width: raise SystemExit(f'{self.name}: a cube needs {w} px of texture width and the sheet has {self.width}')
        x, y, sh = self.shelf
        if x + w > self.width: x, y, sh = 0, y + sh, 0
        if y + h > self.height: raise SystemExit(f'{self.name}: texture {self.width}x{self.height} is full')
        self.shelf = [x + w, y, max(sh, h)]
        return x, y

    def mark(self, cube, face, rows):
        """Draws rows of palette keys on a face, as seen from outside it ('.' keeps the pixel)."""
        c = next(c for c in self.cubes if c['name'] == cube)
        uv = c['faces'][face]
        if uv is None: raise SystemExit(f'{self.name}: {cube} has no {face} face')
        u0, v0, u1, v1 = uv
        if len(rows) != v1 - v0 or any(len(r) != u1 - u0 for r in rows):
            raise SystemExit(f'{self.name}: mark on {cube}.{face} must be {u1 - u0} x {v1 - v0}')
        for y, row in enumerate(rows):
            for x, k in enumerate(row):
                if k != '.': self.set_pixel(c, face, x, y, k)

    def paint(self, cube, faces, fn):
        """Paints whole faces with fn(x, y, w, h, front) -> key or None (keep). x, y count from the face's top left as seen from
        outside; front is how many pixels the column is from the creature's front edge on a side face (east/west), else None."""
        c = next(c for c in self.cubes if c['name'] == cube)
        for face in faces:
            uv = c['faces'].get(face)
            if uv is None: continue
            u0, v0, u1, v1 = uv; w, h = u1 - u0, v1 - v0
            for y in range(h):
                for x in range(w):
                    front = (w - 1 - x) if face == 'east' else x if face == 'west' else None
                    k = fn(x, y, w, h, front)
                    if k: self.set_pixel(c, face, x, y, k)

    def band(self, cube, faces, row, key):
        """Fills one row (0 = top, -1 = bottom) of the given faces with a key: a lit top edge or a shaded bottom one."""
        c = next(c for c in self.cubes if c['name'] == cube)
        for face in faces:
            uv = c['faces'][face]
            if uv is None: continue
            u0, v0, u1, v1 = uv; h = v1 - v0; y = row if row >= 0 else h + row
            for x in range(u1 - u0): self.set_pixel(c, face, x, y, key)

    # --- animation ---------------------------------------------------------------------------------------------------
    def animation(self, name, length, tracks, loop='loop'):
        """tracks: {bone: {'rotation' | 'position': [(time, (x, y, z)), ...]}}; values are added to the rest pose."""
        animators = {}
        for bone, channels in tracks.items():
            if bone not in self.bones: raise SystemExit(f'{self.name}: animation {name} moves unknown bone {bone}')
            keys = []
            for channel, points in channels.items():
                for point in points:
                    t, v = point[0], point[1]
                    smooth = point[2] if len(point) > 2 else 'catmullrom'   # 'linear' for an even spin with no easing
                    keys.append({'channel': channel, 'data_points': [{'x': str(round(v[0], 3)), 'y': str(round(v[1], 3)), 'z': str(round(v[2], 3))}],
                                 'uuid': self.uid(f'k:{name}:{bone}:{channel}:{t}'), 'time': round(t, 4), 'color': -1, 'interpolation': smooth})
            animators[self.uid('g:' + bone)] = {'name': bone, 'type': 'bone', 'keyframes': keys}
        self.animations.append({'uuid': self.uid('a:' + name), 'name': name, 'loop': loop, 'override': False, 'length': length, 'snapping': 24,
                                'selected': False, 'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})

    # --- output --------------------------------------------------------------------------------------------------------
    def png(self):
        raw = b''
        for row in self.pixels:
            raw += b'\x00' + b''.join((bytes.fromhex(self.palette[k][1:]) + (b'' if len(self.palette[k]) == 9 else b'\xff'))
                                      if k else b'\x00\x00\x00\x00' for k in row)   # #RRGGBBAA keeps its alpha (translucent)
        def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.width, self.height, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))

    def bbmodel(self, image):
        elements = []
        for c in self.cubes:
            b = self.bones[c['bone']]
            rot = [0, 0, 0]
            if c['rotation']: rot['xyz'.index(c['rotation'][0])] = c['rotation'][1]
            def written(f, uv):
                fx, fy = c['flips'].get(f, (False, False))
                u0, v0, u1, v1 = uv
                return [u1 if fx else u0, v1 if fy else v0, u0 if fx else u1, v0 if fy else v1]
            faces = {f: ({'uv': written(f, uv), 'texture': 0} if uv else {'uv': [0, 0, 0, 0], 'texture': None}) for f, uv in c['faces'].items()}
            e = {'name': c['name'], 'box_uv': 'uv_offset' in c, 'rescale': False, 'locked': False, 'from': c['from'], 'to': c['to'], 'autouv': 0, 'color': 0,
                 'origin': b['origin'], 'faces': faces, 'type': 'cube', 'uuid': self.uid('c:' + c['name'])}
            if any(rot): e['rotation'] = rot
            if 'uv_offset' in c: e['uv_offset'] = c['uv_offset']
            elements.append(e)
        def group(name):
            b = self.bones[name]
            children = [self.uid('c:' + n) if kind == 'cube' else group(n) for kind, n in b['children']]
            g = {'name': name, 'origin': b['origin'], 'color': 0, 'uuid': self.uid('g:' + name), 'export': True, 'mirror_uv': False, 'isOpen': True,
                 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}
            if any(b['rotation']): g['rotation'] = b['rotation']
            return g
        return {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': self.box}, 'name': self.name, 'model_identifier': '',
                'visible_box': [1, 1, 0], 'resolution': {'width': self.width, 'height': self.height}, 'elements': elements,
                'outliner': [group(n) for n in self.order],
                'textures': [{'path': '', 'name': self.name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'width': self.width, 'height': self.height,
                              'uv_width': self.width, 'uv_height': self.height, 'particle': False, 'render_mode': 'default', 'render_sides': 'auto',
                              'frame_time': 1, 'visible': True, 'internal': True, 'saved': False, 'uuid': self.uid('t'),
                              'source': 'data:image/png;base64,' + base64.b64encode(image).decode()}],
                'animations': self.animations}

    def save(self, suffix=''):
        folder = os.path.join(BUILD, self.name); os.makedirs(folder, exist_ok=True)
        image = self.png(); data = self.bbmodel(image)
        with open(os.path.join(folder, self.name + suffix + '.bbmodel'), 'w', encoding='utf-8') as file: json.dump(data, file, indent=1)
        with open(os.path.join(folder, self.name + suffix + '.png'), 'wb') as file: file.write(image)
        return data

    def write(self, areas=()):
        """Saves the model and a copy with a figure the size of a player, then checks the model and stops on an error.
        areas: the parsed areas file. Take bbmodel() before this, because the figure stays in the model."""
        data = self.save()
        print(f'{self.name}: {len(self.cubes)} cubes, {len(self.bones)} bones, {len(self.animations)} animations')
        right = max(c['to'][0] for c in self.cubes if not is_hitbox(c['bone']))
        self.palette['#'] = '#8a8a90'
        if self.width < 32: self.pixels = [r + [None] * (32 - self.width) for r in self.pixels]; self.width = 32
        self.pixels += [[None] * self.width for _ in range(48)]; self.height += 48; self.shelf = [0, self.height - 48, 0]
        self.bone('player_size', (0, 0, 0))
        self.cube('player_size', 'player_size', (right + 6, 0, -2), (right + 14, 32, 2), {'all': '#'})
        self.save('-preview')
        problems = check(data, areas, self.translucent)
        for p in problems: print(f"  {'warning' if p.warning else 'error'} {p.rule}: {p.text}")
        if not all(p.warning for p in problems): raise SystemExit(1)
        print('  check passed')


# --- motion helpers ------------------------------------------------------------------------------------------------
def cyc(length, pts):
    """A looping track from (phase 0-1, (x, y, z)) points; a seam key is added at 0 and the first value repeats at the end."""
    pts = sorted(pts)
    if pts[0][0] > 0:
        (p0, v0), (p1, v1) = pts[-1], pts[0]
        f = (1 - p0) / (1 - p0 + p1)
        pts = [(0, tuple(round(a + (b - a) * f, 2) for a, b in zip(v0, v1)))] + pts
    return [(round(ph * length, 3), v) for ph, v in pts] + [(length, pts[0][1])]


def lag(points, shift):
    """The same looping (phase, value) points, delayed by `shift` of a cycle (follow-through)."""
    return [(((ph + shift) % 1.0), v) for ph, v in points]
