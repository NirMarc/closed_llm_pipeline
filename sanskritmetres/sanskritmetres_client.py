"""
SanskritMetresClient: HTTP client for the sanskritmetres.appspot.com Sanskrit meter analysis API.

This module provides a robust HTTP client with retry logic, error handling,
and exponential backoff for communicating with the sanskritmetres.appspot.com API.
"""

import time
from typing import Any, Dict, Optional, Mapping, Iterable
import requests
try:
    from .sanskritmetres_const import (
        BASE_URL, TIMEOUT, MAX_RETRIES, BACKOFF_BASE, ALLOW_METHODS_FOR_RETRY
    )
except ImportError:
    from sanskritmetres_const import (
        BASE_URL, TIMEOUT, MAX_RETRIES, BACKOFF_BASE, ALLOW_METHODS_FOR_RETRY
    )

class SanskritMetresClient:
    """
    HTTP client for sanskritmetres.appspot.com API with robust error handling and retry logic.
    
    This client handles all HTTP communication with the sanskritmetres.appspot.com service,
    including automatic retries, exponential backoff, and comprehensive error handling.
    
    Features:
        - Automatic retry with exponential backoff
        - Respect for Retry-After headers
        - Comprehensive error categorization
        - Configurable timeouts and retry limits
        - Support for both GET and POST requests
        
    Example:
        >>> client = SanskritMetresClient()
        >>> response = client.api_request("POST", "https://sanskritmetres.appspot.com/identify", data=form_data)
        >>> if response["ok"]:
        >>>     print("Success:", response["response"].text)
        >>> else:
        >>>     print("Error:", response["error"])
    """
    
    def __init__(self,
                 base_url: str = BASE_URL,
                 timeout: float = TIMEOUT,
                 max_retries: int = MAX_RETRIES,
                 backoff_base: float = BACKOFF_BASE,
                 allow_methods_for_retry: Optional[Iterable[str]] = None,
                 session: Optional[requests.Session] = None):
        """
        Initialize the SanskritMetresClient.
        
        Args:
            base_url (str): Base URL for the sanskritmetres.appspot.com API
            timeout (float): Request timeout in seconds
            max_retries (int): Maximum number of retry attempts
            backoff_base (float): Exponential backoff multiplier for retries
            allow_methods_for_retry (Iterable[str], optional): HTTP methods allowed for retry
            session (requests.Session, optional): Custom session object
        """
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.allow_methods_for_retry = (
            set(allow_methods_for_retry) if allow_methods_for_retry 
            else ALLOW_METHODS_FOR_RETRY
        )
        self.session = session or requests.Session()
    
    def api_request(self,
                    method: str,
                    url: str,
                    *,
                    params: Optional[Dict[str, Any]] = None,
                    data: Optional[Dict[str, Any]] = None,
                    json: Optional[Any] = None,
                    headers: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
        """
        Send HTTP request with retries, backoff, and comprehensive error handling.
        
        This method implements robust HTTP communication with automatic retry logic.
        
        Args:
            method (str): HTTP method (GET, POST, etc.)
            url (str): Target URL for the request
            params (Dict[str, Any], optional): URL parameters for GET requests
            data (Dict[str, Any], optional): Form data for POST requests
            json (Any, optional): JSON payload for requests
            headers (Mapping[str, str], optional): HTTP headers
            
        Returns:
            Dict[str, Any]: Response object with the following structure:
                {
                    "ok": bool,                    # True if request succeeded
                    "status_code": int|None,       # HTTP status code
                    "response": requests.Response|None,  # Response object if successful
                    "error_type": str|None,        # Error category if failed
                    "error": str|None              # Error message if failed
                }
                
        Error Types:
            - "no_content": HTTP 204 (successful but no content)
            - "bad_request": HTTP 400 (client error)
            - "unauthorized": HTTP 401 (authentication required)
            - "forbidden": HTTP 403 (access denied)
            - "not_found": HTTP 404 (resource not found)
            - "unprocessable": HTTP 422 (validation error)
            - "rate_limited": HTTP 429 (too many requests)
            - "server_error": HTTP 5xx (server-side error)
            - "timeout": Request timed out
            - "network_error": Network/connection error
            - "max_retries_exceeded": All retry attempts failed
            - "unexpected_status": Unknown HTTP status code
            
        Example:
            >>> client = SanskritMetresClient()
            >>> form_data = {"input_verse": "verse text"}
            >>> response = client.api_request("POST", "https://sanskritmetres.appspot.com/identify", data=form_data)
            >>> 
            >>> if response["ok"]:
            >>>     print("Analysis:", response["response"].text)
            >>> else:
            >>>     print(f"Error ({response['error_type']}): {response['error']}")
        """
        method = method.upper()
        if method not in self.allow_methods_for_retry:
            raise ValueError(f"Method {method} is not supported")
        attempt = 0
        while attempt <= self.max_retries:
            try:
                resp = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    data=data,
                    json=json,
                    headers=headers,
                    timeout=self.timeout
                )
                status = resp.status_code
                if status == 200:
                    return {
                        "ok": True,
                        "status_code": status,
                        "response": resp,
                        "error_type": None,
                        "error": None
                    }
                if status == 204:
                    return {
                        "ok": False,
                        "status_code": status,
                        "response": resp,
                        "error_type": "no_content",
                        "error": "No content"
                    }
                if status in [400, 401, 403, 404, 422]:
                    error_map = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 422: "unprocessable"}
                    return {
                        "ok": False,
                        "status_code": status,
                        "response": resp,
                        "error_type": error_map.get(status, "client_error"),
                        "error": f"HTTP {status}: {resp.text.strip()[:300]}",
                    }
                if self._should_retry(status):
                    attempt += 1
                    if attempt > self.max_retries:
                        error_type = "rate_limited" if status == 429 else "server_error"
                        return {
                            "ok": False,
                            "status_code": status,
                            "response": resp,
                            "error_type": error_type,
                            "error": f"HTTP {status} after {self.max_retries} retries",
                        }
                    sleep_duration = self._get_retry_delay(resp.headers, attempt)
                    time.sleep(sleep_duration)
                    continue
                return {
                    "ok": False,
                    "status_code": status,
                    "response": resp,
                    "error_type": "unexpected_status",
                    "error": f"Unexpected HTTP {status}",
                }
                
            except requests.Timeout:
                attempt += 1
                if attempt > self.max_retries:
                    return {
                        "ok": False,
                        "status_code": None,
                        "response": None,
                        "error_type": "timeout",
                        "error": (f"Request timed out after {self.timeout}s "
                                  f"(retries: {self.max_retries})"),
                    }
                time.sleep(self.backoff_base ** attempt)
                
            except requests.RequestException as exc:
                return {
                    "ok": False,
                    "status_code": None,
                    "response": None,
                    "error_type": "network_error",
                    "error": str(exc)
                }
        return {
            "ok": False,
            "status_code": None,
            "response": None,
            "error_type": "max_retries_exceeded",
            "error": f"Max retries ({self.max_retries}) exceeded"
        }
  
    def _should_retry(self, status: int) -> bool:
        """
        Determine if an HTTP status code should trigger a retry.
        Args:
            status (int): HTTP status code
        Returns:
            bool: True if the request should be retried
        """
        return status in [429, 500, 502, 503, 504]
    
    def _get_retry_delay(self, headers: Mapping[str, str], attempt: int) -> float:
        """
        Calculate retry delay, respecting Retry-After header if present.
        Args:
            headers (Mapping[str, str]): Response headers
            attempt (int): Current attempt number
        Returns:
            float: Delay in seconds before next retry
        """
        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                return float(retry_after)
            except (ValueError, TypeError):
                pass
        return self.backoff_base ** attempt
    
    def close(self):
        """Close the underlying session."""
        if self.session:
            self.session.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

