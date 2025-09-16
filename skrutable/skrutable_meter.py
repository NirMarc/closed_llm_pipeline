"""
SkrutableMeter: A comprehensive interface to the skrutable.info Sanskrit meter analysis API.

This module provides a class-based interface for analyzing Sanskrit verses,
identifying meters, and extracting prosodic patterns using the skrutable.info web service.
"""

import re
from typing import Any, Dict, List
from bs4 import BeautifulSoup
try:
    from .skrutable_client import SkrutableClient
    from .skrutable_meter_const import (
        BASE_URL, MAX_RETRIES, BACKOFF_BASE, ALLOWED_SCHEMES, ALLOWED_VIRAMA_OPTIONS,
        ALLOWED_RESPLIT_OPTIONS, ALLOWED_MELODY_OPTIONS, ALLOWED_SCAN_DETAILS, TIMEOUT
    )
except ImportError:
    from skrutable_client import SkrutableClient
    from skrutable_meter_const import (
        BASE_URL, MAX_RETRIES, BACKOFF_BASE, ALLOWED_SCHEMES, ALLOWED_VIRAMA_OPTIONS,
        ALLOWED_RESPLIT_OPTIONS, ALLOWED_MELODY_OPTIONS, ALLOWED_SCAN_DETAILS, TIMEOUT
    )

