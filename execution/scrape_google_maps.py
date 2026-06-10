import os
import sys
import json
import argparse
import re
import ssl
import urllib.request
import urllib.parse
from datetime import datetime, timezone

def load_env(env_path=None):
    if env_path is None:
        # Check current directory and up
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

def fetch_places(query, api_key):
    encoded_query = urllib.parse.quote(query)
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?query={encoded_query}&key={api_key}"
    
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Mozilla/5.0")
    
    try:
        with urllib.request.urlopen(req) as response:
            body = response.read().decode('utf-8')
            data = json.loads(body)
            if data.get("status") == "OK":
                return data.get("results", [])
            elif data.get("status") == "ZERO_RESULTS":
                return []
            else:
                print(f"Places API Error Status: {data.get('status')}. Error Message: {data.get('error_message', 'No details')}")
                return []
    except Exception as e:
        print(f"Network error querying Places API: {e}")
        return []

def fetch_place_details(place_id, api_key):
    url = f"https://maps.googleapis.com/maps/api/place/details/json?place_id={place_id}&fields=name,formatted_address,website,rating,formatted_phone_number&key={api_key}"
    
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Mozilla/5.0")
    
    try:
        with urllib.request.urlopen(req) as response:
            body = response.read().decode('utf-8')
            data = json.loads(body)
            if data.get("status") == "OK":
                return data.get("result", {})
            else:
                return {}
    except Exception as e:
        print(f"Error fetching place details for {place_id}: {e}")
        return {}

def extract_email_from_website(url_str):
    if not url_str:
        return ""
        
    # Standardize URL format
    if not url_str.startswith("http://") and not url_str.startswith("https://"):
        url_str = "http://" + url_str
        
    print(f"Scraping website for email: {url_str}")
    
    # Bypass SSL errors (common on local business sites)
    ctx = ssl._create_unverified_context()
    
    req = urllib.request.Request(url_str)
    req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36")
    
    try:
        with urllib.request.urlopen(req, timeout=5, context=ctx) as response:
            html = response.read().decode('utf-8', errors='ignore')
            # Regex for email
            email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,4}"
            emails = re.findall(email_pattern, html)
            
            # Filter matches
            for email in emails:
                email_lower = email.lower()
                # Skip false positives that look like image file suffixes or assets
                if any(email_lower.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.pdf', '.css', '.js', '.html']):
                    continue
                if '@' in email:
                    return email
    except Exception as e:
        print(f"Failed to scrape website {url_str}: {e}")
        
    return ""

def main():
    parser = argparse.ArgumentParser(description="Scrape leads from Google Places API.")
    parser.add_argument("--service", required=True, help="Type of service/business (e.g. plumber)")
    parser.add_argument("--city", required=True, help="City (e.g. Miami)")
    parser.add_argument("--count", type=int, required=True, help="Exact number of leads to scrape")
    
    args = parser.parse_args()
    
    # Load env variables
    env = load_env()
    api_key = env.get("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("Error: GOOGLE_MAPS_API_KEY is not set in .env")
        sys.exit(1)
        
    query = f"{args.service} in {args.city}"
    print(f"Scraping up to {args.count} leads for: '{query}'")
    
    # 1. Fetch search results
    raw_results = fetch_places(query, api_key)
    print(f"Found {len(raw_results)} total search results.")
    
    # Limit to the requested count
    target_results = raw_results[:args.count]
    
    leads = []
    
    for i, place in enumerate(target_results):
        place_id = place.get("place_id")
        name = place.get("name")
        address = place.get("formatted_address")
        rating = place.get("rating")
        
        print(f"[{i+1}/{len(target_results)}] Fetching details for '{name}'...")
        
        # 2. Get details (website and phone) using details API
        website = ""
        phone = ""
        email = ""
        if place_id:
            details = fetch_place_details(place_id, api_key)
            website = details.get("website", "")
            phone = details.get("formatted_phone_number", "")
            
            # Scrape email from website if available
            if website:
                email = extract_email_from_website(website)
            
        lead = {
            "name": name,
            "service": args.service,
            "address": address,
            "website": website if website else "",
            "rating": rating if rating is not None else None,
            "phone": phone if phone else "",
            "email": email if email else "",
            "date_created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": "lead"
        }
        leads.append(lead)
        
    # Ensure we output exactly `count` leads or fewer if not enough exist
    print(f"Successfully scraped {len(leads)} leads.")
    
    # Save to .tmp/scraped_leads.json and .tmp/scraped_leads.csv
    project_dir = os.path.dirname(os.path.dirname(__file__))
    tmp_dir = os.path.join(project_dir, '.tmp')
    os.makedirs(tmp_dir, exist_ok=True)
    
    # Save JSON
    json_path = os.path.join(tmp_dir, 'scraped_leads.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(leads, f, indent=2)
    print(f"Leads written to JSON: {json_path}")
    
    # Save CSV
    import csv
    csv_path = os.path.join(tmp_dir, 'scraped_leads.csv')
    fieldnames = ["name", "service", "address", "website", "rating", "phone", "email", "date_created", "status"]
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)
    print(f"Leads written to CSV: {csv_path}")
    print(json.dumps(leads, indent=2))

if __name__ == "__main__":
    main()
