"""
SanskritMetres: A Python package for Sanskrit meter analysis using sanskritmetres.appspot.com API.

This package provides tools for analyzing Sanskrit verses, identifying meters,
and extracting prosodic patterns using the sanskritmetres.appspot.com web service.

Modules:
    - sanskritmetres_client: HTTP client for sanskritmetres.appspot.com API
    - sanskritmetres_meter: High-level interface for sanskritmetres.appspot.com meter analysis
    - sanskritmetres_const: Constants for sanskritmetres.appspot.com API

Example:
    >>> from skrutable.sanskritmetres import SanskritMetresMeter
    >>> meter = SanskritMetresMeter()
    >>> result = meter.analyze_verse("sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ")
    >>> print(f"Meter: {result['meter_name']}")
    >>> print(f"Debug: {result['debugging_output']}")
"""

from .sanskritmetres_client import SanskritMetresClient, api_request
from .sanskritmetres_const import (
    BASE_URL,
    TIMEOUT,
    MAX_RETRIES,
    BACKOFF_BASE,
    ALLOW_METHODS_FOR_RETRY
)

# Try to import SanskritMetresMeter if it exists
try:
    from .sanskritmetres_meter import SanskritMetresMeter
    __all__ = [
        'SanskritMetresClient',
        'SanskritMetresMeter',
        'api_request',
        'BASE_URL',
        'TIMEOUT',
        'MAX_RETRIES',
        'BACKOFF_BASE',
        'ALLOW_METHODS_FOR_RETRY'
    ]
except ImportError:
    # SanskritMetresMeter not available
    __all__ = [
        'SanskritMetresClient',
        'api_request',
        'BASE_URL',
        'TIMEOUT',
        'MAX_RETRIES',
        'BACKOFF_BASE',
        'ALLOW_METHODS_FOR_RETRY'
    ]

__version__ = "1.0.0"
__author__ = "Sanskrit Analysis Team"
__description__ = "Python package for Sanskrit meter analysis using sanskritmetres.appspot.com API"
