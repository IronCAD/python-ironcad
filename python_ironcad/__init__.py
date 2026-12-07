import comtypes.automation
import ctypes

from . import tlbparser_patch

tlbparser_patch.install()
comtypes.automation._vartype_to_ctype[13] = ctypes.c_ulonglong


from .core import IronCAD, ICAPI
