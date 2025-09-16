"""
Skrutable: A Python package for Sanskrit meter analysis using multiple APIs.

This package provides tools for analyzing Sanskrit verses, identifying meters,
and extracting prosodic patterns using both skrutable.info and sanskritmetres.appspot.com web services.

Modules:
    - skrutable_client: HTTP client for skrutable.info API
    - skrutable_meter: High-level interface for skrutable.info meter analysis
    - skrutable_meter_const: Constants for skrutable.info API
    - sanskritmetres_client: HTTP client for sanskritmetres.appspot.com API
    - sanskritmetres_meter: High-level interface for sanskritmetres.appspot.com meter analysis
    - sanskritmetres_const: Constants for sanskritmetres.appspot.com API

Example:
    >>> from skrutable import SkrutableMeter, SanskritMetresMeter
    >>> skrutable_meter = SkrutableMeter()
    >>> sanskritmetres_meter = SanskritMetresMeter()
    >>> result1 = skrutable_meter.analyze_verse("sarvadharman parityajya mam ekam saranam vraja")
    >>> result2 = sanskritmetres_meter.analyze_verse("sarvadharman parityajya mam ekam saranam vraja")
    >>> print(f"Skrutable Meter: {result1['meter_name']}")
    >>> print(f"SanskritMetres Meter: {result2['meter_name']}")
"""

from .skrutable_client import SkrutableClient, api_request
from .skrutable_meter_const import (
    BASE_URL,
    TIMEOUT,
    MAX_RETRIES,
    BACKOFF_BASE,
    ALLOWED_SCHEMES,
    ALLOWED_VIRAMA_OPTIONS,
    ALLOWED_RESPLIT_OPTIONS,
    ALLOWED_MELODY_OPTIONS,
    ALLOWED_SCAN_DETAILS
)
from .sanskritmetres.sanskritmetres_client import SanskritMetresClient
from .sanskritmetres.sanskritmetres_client import api_request as sanskritmetres_api_request

# Try to import meter analysis classes if they exist
try:
    from .skrutable_meter import SkrutableMeter
    skrutable_available = True
except ImportError:
    skrutable_available = False

try:
    from .sanskritmetres.sanskritmetres_meter import SanskritMetresMeter
    sanskritmetres_available = True
except ImportError:
    sanskritmetres_available = False

# Build __all__ list based on what's available
__all__ = [
    'SkrutableClient',
    'SanskritMetresClient',
    'api_request',
    'sanskritmetres_api_request',
    'BASE_URL',
    'TIMEOUT',
    'MAX_RETRIES',
    'BACKOFF_BASE',
    'ALLOWED_SCHEMES',
    'ALLOWED_VIRAMA_OPTIONS',
    'ALLOWED_RESPLIT_OPTIONS',
    'ALLOWED_MELODY_OPTIONS',
    'ALLOWED_SCAN_DETAILS'
]

if skrutable_available:
    __all__.append('SkrutableMeter')

if sanskritmetres_available:
    __all__.append('SanskritMetresMeter')

__version__ = "1.0.0"
__author__ = "Sanskrit Analysis Team"
__description__ = "Python package for Sanskrit meter analysis using multiple APIs"
