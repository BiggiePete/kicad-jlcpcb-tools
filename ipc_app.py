"""Run JLCPCB Tools as a KiCad 11+ IPC API plugin.

``ipc_plugin.py`` selects the IPC backend and calls ``main``.  The window and
board logic are the same as the SWIG action plugin; ``ipc_pcbnew`` supplies the
pcbnew objects and every board edit is one KiCad commit so it can be undone.
"""

# pyright: reportMissingImports=false
# ruff: noqa: UP045

from collections.abc import Callable
import hashlib
from pathlib import Path
import sys
import traceback
from typing import Any, Optional

import wx  # pylint: disable=import-error

from . import ipc_pcbnew
from .core.version import is_supported_version
from .fabrication import Fabrication
from .kicad_backend import BoardChanged
from .mainwindow import JLCPCBTools, KicadProvider

COMMIT_MESSAGE = "JLCPCB Tools"


class IpcFabrication(Fabrication):
    """Fabrication whose plots use the live IPC board and its variants."""

    def _board_content(self) -> bytes:
        """Return the live board as KiCad would save it."""
        return self.board.serialize()

    def _serialize_board(self, destination: Path) -> str:
        """Write the live board as KiCad would save it and return its digest."""
        content = self._board_content()
        digest = hashlib.sha256(content).hexdigest()
        destination.write_bytes(content)
        return digest

    def _get_plot_board(self) -> Any:
        """Plot the live board in the explicit variant without switching the editor."""
        self._require_output_snapshot()
        self.validate_generation()
        operation = getattr(self, "_generation", None)
        if operation is None:
            return self.board
        if operation.plot_board is None:
            temporary_path = Path(operation.directory.name) / "plot-source.kicad_pcb"
            source_digest = self._serialize_board(temporary_path)
            plot_board = self.board.plot_view(self.variant_name)
            self.validate_generation()
            operation.plot_board = plot_board
            operation.plot_source_digest = source_digest
            operation.plot_project_properties = self._capture_plot_project_properties(
                plot_board
            )
        return operation.plot_board


class IpcKicadProvider(KicadProvider):
    """Provide the IPC pcbnew facade and its fabrication implementation."""

    create_fabrication = IpcFabrication

    def get_pcbnew(self) -> Any:
        """Return the IPC-backed pcbnew module."""
        return ipc_pcbnew


def run_board_action(action: Callable[[], None]) -> None:
    """Apply a board edit as one undoable KiCad commit."""
    board = ipc_pcbnew.GetBoard()
    if board is None:
        raise BoardChanged("The PCB editor no longer has an open board")
    with board.commit(COMMIT_MESSAGE):
        action()


def _show_error(message: str) -> None:
    wx.MessageBox(message, "JLCPCB Tools", wx.OK | wx.ICON_ERROR)


def _open_window(app: Optional[wx.App] = None) -> Optional[Any]:
    """Validate the editor state and show the main window."""
    del app  # The wx application exists; KiCad owns the IPC connection.
    ipc_pcbnew.connect()
    version = ipc_pcbnew.GetBuildVersion()
    if not is_supported_version(version):
        _show_error(f"JLCPCB Tools does not support KiCad {version}.")
        return None
    board = ipc_pcbnew.GetBoard()
    if board is None:
        _show_error("Open a board in the PCB Editor before starting JLCPCB Tools.")
        return None
    window = JLCPCBTools(
        None,
        kicad_provider=IpcKicadProvider(),
        commit=run_board_action,
    )
    window.Center()
    window.Show()
    window.Raise()
    return window


def main() -> int:
    """Open the JLCPCB Tools window and run until it is closed."""
    app = wx.App(False)
    try:
        if _open_window(app) is None:
            return 1
    except Exception as error:
        traceback.print_exc(file=sys.stderr)
        _show_error(f"JLCPCB Tools failed to start:\n\n{error}")
        return 1
    app.MainLoop()
    return 0
