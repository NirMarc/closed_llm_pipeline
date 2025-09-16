#!/usr/bin/env python3
"""
Example script showing how to add new meter mappings dynamically.

This demonstrates how to maintain and extend the meter mapping system
over time as new variations are discovered.
"""

from meter_comparison import MeterComparison

def demonstrate_adding_mappings():
    """Show how to add new meter mappings."""
    
    print("🔧 METER MAPPING MAINTENANCE EXAMPLE")
    print("=" * 50)
    
    with MeterComparison() as comparator:
        # Example: Suppose we discover a new variation that's not mapped
        new_variation = "anushtup_variant"
        canonical_form = "anuṣṭubh"
        
        print(f"📝 Testing unknown variation: '{new_variation}'")
        before_mapping = comparator.normalize_meter_name(new_variation)
        print(f"   Before mapping: '{new_variation}' → '{before_mapping}'")
        
        # Add the new mapping
        print(f"\n🔧 Adding mapping: '{new_variation}' → '{canonical_form}'")
        comparator.add_meter_mapping(new_variation, canonical_form)
        
        # Test again
        after_mapping = comparator.normalize_meter_name(new_variation)
        print(f"   After mapping: '{new_variation}' → '{after_mapping}'")
        
        # Show current mapping count
        all_mappings = comparator.get_all_mappings()
        canonical_meters = comparator.get_canonical_meters()
        
        print("\n📊 Current system status:")
        print(f"   Total mappings: {len(all_mappings)}")
        print(f"   Canonical meters: {len(canonical_meters)}")
        
        print("\n📋 Some example mappings:")
        examples = [
            ("anuṣṭubh", "anuṣṭubh"),
            ("anuṣṭup", "anuṣṭubh"), 
            ("sloka", "anuṣṭubh"),
            ("arya", "āryā"),
            ("sardulvikridita", "śārdūlavikrīḍita")
        ]
        
        for variant, _ in examples:
            if variant in all_mappings:
                print(f"   '{variant}' → '{all_mappings[variant]}'")

def show_mapping_maintenance_workflow():
    """Show typical workflow for maintaining mappings."""
    
    print("\n🔄 TYPICAL MAINTENANCE WORKFLOW")
    print("=" * 50)
    
    print("""
When you encounter a new meter name variation:

1. 🔍 Test if it's already mapped:
   >>> comparator = MeterComparison()
   >>> result = comparator.normalize_meter_name("new_variation")
   >>> print(f"Maps to: {result}")

2. 🔧 If not mapped, add it:
   >>> comparator.add_meter_mapping("new_variation", "canonical_form")

3. ✅ Verify the mapping works:
   >>> result = comparator.normalize_meter_name("new_variation")
   >>> print(f"Now maps to: {result}")

4. 💾 Update the METER_MAPPINGS in meter_comparison.py for persistence

Common scenarios to add mappings for:
- Different transliteration schemes (IAST, HK, SLP, etc.)
- Alternative spellings (with/without diacritics)
- Regional variations
- Historical variations
- API-specific naming conventions
""")

if __name__ == "__main__":
    demonstrate_adding_mappings()
    show_mapping_maintenance_workflow()
    print("\n✅ Mapping maintenance example completed!")
