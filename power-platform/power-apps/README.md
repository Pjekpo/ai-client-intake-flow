# Power Apps canvas form

A single-screen enquiry form that saves to the **Client Enquiries** SharePoint list with `Patch`. Saving the item is what starts the cloud flow.

## Build it (about 15 minutes)

1. In [make.powerapps.com](https://make.powerapps.com), open the **Upward Forge Intake** solution, then **New > App > Canvas app**. Name it `Upward Forge Enquiry Form` and choose the **Tablet** format.
2. **Data > Add data > SharePoint**, pick your site, tick **Client Enquiries**, and connect. The data source must be called `Client Enquiries`.
3. In the **Tree view**, select **Screen1** and rename it `EnquiryScreen`.
4. Open `EnquiryForm.pa.yaml` in this folder, copy everything, select `EnquiryScreen` in the Tree view and press **Ctrl+V**. The first time, allow the browser to use the clipboard. Studio checks the code and adds 22 controls.
5. If Studio asks to upgrade a control version, accept.
6. **Save**, then **Publish**. Press **F5** and send a test enquiry. A new item should appear in the list within a few seconds.

## What the form does

- Required: name, a valid email address (`IsMatch(..., Match.Email)`) and a message. Anything else shows an error banner and nothing is saved.
- `Patch(...)` writes the item with `Source = "Power Apps form"`. `Status` takes the list default, `New`.
- `IfError(...)` shows a friendly message if SharePoint rejects the save, so the user never sees a raw error.
- All controls reset after a successful send.

## Changing the form

Edit `scripts/build_powerapps_yaml.py` and run `python scripts/build_powerapps_yaml.py` rather than editing the YAML by hand. `tests/test_power_platform.py` checks that the YAML matches the official Power Apps YAML schema, that every control a formula refers to exists, and that every column in the `Patch` exists in the list.

## Share it

Share the app from **Apps > ... > Share**. Canvas apps need each user to sign in with a licensed work account, so this form suits internal use, for example logging enquiries that come in by phone or at events. The Copilot Studio agent feeds the same list from a chat.
