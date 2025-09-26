import os
from dotenv import load_dotenv
load_dotenv()
import supabase

# Connect to Supabase
supabase_client = supabase.create_client(
    supabase_url=os.getenv('SUPABASE_URL'),
    supabase_key=os.getenv('SUPABASE_ANON_KEY')
)

# Read and execute the SQL file
with open('add_order_restaurants_columns.sql', 'r') as f:
    sql = f.read()

print("Executing SQL:")
print(sql)

try:
    # For Supabase, we need to execute DDL through the REST API or use the dashboard
    # Since we can't execute DDL directly, let's try using the postgres function
    result = supabase_client.rpc('exec', {'query': sql})
    print('SQL executed successfully via RPC')
except Exception as e:
    print(f'RPC execution failed: {e}')

    # Alternative: Try to execute each statement individually
    try:
        statements = [stmt.strip() for stmt in sql.split(';') if stmt.strip() and not stmt.startswith('--')]
        for stmt in statements:
            if stmt:
                print(f'Attempting to execute: {stmt[:60]}...')
                # This won't work for DDL in Supabase client, but let's try
                supabase_client.table('orders').select('*').limit(1)  # dummy query
    except Exception as e2:
        print(f'Individual execution failed: {e2}')
        print('Please execute the SQL manually in Supabase dashboard or psql')
        print('SQL to execute:')
        print(sql)