def api_request(method: str,
                url: str,
                *,
                params: Optional[Dict[str, Any]] = None,
                data: Optional[Dict[str, Any]] = None,
                json: Optional[Any] = None,
                headers: Optional[Mapping[str, str]] = None,
                timeout: float = TIMEOUT,
                max_retries: int = MAX_RETRIES,
                backoff_base: float = BACKOFF_BASE,
                allow_methods_for_retry: Optional[Iterable[str]] = None,
                session: Optional[requests.Session] = None) -> Dict[str, Any]:
    """
    Convenience function that creates a client and makes a single request.
    
    This function provides a simple interface for one-off requests.
    
    Args:
        method (str): HTTP method
        url (str): Target URL
        params (Dict[str, Any], optional): URL parameters
        data (Dict[str, Any], optional): Form data
        json (Any, optional): JSON payload
        headers (Mapping[str, str], optional): HTTP headers
        timeout (float): Request timeout in seconds
        max_retries (int): Maximum retry attempts
        backoff_base (float): Exponential backoff multiplier
        allow_methods_for_retry (Iterable[str], optional): Methods allowed for retry
        session (requests.Session, optional): Custom session
        
    Returns:
        Dict[str, Any]: Same response format as SanskritMetresClient.api_request
        
    Example:
        >>> from skrutable.sanskritmetres_client import api_request
        >>> response = api_request("POST", "https://sanskritmetres.appspot.com/identify", data=form_data)
        >>> if response["ok"]:
        >>>     print("Success!")
    """
    client = SanskritMetresClient(
        timeout=timeout,
        max_retries=max_retries,
        backoff_base=backoff_base,
        allow_methods_for_retry=allow_methods_for_retry,
        session=session
    )
    try:
        return client.api_request(method, url, params=params, data=data, json=json, headers=headers)
    finally:
        client.close()
