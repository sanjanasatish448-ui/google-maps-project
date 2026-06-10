import os
import sys
import json
import argparse
import urllib.request
import urllib.error
import urllib.parse

def load_env(env_path=None):
    if env_path is None:
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    
    env_vars = {}
    if not os.path.exists(env_path):
        return env_vars
        
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                key, val = line.split('=', 1)
                env_vars[key.strip()] = val.strip()
    return env_vars

def main():
    parser = argparse.ArgumentParser(description="Search leads from Airtable.")
    parser.add_argument("--city", help="City name to find in the address field")
    parser.add_argument("--service", help="Service type (e.g. plumber)")
    parser.add_argument("--min-rating", type=float, default=0.0, help="Minimum rating value")
    parser.add_argument("--status", default="lead", help="Status of the lead (default: lead)")
    parser.add_argument("--count", type=int, default=5, help="Number of records to return")
    
    args = parser.parse_args()
    
    # Load env variables
    env = load_env()
    api_key = env.get("AIRTABLE_API_KEY")
    base_id = env.get("AIRTABLE_BASE_ID")
    table_name = env.get("AIRTABLE_TABLE_NAME")
    
    if not api_key or not base_id or not table_name:
        print("Error: Missing API configurations in .env")
        sys.exit(1)
        
    # Build filterByFormula
    formulas = []
    if args.city:
        # Check if city name is within the address (case insensitive check using FIND)
        formulas.append(f"FIND(LOWER('{args.city}'), LOWER({{address}}))")
    if args.service:
        formulas.append(f"LOWER({{service}}) = LOWER('{args.service}')")
    if args.min_rating is not None:
        formulas.append(f"{{rating}} >= {args.min_rating}")
    if args.status:
        formulas.append(f"LOWER({{Status}}) = LOWER('{args.status}')")
        
    if len(formulas) > 1:
        formula = f"AND({', '.join(formulas)})"
    elif len(formulas) == 1:
        formula = formulas[0]
    else:
        formula = ""
        
    params = {
        "sort[0][field]": "rating",
        "sort[0][direction]": "desc",
        "maxRecords": str(args.count)
    }
    if formula:
        params["filterByFormula"] = formula
        
    query_string = urllib.parse.urlencode(params)
    url = f"https://api.airtable.com/v0/{base_id}/{urllib.parse.quote(table_name)}?{query_string}"
    
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("User-Agent", "Mozilla/5.0")
    
    try:
        with urllib.request.urlopen(req) as response:
            body = response.read().decode('utf-8')
            res_data = json.loads(body)
            records = res_data.get("records", [])
            
            # Map back to lead schema
            results = []
            for record in records:
                fields = record.get("fields", {})
                lead = {
                    "name": fields.get("Name"),
                    "service": fields.get("service"),
                    "address": fields.get("address"),
                    "website": fields.get("website", ""),
                    "phone": fields.get("phone", ""),
                    "email": fields.get("email", ""),
                    "rating": fields.get("rating"),
                    "date_created": fields.get("date_created"),
                    "status": fields.get("Status")
                }
                results.append(lead)
                
            print(json.dumps(results, indent=2))
            
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.reason}")
        try:
            err_body = e.read().decode('utf-8')
            print("Details:", err_body)
        except:
            pass
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
