"""
MeterComparison: A class that compares meter analysis results from multiple APIs.

This module provides a comprehensive comparison tool that analyzes Sanskrit verses
using both skrutable.info and sanskritmetres.appspot.com APIs, then compares
and validates the results against known meter patterns.
"""

import warnings
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

# Import the meter analysis classes
try:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from skrutable.skrutable_meter import SkrutableMeter
    SKRUTABLE_AVAILABLE = True
except ImportError:
    SKRUTABLE_AVAILABLE = False
    warnings.warn("SkrutableMeter not available - skrutable analysis will be skipped")

try:
    from sanskritmetres.sanskritmetres_meter import SanskritMetresMeter
    SANSKRITMETRES_AVAILABLE = True
except ImportError:
    SANSKRITMETRES_AVAILABLE = False
    warnings.warn("SanskritMetresMeter not available - sanskritmetres analysis will be skipped")

@dataclass
class MeterResult:
    """Container for meter analysis results from a single API."""
    api_name: str
    meter_name: str
    normalized_name: str
    raw_result: Dict[str, Any]
    success: bool
    error: Optional[str] = None

@dataclass
class ComparisonResult:
    """Container for comparison results between multiple APIs."""
    input_verse: str
    skrutable_result: Optional[MeterResult]
    sanskritmetres_result: Optional[MeterResult]
    meters_match: bool
    consensus_meter: Optional[str]
    warnings: List[str]
    all_results: Dict[str, MeterResult]

