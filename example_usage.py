#!/usr/bin/env python3
"""
Example usage of the MeterComparison class.

This script shows how to use the MeterComparison class to analyze Sanskrit verses
and compare results from multiple APIs.
"""

from meters.meter_comparison import MeterComparison

def main():
    """Demonstrate basic usage of MeterComparison."""
    
    # Example verse
    verse = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
    
    print("📚 Sanskrit Meter Analysis Comparison")
    print("=" * 50)
    print(f"Verse: {verse}\n")
    
    # Create comparator and analyze
    with MeterComparison() as comparator:
        result = comparator.compare_meters(verse)
        
        print("Results:")
        print(f"  Consensus Meter: {result.consensus_meter}")
        print(f"  APIs Agree: {'Yes' if result.meters_match else 'No'}")
        
        if result.results.get('skrutable'):
            print(f"  Skrutable: {result.results.get('skrutable').meter_name}")
        
        if result.results.get('sanskritmetres'):
            print(f"  SanskritMetres: {result.results.get('sanskritmetres').meter_name}")
        
        # Show warnings if any
        if result.warnings:
            print("\nWarnings:")
            for warning in result.warnings:
                print(f"  - {warning}")

if __name__ == "__main__":
    main()
