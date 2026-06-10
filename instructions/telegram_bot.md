# Workflow Instruction: telegram_bot

This workflow implements the main Telegram chatbot orchestrator. It receives user messages, interprets their intent using Gemini, runs the corresponding sub-workflows, and replies to the user on Telegram.

## Execution Steps
1. **Load Environment:** Read API keys and tokens from `.env` file.
2. **Listen for Messages:** Use Telegram `getUpdates` API in a polling loop to check for new messages.
3. **Parse Intent with Gemini:** Send the incoming text to Gemini with instructions to output a structured JSON indicating the intent:
   - **Intent 1: `scrape_and_save`**
     Parameters: `service`, `city`, `count`
   - **Intent 2: `search_leads`**
     Parameters: `city`, `service`, `min_rating`, `status`, `count`
   - **Intent 3: `unknown`** (for generic chatter or unsupported inputs)
4. **Execute Sub-Workflows:**
   - For `scrape_and_save`:
     1. Run `execution/scrape_google_maps.py` with the parsed arguments.
     2. Run `execution/airtable_save_leads.py`.
     3. Run `execution/airtable_search_leads.py` to get the top saved leads.
     4. Send a success message to the Telegram user, highlighting the top results.
   - For `search_leads`:
     1. Run `execution/airtable_search_leads.py` with the parsed arguments.
     2. Send the formatted search results back to the Telegram user.
   - For `unknown`:
     1. Send a friendly response explaining the capabilities of the bot (e.g., "I can help you find leads on Google Maps and search them. Try saying: 'Find 5 plumbers in Miami'").
5. **Acknowledge Update:** Keep track of the last processed `update_id` to avoid reprocessing messages.

## Example Chatbot Flow
- **User sends:** "Find 5 plumbers in Miami"
- **Gemini parses:** `{"intent": "scrape_and_save", "service": "plumber", "city": "Miami", "count": 5}`
- **Bot executes:** Scrapes 5 plumbers in Miami, saves to Airtable, queries top results, and sends them to the user.
