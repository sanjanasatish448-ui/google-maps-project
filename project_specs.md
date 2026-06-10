# Project Specification: Google Maps & Airtable Telegram Chatbot

This project implements a Telegram chatbot that processes user messages, determines the intent using Gemini, executes specific lead workflows (scraping Google Maps and managing leads in Airtable), and responds back to the user on Telegram.

## User Inputs
The user sends messages to the Telegram chatbot, which are parsed using Gemini to extract key parameters. Example input: `"Find 5 plumbers in Miami"`

## Workflows
The system includes exactly three workflows:

1. **`scrape_google_maps`**
   - **Input:** `service`, `city`, `count`
   - **Output:** Exactly `count` leads.
   - **Lead Fields:**
     - `name`
     - `service`
     - `address`
     - `website` (if available)
     - `rating` (if available)
     - `date_created` (date scraped)
     - `status` (default: `"lead"`)
     - `phone` (if available)
     - `email` (if available)

2. **`airtable_save_leads`**
   - **Input:** A list of leads obtained from `scrape_google_maps`.
   - **Action:** Uploads the leads to Airtable.
   - **Columns:** Must match the lead fields exactly (`name`, `service`, `address`, `website`, `rating`, `date_created`, `status`, `phone`, `email`).

3. **`airtable_search_leads`**
   - **Input Filters:** `city`, `service`, `minimum rating`, `status`, `count`
   - **Action:** Searches the Airtable base using these filters.
   - **Sorting:** Sorts results by `rating` in descending order (highest first).
   - **Output:** Returns exactly `count` results (or fewer if not enough exist matching the criteria).

## Tools & Services Used
- **Language:** Python 3.10+
- **API Services:**
  - **Telegram Bot API:** For sending and receiving messages.
  - **Google Gemini API:** For intent parsing and message understanding.
  - **Google Maps API (Places API):** For scraping business details.
  - **Airtable API / SDK:** For storing and searching leads.
- **Hosting/Deployment:** Modal (for serverless execution in the cloud)
- **Secrets Management:** Modal Secrets (no hardcoded API keys)

## Expected Outputs
- Newly scraped leads saved in the Airtable base with matching column fields.
- Detailed responses sent back to the user in Telegram confirming completion and reviewing the top results.

## Data Storage
- **Primary Database:** Airtable table with matching lead columns.
- **Local Cache (Optional/Temporary):** Local files under `.tmp/` during development.

## Deployment
- **Platform:** Modal
- **Secrets:** Handled via Modal's secret integration environment variables.

## Definition of Done ("Done")
When the user sends the command: `"Find 5 plumbers in Miami"` to the Telegram bot, the system:
1. Scrapes exactly 5 plumbers in Miami from Google Maps.
2. Saves these 5 leads in the Airtable base.
3. Replies in Telegram confirming completion of the scraping and save process.
4. Reviews the top results directly in the Telegram response.
