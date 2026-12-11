"""
Schema Analyzer - Generates schema documentation for LLM context
"""

import sqlite3
import json
import config

class SchemaAnalyzer:
    def __init__(self):
        self.db_path = config.DATABASE_PATH
        self.output_path = config.SCHEMA_OUTPUT
    
    def get_all_tables(self):
        """Get list of all tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        return tables
    
    def get_table_schema(self, table_name):
        """Get detailed schema for a table"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get column info
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        
        # Get sample data (first 3 rows) with actual values
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
        sample_rows = cursor.fetchall()
        column_names = [description[0] for description in cursor.description]
        
        # Get row count
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        row_count = cursor.fetchone()[0]
        
        conn.close()
        
        # Format column info with sample values
        column_info = {}
        for col in columns:
            col_name = col[1]
            # Get sample values for this column
            sample_values = []
            col_index = next((i for i, name in enumerate(column_names) if name == col_name), None)
            if col_index is not None:
                for row in sample_rows:
                    val = row[col_index]
                    if val is not None and val != '':
                        sample_values.append(str(val)[:50])  # Limit length
                
            column_info[col_name] = {
                'type': col[2],
                'primary_key': bool(col[5]),
                'sample_values': list(set(sample_values))[:5]  # First 5 unique samples
            }
        
        return {
            'columns': column_info,
            'row_count': row_count
        }
    
    def identify_relationships(self, tables):
        """Identify foreign key relationships"""
        relationships = []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = cursor.fetchall()
            
            for col in columns:
                col_name = col[1]
                
                # Check if column name suggests FK (ends with ID or _EXD_OBJECT_ID)
                if 'ID' in col_name.upper() and not col[5]:  # Not a PK
                    # Try to find matching table
                    if col_name.endswith('_EXD_OBJECT_ID'):
                        # Extract table name from pattern like COMPANY_EXD_OBJECT_ID
                        potential_table = col_name.replace('_EXD_OBJECT_ID', '')
                    elif col_name.upper().endswith('ID'):
                        potential_table = col_name[:-2]  # Remove 'ID'
                    else:
                        continue
                    
                    # Check various naming patterns
                    for target_table in tables:
                        table_upper = target_table.upper().replace('_', '')
                        potential_upper = potential_table.upper().replace('_', '')
                        
                        if table_upper == potential_upper or table_upper.endswith(potential_upper):
                            relationships.append({
                                'from_table': table,
                                'from_column': col_name,
                                'to_table': target_table,
                                'to_column': col_name
                            })
                            break
        
        conn.close()
        return relationships
    
    def generate_schema_context(self):
        """Generate complete schema documentation"""
        print("=" * 60)
        print("Generating Schema Context...")
        print("=" * 60)
        
        tables = self.get_all_tables()
        print(f"\nAnalyzing {len(tables)} tables...\n")
        
        schema_context = {
            'database': config.DATABASE_PATH,
            'tables': {},
            'relationships': [],
            'business_concepts': self._create_business_concepts()
        }
        
        # Analyze each table
        for table in tables:
            print(f"  Analyzing: {table}")
            schema_context['tables'][table] = self.get_table_schema(table)
        
        # Identify relationships
        print("\nIdentifying relationships...")
        schema_context['relationships'] = self.identify_relationships(tables)
        
        print(f"  Found {len(schema_context['relationships'])} relationships")
        
        # Save to JSON
        with open(self.output_path, 'w') as f:
            json.dump(schema_context, f, indent=2, default=str)
        
        print(f"\nSchema context saved to: {self.output_path}")
        print("=" * 60)
        
        return schema_context
    
    def _create_business_concepts(self):
        """Map business concepts to database columns"""
        return {
            "companies": {
                "table": "Entity_Company",
                "key_columns": ["Entity_ID", "Company_Name", "Company_Category"],
                "status_column": "Company_Status",
                "important_notes": "Use Company_Name for company names. ALWAYS filter company names using LIKE (e.g., Company_Name LIKE '%Ironwood%') because company names have suffixes like 'Inc', 'LLC', 'Corp', 'Ltd'. Company_Category values: 'Prospect', 'Referral Partner', 'Active Customer', 'Past Customer'. Company_Status values: Active, Inactive. Entity_ID is the primary key for JOINs.",
                "description": "Company/customer information"
            },
            "contacts": {
                "table": "entity_contact",
                "key_columns": ["FULL_NAME", "FIRST_NAME", "LAST_NAME", "COMPANY"],
                "important_notes": "COMPANY column contains company NAME (not ID). Use LIKE for matching.",
                "description": "Contact persons for companies"
            },
            "opportunities": {
                "table": "entityopportunity",
                "key_columns": ["Entity_ID", "OPPORTUNITY_NAME", "COMPANY", "OPPORTUNITY_STAGE", "STATUS", "ARR_AMOUNT", "MRR_AMOUNT", "SALES_REPRESENTATIVE", "LEAD_SOURCE", "EXPECTED_CLOSE_DATE"],
                "status_column": "STATUS",
                "important_notes": "Entity_ID is the opportunity ID (e.g. 104843). COMPANY column contains CODES, not names! Use COMPANY_EXD_OBJECT_ID to JOIN to Entity_Company.Entity_ID to get company names (or search OPPORTUNITY_NAME LIKE '%CompanyName%'). Status values: Active (means open/active opportunity), Inactive (means closed). ARR_AMOUNT = Annual Recurring Revenue per opportunity. MRR_AMOUNT = Monthly Recurring Revenue per opportunity. ARR and MRR are SEPARATE financial metrics — never sum them together. When asked for total ARR or revenue across open opportunities, calculate BOTH SUM(ARR_AMOUNT) and SUM(MRR_AMOUNT) and COUNT(*). To get 'open opportunities', filter by STATUS = 'Active' (or OPPORTUNITY_STAGE NOT IN ('Closed Won', 'Closed Lost')). OPPORTUNITY_STAGE values: Discovery, Qualification, Proposal Sent, Negotiation, On Hold, Closed Won, Closed Lost. SALES_REPRESENTATIVE = the sales rep name. LEAD_SOURCE = where the opportunity came from.",
                "join_example": "JOIN Entity_Company ON entityopportunity.COMPANY_EXD_OBJECT_ID = Entity_Company.Entity_ID",
                "description": "Sales opportunities with ARR/MRR financial data"
            },
            "opportunity_stages": {
                "description": "Opportunity pipeline stages in order from earliest to latest",
                "stage_order": [
                    {"stage": "Discovery", "order": 1, "meaning": "Initial contact and needs assessment"},
                    {"stage": "Qualification", "order": 2, "meaning": "Evaluating fit and budget"},
                    {"stage": "Proposal Sent", "order": 3, "meaning": "Formal proposal submitted (also 'Proposal')"},
                    {"stage": "Negotiation", "order": 4, "meaning": "Terms being negotiated, last stage before close"},
                    {"stage": "Closed Won", "order": 5, "meaning": "Deal closed successfully"}
                ],
                "important_notes": "On Hold and Closed Lost are NOT active pipeline progression stages. 'Furthest along' means the highest stage order number. Use CASE WHEN to assign numeric order for sorting: CASE OPPORTUNITY_STAGE WHEN 'Discovery' THEN 1 WHEN 'Qualification' THEN 2 WHEN 'Proposal Sent' THEN 3 WHEN 'Proposal' THEN 3 WHEN 'Negotiation' THEN 4 WHEN 'Closed Won' THEN 5 ELSE 0 END"
            },
            "placements": {
                "table": "entity_placement",
                "key_columns": ["Entity_ID", "RESOURCE_NAME", "RESOURCE_NAME_EXD_OBJECT_ID", "CUSTOMER_NAME", "POSITION", "ACTIVE", "DEPARTMENT", "BILLING_AMOUNT"],
                "status_column": "ACTIVE",
                "important_notes": "Entity_ID is placement ID. POSITION = job title (e.g. Accountant, Executive Assistant, Recruiter). ACTIVE values: 'Active - Placed' (currently working), 'Active - Terminated' (scheduled to terminate), 'Inactive' (on bench), 'Inactive - Terminated'. CUSTOMER_NAME = company name (e.g. 'Northwind Energy Ltd'). ALWAYS use LIKE for customer matching: CUSTOMER_NAME LIKE '%Northwind Energy%'. BILLING_AMOUNT = monthly billing amount for this placement (formatted like '16,540', clean with CAST(REPLACE(BILLING_AMOUNT, ',', '') AS REAL)). RESOURCE_NAME_EXD_OBJECT_ID is the FK to relay_user.Entity_ID — use this to resolve the real person identity. For department queries, use the DEPARTMENT column directly in this table.",
                "description": "Employee placements at customer sites. Use POSITION column for job titles. Use BILLING_AMOUNT for billing/revenue analysis."
            },
            "relay_users": {
                "table": "relay_user",
                "key_columns": ["Entity_ID", "Preferred_Full_Name", "Job_Title", "Employee_Type", "Bench_Status", "User_Status", "Email_Address"],
                "important_notes": "This is the AUTHORITATIVE source for employee/resource identity. Entity_ID is the PK. Preferred_Full_Name (EXACT column name: Preferred_Full_Name) is the REAL person name. Use this table to resolve who a person actually is when joining from entity_placement.RESOURCE_NAME_EXD_OBJECT_ID = relay_user.Entity_ID. The relay_user has the true name, job title, bench status, and employment details.",
                "description": "Employee/resource master data — the single source of truth for person identity"
            },
            "positions_table": {
                "table": "position",
                "key_columns": ["Entity_ID", "POSITION_NAME", "JOB_NAME", "CUSTOMER_NAME"],
                "important_notes": "Entity_ID is position ID. POSITION_NAME contains person names, not job titles! This table is about job openings/requisitions.",
                "description": "Job openings/requisitions"
            },
            "cases": {
                "table": "cases_customer_management",
                "key_columns": ["CASE_ID", "CUSTOMER", "STATUS", "TITLE"],
                "status_column": "STATUS",
                "important_notes": "CASE_ID is the case number. CUSTOMER contains company names (use LIKE '%Name%'). Status values: Open, Closed",
                "description": "Customer management cases"
            },
            "COMPANY_MATCHING_RULES": {
                "description": "CRITICAL rules for filtering by company or customer names",
                "important_notes": "Company names in the database contain suffixes like 'Inc', 'LLC', 'Corp', 'Ltd', 'Co', 'Group'. When a user asks about a company (e.g. 'Northwind energy' or 'Ironwood Logistics'), NEVER use exact match `= 'Northwind energy'`. ALWAYS use case-insensitive partial match `LIKE '%Northwind Energy%'` or `LIKE '%Ironwood Logistics%'` on CUSTOMER_NAME in entity_placement or Company_Name in Entity_Company."
            },
            "FK_RESOLUTION_RULES": {
                "description": "CRITICAL rules for resolving foreign keys and identity",
                "important_notes": "ALL columns ending in _EXD_OBJECT_ID are foreign keys pointing to another table's Entity_ID column. RESOURCE_NAME in entity_placement is FABRICATED per row and UNRELIABLE for identifying people — the same RESOURCE_NAME_EXD_OBJECT_ID FK can show different RESOURCE_NAME values on different rows. To count distinct people or identify who someone is, ALWAYS JOIN entity_placement.RESOURCE_NAME_EXD_OBJECT_ID = relay_user.Entity_ID and use relay_user.Preferred_Full_Name. Similarly, CUSTOMER_NAME_EXD_OBJECT_ID in entity_placement points to Entity_Company.Entity_ID. COMPANY_EXD_OBJECT_ID in entityopportunity points to Entity_Company.Entity_ID.",
                "rules": [
                    "To count distinct people across placements: COUNT(DISTINCT RESOURCE_NAME_EXD_OBJECT_ID)",
                    "To get real person name: JOIN relay_user ON entity_placement.RESOURCE_NAME_EXD_OBJECT_ID = relay_user.Entity_ID, select relay_user.Preferred_Full_Name",
                    "To get company name for opportunity: JOIN Entity_Company ON entityopportunity.COMPANY_EXD_OBJECT_ID = Entity_Company.Entity_ID",
                    "To get company name for placement: use CUSTOMER_NAME directly (it is already a text name) with LIKE '%name%' OR JOIN via CUSTOMER_NAME_EXD_OBJECT_ID = Entity_Company.Entity_ID",
                    "Never match records across tables using display name strings — always use _EXD_OBJECT_ID foreign keys"
                ]
            },
            "QUERY_PATTERNS": {
                "company_with_opportunities": "To get company names with opportunities, JOIN entityopportunity.COMPANY_EXD_OBJECT_ID = Entity_Company.Entity_ID (and filter with Entity_Company.Company_Name LIKE '%Name%')",
                "count_by_company": "GROUP BY company name and use COUNT(*)",
                "active_records": "Use STATUS = 'Active' or ACTIVE = 'Active - Placed'",
                "bench_resources": "entity_placement WHERE ACTIVE = 'Inactive'",
                "customer_info": "Entity_Company has all company details",
                "people_serving_multiple_customers": "SELECT ep.RESOURCE_NAME_EXD_OBJECT_ID, ru.Preferred_Full_Name, ru.Job_Title, COUNT(DISTINCT ep.CUSTOMER_NAME) AS num_customers, GROUP_CONCAT(DISTINCT ep.CUSTOMER_NAME) AS customers, COUNT(*) AS num_placements, SUM(CASE WHEN ep.ACTIVE LIKE 'Active%' THEN 1 ELSE 0 END) AS active_placements FROM entity_placement ep JOIN relay_user ru ON ep.RESOURCE_NAME_EXD_OBJECT_ID = ru.Entity_ID GROUP BY ep.RESOURCE_NAME_EXD_OBJECT_ID HAVING COUNT(DISTINCT ep.CUSTOMER_NAME) > 1 ORDER BY num_customers DESC",
                "total_arr_mrr": "SELECT COUNT(*) as open_opp_count, SUM(CAST(REPLACE(ARR_AMOUNT, ',', '') AS REAL)) as total_arr, SUM(CAST(REPLACE(MRR_AMOUNT, ',', '') AS REAL)) as total_mrr FROM entityopportunity WHERE STATUS = 'Active'",
                "billing_by_resource": "SELECT ep.RESOURCE_NAME_EXD_OBJECT_ID, ru.Preferred_Full_Name, ep.POSITION, ep.ACTIVE, CAST(REPLACE(ep.BILLING_AMOUNT, ',', '') AS REAL) as billing_amount FROM entity_placement ep JOIN relay_user ru ON ep.RESOURCE_NAME_EXD_OBJECT_ID = ru.Entity_ID WHERE ep.CUSTOMER_NAME LIKE '%CompanyName%' ORDER BY billing_amount DESC",
                "opportunity_pipeline": "SELECT eo.Entity_ID, eo.OPPORTUNITY_NAME, eo.OPPORTUNITY_STAGE, eo.ARR_AMOUNT, eo.MRR_AMOUNT, eo.SALES_REPRESENTATIVE, eo.LEAD_SOURCE, eo.EXPECTED_CLOSE_DATE, ec.Company_Name FROM entityopportunity eo JOIN Entity_Company ec ON eo.COMPANY_EXD_OBJECT_ID = ec.Entity_ID WHERE ec.Company_Name LIKE '%CompanyName%' OR eo.OPPORTUNITY_NAME LIKE '%CompanyName%' ORDER BY CASE eo.OPPORTUNITY_STAGE WHEN 'Discovery' THEN 1 WHEN 'Qualification' THEN 2 WHEN 'Proposal Sent' THEN 3 WHEN 'Proposal' THEN 3 WHEN 'Negotiation' THEN 4 WHEN 'Closed Won' THEN 5 ELSE 0 END DESC",
                "important": "Always use Entity_ID for JOINs, not names! Always resolve person identity through relay_user.Preferred_Full_Name! Always use LIKE '%Name%' for company filtering!"
            }
        }
    
    def get_schema_summary(self):
        """Get human-readable schema summary"""
        with open(self.output_path, 'r') as f:
            schema = json.load(f)
        
        summary = []
        summary.append("\nDatabase Schema Summary:")
        summary.append("=" * 60)
        
        # Show business concepts first
        if 'business_concepts' in schema:
            summary.append("\nBUSINESS CONCEPTS:")
            for concept, info in schema['business_concepts'].items():
                if 'description' in info:
                    summary.append(f"\n  {concept.upper()}: {info['description']}")
                    summary.append(f"    Table: {info.get('table', 'N/A')}")
                    if 'key_columns' in info:
                        summary.append(f"    Key columns: {', '.join(info['key_columns'])}")
                    if 'important_notes' in info:
                        summary.append(f"    Note: {info['important_notes']}")
        
        summary.append("\n" + "=" * 60)
        summary.append("\nTABLES:")
        
        for table_name, table_info in schema['tables'].items():
            summary.append(f"\n{table_name} ({table_info['row_count']} rows)")
            summary.append("  Important Columns:")
            # Show first 10 columns with samples
            for i, (col_name, col_info) in enumerate(list(table_info['columns'].items())[:10]):
                pk_marker = " [PK]" if col_info['primary_key'] else ""
                samples = ""
                if col_info.get('sample_values'):
                    samples = f" (e.g., {', '.join(col_info['sample_values'][:2])})"
                summary.append(f"    - {col_name}: {col_info['type']}{pk_marker}{samples}")
            
            if len(table_info['columns']) > 10:
                summary.append(f"    ... and {len(table_info['columns']) - 10} more columns")
        
        if schema['relationships']:
            summary.append("\n" + "=" * 60)
            summary.append("\nRELATIONSHIPS (sample):")
            for rel in schema['relationships'][:10]:
                summary.append(f"  {rel['from_table']}.{rel['from_column']} -> {rel['to_table']}.{rel['to_column']}")
        
        return "\n".join(summary)

if __name__ == "__main__":
    analyzer = SchemaAnalyzer()
    analyzer.generate_schema_context()
    print(analyzer.get_schema_summary())
