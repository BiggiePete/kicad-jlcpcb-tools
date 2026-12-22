"""KiCad 11: the design-variant and field API is the same as KiCad 10's.

KiCad 11 removed the SWIG ``pcbnew`` Python bindings; when this plugin
runs as an IPC plugin the SWIG backend is handed ``ipc_pcbnew``, whose
footprints expose the same records as KiCad 10's.  The device itself keeps
one case per major so callers can tell the versions apart.
"""

from .kicad10 import KiCad10


class KiCad11(KiCad10):
    """KiCad 11's footprints."""

    major = 11
