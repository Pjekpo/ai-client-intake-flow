# Desktop flow (RPA): enquiries into a legacy CRM

Many organisations, NHS trusts included, run systems with no API, where data has to be typed in through the screen. This Power Automate for desktop flow does that job: it reads the triaged enquiries, types each one into a legacy CRM form, waits for the slow system to confirm, and logs every outcome.

- `legacy-crm/index.html`: the "legacy CRM". A plain page with a lead form, validation, a deliberate save delay and a duplicate-email check. Nothing is stored, so the list starts empty each time the page loads. The intake API serves it at `https://upward-forge-intake.onrender.com/demo/legacy-crm`, which is the address the flow opens.
- `triaged-enquiries.csv`: sample input in the same shape as a **Client Enquiries** export. Row 104 is spam (skipped) and row 105 is a duplicate (rejected), so the run shows both the happy path and the exception paths.
- `EnquiriesToLegacyCRM.robin.txt`: the flow, as text you paste into the designer.
- Output: `rpa-results.csv` with one line per enquiry: `Entered` with the CRM reference, `Failed` with the reason, or `Skipped`.

## What the flow shows

| RPA skill | Where |
|---|---|
| Reading structured input | Read from CSV file into a data table |
| Input sanitising | Replaces characters that could break the browser scripts, because the data came from a public form |
| Business rules | Urgency mapped to priority: High P1, Medium P2, Low P3. Spam skipped |
| Browser automation | Launch Edge, run JavaScript on the page to fill fields and click Save |
| Waiting for a slow system | Waits up to two minutes for the CRM form to appear (the free web host shows a loading page while it wakes up), then polls the status banner once a second for up to 10 seconds after each save |
| Exception handling | Validation errors and duplicates are logged as Failed and the loop carries on |
| Audit trail | `rpa-results.csv` with an outcome for every row |

## Run it on your laptop (Windows 10 or 11)

Power Automate for desktop is free on Windows for attended flows that you start yourself.

1. Clone the repo to `C:\UpwardForge\ai-client-intake-flow`. If you use another folder, change the `FlowFolder` line at the top of the flow after pasting.
2. Install or open **Power Automate** (it is built into Windows 11; otherwise get it from the Microsoft Store) and sign in.
3. Install the **Microsoft Power Automate** browser extension for Edge when Power Automate prompts you, or from **Tools > Browser extensions > Microsoft Edge**.
4. The flow opens the demo CRM from the web, so Edge needs no extra settings. The first run after a quiet spell can wait up to a minute while the free Render service wakes up.
5. In Power Automate, select **New flow**, name it `Enquiries to legacy CRM`, and make sure **Power Fx** is turned off for this flow.
6. Open `EnquiriesToLegacyCRM.robin.txt`, copy everything, click inside the empty flow designer and press **Ctrl+V**. The actions appear.
7. Run it. Edge opens the legacy CRM, the leads appear in the **Saved leads** table, and a message box shows when it finishes. Open `rpa-results.csv` to see the log.
8. Run it as often as you like. The CRM page starts empty every time the flow opens it.

## If the paste is rejected

The action names in the text file were checked against a flow exported from Power Automate for desktop in December 2026. Microsoft sometimes renames actions between versions, so if a line shows as **Unknown action** or appears in the Errors list, delete it, add that action from the **Actions** pane with the settings below, and keep the rest. "Replace with" can't be left empty in Replace text.

| # | Action | Settings |
|---|---|---|
| 1 | Set variable `FlowFolder` | `C:\UpwardForge\ai-client-intake-flow\power-platform\desktop-flow` |
| 2 to 4 | Set variable `InputCsv`, `SafeCsv`, `ResultsCsv` | `%FlowFolder%\triaged-enquiries.csv`, `%FlowFolder%\triaged-enquiries.safe.csv`, `%FlowFolder%\rpa-results.csv` |
| 5 | Read text from file | File `%InputCsv%`, UTF-8, store into `CsvText` |
| 6 to 8 | Replace text (three times) | In `%CsvText%` replace the backtick with `'`, `$` with `-`, and `\` with `/`. Store each result into `CsvText` (rename the produced variable) |
| 9 | Write text to file | `%CsvText%` to `%SafeCsv%`, overwrite |
| 10 | Read from CSV file | `%SafeCsv%`, UTF-8, first line has column names, trim fields. Store into `Enquiries` |
| 11 | Write text to file | `EnquiryId,Name,Outcome,Detail` to `%ResultsCsv%`, overwrite, new line |
| 12 | Launch new Microsoft Edge | `%CrmUrl%` (set to `https://upward-forge-intake.onrender.com/demo/legacy-crm`), page load timeout 120 seconds, store into `Browser` |
| 12b | Loop 1 to 60 | Run the `PageState` script, **Exit loop** when it returns `READY`, otherwise **Wait** 2 seconds |
| 13 | For each | `Row` in `%Enquiries%` |
| 14 | If `%Row[4]%` = `Spam` | Write `Skipped` line to the results file, then **Next loop** |
| 15 | If / Else if / Else on `%Row[5]%` | Set `Priority` to `P1`, `P2` or `P3` |
| 16 | Run JavaScript function on web page | The first script in the text file, store into `FillResult` |
| 17 | If `%FillResult%` is not `SUBMITTED` | Write `Failed` line, **Next loop** |
| 18 | Loop 1 to 10 | **Wait** 1 second, run the second script into `SaveState`, **Exit loop** if it isn't `PENDING` |
| 19 | Run JavaScript function on web page | The third script, store into `SaveDetail` |
| 20 | If `%SaveState%` = `OK` | Set `Outcome` to `Entered`, else `Failed`. Write the result line |
| 21 | Close web browser, Display message | After the loop |

The JavaScript in the text file uses only backtick strings, so it can be pasted as is. `tests/test_desktop_flow.py` runs the same three scripts against the CRM page in a headless browser, so the page logic is tested even though the desktop flow itself can only run on Windows.
