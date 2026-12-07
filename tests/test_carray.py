"""Unit tests that run without IronCAD or comtypes (on any OS).

Run with:  python -m unittest discover tests
"""

import ctypes
import importlib.util
import pathlib
import unittest

# Load the module by path: importing the python_ironcad package itself
# currently requires Windows, comtypes and an IronCAD installation.
_path = pathlib.Path(__file__).parent.parent / "python_ironcad" / "_carray.py"
_spec = importlib.util.spec_from_file_location("_carray", _path)
_carray = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_carray)
carray_bounds = _carray.carray_bounds


# Same layout as the Windows SDK structs and comtypes' declarations,
# including rgbounds declared with room for a single entry.
class SAFEARRAYBOUND(ctypes.Structure):
    _fields_ = [("cElements", ctypes.c_ulong), ("lLbound", ctypes.c_long)]


class TYPEDESC(ctypes.Structure):
    _fields_ = [("lptdesc", ctypes.c_void_p), ("vt", ctypes.c_ushort)]


class ARRAYDESC(ctypes.Structure):
    _fields_ = [
        ("tdescElem", TYPEDESC),
        ("cDims", ctypes.c_ushort),
        ("rgbounds", SAFEARRAYBOUND * 1),
    ]


def make_arraydesc(dims):
    """Build an ARRAYDESC with len(dims) bounds in memory, like oleaut32 does."""

    class Wide(ctypes.Structure):
        _fields_ = [
            ("tdescElem", TYPEDESC),
            ("cDims", ctypes.c_ushort),
            ("rgbounds", SAFEARRAYBOUND * len(dims)),
        ]

    wide = Wide()
    wide.cDims = len(dims)
    for i, (lbound, count) in enumerate(dims):
        wide.rgbounds[i].lLbound = lbound
        wide.rgbounds[i].cElements = count
    desc = ctypes.cast(ctypes.pointer(wide), ctypes.POINTER(ARRAYDESC)).contents
    return desc, wide  # keep `wide` alive while `desc` is used


class CArrayBoundsTest(unittest.TestCase):
    def test_declared_field_cannot_hold_more_than_one_bound(self):
        # The comtypes bug this module works around.
        desc, _keep = make_arraydesc([(0, 4), (0, 4)])
        with self.assertRaises(IndexError):
            desc.rgbounds[1]

    def test_one_dimension(self):
        desc, _keep = make_arraydesc([(0, 16)])
        self.assertEqual(carray_bounds(desc), [(0, 16)])

    def test_two_dimensions(self):
        desc, _keep = make_arraydesc([(0, 4), (0, 3)])
        self.assertEqual(carray_bounds(desc), [(0, 4), (0, 3)])

    def test_three_dimensions_with_lower_bounds(self):
        desc, _keep = make_arraydesc([(1, 2), (0, 5), (-1, 7)])
        self.assertEqual(carray_bounds(desc), [(1, 2), (0, 5), (-1, 7)])


if __name__ == "__main__":
    unittest.main()
