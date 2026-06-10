# Workflow Instruction: airtable_save_leads

This workflow reads the scraped leads from the local temporary file and uploads them to the specified Airtable base.

## Inputs
- Reads leads from `.tmp/scraped_leads.json` (created by the `scrape_google_maps` workflow).

## Execution Steps
1. **Load Environment:** Read the Airtable credentials (`AIRTABLE_API_KEY`, `AIRTABLE_BASE_ID`, `AIRTABLE_TABLE_NAME`) from the `.env` file.
2. **Read Scraped Leads:** Load the leads from `.tmp/scraped_leads.json`.
3. **Map Fields:** For each lead, map the fields to the Airtable table columns:
   - `name` ➔ `Name`
   - `service` ➔ `service`
   - `address` ➔ `address`
   - `website` ➔ `website`
   - `rating` ➔ `rating`
   - `date_created` ➔ `date_created`
   - `status` ➔ `Status`
4. **Chunk Requests:** Airtable's record creation API allows a maximum of 10 records per request. Divide the leads into batches of up to 10.
5. **Upload to Airtable:** Send a `POST` request for each batch to the Airtable API:
   `POST https://api.airtable.com/v0/{baseId}/{tableName}`
6. **Print Confirmation:** Print details of successfully saved leads.

## Expected Output
Confirmation message containing the number of successfully saved leads and their names.
