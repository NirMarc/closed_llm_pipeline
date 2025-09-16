"""
SanskritMetresMeter: A comprehensive interface to the sanskritmetres.appspot.com Sanskrit meter analysis API.

This module provides a class-based interface for analyzing Sanskrit verses,
identifying meters, and extracting prosodic patterns using the sanskritmetres.appspot.com web service.
"""

import re
from typing import Any, Dict, List
from bs4 import BeautifulSoup
try:
    from .sanskritmetres_client import SanskritMetresClient
    from .sanskritmetres_const import (
        BASE_URL, MAX_RETRIES, BACKOFF_BASE, TIMEOUT
    )
except ImportError:
    from sanskritmetres_client import SanskritMetresClient
    from sanskritmetres_const import (
        BASE_URL, MAX_RETRIES, BACKOFF_BASE, TIMEOUT
    )

class SanskritMetresMeter:
    """
    A comprehensive interface to the sanskritmetres.appspot.com Sanskrit meter analysis API.

    This class provides methods to analyze Sanskrit verses for meter identification,
    syllable patterns, and prosodic analysis using the sanskritmetres.appspot.com web service.

    Features:
        - Meter identification (Anuṣṭup, Triṣṭubh, Jagatī, etc.)
        - Debugging output with detailed analysis
        - Robust error handling with retries and backoff
        - HTML response parsing

    Example:
        >>> meter = SanskritMetresMeter()
        >>> result = meter.analyze_verse("sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti")
        >>> print(f"Meter: {result['meter_name']}")
        >>> print(result['debugging_output'])
    """

    def __init__(self,
                 base_url: str = BASE_URL,
                 timeout: float = TIMEOUT,
                 max_retries: int = MAX_RETRIES,
                 backoff_base: float = BACKOFF_BASE):
        """
        Initialize the SanskritMetresMeter analyzer.

        Args:
            base_url (str): Base URL for the sanskritmetres.appspot.com API
            timeout (float): Request timeout in seconds
            max_retries (int): Maximum number of retry attempts
            backoff_base (float): Exponential backoff multiplier for retries
        """
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base

        # Initialize the HTTP client
        self.client = SanskritMetresClient(
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff_base=backoff_base
        )

    def analyze_verse(self, input_verse: str) -> Dict[str, Any]:
        """
        Analyze a Sanskrit verse for meter identification and prosodic patterns.

        Args:
            input_verse (str): Sanskrit verse text to analyze

        Returns:
            Dict[str, Any]: Analysis results containing:
                - meter_name (str): Identified meter name (e.g., "Anuṣṭup")
                - debugging_output (str): Detailed debugging information from the API
                - raw_html (str): Full HTML response from the API
                - error (str, optional): Error message if analysis failed

        Example:
            >>> meter = SanskritMetresMeter()
            >>> result = meter.analyze_verse("sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ")
            >>> print(f"Meter: {result['meter_name']}")  # "Anuṣṭup"
            >>> print(f"Debug: {result['debugging_output']}")
        """
        if not input_verse or not input_verse.strip():
            return self._error_response("Input verse cannot be empty")
        if not self._is_verse(input_verse):
            return self._error_response("Input text is not a verse")

        form_data = {"input_verse": input_verse.strip()}
        response = self.client.api_request(method="POST", url=self.base_url, data=form_data)
        
        if not response["ok"]:
            return self._error_response(f"API request failed: {response['error']}")
        
        resp_obj = response["response"]
        html_content = resp_obj.text
        
        meter_name = self._extract_meter_name(html_content)
        debugging_output = self._extract_debugging_output(html_content)
        
        return {
            "meter_name": meter_name,
            "debugging_output": debugging_output,
            "raw_html": html_content
        }

    def get_meter_name_only(self, verse_text: str) -> str:
        """
        Extract only the meter name from the API response.
        
        Args:
            verse_text (str): Sanskrit verse text to analyze
            
        Returns:
            str: Meter name or error message
            
        Example:
            >>> meter_analyzer = SanskritMetresMeter()
            >>> meter_name = meter_analyzer.get_meter_name_only("sa taiḥ pṛṣṭas tathā samyag")
            >>> print(meter_name)  # "Anuṣṭup"
        """
        result = self.analyze_verse(verse_text)
        return result.get("meter_name", result.get("error", "Unknown"))

    def get_debugging_output_only(self, verse_text: str) -> str:
        """
        Extract only the debugging output from the API response.
        
        Args:
            verse_text (str): Sanskrit verse text to analyze
            
        Returns:
            str: Debugging output or error message
            
        Example:
            >>> meter_analyzer = SanskritMetresMeter()
            >>> debug_info = meter_analyzer.get_debugging_output_only("sa taiḥ pṛṣṭas tathā samyag")
            >>> print(debug_info)  # Shows scanning patterns, identification details, etc.
        """
        result = self.analyze_verse(verse_text)
        return result.get("debugging_output", result.get("error", "No debugging output available"))

    def batch_analyze(self, verses: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze multiple verses in batch.

        Args:
            verses (List[str]): List of Sanskrit verses to analyze

        Returns:
            List[Dict[str, Any]]: List of analysis results for each verse

        Example:
            >>> meter_analyzer = SanskritMetresMeter()
            >>> verses = ["verse1", "verse2", "verse3"]
            >>> results = meter_analyzer.batch_analyze(verses)
            >>> for i, result in enumerate(results):
            >>>     print(f"Verse {i+1}: {result['meter_name']}")
        """
        results = []
        for verse in verses:
            result = self.analyze_verse(verse)
            results.append(result)
        return results

    def close(self):
        """Close the underlying HTTP client."""
        if self.client:
            self.client.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def _extract_meter_name(self, html_content: str) -> str:
        """
        Extract meter name from HTML response.
        
        Args:
            html_content (str): HTML response from API
            
        Returns:
            str: Extracted meter name or 'Unknown'
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Look for the meter name in the pattern: "The metre is: <font size="+2">Anuṣṭup (Śloka) (अनुष्टुप् (श्लोक))</font>"
            # We extract only "Anuṣṭup" (before the first parenthesis)
            meter_paragraph = soup.find('p', string=lambda text: text and 'The metre is:' in text)
            if meter_paragraph:
                font_tag = meter_paragraph.find('font')
                if font_tag:
                    meter_text = font_tag.get_text().strip()
                    # Extract only the meter name before any parentheses (e.g., "Anuṣṭup" from "Anuṣṭup (Śloka)")
                    match = re.match(r'^([^(]+)', meter_text)
                    if match:
                        return match.group(1).strip()
                    return meter_text
            
            # Alternative: look for any font tag with size="+2" which typically contains the meter name
            font_tags = soup.find_all('font', {'size': '+2'})
            for font_tag in font_tags:
                meter_text = font_tag.get_text().strip()
                if meter_text:
                    # Extract only the meter name before any parentheses (e.g., "Anuṣṭup" from "Anuṣṭup (Śloka)")
                    match = re.match(r'^([^(]+)', meter_text)
                    if match:
                        return match.group(1).strip()
                    return meter_text
            
            return "Unknown"
        except (AttributeError, TypeError, ValueError) as exc:
            return f"Error parsing meter name: {str(exc)}"

    def _extract_debugging_output(self, html_content: str) -> str:
        """
        Extract debugging output from HTML response.
        
        Args:
            html_content (str): HTML response from API
            
        Returns:
            str: Extracted debugging output or empty string
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Look for debugging output section
            debug_section = soup.find('p', string=lambda text: text and 'Debugging output:' in text)
            if not debug_section:
                return ""
            
            # Find all details tags after the debugging output paragraph
            debugging_parts = []
            current_element = debug_section.find_next_sibling()
            
            while current_element:
                if current_element.name == 'details':
                    summary = current_element.find('summary')
                    pre = current_element.find('pre')
                    
                    if summary and pre:
                        summary_text = summary.get_text().strip()
                        pre_text = pre.get_text().strip()
                        debugging_parts.append(f"{summary_text}:\n{pre_text}")
                elif current_element.name == 'hr':
                    # Stop at the next horizontal rule
                    break
                
                current_element = current_element.find_next_sibling()
            
            return "\n\n".join(debugging_parts)
        except (AttributeError, TypeError, ValueError) as exc:
            return f"Error parsing debugging output: {str(exc)}"

    def _error_response(self, error_msg: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            "meter_name": "Error",
            "debugging_output": "",
            "raw_html": "",
            "error": error_msg
        }

    # TODO: placeholder - needs to be implemented
    def _is_verse(self, verse_text: str) -> bool:
        """Check if verse has a recognized meter."""
        return True

if __name__ == "__main__":
    TEST_VERSE = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
    print("🔍 SANSKRITMETRES METER ANALYSIS")
    print("=" * 60)
    print(f"📝 Input verse:\n{TEST_VERSE}\n")
    
    with SanskritMetresMeter() as meter_analyzer:
        analysis = meter_analyzer.analyze_verse(TEST_VERSE)

    print("📊 Analysis Results:")
    print(f"   📏 Meter Name: {analysis['meter_name']}")
    
    if 'error' in analysis:
        print(f"   ❌ Error: {analysis['error']}")
    
    print("\n🐛 Debugging Output:")
    print("-" * 50)
    print(analysis.get('debugging_output', 'No debugging output available'))
    print("-" * 50)

    print("\n✅ SanskritMetresMeter class ready for use!")
