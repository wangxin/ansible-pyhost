"""Deprecated alias for :mod:`ansible_pyhost`.

This distribution exists only so that ``import ansible_host`` keeps working
after the package was renamed to ``ansible-pyhost`` in 0.2.0. New code should
import from ``ansible_pyhost``; this shim will be removed in 0.3.
"""

from __future__ import annotations

import warnings

from ansible_pyhost import *  # noqa: F401,F403
from ansible_pyhost import __all__ as __all__
from ansible_pyhost import __version__ as __version__

warnings.warn(
    "The 'ansible-host' package was renamed to 'ansible-pyhost'. "
    "Import from 'ansible_pyhost' instead; this alias will be removed in 0.3.",
    DeprecationWarning,
    stacklevel=2,
)
