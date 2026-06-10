import os
import sys
import json
import time
import subprocess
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

# Load env variables globally
env = load_env()
TELEGRAM_BOT_TOKEN = env.get("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = env.get("GEMINI_API_KEY")

def send_telegram_message(chat_id, text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    req = urllib.request.Request(url, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "Mozilla/5.0")
    
    data = json.dumps(payload).encode('utf-8')
    try:
        with urllib.request.urlopen(req, data=data) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Error sending message to Telegram: {e}")
        return None

def parse_message_intent(message_text):
    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY is not set.")
        return {"intent": "unknown"}
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    
    prompt = f"""You are a Telegram chatbot NLU parser. Analyze the user's message and determine the correct intent.
Output ONLY a raw valid JSON object. Do not wrap it in markdown code blocks or any other formatting.

Possible intents:
1. "scrape_and_save": When the user wants to search, find, or scrape leads/businesses from Google Maps.
   Required fields:
   - "intent": "scrape_and_save"
   - "service": The type of business (string, e.g., "plumber")
   - "city": The city/location (string, e.g., "Miami")
   - "count": The number of businesses to find (integer, default is 5 if not specified)

2. "search_leads": When the user wants to search, filter, or retrieve leads already saved in Airtable.
   Required fields:
   - "intent": "search_leads"
   - "service": The service type (string, optional, null if not specified)
   - "city": The city (string, optional, null if not specified)
   - "min_rating": Minimum rating (float, optional, null if not specified)
   - "status": The status (string, optional, null if not specified)
   - "count": The maximum number of results to show (integer, default is 5 if not specified)

3. "unknown": For general greetings, generic chit-chat, or requests that don't match the workflows.
   Required fields:
   - "intent": "unknown"

Message to parse: "{message_text}"
"""

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }
    
    req = urllib.request.Request(url, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "Mozilla/5.0")
    
    data = json.dumps(payload).encode('utf-8')
    try:
        with urllib.request.urlopen(req, data=data) as response:
            body = response.read().decode('utf-8')
            res_data = json.loads(body)
            candidates = res_data.get("candidates", [])
            if candidates:
                text_out = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                
                # Clean up potential markdown formatting (```json ... ```)
                cleaned = text_out.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[1]
                if cleaned.endswith("```"):
                    cleaned = cleaned.rsplit("\n", 1)[0]
                cleaned = cleaned.strip()
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:].strip()
                
                return json.loads(cleaned)
    except Exception as e:
        print(f"Error parsing intent with Gemini: {e}")
        
    return {"intent": "unknown"}

def handle_scrape_and_save(chat_id, service, city, count):
    send_telegram_message(chat_id, f"🔍 *Starting search* for {count} '{service}' in {city}...")
    
    project_dir = os.path.dirname(os.path.dirname(__file__))
    
    # 1. Run scrape_google_maps.py
    scrape_script = os.path.join(project_dir, 'execution', 'scrape_google_maps.py')
    print(f"Executing: {scrape_script} for {service} in {city}")
    
    try:
        res = subprocess.run([
            sys.executable, scrape_script,
            "--service", service,
            "--city", city,
            "--count", str(count)
        ], capture_output=True, text=True, check=True)
        print("Scrape output:", res.stdout)
    except subprocess.CalledProcessError as e:
        send_telegram_message(chat_id, f"❌ Failed to scrape Google Maps: {e.stderr or e.stdout}")
        return
        
    # 2. Run airtable_save_leads.py
    save_script = os.path.join(project_dir, 'execution', 'airtable_save_leads.py')
    print(f"Executing: {save_script}")
    
    try:
        res = subprocess.run([
            sys.executable, save_script
        ], capture_output=True, text=True, check=True)
        print("Save output:", res.stdout)
    except subprocess.CalledProcessError as e:
        send_telegram_message(chat_id, f"❌ Failed to save leads to Airtable: {e.stderr or e.stdout}")
        return
        
    # 3. Load scraped leads from .tmp/scraped_leads.json to get accurate count and details
    scraped_leads_path = os.path.join(project_dir, '.tmp', 'scraped_leads.json')
    saved_leads = []
    if os.path.exists(scraped_leads_path):
        try:
            with open(scraped_leads_path, 'r', encoding='utf-8') as f:
                saved_leads = json.load(f)
        except Exception as e:
            print(f"Error reading JSON from '{scraped_leads_path}': {e}")
            
    # Sort in memory by rating descending (highest first)
    saved_leads = sorted(saved_leads, key=lambda x: x.get('rating') or 0.0, reverse=True)
        
    # 4. Reply with results and summary
    response_lines = [
        f"✅ *Successfully saved {len(saved_leads)} leads to Airtable!*",
        "",
        "📋 *Top Results Summary:*"
    ]
    
    for idx, lead in enumerate(saved_leads):
        rating_str = f"⭐️ {lead.get('rating')}" if lead.get('rating') else "No rating"
        website_str = f"[Website]({lead.get('website')})" if lead.get('website') else "No website"
        contact_info = []
        if lead.get("phone"):
            contact_info.append(f"📞 {lead.get('phone')}")
        if lead.get("email"):
            contact_info.append(f"✉️ {lead.get('email')}")
        contact_str = " | ".join(contact_info) if contact_info else "No contact details"
        response_lines.append(
            f"{idx+1}. *{lead.get('name')}* - {rating_str} - {website_str}\n   📍 {lead.get('address')}\n   {contact_str}"
        )
        
    send_telegram_message(chat_id, "\n".join(response_lines))

