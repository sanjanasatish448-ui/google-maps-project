import os
import sys
import json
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
    # Load env variables
    env = load_env()
    api_key = env.get("AIRTABLE_API_KEY")
    base_id = env.get("AIRTABLE_BASE_ID")
    table_name = env.get("AIRTABLE_TABLE_NAME")
    
    if not api_key or not base_id or not table_name:
        print("Error: Missing AIRTABLE_API_KEY, AIRTABLE_BASE_ID, or AIRTABLE_TABLE_NAME in .env")
        sys.exit(1)
        
    # Read scraped leads
    project_dir = os.path.dirname(os.path.dirname(__file__))
    input_path = os.path.join(project_dir, '.tmp', 'scraped_leads.json')
    
    if not os.path.exists(input_path):
        print(f"Error: Input file '{input_path}' not found. Run the scrape_google_maps workflow first.")
        sys.exit(1)
        
    with open(input_path, 'r', encoding='utf-8') as f:
        try:
            leads = json.load(f)
        except Exception as e:
            print(f"Error reading JSON from '{input_path}': {e}")
            sys.exit(1)
            
    if not leads:
        print("No leads to save.")
        sys.exit(0)
        
    print(f"Preparing to upload {len(leads)} leads to Airtable table '{table_name}'...")
    
    # Format records for Airtable
    records = []
    for lead in leads:
        fields = {
            "Name": lead.get("name"),
            "service": lead.get("service"),
            "address": lead.get("address"),
            "website": lead.get("website", ""),
            "phone": lead.get("phone", ""),
            "email": lead.get("email", ""),
            "date_created": lead.get("date_created"),
            "Status": lead.get("status", "lead")
        }
        
        # If rating is available, map it. Otherwise omit or keep None
        rating = lead.get("rating")
        if rating is not None:
            fields["rating"] = rating
            
        records.append({"fields": fields})
        
    # Airtable allows max 10 records per POST request
    chunk_size = 10
    chunks = [records[i:i + chunk_size] for i in range(0, len(records), chunk_size)]
    
    url = f"https://api.airtable.com/v0/{base_id}/{urllib.parse.quote(table_name)}"
    
    success_count = 0
    
    for i, chunk in enumerate(chunks):
        print(f"Uploading batch {i+1}/{len(chunks)} ({len(chunk)} records)...")
        payload = {"records": chunk, "typecast": True}
        
        req = urllib.request.Request(url, method="POST")
        req.add_header("Authorization", f"Bearer {api_key}")
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "Mozilla/5.0")
        
        data = json.dumps(payload).encode('utf-8')
        
        try:
            with urllib.request.urlopen(req, data=data) as response:
                body = response.read().decode('utf-8')
                res_data = json.loads(body)
                batch_success = len(res_data.get("records", []))
                success_count += batch_success
                print(f"-> Batch {i+1} uploaded successfully: saved {batch_success} records.")
        except urllib.error.HTTPError as e:
            print(f"-> Batch {i+1} failed with HTTP Error {e.code}: {e.reason}")
            try:
                err_body = e.read().decode('utf-8')
                err_data = json.loads(err_body)
                print("   Error Details:", json.dumps(err_data, indent=2))
            except:
                pass
        except Exception as e:
            print(f"-> Batch {i+1} failed: {e}")
            
    print(f"\nUpload complete. Successfully saved {success_count} of {len(leads)} leads to Airtable.")

if __name__ == "__main__":
    main()
