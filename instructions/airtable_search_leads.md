# Workflow Instruction: airtable_search_leads

This workflow searches the Airtable Leads table based on specified filters, sorts them by rating (highest first), and returns the results.

## Inputs
The workflow accepts the following filter parameters:
- `city` (string): The city name to find in the lead's address.
- `service` (string): The type of service/business (e.g. "coffee shop").
- `min_rating` (float): The minimum rating to filter by.
- `status` (string): The lead status (e.g. "lead").
- `count` (integer): The maximum number of results to return.

## Execution Steps
1. **Load Environment:** Read the Airtable credentials (`AIRTABLE_API_KEY`, `AIRTABLE_BASE_ID`, `AIRTABLE_TABLE_NAME`) from the `.env` file.
2. **Build Formula:** Construct the Airtable `filterByFormula` parameter to combine the filters using `AND`:
   - Match city in address: `FIND('{city}', {address})`
   - Match service: `{service} = '{service}'`
   - Match minimum rating: `{rating} >= {min_rating}`
   - Match status: `{Status} = '{status}'`
3. **Set Sorting:** Add the sorting parameters to sort by `rating` in descending order (`desc`).
4. **Set Limit:** Pass `maxRecords={count}` to limit the output.
5. **Send Request:** Perform a `GET` request to the Airtable table endpoint:
   `GET https://api.airtable.com/v0/{baseId}/{tableName}?filterByFormula=...&sort[0][field]=rating&sort[0][direction]=desc&maxRecords=...`
6. **Output Results:** Print the retrieved leads in JSON format to stdout.

## Expected Output
A JSON array containing the matching leads sorted by rating (highest first).
