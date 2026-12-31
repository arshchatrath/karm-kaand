"""Thin a skinned mesh without inventing vertices, so textures, weights and face shapes stay exact.

Every step slides one vertex onto a neighbour (quadric error over the resting shape and the given
expressions). Texture seams and open edges only slide along themselves.
"""
import heapq

import numpy as np


def quadrics(p, tris, weight):
    """Sum of plane quadrics per vertex, as 4x4 matrices."""
    n = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    area = np.linalg.norm(n, axis=1)
    n = n / np.maximum(area, 1e-15)[:, None]
    plane = np.c_[n, -(n * p[tris[:, 0]]).sum(1)]
    q = plane[:, :, None] * plane[:, None, :] * area[:, None, None]
    out = np.zeros((len(p), 4, 4))
    for k in range(3):
        np.add.at(out, tris[:, k], q)
    return out * weight[:, None, None]


def thin(p, tris, target, shapes=(), care=None, uv=None, edge=4.):
    """Returns new triangles over the same vertices. p has one row per exported vertex; copies of a point share its place."""
    tris = np.asarray(tris, dtype=int)
    _, place = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    place = place.ravel()
    count = place.max() + 1
    spot = np.zeros((count, 3))
    spot[place] = p
    looks = [spot]
    for delta in shapes:
        moved = np.zeros((count, 3))
        moved[place] = p + delta
        looks.append(moved)
    weight = np.ones(count)
    if care is not None:
        np.maximum.at(weight, place, care)
    faces = place[tris]
    good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    tris, faces = tris[good].copy(), faces[good]
    Q = np.stack([quadrics(s, faces, weight) for s in looks])
    # Open edges and texture seams hold their line: a wall standing on the edge.
    sides = {}
    for t, (f, g) in enumerate(zip(faces.tolist(), tris.tolist())):
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            sides.setdefault((min(a, b), max(a, b)), []).append((t, (g[k], g[(k + 1) % 3]) if a < b else (g[(k + 1) % 3], g[k])))
    hard = {}
    for (a, b), uses in sides.items():
        open_ = len(uses) != 2
        if open_ or uses[0][1] != uses[1][1]:
            hard[a, b] = open_
            t = uses[0][0]
            n = np.cross(spot[faces[t][1]] - spot[faces[t][0]], spot[faces[t][2]] - spot[faces[t][0]])
            way = spot[b] - spot[a]
            wall = np.cross(way, n)
            size = np.linalg.norm(wall)
            if size > 1e-15:
                wall /= size
                plane = np.r_[wall, -wall @ spot[a]]
                Q[:, [a, b]] += np.outer(plane, plane) * (way @ way) * edge * (1 if open_ else .4)
    on_hard = {}
    for a, b in hard:
        on_hard.setdefault(a, set()).add(b)
        on_hard.setdefault(b, set()).add(a)
    around = [set() for _ in range(count)]
    for t, f in enumerate(faces.tolist()):
        for v in f:
            around[v].add(t)
    alive = np.ones(len(faces), dtype=bool)
    look = np.stack(looks)
    ones = np.concatenate([look, np.ones((*look.shape[:2], 1))], -1)
    stamp = np.zeros(count, dtype=int)
    faces, tris = faces.tolist(), tris.tolist()

    def price(u, v):
        h = ones[:, v]
        q = Q[:, u] + Q[:, v]
        reach = spot[u] - spot[v]
        return float(np.einsum("si,sij,sj->", h, q, h)) + 1e-9 * float(reach @ reach) * weight[u]

    def allowed(u, v):
        ring = on_hard.get(u)
        return not ring or (len(ring) == 2 and v in ring)

    heap = []
    for a, b in sides:
        for u, v in ((a, b), (b, a)):
            if allowed(u, v):
                heap.append((price(u, v), u, v, 0, 0))
    heapq.heapify(heap)
    left = len(faces)
    while left > target and heap:
        cost, u, v, su, sv = heapq.heappop(heap)
        if su != stamp[u] or sv != stamp[v] or not around[u] or not around[v] or not allowed(u, v):
            continue
        shared = around[u] & around[v]
        if not shared:
            continue
        # Each copy of u must know which copy of v it becomes.
        swap = {}
        clash = False
        for t in shared:
            a, b = tris[t][faces[t].index(u)], tris[t][faces[t].index(v)]
            clash |= swap.setdefault(a, b) != b
        rest = around[u] - shared
        if clash or any(tris[t][faces[t].index(u)] not in swap for t in rest):
            continue
        near_u = {w for t in around[u] for w in faces[t]}
        near_v = {w for t in around[v] for w in faces[t]}
        if len((near_u & near_v) - {u, v}) > len(shared):
            continue
        if rest:
            rows = np.array([[faces[t][(faces[t].index(u) + k) % 3] for k in (1, 2)] for t in rest])
            e, f = look[:, rows[:, 0]], look[:, rows[:, 1]]
            before = np.cross(e - look[:, [u]], f - look[:, [u]])
            after = np.cross(e - look[:, [v]], f - look[:, [v]])
            size = np.linalg.norm(before, axis=-1) * np.linalg.norm(after, axis=-1)
            if ((before * after).sum(-1) < .35 * size).any() or (np.linalg.norm(after, axis=-1) < 1e-10).any():
                continue
        for t in shared:
            alive[t] = False
            left -= 1
            for w in faces[t]:
                if w != u:
                    around[w].discard(t)
        for t in rest:
            k = faces[t].index(u)
            faces[t][k] = v
            tris[t][k] = swap[tris[t][k]]
            around[v].add(t)
        around[u] = set()
        Q[:, v] += Q[:, u]
        ring = on_hard.pop(u, None)
        if ring:
            other = next(iter(ring - {v}), None)
            on_hard[v].discard(u)
            if other is not None:
                on_hard[other].discard(u)
                on_hard[other].add(v)
                on_hard[v].add(other)
        stamp[u] += 1
        stamp[v] += 1
        for w in {w for t in around[v] for w in faces[t]} - {v}:
            for a, b in ((v, w), (w, v)):
                if allowed(a, b):
                    heapq.heappush(heap, (price(a, b), a, b, stamp[a], stamp[b]))
    return np.array(tris, dtype=int)[alive]
