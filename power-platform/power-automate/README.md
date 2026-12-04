# Cloud flow: Intake - triage new enquiry

When a new item lands in **Client Enquiries**, the flow sends it to the triage API through the custom connector, writes the category, score, summary and draft back to the item, and emails you the draft with buttons. Nothing goes to the client until you choose **Send reply**.

```
SharePoint: item created
└─ Scope "Try"
   ├─ Triage an enquiry (custom connector)
   ├─ Condition: category is Spam ─ yes ─> Update item (Status = Spam) ─> Terminate
   ├─ Update item (Status = Triaged, AI fields)
   ├─ Send email with options to you: Send reply / Edit first / I will reply myself
   └─ Switch on your choice
      ├─ Send reply          ─> Send an email (V2) to the client ─> Status = Replied
      ├─ Edit first          ─> Draft an email message in your Outlook ─> Status = Manual reply
      └─ I will reply myself ─> Status = Manual reply
└─ Scope "Catch" (runs only if Try failed or timed out)
   ├─ Update item (Status = Failed)
   └─ Email you a link to the failed run
```

## Before you start

- The **Client Enquiries** list exists (`../sharepoint/README.md`).
- The **Upward Forge Intake** custom connector exists and has a working connection (`../connector/README.md`).
- You are on a Power Automate Premium trial or licence, because custom connectors are premium.

## Build it (about 30 minutes)

Rename each action as shown in **bold**, because the expressions below refer to those names. To enter an expression, click in a field, press `/` (or the **fx** button) and paste it.

1. In the **Upward Forge Intake** solution: **New > Automation > Cloud flow > Automated**. Name `Intake - triage new enquiry`. Trigger: **SharePoint > When an item is created**. Site address: your site. List name: `Client Enquiries`.

2. Add a **Scope** and rename it **Try**. Steps 3 to 8 go inside it.

3. Add **Upward Forge Intake > Triage an enquiry**. Rename it **Triage**. Fill in:

   | Field | Value |
   |---|---|
   | Name | `Title` (dynamic content from the trigger) |
   | Email | `Email` |
   | Message | `Message` |
   | Enquiry ID | expression `string(triggerOutputs()?['body/ID'])` |
   | Company, Phone, Service interest, Budget, Source | the matching trigger fields `Company`, `Phone`, `ServiceInterest`, `Budget`, `Source` |

4. Add a **Condition**, rename it **Is spam**: `body('Triage')?['category']` is equal to `Spam`.
   - **True** branch: add **SharePoint > Update item**, rename **Mark as spam**. Id: trigger `ID`. Title: trigger `Title`. Status Value: `Spam`. Category: `body('Triage')?['category']`. TriageEngine: `body('Triage')?['engine']`. Then add **Control > Terminate**, status **Succeeded**.
   - **False** branch: leave empty.

5. After the condition (still inside **Try**), add **SharePoint > Update item**, rename **Save triage**:

   | Field | Expression |
   |---|---|
   | Id | trigger `ID` |
   | Title | trigger `Title` |
   | Status Value | `Triaged` (type it as a custom value) |
   | Category | `body('Triage')?['category']` |
   | Urgency | `body('Triage')?['urgency']` |
   | LeadScore | `body('Triage')?['lead_score']` |
   | Summary | `body('Triage')?['summary']` |
   | SuggestedNextStep | `body('Triage')?['suggested_next_step']` |
   | DraftSubject | `body('Triage')?['reply_subject']` |
   | DraftReply | `body('Triage')?['reply_body_text']` |
   | NeedsReview | `body('Triage')?['needs_human_review']` |
   | ReviewReasons | `body('Triage')?['review_reasons_text']` |
   | TriageEngine | `body('Triage')?['engine']` |

6. Add **Office 365 Outlook > Send email with options**, rename **Ask Praise**:

   | Field | Value |
   |---|---|
   | To | your own work email address |
   | Subject | `concat(if(body('Triage')?['needs_human_review'], '[Review] ', ''), '[', body('Triage')?['urgency'], ' | ', string(body('Triage')?['lead_score']), '] ', body('Triage')?['category'], ': ', triggerOutputs()?['body/Title'])` |
   | User Options | `Send reply,Edit first,I will reply myself` |
   | Body | `body('Triage')?['review_html']` |
   | Importance | `if(equals(body('Triage')?['urgency'], 'High'), 'High', 'Normal')` |
   | Use only HTML message (advanced) | Yes, so the summary, the draft and the buttons show in every mail client |
   | Show HTML confirmation dialog (advanced) | Yes, so mail filters can't click a button for you |

   The flow waits here until you click a button in the email.

7. Add **Control > Switch**, rename **Your choice**. On: `body('Ask_Praise')?['SelectedOption']`.
   - **Case** `Send reply`:
     1. **Office 365 Outlook > Send an email (V2)**, rename **Send reply to client**. To: trigger `Email`. Subject: `body('Triage')?['reply_subject']`. Body: `body('Triage')?['reply_body_html']`.
     2. **SharePoint > Update item**, rename **Mark replied**. Id: trigger `ID`. Title: trigger `Title`. Status Value: `Replied`.
   - **Case** `Edit first`:
     1. **Office 365 Outlook > Draft an email message**, rename **Draft in Outlook**. To: trigger `Email`. Subject: `body('Triage')?['reply_subject']`. Body: `body('Triage')?['reply_body_html']`. The draft appears in your Outlook Drafts folder to edit and send.
     2. **Update item**, rename **Mark drafted**. Id, Title, Status Value: `Manual reply`.
   - **Case** `I will reply myself`: **Update item**, rename **Mark manual**. Id, Title, Status Value: `Manual reply`.

8. Collapse **Try**. Below it (not inside), add another **Scope**, rename **Catch**. Open its **... > Settings > Run after**, untick **Is successful**, tick **Has failed** and **Has timed out**. Inside it:
   1. **Update item**, rename **Mark failed**. Id, Title, Status Value: `Failed`.
   2. **Send an email (V2)** to yourself. Subject: `concat('Intake flow failed for enquiry ', string(triggerOutputs()?['body/ID']))`. Body: `concat('Open the run: https://make.powerautomate.com/environments/', workflow()?['tags']?['environmentName'], '/flows/', workflow()?['name'], '/runs/', workflow()?['run']?['name'])`.

9. **Save**, then **Test > Manually**, and send an enquiry from the Power Apps form. Check the item fills in, the email arrives with three buttons, and each button does the right thing.

## Things worth knowing for PL-900 and interviews

- **Trigger:** automated, from a standard connector (SharePoint). The custom connector is premium, which is why the flow needs a premium licence.
- **Error handling:** the Try and Catch scopes with **Run after** are the standard pattern. The API also falls back to rules if OpenAI fails, so most AI outages never reach Catch.
- **Human in the loop:** every reply waits for your approval, and the API's review flags (possible prompt injection, sensitive data, money or promises in the draft, low confidence) appear in the email.
- **Data minimisation:** the API sends OpenAI the name, company, form choices and message only, never the email address or phone number, with `store: false`.
- **ALM:** build everything inside the **Upward Forge Intake** solution, then **Export solution** (unmanaged) and commit the zip under `power-platform/solution/` so the flow is in source control.
