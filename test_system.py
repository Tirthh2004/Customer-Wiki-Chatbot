"""
Simple test script to verify the system is working
"""

import os
import sys

def check_file(filename):
    """Check if file exists"""
    exists = os.path.exists(filename)
    status = "✓" if exists else "❌"
    print(f"  {status} {filename}")
    return exists

def test_database():
    """Test database creation"""
    print("\n[1] Testing Database...")
    try:
        from db_manager import DatabaseManager
        db = DatabaseManager()
        
        if not os.path.exists(db.db_path):
            print("  Database not found. Creating...")
            db.build_database()
        else:
            print(f"  ✓ Database exists: {db.db_path}")
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return False

def test_schema():
    """Test schema generation"""
    print("\n[2] Testing Schema...")
    try:
        from schema_analyzer import SchemaAnalyzer
        analyzer = SchemaAnalyzer()
        
        if not os.path.exists(analyzer.output_path):
            print("  Schema not found. Generating...")
            analyzer.generate_schema_context()
        else:
            print(f"  ✓ Schema exists: {analyzer.output_path}")
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return False

def test_validator():
    """Test SQL validator"""
    print("\n[3] Testing Validator...")
    try:
        from validator import SQLValidator
        validator = SQLValidator()
        
        # Test valid query
        result = validator.validate_query("SELECT * FROM Entity_Company")
        if result['valid']:
            print("  ✓ Valid query accepted")
        else:
            print("  ❌ Valid query rejected")
            return False
        
        # Test LIMIT clause blocking
        result = validator.validate_query("SELECT * FROM Entity_Company LIMIT 10")
        if not result['valid']:
            print("  ✓ LIMIT clause blocked (correct)")
        else:
            print("  ❌ LIMIT clause not blocked")
            return False
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return False

def main():
    print("="*60)
    print("System Test")
    print("="*60)
    
    # Check files
    print("\nChecking files...")
    files = [
        'config.py',
        'db_manager.py',
        'schema_analyzer.py',
        'validator.py',
        'query_orchestrator.py',
        'chatbot.py',
        'requirements.txt'
    ]
    
    all_exist = all(check_file(f) for f in files)
    
    if not all_exist:
        print("\n❌ Some files are missing!")
        return
    
    # Test components
    tests = [
        test_database,
        test_schema,
        test_validator
    ]
    
    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"\n❌ Test failed: {str(e)}")
            results.append(False)
    
    # Summary
    print("\n" + "="*60)
    print("Summary")
    print("="*60)
    
    if all(results):
        print("\n✓ All tests passed!")
        print("\nSystem is ready. Run: python chatbot.py")
    else:
        print("\n❌ Some tests failed")
        print("\nPlease check:")
        print("1. Azure credentials in config.py")
        print("2. CSV files in Data folder")
        print("3. Dependencies installed (pip install -r requirements.txt)")

if __name__ == "__main__":
    main()
