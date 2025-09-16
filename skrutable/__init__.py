"""
Skrutable: A Python package for Sanskrit meter analysis using skrutable.info API.

This package provides tools for analyzing Sanskrit verses, identifying meters,
and extracting prosodic patterns using the skrutable.info web service.

Modules:
    - skrutable_client: HTTP client with robust error handling and retry logic
    - skrutable_meter: High-level interface for meter analysis
    - skrutable_meter_const: Constants and configuration values

Example:
    >>> from skrutable import SkrutableMeter
    >>> meter = SkrutableMeter()
    >>> result = meter.analyze_verse("sarvadharman parityajya mam ekam saranam vraja")
    >>> print(f"Meter: {result['meter_name']}")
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

# Try to import SkrutableMeter if it exists
try:
    from .skrutable_meter import SkrutableMeter
    __all__ = [
        'SkrutableClient',
        'SkrutableMeter', 
        'api_request',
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
except ImportError:
    # SkrutableMeter not available
    __all__ = [
        'SkrutableClient',
        'api_request',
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

__version__ = "1.0.0"
__author__ = "Sanskrit Analysis Team"
__description__ = "Python package for Sanskrit meter analysis using skrutable.info API"
