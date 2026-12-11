"""
SQL Validator - Ensures queries are safe and complete
"""

import re
import sqlite3
import config

class SQLValidator:
    def __init__(self):
        self.db_path = config.DATABASE_PATH
    
    def validate_query(self, sql_query):
        """Validate SQL query for safety and completeness"""
        errors = []
        
        # Check for LIMIT clause
        if not config.ALLOW_LIMIT_CLAUSE:
            if re.search(r'\bLIMIT\b', sql_query, re.IGNORECASE):
                # Allow LIMIT if used with ORDER BY (ranking/top-N queries)
                has_order_by = re.search(r'\bORDER\s+BY\b', sql_query, re.IGNORECASE)
                if not has_order_by:
                    errors.append("LIMIT clause without ORDER BY is not allowed - all data must be returned")
        
        # Check for dangerous keywords
        dangerous_keywords = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE']
        for keyword in dangerous_keywords:
            if re.search(rf'\b{keyword}\b', sql_query, re.IGNORECASE):
                errors.append(f"Dangerous keyword '{keyword}' not allowed")
        
        # Basic SQL injection patterns
        injection_patterns = [
            r';\s*DROP',
            r';\s*DELETE',
            r';\s*INSERT',
            r';\s*UPDATE',
            r'UNION.*SELECT',
            r'exec\s*\(',
            r'execute\s*\('
        ]
        
        for pattern in injection_patterns:
            if re.search(pattern, sql_query, re.IGNORECASE):
                errors.append(f"Potential SQL injection pattern detected")
                break
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def check_table_exists(self, table_name):
        """Check if table exists in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
        exists = cursor.fetchone() is not None
        
        conn.close()
        return exists
    
    def extract_tables(self, sql_query):
        """Extract table names from SQL query"""
        # Simple extraction - looks for FROM and JOIN clauses
        tables = []
        
        from_pattern = r'FROM\s+(\w+)'
        join_pattern = r'JOIN\s+(\w+)'
        
        tables.extend(re.findall(from_pattern, sql_query, re.IGNORECASE))
        tables.extend(re.findall(join_pattern, sql_query, re.IGNORECASE))
        
        return list(set(tables))
    
    def validate_and_check(self, sql_query):
        """Complete validation with table existence check"""
        # Basic validation
        result = self.validate_query(sql_query)
        
        if not result['valid']:
            return result
        
        # Check tables exist
        tables = self.extract_tables(sql_query)
        for table in tables:
            if not self.check_table_exists(table):
                result['valid'] = False
                result['errors'].append(f"Table '{table}' does not exist")
        
        return result

if __name__ == "__main__":
    validator = SQLValidator()
    
    # Test queries
    test_queries = [
        "SELECT * FROM Entity_Company",
        "SELECT * FROM Entity_Company LIMIT 10",
        "DROP TABLE Entity_Company",
        "SELECT * FROM NonExistentTable"
    ]
    
    print("Testing Validator:\n")
    for query in test_queries:
        result = validator.validate_and_check(query)
        print(f"Query: {query}")
        print(f"Valid: {result['valid']}")
        if not result['valid']:
            print(f"Errors: {result['errors']}")
        print()
