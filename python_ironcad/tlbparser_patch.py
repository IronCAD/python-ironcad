"""Fix for multi-dimensional fixed-size arrays in comtypes' type library parser.

comtypes reads only the first dimension of a fixed-size C array (VT_CARRAY),
so a struct member such as ``double m[4][4]`` is generated as ``c_double * 4``
and the struct comes out too small. This module replaces
``comtypes.tools.tlbparser.Parser.make_type`` with a version that reads every
dimension, and hands every other type to the original method.
"""

from comtypes import automation
from comtypes.tools import tlbparser, typedesc

from ._carray import carray_bounds

_original_make_type = tlbparser.Parser.make_type


def make_type(self, tdesc, tinfo):
    if tdesc.vt == automation.VT_CARRAY:
        arraydesc = tdesc._.lpadesc[0]
        typ = self.make_type(arraydesc.tdescElem, tinfo)
        # rgbounds lists the dimensions left to right, as written in C
        # (double m[4][3] -> 4, 3). Wrap from the rightmost one so the result
        # is (c_double * 3) * 4, which matches the C memory layout.
        for lbound, count in reversed(carray_bounds(arraydesc)):
            typ = typedesc.ArrayType(typ, lbound, count - 1)
        return typ
    return _original_make_type(self, tdesc, tinfo)


def install():
    """Patch comtypes' parser. Calling it more than once has no further effect."""
    tlbparser.Parser.make_type = make_type