class SkrutableMeter:
    """
    A comprehensive interface to the skrutable.info Sanskrit meter analysis API.

    This class provides methods to analyze Sanskrit verses for meter identification,
    syllable patterns, and prosodic analysis using the skrutable.info web service.

    Features:
        - Meter identification (anuṣṭubh, triṣṭubh, jagatī, etc.)
        - Syllable-by-syllable weight analysis (laghu/guru patterns)
        - Detailed prosodic breakdown with gaṇa patterns
        - Robust error handling with retries and backoff
        - Multiple input/output scheme support (IAST, HK, SLP, etc.)

    Example:
        >>> meter = SkrutableMeter()
        >>> result = meter.analyze_verse("sarvadharman parityajya mam ekam saranam vraja")
        >>> print(f"Meter: {result['meter_name']}")
        >>> print(result['meter_text'])
    """

    def __init__(self,
                 base_url: str = BASE_URL,
                 timeout: float = TIMEOUT,
                 max_retries: int = MAX_RETRIES,
                 backoff_base: float = BACKOFF_BASE):
        """
        Initialize the SkrutableMeter analyzer.

        Args:
            base_url (str): Base URL for the skrutable.info API
            timeout (float): Request timeout in seconds
            max_retries (int): Maximum number of retry attempts
            backoff_base (float): Exponential backoff multiplier for retries
        """
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base

        # Available options for API parameters
        self.schemes = ALLOWED_SCHEMES
        self.virama_options = ALLOWED_VIRAMA_OPTIONS
        self.resplit_options = ALLOWED_RESPLIT_OPTIONS
        self.melody_options = ALLOWED_MELODY_OPTIONS
        self.scan_details = ALLOWED_SCAN_DETAILS

        # Initialize the HTTP client
        self.client = SkrutableClient(
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff_base=backoff_base
        )

    def analyze_verse(self,
                      input_text: str,
                      from_scheme: str = "IAST",
                      to_scheme: str = "IAST",
                      virama_option: str = "preserve_space",
                      detailed: bool = True,
                      resplit_option: str = "resplit_lite_keep_mid",
                      melody_option: str = "Madhura Godbole") -> Dict[str, Any]:
        """
        Analyze a Sanskrit verse for meter identification and prosodic patterns.

        Args:
            input_text (str): Sanskrit verse text to analyze
            from_scheme (str): Input transliteration scheme (default: "IAST")
            to_scheme (str): Output transliteration scheme (default: "IAST")
            virama_option (str): Virāma handling option (default: "preserve_space")
            detailed (bool): Include detailed scan analysis (default: True)
            resplit_option (str): Pāda re-splitting option (default: "resplit_lite_keep_mid")
            melody_option (str): Melody reciter option (default: "Madhura Godbole")

        Returns:
            Dict[str, Any]: Analysis results containing:
                - is_verse (bool): Whether text is recognized as having valid meter
                - meter_name (str): Identified meter name (e.g., "anuṣṭubh")
                - meter_text (str): Full prosodic analysis text from API
                - analysis_details (dict): Details of requested analysis options
                - error (str, optional): Error message if analysis failed

        Example:
            >>> meter = SkrutableMeter()
            >>> result = meter.analyze_verse("kathaṃ bhīṣmam ahaṃ saṃkhye")
            >>> print(f"Meter: {result['meter_name']}")
            >>> print(f"Valid verse: {result['is_verse']}")
        """
        if not input_text or not input_text.strip():
            return self._error_response("Input text cannot be empty")
        if not self._is_verse(input_text):
            return self._error_response("Input text is not a verse")
        if from_scheme not in self.schemes:
            return self._error_response(f"Invalid from_scheme: {from_scheme}")
        if to_scheme not in self.schemes:
            return self._error_response(f"Invalid to_scheme: {to_scheme}")

        form_data = self._build_form_data(input_text, from_scheme, to_scheme, virama_option, detailed, resplit_option, melody_option)
        response = self.client.api_request(method="POST", url=self.base_url, data=form_data)
        if not response["ok"]:
            return self._error_response(f"API request failed: {response['error']}")
        resp_obj = response["response"]
        meter_text = self._extract_meter_text(resp_obj)
        if not meter_text:
            return {
                "is_verse": False,
                "meter_name": "Not recognized as verse",
                "meter_text": meter_text,
                "analysis_details": self._get_analysis_details(form_data, detailed)
            }
        meter_name = self._extract_meter_name(meter_text)
        return {
            "is_verse": True,
            "meter_name": meter_name,
            "meter_text": meter_text,
            "analysis_details": self._get_analysis_details(form_data, detailed)
        }

    def is_known_meter(self, verse_text: str) -> bool:
        """
        Simple boolean check if verse has a recognized meter.
        Args:
            verse_text (str): Sanskrit verse text in IAST format
        Returns:
            bool: True if verse has recognized meter, False otherwise

        Example:
            >>> meter_analyzer = SkrutableMeter()
            >>> is_valid = meter_analyzer.is_known_meter("sarvadharman parityajya")
            >>> print(f"Valid meter: {is_valid}")
        """
        result = self.analyze_verse(verse_text, detailed=False)
        return result.get("is_verse", False)

    def get_meter_text_only(self, verse_text: str) -> str:
        """
        Extract only the raw meter analysis text from the API response.
        Args:
            verse_text (str): Sanskrit verse text to analyze
        Returns:
            str: Raw meter analysis text or error message

        Example:
            >>> meter_analyzer = SkrutableMeter()
            >>> analysis = meter_analyzer.get_meter_text_only("kathaṃ bhīṣmam ahaṃ saṃkhye")
            >>> print(analysis)  # Shows laghu/guru patterns, syllable breakdown, etc.
        """
        result = self.analyze_verse(verse_text, detailed=True)
        return result.get("meter_text", result.get("error", "No analysis available"))

    def batch_analyze(self, verses: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze multiple verses in batch.

        Args:
            verses (List[str]): List of Sanskrit verses to analyze

        Returns:
            List[Dict[str, Any]]: List of analysis results for each verse

        Example:
            >>> meter_analyzer = SkrutableMeter()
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

    def _build_form_data(self,
                         input_text: str,
                         from_scheme: str,
                         to_scheme: str,
                         virama_option: str,
                         detailed: bool,
                         resplit_option: str,
                         melody_option: str) -> Dict[str, Any]:
        """Build form data dictionary for API request."""
        return {
            "text_input": input_text.strip(),
            "from_scheme": from_scheme,
            "virAma_option": virama_option,
            "to_scheme": to_scheme,
            "scan_detail": self.scan_details if detailed else [],
            "resplit_option": resplit_option,
            "melody_option": melody_option,
            "skrutable_action": "identify meter"
        }

    def _extract_meter_text(self, response) -> str:
        """
        Extract meter analysis text from HTML response.
        Args:
            response: requests.Response object
        Returns:
            str: Extracted meter text or error message
        """
        try:
            soup = BeautifulSoup(response.text, 'html.parser')
            output_textarea = soup.find('textarea', {'id': 'text_output'})

            if output_textarea:
                return output_textarea.get_text().strip()
            return "Error: Could not find output in HTML response"
        except (AttributeError, TypeError) as exc:
            return f"Error parsing HTML response: {str(exc)}"

    def _extract_meter_name(self, meter_text: str) -> str:
        """
        Extract meter name from the analysis text.
        Args:
            meter_text (str): Raw meter analysis text
        Returns:
            str: Extracted meter name or 'Unknown'
        """
        if not meter_text:
            return "Unknown"

        lines = [line.strip() for line in meter_text.splitlines() if line.strip()]
        if not lines:
            return "Unknown"
        last_line = lines[-1]
        match = re.match(r"^([a-zA-Zāīūṛḷṃḥṅñṭḍṇśṣ]+)\s*\(", last_line)
        if match:
            return match.group(1).strip()
        known_meters = [
            "anuṣṭubh", "triṣṭubh", "jagatī", "śārdūlavikrīḍita",
            "vasantatilakā", "mālinī", "upajāti", "indravajrā",
            "upendravajrā", "vamśastha", "rathoddhatā"
        ]
        for meter_name in known_meters:
            if meter_name in meter_text.lower():
                return meter_name
        return "Unknown"

    def _get_analysis_details(self, form_data: Dict[str, Any], detailed: bool) -> Dict[str, Any]:
        """Get analysis details from form data."""
        if not detailed:
            return {}

        return {
            "weights_requested": "weights" in form_data.get("scan_detail", []),
            "morae_requested": "morae" in form_data.get("scan_detail", []),
            "gaRas_requested": "gaRas" in form_data.get("scan_detail", []),
            "alignment_requested": "alignment" in form_data.get("scan_detail", []),
            "from_scheme": form_data.get("from_scheme"),
            "to_scheme": form_data.get("to_scheme"),
            "resplit_option": form_data.get("resplit_option"),
            "melody_option": form_data.get("melody_option")
        }

    def _error_response(self, error_msg: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            "is_verse": False,
            "meter_name": "Error",
            "meter_text": "",
            "analysis_details": {},
            "error": error_msg
        }
    
    # TODO: place holder - needs to be implomented
    def _is_verse(self, verse_text: str) -> bool:
        """Check if verse has a recognized meter."""
        return True

if __name__ == "__main__":
    TEST_VERSE = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
    print("🔍 SKRUTABLE METER ANALYSIS")
    print("=" * 60)
    print(f"📝 Input verse:\n{TEST_VERSE}\n")
    with SkrutableMeter() as meter_analyzer:
        analysis = meter_analyzer.analyze_verse(TEST_VERSE, detailed=True)

    print("📊 Analysis Results:")
    print(f"   ✅ Is Verse: {analysis['is_verse']}")
    print(f"   📏 Meter Name: {analysis['meter_name']}")
    print(f"   🔧 Analysis Details: {analysis['analysis_details']}")

    if 'error' in analysis:
        print(f"   ❌ Error: {analysis['error']}")

    print("\n📄 Full Meter Analysis:")
    print("-" * 50)
    print(analysis.get('meter_text', 'No analysis available'))
    print("-" * 50)

    print("\n✅ SkrutableMeter class ready for use!")
    