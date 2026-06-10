# Workflow Instruction: scrape_google_maps

This workflow searches for businesses on Google Maps based on a specific service type and city, extracts their details, and outputs a list of leads.

## Inputs
The workflow accepts the following parameters:
- `service` (string): The type of service or business to search for (e.g., "plumber", "dentist").
- `city` (string): The city/location to search in (e.g., "Miami", "New York").
- `count` (integer): The exact number of leads to return.

## Execution Steps
1. **Load Environment:** Read the `GOOGLE_MAPS_API_KEY` from the `.env` file.
2. **Execute Text Search:** Query the Google Places Text Search API with the search term `"{service} in {city}"`.
3. **Limit Results:** Extract up to `count` place entries from the results.
4. **Fetch Place Details:** For each extracted place, query the Google Places Details API using its `place_id` to retrieve the website URL and the business phone number (`formatted_phone_number`).
5. **Map to Lead Schema:** Construct a lead record for each place containing:
   - `name`: Business name
   - `service`: Service type queried (e.g. "plumber")
   - `address`: Formatted address of the business
   - `website`: Website URL (if available, else empty string)
   - `rating`: Average customer rating (if available, else null)
   - `phone`: Business phone number (if available from Details API, else empty string)
   - `email`: Scraped email address from the website (if available by checking the website URL, else empty string)
   - `date_created`: Current timestamp (UTC ISO format: `YYYY-MM-DDTHH:MM:SSZ`)
   - `status`: Default value `"lead"`
6. **Save Output:** Write the list of leads as a JSON array to `.tmp/scraped_leads.json`.
7. **Return Results:** Output the resulting list of leads to stdout.

## Expected Output Format
The resulting file `.tmp/scraped_leads.json` will contain a JSON array of lead objects:
```json
[
  {
    "name": "Miami Plumber Pros",
    "service": "plumber",
    "address": "123 Main St, Miami, FL 33101",
    "website": "https://miamiplumberpros.com",
    "rating": 4.8,
    "phone": "+1 305-555-0199",
    "email": "info@miamiplumberpros.com",
    "date_created": "2026-06-10T03:40:00Z",
    "status": "lead"
  }
]
```
