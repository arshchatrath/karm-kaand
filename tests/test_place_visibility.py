from pathlib import Path
import random
import runpy
import sys
from types import ModuleType

import numpy as np


def test_legacy_visibility_samples_are_byte_identical(monkeypatch):
    # The exporter can construct its viewpoints without starting Blender.
    mathutils = ModuleType("mathutils")
    mathutils.Vector = tuple
    bvh = ModuleType("mathutils.bvhtree")
    bvh.BVHTree = object
    monkeypatch.setitem(sys.modules, "bpy", ModuleType("bpy"))
    monkeypatch.setitem(sys.modules, "mathutils", mathutils)
    monkeypatch.setitem(sys.modules, "mathutils.bvhtree", bvh)
    exporter = Path(__file__).resolve().parents[1] / "tools" / "coaching_export.py"
    visibility_eyes = runpy.run_path(str(exporter))["visibility_eyes"]

    walk = [-9.28, 9.28, -7.58, 7.12]
    x0, x1, z0, z1 = walk
    legacy = [(x, z, 1.6) for x in np.linspace(x0, x1, 13) for z in np.linspace(z0, z1, 6)]
    actual = visibility_eyes({"walk": walk})
    random.Random(1729).shuffle(legacy)
    random.Random(1729).shuffle(actual)

    assert np.array(actual, dtype="<f8").tobytes() == np.array(legacy, dtype="<f8").tobytes()
