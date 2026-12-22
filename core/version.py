"""Contains helper functions used all over the plugin."""

from packaging.version import Version

# The KiCad releases this plugin supports.  KiCad 7 through 10 run the
# SWIG action plugin; KiCad 11 runs the IPC plugin (see ``ipc_plugin.py``).
MINIMUM_KICAD_VERSION = Version("7.0")
MAXIMUM_KICAD_VERSION = Version("12.0")


def _parse_version(version: str) -> Version:
    """Parse KiCad's version, including distribution and development suffixes."""
    # Select the API using the release before KiCad's dash-separated build suffixes.
    return Version(version.split("-", 1)[0])


def is_version7(version: str) -> bool:
    """Check if version is 7."""
    return Version("6.99") <= _parse_version(version) < Version("8.0")


def is_supported_version(version: str) -> bool:
    """Return whether this KiCad version is one the plugin supports.

    KiCad nightlies report the major they follow: 10.99 is a KiCad 10
    development build, 11.99 follows KiCad 11.  Both belong to their major.
    """
    try:
        parsed = _parse_version(version)
    except (TypeError, ValueError):
        return False
    # A development build reports the next major as <major>.99, which falls
    # before that major's 0.0 release; treat it as the major it precedes.
    if parsed.minor == 99:
        parsed = Version(f"{parsed.major}.0")
    return MINIMUM_KICAD_VERSION <= parsed < MAXIMUM_KICAD_VERSION
