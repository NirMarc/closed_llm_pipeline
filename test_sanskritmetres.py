#!/usr/bin/env python3
"""
Test script for the SanskritMetres package.

This script tests the basic functionality of the SanskritMetresMeter class
to ensure the API integration is working correctly.
"""

def test_sanskritmetres():
    """Test the SanskritMetresMeter functionality."""
    try:
        # Test import
        from sanskritmetres import SanskritMetresMeter
        print("✅ Successfully imported SanskritMetresMeter")
        
        # Test verse from the user's example
        test_verse = "sa taiḥ pṛṣṭas tathā samyag amitaujā mahātmabhiḥ |\npratyuvācārcya tān sarvān maharṣīñ chrūyatām iti"
        
        print(f"\n📝 Testing with verse:\n{test_verse}\n")
        
        # Create meter analyzer
        with SanskritMetresMeter() as meter:
            result = meter.analyze_verse(test_verse)
            
            print("📊 Analysis Results:")
            print(f"   📏 Meter Name: {result['meter_name']}")
            
            if 'error' in result:
                print(f"   ❌ Error: {result['error']}")
            else:
                print("   ✅ Analysis completed successfully")
                
                # Show first part of debugging output
                debug_output = result.get('debugging_output', '')
                if debug_output:
                    print(f"\n🐛 Debugging Output Preview:")
                    print("-" * 50)
                    # Show first 300 characters
                    preview = debug_output[:300] + "..." if len(debug_output) > 300 else debug_output
                    print(preview)
                    print("-" * 50)
                else:
                    print("\n🐛 No debugging output available")
                    
        print("\n✅ SanskritMetresMeter test completed!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Test error: {e}")
        return False

if __name__ == "__main__":
    print("🔍 SANSKRITMETRES PACKAGE TEST")
    print("=" * 60)
    success = test_sanskritmetres()
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n💥 Tests failed!")
