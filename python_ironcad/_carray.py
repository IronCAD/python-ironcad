"""Reading the bounds of fixed-size C arrays from a type library.

This module uses only ``ctypes`` so it can be imported and tested without
comtypes or IronCAD.
"""

import ctypes


def carray_bounds(arraydesc):
    """Return ``[(lLbound, cElements), ...]`` for every dimension of an ARRAYDESC.

    In C, ``ARRAYDESC.rgbounds`` is a variable-length array with ``cDims``
    entries, but comtypes declares it as ``SAFEARRAYBOUND * 1``. Indexing it
    past the first entry raises ``IndexError``, so the bounds are read through
    a pointer to the same memory instead.
    """
    field = type(arraydesc).rgbounds
    bound_type = arraydesc.rgbounds._type_
    bounds = ctypes.cast(
        ctypes.addressof(arraydesc) + field.offset,
        ctypes.POINTER(bound_type),
    )
    return [(bounds[i].lLbound, bounds[i].cElements) for i in range(arraydesc.cDims)]
