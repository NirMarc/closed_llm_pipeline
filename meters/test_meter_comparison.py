#!/usr/bin/env python3
"""
Test script for the MeterComparison class.

This script demonstrates how to use the MeterComparison class to analyze
Sanskrit verses using multiple APIs and compare their results.
"""

from meter_comparison import MeterComparison

def test_single_verse():
    """Test meter comparison with a single verse."""
    print("🔍 SINGLE VERSE COMPARISON TEST")
    print("=" * 60)
    
    # Test verse from user's example
    test_verse = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
    print(f"📝 Testing verse:\n{test_verse}\n")
    
    with MeterComparison() as comparator:
        result = comparator.compare_meters(test_verse)
        
        print("📊 Comparison Results:")
        print(f"   📏 Consensus Meter: {result.consensus_meter}")
        print(f"   🤝 Meters Match: {result.meters_match}")
        
        if result.results.get('skrutable'):
            print(f"   🔧 Skrutable Result: {result.results.get('skrutable').meter_name}")
            print(f"      Normalized: {result.results.get('skrutable').normalized_name}")
        else:
            print("   🔧 Skrutable: Failed or unavailable")
        
        if result.results.get('sanskritmetres'):
            print(f"   🌐 SanskritMetres Result: {result.results.get('sanskritmetres').meter_name}")
            print(f"      Normalized: {result.results.get('sanskritmetres').normalized_name}")
        else:
            print("   🌐 SanskritMetres: Failed or unavailable")
        
        if result.warnings:
            print(f"\n⚠️  Warnings ({len(result.warnings)}):")
            for i, warning in enumerate(result.warnings, 1):
                print(f"   {i}. {warning}")
        else:
            print("\n✅ No warnings - results match!")
    
    print("\n" + "=" * 60)
    return result

def test_batch_verses():
    """Test meter comparison with multiple verses."""
    print("\n🔍 BATCH VERSE COMPARISON TEST")
    print("=" * 60)
    
    # Sample verses with different meters
    test_verses = [
        "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti",
        "sarvadharman parityajya mam ekam saranam vraja",
        "kathaṃ bhīṣmam ahaṃ saṃkhye droṇaṃ ca madhusūdana"
    ]
    
    with MeterComparison() as comparator:
        results = comparator.batch_compare(test_verses)
        
        print(f"📊 Analyzed {len(test_verses)} verses:")
        for i, result in enumerate(results, 1):
            verse_preview = result.input_verse[:50] + "..." if len(result.input_verse) > 50 else result.input_verse
            print(f"\n   {i}. {verse_preview}")
            print(f"      Consensus: {result.consensus_meter}")
            print(f"      Match: {'✅' if result.meters_match else '❌'}")
            if result.warnings:
                print(f"      Warnings: {len(result.warnings)}")
        
        # Get statistics
        stats = comparator.get_statistics(results)
        print("\n📈 Statistics:")
        print(f"   Total verses: {stats['total_verses']}")
        print(f"   Exact matches: {stats['exact_matches']}")
        print(f"   Match rate: {stats['match_rate']:.1%}")
        print(f"   Skrutable success: {stats['skrutable_success_rate']:.1%}")
        print(f"   SanskritMetres success: {stats['sanskritmetres_success_rate']:.1%}")
        print(f"   Both APIs success: {stats['both_apis_success_rate']:.1%}")
    
    print("\n" + "=" * 60)
    return results

def test_meter_normalization():
    """Test meter name normalization functionality."""
    print("\n🔍 METER NORMALIZATION TEST")
    print("=" * 60)
    
    comparator = MeterComparison()
    
    test_names = [
        "Anuṣṭubh (Śloka)",
        "ANUSTUBH",
        "anuṣṭubh",
        "Āryā",
        "arya",
        "Śārdūlavikrīḍita",
        "sardulvikridita",
        "Unknown",
        "Error"
    ]
    
    print("📝 Testing meter name normalization:")
    for name in test_names:
        normalized = comparator.normalize_meter_name(name)
        is_known = comparator.is_known_meter(name)
        print(f"   '{name}' → '{normalized}' (Known: {'✅' if is_known else '❌'})")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    print("🎯 METER COMPARISON COMPREHENSIVE TEST")
    print("=" * 80)
    
    try:
        # Test single verse
        single_result = test_single_verse()
        
        # Test batch processing
        batch_results = test_batch_verses()
        
        # Test normalization
        test_meter_normalization()
        
        print("\n🎉 All tests completed successfully!")
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("Make sure both skrutable and sanskritmetres modules are available.")
    except (ConnectionError, RuntimeError) as e:
        print(f"❌ Test Error: {e}")
        print("Check your network connection and API availability.")
    
    print("\n" + "=" * 80)
