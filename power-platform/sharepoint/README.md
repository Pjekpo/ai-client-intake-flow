# SharePoint list: Client Enquiries

The list stores every enquiry and the AI triage the flow writes back. The column names below are used by the Power Apps form, the cloud flow and the Copilot Studio agent flow, so type them exactly (no spaces). `client-enquiries.columns.json` holds the same schema, and the tests check the app uses these names.

## Create it (about 10 minutes)

1. Go to your SharePoint site (for example `https://<tenant>.sharepoint.com/sites/UpwardForge`). Create a team site called **Upward Forge** if you don't have one.
2. **New > List > Blank list**. Name: `Client Enquiries`.
3. Add the columns below with **+ Add column**. Use the name in the first column of the table exactly as written.
4. For **Status**, add the six choices in order and set the default value to `New`.
5. For **LeadScore**, set decimal places to 0, minimum 0, maximum 100.
6. For the three plain-text **Multiple lines of text** columns, turn off "Use enhanced rich text".

| Column | Type | Filled by | Notes |
|---|---|---|---|
| Title | Single line of text (built in) | Form | The person's full name. Keep the name Title. Required. |
| Email | Single line of text | Form | Checked by the form and the API. |
| Company | Single line of text | Form | |
| Phone | Single line of text | Form | |
| ServiceInterest | Single line of text | Form | |
| Budget | Single line of text | Form | |
| Message | Multiple lines of text | Form | Plain text. |
| Source | Single line of text | Form | `Power Apps form` or `Copilot Studio agent`. |
| Status | Choice | Flow | New, Triaged, Replied, Manual reply, Spam, Failed. Default New. |
| Category | Single line of text | Flow | |
| Urgency | Single line of text | Flow | |
| LeadScore | Number | Flow | 0 decimals, 0 to 100. |
| Summary | Multiple lines of text | Flow | Plain text. |
| SuggestedNextStep | Single line of text | Flow | |
| DraftSubject | Single line of text | Flow | |
| DraftReply | Multiple lines of text | Flow | Plain text. |
| NeedsReview | Yes/No | Flow | Default No. |
| ReviewReasons | Multiple lines of text | Flow | Plain text. |
| TriageEngine | Single line of text | Flow | `openai` or `rules`. |

## Useful view

Create a view called **Needs attention**: filter `Status` is `Triaged` or `NeedsReview` is `Yes`, sort by `LeadScore` descending. It works as a simple lead board.