class MeterComparison:
    """
    A comprehensive meter analysis and comparison tool.
    
    This class analyzes Sanskrit verses using multiple APIs and compares
    the results, handling variations in meter name formatting and providing
    warnings when results don't match.
    
    Features:
        - Dual API analysis (skrutable.info and sanskritmetres.appspot.com)
        - Intelligent meter name mapping and normalization
        - Known meter validation against common Sanskrit meters
        - Comprehensive warning system for genuine mismatches
        - Detailed comparison reporting
    
    Example:
        >>> comparator = MeterComparison()
        >>> result = comparator.compare_meters("sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ")
        >>> print(f"Consensus: {result.consensus_meter}")
        >>> print(f"Match: {result.meters_match}")
    """
    
    # Comprehensive meter mapping - maps various spellings/transliterations to canonical forms
    METER_MAPPINGS = {
        # Anuṣṭubh variations (most common meter)
        'anuṣṭubh': 'anuṣṭubh',
        'anuṣṭup': 'anuṣṭubh',  # Same meter, different spelling
        'anustubh': 'anuṣṭubh',
        'anustup': 'anuṣṭubh',
        'anushtubh': 'anuṣṭubh',
        'anushtup': 'anuṣṭubh',
        'vaktra': 'anuṣṭubh',    # Alternative name
        'śloka': 'anuṣṭubh',     # Common alternative name
        'sloka': 'anuṣṭubh',
        
        # Āryā variations
        'āryā': 'āryā',
        'arya': 'āryā',
        'aarya': 'āryā',
        
        # Indravajrā variations
        'indravajrā': 'indravajrā',
        'indravajra': 'indravajrā',
        
        # Upajāti variations
        'upajāti': 'upajāti',
        'upajati': 'upajāti',
        
        # Upendravajrā variations
        'upendravajrā': 'upendravajrā',
        'upendravajra': 'upendravajrā',
        
        # Drutavilambita variations
        'drutavilambita': 'drutavilambita',
        
        # Narkuṭaka variations
        'narkuṭaka': 'narkuṭaka',
        'narkutaka': 'narkuṭaka',
        
        # Puṣpitāgrā variations
        'puṣpitāgrā': 'puṣpitāgrā',
        'pushpitagra': 'puṣpitāgrā',
        'puspitaagraa': 'puṣpitāgrā',
        
        # Pṛthvī variations
        'pṛthvī': 'pṛthvī',
        'prithvi': 'pṛthvī',
        'prthvi': 'pṛthvī',
        
        # Pramitākṣarā variations
        'pramitākṣarā': 'pramitākṣarā',
        'pramitakshara': 'pramitākṣarā',
        'pramitaaksharaa': 'pramitākṣarā',
        
        # Praharṣiṇī variations
        'praharṣiṇī': 'praharṣiṇī',
        'praharsini': 'praharṣiṇī',
        'praharshinii': 'praharṣiṇī',
        
        # Mañjubhāṣiṇī variations
        'mañjubhāṣiṇī': 'mañjubhāṣiṇī',
        'manjubhashini': 'mañjubhāṣiṇī',
        'manjubhaashinii': 'mañjubhāṣiṇī',
        
        # Mandākrāntā variations
        'mandākrāntā': 'mandākrāntā',
        'mandakranta': 'mandākrāntā',
        'mandaakraantaa': 'mandākrāntā',
        
        # Mālabhāriṇī variations
        'mālabhāriṇī': 'mālabhāriṇī',
        'malabharini': 'mālabhāriṇī',
        'maalabhaariinii': 'mālabhāriṇī',
        
        # Mālinī variations
        'mālinī': 'mālinī',
        'malini': 'mālinī',
        'maalinii': 'mālinī',
        
        # Rathoddhatā variations
        'rathoddhatā': 'rathoddhatā',
        'rathuddhata': 'rathoddhatā',
        'rathoddhata': 'rathoddhatā',
        
        # Rucirā variations
        'rucirā': 'rucirā',
        'rucira': 'rucirā',
        'ruciraa': 'rucirā',
        
        # Vaṃśamālā variations
        'vaṃśamālā': 'vaṃśamālā',
        'vamsamala': 'vaṃśamālā',
        'vamsamaalaa': 'vaṃśamālā',
        
        # Vaṃśastha variations
        'vaṃśastha': 'vaṃśastha',
        'vamsastha': 'vaṃśastha',
        
        # Vasantatilaka variations
        'vasantatilaka': 'vasantatilaka',
        'vasantatilakaa': 'vasantatilaka',
        
        # Viyoginī variations
        'viyoginī': 'viyoginī',
        'viyogini': 'viyoginī',
        'viyoginii': 'viyoginī',
        
        # Śārdūlavikrīḍita variations
        'śārdūlavikrīḍita': 'śārdūlavikrīḍita',
        'sardulvikridita': 'śārdūlavikrīḍita',
        'saarduulavikrīdita': 'śārdūlavikrīḍita',
        'shardulvikridita': 'śārdūlavikrīḍita',
        
        # Śālinī variations
        'śālinī': 'śālinī',
        'salini': 'śālinī',
        'saalinii': 'śālinī',
        'shalini': 'śālinī',
        
        # Śikhariṇī variations
        'śikhariṇī': 'śikhariṇī',
        'sikharini': 'śikhariṇī',
        'sikhariinii': 'śikhariṇī',
        'shikharini': 'śikhariṇī',
        
        # Sragdharā variations
        'sragdharā': 'sragdharā',
        'sragdhara': 'sragdharā',
        'sragdharaa': 'sragdharā',
        
        # Hariṇī variations
        'hariṇī': 'hariṇī',
        'harini': 'hariṇī',
        'hariinii': 'hariṇī',
    }
    
    # Canonical meter names (the "official" forms we want to use)
    CANONICAL_METERS = set(METER_MAPPINGS.values())
    
    def __init__(self):
        """Initialize the MeterComparison with available meter analyzers."""
        self.skrutable_analyzer = SkrutableMeter() if SKRUTABLE_AVAILABLE else None
        self.sanskritmetres_analyzer = SanskritMetresMeter() if SANSKRITMETRES_AVAILABLE else None
        
        if not SKRUTABLE_AVAILABLE and not SANSKRITMETRES_AVAILABLE:
            raise ImportError("Neither SkrutableMeter nor SanskritMetresMeter is available")
    
    def normalize_meter_name(self, meter_name: str) -> str:
        """
        Normalize and map meter names to canonical forms.
        
        This method uses a comprehensive mapping system to handle different
        spellings, transliterations, and alternative names for the same meter.
        
        Args:
            meter_name (str): Raw meter name from API
            
        Returns:
            str: Canonical meter name or 'unknown' if not recognized
        """
        if not meter_name or meter_name in ['Unknown', 'Error', 'Not recognized as verse']:
            return 'unknown'
        
        # Clean up the input
        clean_name = meter_name.lower().strip()
        
        # Remove extra whitespace and common parenthetical additions
        clean_name = re.sub(r'\s+', ' ', clean_name)
        clean_name = re.sub(r'\s*\([^)]*\)\s*', '', clean_name)  # Remove (Śloka), etc.
        clean_name = clean_name.strip()
        
        # First, try direct mapping
        if clean_name in self.METER_MAPPINGS:
            return self.METER_MAPPINGS[clean_name]
        
        # If no direct match, try with basic diacritic normalization
        normalized = clean_name
        basic_replacements = {
            'ā': 'a', 'ī': 'i', 'ū': 'u', 'ṛ': 'r', 'ḷ': 'l',
            'ṃ': 'm', 'ḥ': 'h', 'ṅ': 'n', 'ñ': 'n', 'ṭ': 't',
            'ḍ': 'd', 'ṇ': 'n', 'ś': 's', 'ṣ': 's'
        }
        
        for old, new in basic_replacements.items():
            normalized = normalized.replace(old, new)
        
        # Try mapping the normalized version
        if normalized in self.METER_MAPPINGS:
            return self.METER_MAPPINGS[normalized]
        
        # If still no match, return the cleaned version
        return clean_name
    
    def is_known_meter(self, meter_name: str) -> str:
        """
        Check if a meter name is known and return its canonical form.
        
        Args:
            meter_name (str): Meter name to check
            
        Returns:
            str: Canonical meter name if known, 'unknown' if not recognized
        """
        canonical = self.normalize_meter_name(meter_name)
        return canonical if canonical in self.CANONICAL_METERS else 'unknown'
    
    def analyze_with_skrutable(self, verse: str) -> MeterResult:
        """
        Analyze verse using SkrutableMeter.
        
        Args:
            verse (str): Sanskrit verse text
            
        Returns:
            MeterResult: Analysis results from skrutable API
        """
        if not self.skrutable_analyzer:
            return MeterResult(
                api_name="skrutable",
                meter_name="unavailable",
                normalized_name="unavailable",
                raw_result={},
                success=False,
                error="SkrutableMeter not available"
            )
        
        try:
            analysis_result = self.skrutable_analyzer.analyze_verse(verse)
            meter_name = analysis_result.get('meter_name', 'Unknown')
            success = analysis_result.get('is_verse', False) and meter_name not in ['Unknown', 'Error']
            
            return MeterResult(
                api_name="skrutable",
                meter_name=meter_name,
                normalized_name=self.normalize_meter_name(meter_name),
                raw_result=analysis_result,
                success=success,
                error=analysis_result.get('error')
            )
        except (ConnectionError, TimeoutError, ValueError) as e:
            return MeterResult(
                api_name="skrutable",
                meter_name="error",
                normalized_name="error",
                raw_result={},
                success=False,
                error=str(e)
            )
    
    def analyze_with_sanskritmetres(self, verse: str) -> MeterResult:
        """
        Analyze verse using SanskritMetresMeter.
        
        Args:
            verse (str): Sanskrit verse text
            
        Returns:
            MeterResult: Analysis results from sanskritmetres API
        """
        if not self.sanskritmetres_analyzer:
            return MeterResult(
                api_name="sanskritmetres",
                meter_name="unavailable",
                normalized_name="unavailable",
                raw_result={},
                success=False,
                error="SanskritMetresMeter not available"
            )
        
        try:
            analysis_result = self.sanskritmetres_analyzer.analyze_verse(verse)
            meter_name = analysis_result.get('meter_name', 'Unknown')
            success = meter_name not in ['Unknown', 'Error', '']
            
            return MeterResult(
                api_name="sanskritmetres",
                meter_name=meter_name,
                normalized_name=self.normalize_meter_name(meter_name),
                raw_result=analysis_result,
                success=success,
                error=analysis_result.get('error')
            )
        except (ConnectionError, TimeoutError, ValueError) as e:
            return MeterResult(
                api_name="sanskritmetres",
                meter_name="error",
                normalized_name="error",
                raw_result={},
                success=False,
                error=str(e)
            )
    
    def compare_meters(self, verse: str) -> ComparisonResult:
        """
        Compare meter analysis results from multiple APIs.
        
        Args:
            verse (str): Sanskrit verse text to analyze
            
        Returns:
            ComparisonResult: Comprehensive comparison results
        """
        # Analyze with both APIs
        skrutable_result = self.analyze_with_skrutable(verse)
        sanskritmetres_result = self.analyze_with_sanskritmetres(verse)
        
        # Collect all results
        all_results = {}
        if skrutable_result.success:
            all_results['skrutable'] = skrutable_result
        if sanskritmetres_result.success:
            all_results['sanskritmetres'] = sanskritmetres_result
        
        # Determine if meters match
        meters_match = False
        consensus_meter = None
        warnings_list = []
        
        if skrutable_result.success and sanskritmetres_result.success:
            # Both APIs succeeded - compare canonical forms
            skrutable_canonical = skrutable_result.normalized_name
            sanskritmetres_canonical = sanskritmetres_result.normalized_name
            
            if skrutable_canonical == sanskritmetres_canonical:
                # Meters match after mapping - this is good!
                meters_match = True
                consensus_meter = skrutable_canonical  # Use canonical form
                
                # Only log a note if the original names were different (but mapped to same)
                if skrutable_result.meter_name.lower() != sanskritmetres_result.meter_name.lower():
                    warnings_list.append(
                        f"Meter names differ but map to same canonical form: "
                        f"skrutable='{skrutable_result.meter_name}' vs "
                        f"sanskritmetres='{sanskritmetres_result.meter_name}' → '{skrutable_canonical}'"
                    )
            else:
                # Genuine mismatch even after mapping
                meters_match = False
                warnings_list.append(
                    f"Genuine meter mismatch: skrutable='{skrutable_result.meter_name}' ({skrutable_canonical}) vs "
                    f"sanskritmetres='{sanskritmetres_result.meter_name}' ({sanskritmetres_canonical})"
                )
                
                # Try to determine consensus based on known meters
                skrutable_known = self.is_known_meter(skrutable_result.meter_name)
                sanskritmetres_known = self.is_known_meter(sanskritmetres_result.meter_name)
                
                if skrutable_known != 'unknown' and sanskritmetres_known == 'unknown':
                    consensus_meter = skrutable_known
                    warnings_list.append("Using skrutable result (known meter)")
                elif sanskritmetres_known != 'unknown' and skrutable_known == 'unknown':
                    consensus_meter = sanskritmetres_known
                    warnings_list.append("Using sanskritmetres result (known meter)")
                else:
                    # Both or neither are known - use skrutable as default
                    consensus_meter = skrutable_canonical
                    warnings_list.append("Using skrutable result as default")
        
        elif skrutable_result.success:
            # Only skrutable succeeded
            consensus_meter = skrutable_result.meter_name
            if not sanskritmetres_result.success:
                warnings_list.append(f"sanskritmetres failed: {sanskritmetres_result.error}")
        
        elif sanskritmetres_result.success:
            # Only sanskritmetres succeeded
            consensus_meter = sanskritmetres_result.meter_name
            if not skrutable_result.success:
                warnings_list.append(f"skrutable failed: {skrutable_result.error}")
        
        else:
            # Both failed
            warnings_list.append("Both APIs failed to analyze the verse")
            warnings_list.append(f"skrutable error: {skrutable_result.error}")
            warnings_list.append(f"sanskritmetres error: {sanskritmetres_result.error}")
        
        # Check if consensus meter is known
        if consensus_meter:
            canonical_consensus = self.is_known_meter(consensus_meter)
            if canonical_consensus == 'unknown':
                warnings_list.append(f"Consensus meter '{consensus_meter}' is not in the list of common meters")
        
        # Issue warnings
        for warning_msg in warnings_list:
            warnings.warn(f"MeterComparison: {warning_msg}", UserWarning)
        
        return ComparisonResult(
            input_verse=verse,
            skrutable_result=skrutable_result if skrutable_result.success else None,
            sanskritmetres_result=sanskritmetres_result if sanskritmetres_result.success else None,
            meters_match=meters_match,
            consensus_meter=consensus_meter,
            warnings=warnings_list,
            all_results=all_results
        )
    
    def batch_compare(self, verses: List[str]) -> List[ComparisonResult]:
        """
        Compare meter analysis for multiple verses.
        
        Args:
            verses (List[str]): List of Sanskrit verses to analyze
            
        Returns:
            List[ComparisonResult]: List of comparison results
        """
        results = []
        for verse in verses:
            verse_result = self.compare_meters(verse)
            results.append(verse_result)
        return results
    
    def get_statistics(self, results: List[ComparisonResult]) -> Dict[str, Any]:
        """
        Get statistics from a batch of comparison results.
        
        Args:
            results (List[ComparisonResult]): List of comparison results
            
        Returns:
            Dict[str, Any]: Statistics summary
        """
        total = len(results)
        matches = sum(1 for r in results if r.meters_match)
        skrutable_success = sum(1 for r in results if r.skrutable_result is not None)
        sanskritmetres_success = sum(1 for r in results if r.sanskritmetres_result is not None)
        both_success = sum(1 for r in results if r.skrutable_result and r.sanskritmetres_result)
        
        return {
            'total_verses': total,
            'exact_matches': matches,
            'match_rate': matches / total if total > 0 else 0,
            'skrutable_success_rate': skrutable_success / total if total > 0 else 0,
            'sanskritmetres_success_rate': sanskritmetres_success / total if total > 0 else 0,
            'both_apis_success_rate': both_success / total if total > 0 else 0
        }
    
    def close(self):
        """Close underlying analyzers."""
        if self.skrutable_analyzer:
            self.skrutable_analyzer.close()
        if self.sanskritmetres_analyzer:
            self.sanskritmetres_analyzer.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def add_meter_mapping(self, variant: str, canonical: str):
        """
        Add a new meter name mapping for future maintenance.
        
        This method allows you to dynamically add new meter name variations
        that should map to canonical forms.
        
        Args:
            variant (str): The variant spelling/name to map
            canonical (str): The canonical form it should map to
            
        Example:
            >>> comparator = MeterComparison()
            >>> comparator.add_meter_mapping("anustup", "anuṣṭubh")
        """
        variant_clean = variant.lower().strip()
        self.METER_MAPPINGS[variant_clean] = canonical
        self.CANONICAL_METERS.add(canonical)
        
    def get_all_mappings(self) -> Dict[str, str]:
        """
        Get all current meter mappings.
        
        Returns:
            Dict[str, str]: Dictionary of variant → canonical mappings
        """
        return self.METER_MAPPINGS.copy()
    
    def get_canonical_meters(self) -> set:
        """
        Get all canonical meter names.
        
        Returns:
            set: Set of canonical meter names
        """
        return self.CANONICAL_METERS.copy()

if __name__ == "__main__":
    # Test the comparison class
    test_verse = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
    
    print("🔍 METER COMPARISON TEST")
    print("=" * 60)
    print(f"📝 Input verse:\n{test_verse}\n")
    
    with MeterComparison() as comparator:
        result = comparator.compare_meters(test_verse)
        
        print("📊 Comparison Results:")
        print(f"   📏 Consensus Meter: {result.consensus_meter}")
        print(f"   🤝 Meters Match: {result.meters_match}")
        
        if result.skrutable_result:
            print(f"   🔧 Skrutable: {result.skrutable_result.meter_name}")
        
        if result.sanskritmetres_result:
            print(f"   🌐 SanskritMetres: {result.sanskritmetres_result.meter_name}")
        
        if result.warnings:
            print("\n⚠️  Warnings:")
            for warning in result.warnings:
                print(f"   - {warning}")
        
        print("\n✅ Meter comparison test completed!")