def handle_search_leads(chat_id, city, service, min_rating, status, count):
    send_telegram_message(chat_id, "🔍 Searching Airtable database...")
    
    project_dir = os.path.dirname(os.path.dirname(__file__))
    search_script = os.path.join(project_dir, 'execution', 'airtable_search_leads.py')
    
    cmd = [sys.executable, search_script]
    if city:
        cmd.extend(["--city", city])
    if service:
        cmd.extend(["--service", service])
    if min_rating is not None:
        cmd.extend(["--min-rating", str(min_rating)])
    if status:
        cmd.extend(["--status", status])
    cmd.extend(["--count", str(count)])
    
    print(f"Executing search: {' '.join(cmd)}")
    
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        leads = json.loads(res.stdout)
    except Exception as e:
        send_telegram_message(chat_id, f"❌ Failed to search Airtable: {e}")
        return
        
    if not leads:
        send_telegram_message(chat_id, "ℹ️ No matching leads found in Airtable.")
        return
        
    response_lines = [
        f"🔍 *Found {len(leads)} matching leads in Airtable:*",
        ""
    ]
    
    for idx, lead in enumerate(leads):
        rating_str = f"⭐️ {lead.get('rating')}" if lead.get('rating') else "No rating"
        website_str = f"[Website]({lead.get('website')})" if lead.get('website') else "No website"
        contact_info = []
        if lead.get("phone"):
            contact_info.append(f"📞 {lead.get('phone')}")
        if lead.get("email"):
            contact_info.append(f"✉️ {lead.get('email')}")
        contact_str = " | ".join(contact_info) if contact_info else "No contact details"
        response_lines.append(
            f"{idx+1}. *{lead.get('name')}* ({lead.get('service')})\n   Rating: {rating_str} | {website_str}\n   📍 {lead.get('address')}\n   {contact_str}"
        )
        
    send_telegram_message(chat_id, "\n".join(response_lines))

def handle_message(update):
    message = update.get("message") or update.get("edited_message")
    if not message:
        return
        
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "")
    
    if not chat_id or not text:
        return
        
    print(f"Received message: '{text}' from chat_id {chat_id}")
    
    # Send quick typing indicator
    # (Optional, but makes it feel premium)
    
    # Parse intent
    parsed = parse_message_intent(text)
    intent = parsed.get("intent", "unknown")
    print(f"Gemini parsed intent: {json.dumps(parsed)}")
    
    if intent == "scrape_and_save":
        service = parsed.get("service")
        city = parsed.get("city")
        count = parsed.get("count", 5)
        
        if not service or not city:
            send_telegram_message(chat_id, "❌ Sorry, I couldn't determine the service type or city. Try asking like: 'Find 5 plumbers in Miami'.")
        else:
            handle_scrape_and_save(chat_id, service, city, count)
            
    elif intent == "search_leads":
        city = parsed.get("city")
        service = parsed.get("service")
        min_rating = parsed.get("min_rating")
        status = parsed.get("status")
        count = parsed.get("count", 5)
        
        handle_search_leads(chat_id, city, service, min_rating, status, count)
        
    else:
        # Unknown or generic chatter
        help_text = (
            "👋 Hello! I am your Google Maps Leads Assistant.\n\n"
            "Here is what I can do:\n"
            "1️⃣ *Scrape and save new leads* to Airtable:\n"
            "   👉 _'Find 5 plumbers in Miami'_\n"
            "   👉 _'Get 3 coffee shops in Toronto'_\n\n"
            "2️⃣ *Search saved leads* in Airtable:\n"
            "   👉 _'Show me coffee shops in Toronto'_\n"
            "   👉 _'Search for plumbers with a rating above 4.5'_"
        )
        send_telegram_message(chat_id, help_text)

def main():
    if not TELEGRAM_BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN is not set in .env")
        sys.exit(1)
        
    # Get latest update first to skip historical messages on startup
    url_updates = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    req = urllib.request.Request(url_updates)
    req.add_header("User-Agent", "Mozilla/5.0")
    
    offset = 0
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get("ok"):
                result = data.get("result", [])
                if result:
                    offset = result[-1].get("update_id") + 1
    except Exception as e:
        print(f"Error initializing offset: {e}")
        
    print(f"Telegram Bot orchestrator started. Listening starting from offset: {offset}...")
    
    while True:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates?timeout=30&offset={offset}"
        req_poll = urllib.request.Request(url)
        req_poll.add_header("User-Agent", "Mozilla/5.0")
        
        try:
            with urllib.request.urlopen(req_poll) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get("ok"):
                    for update in data.get("result", []):
                        handle_message(update)
                        offset = update.get("update_id") + 1
        except KeyboardInterrupt:
            print("\nShutting down bot...")
            break
        except urllib.error.HTTPError as e:
            print(f"HTTP Error polling updates ({e.code}): {e.reason}")
            time.sleep(5)
        except Exception as e:
            print(f"Error polling updates: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
