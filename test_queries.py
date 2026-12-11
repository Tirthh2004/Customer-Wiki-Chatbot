"""
Test specific queries to debug issues
"""

import sqlite3
import config

def test_query(description, sql):
    """Execute and display query results"""
    print(f"\n{'='*60}")
    print(f"TEST: {description}")
    print(f"{'='*60}")
    print(f"SQL: {sql}\n")
    
    try:
        conn = sqlite3.connect(config.DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute(sql)
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        print(f"Columns: {', '.join(columns)}")
        print(f"Rows returned: {len(results)}\n")
        
        if results:
            print("Sample results:")
            for i, row in enumerate(results[:5]):
                print(f"\nRow {i+1}:")
                for col, val in zip(columns, row):
                    if val:
                        print(f"  {col}: {val}")
        else:
            print("NO RESULTS!")
        
        conn.close()
        return len(results)
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return 0

# Test queries
print("\n" + "="*60)
print("TESTING KEY QUERIES")
print("="*60)

# 1. How many companies total?
test_query(
    "Total companies in CRM",
    "SELECT COUNT(*) as total FROM Entity_Company"
)

# 2. Companies with specific status
test_query(
    "Active customers",
    "SELECT Company_Name, Company_Status FROM Entity_Company WHERE Company_Status LIKE '%Active%' LIMIT 5"
)

# 3. Contacts
test_query(
    "Total contacts",
    "SELECT COUNT(*) as total FROM entity_contact"
)

# 4. Opportunities
test_query(
    "Open opportunities",
    "SELECT OPPORTUNITY_NAME, COMPANY, OPPORTUNITY_STAGE, STATUS FROM entityopportunity WHERE STATUS = 'Active' LIMIT 5"
)

# 5. Placements - bench status
test_query(
    "Resources on bench",
    "SELECT RESOURCE_NAME, POSITION, ACTIVE, PLACEMENT_STATUS FROM entity_placement WHERE ACTIVE LIKE '%Bench%' OR PLACEMENT_STATUS LIKE '%Bench%' LIMIT 5"
)

# 6. Position title search
test_query(
    "Accountants by position",
    "SELECT POSITION_NAME FROM position WHERE POSITION_NAME LIKE '%Account%' LIMIT 5"
)

# 7. Check what column names exist in position table
test_query(
    "Position table structure",
    "SELECT * FROM position LIMIT 1"
)

# 8. Check Entity_Company for Northwind
test_query(
    "Search for Northwind Logistics",
    "SELECT Company, Company_Name, Company_Status FROM Entity_Company WHERE Company LIKE '%Northwind%' OR Company_Name LIKE '%Northwind%'"
)

# 9. All company names (sample)
test_query(
    "Sample company names",
    "SELECT DISTINCT Company_Name FROM Entity_Company WHERE Company_Name IS NOT NULL LIMIT 10"
)

print("\n" + "="*60)
print("TEST COMPLETE")
print("="*60)
