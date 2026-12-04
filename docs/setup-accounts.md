# Accounts and licences

Everything in Power Platform and Copilot Studio needs a **work or school account** (Microsoft Entra ID). A personal Gmail or Outlook.com address is refused. Checked on 4 December 2026.

## 1. Your own Microsoft 365 tenant

Use your own tenant, never a client's.

- **Microsoft 365 Business Basic** gives you a work account, Outlook (Exchange), SharePoint and Teams. The UK price is £5.40 per user per month, paid yearly, excluding VAT, and Microsoft offers a 30-day trial.
- Without a domain you get an address like `praise@upwardforge.onmicrosoft.com`. You can add your own domain later in the Microsoft 365 admin centre.
- Create one SharePoint team site called **Upward Forge** for the list.

## 2. Power Apps and Power Automate trials (premium)

The custom connector is a premium feature, so the free licence that comes with Microsoft 365 isn't enough.

- **Do not** use the Power Apps Developer Plan. Since 15 November 2026 signing up no longer creates a developer environment, and existing unmanaged developer environments are suspended from 15 December 2026 and deleted from 15 January 2027. Microsoft's own notice points people without a licence to the free 90-day Power Apps trial instead.
- Start the **Power Apps trial** from [make.powerapps.com](https://make.powerapps.com) and the **Power Automate trial** from [make.powerautomate.com](https://make.powerautomate.com). The Power Automate trial lasts 90 days and includes premium connectors.

## 3. Copilot Studio trial

- Sign up at [copilotstudio.microsoft.com](https://copilotstudio.microsoft.com) with the same work account.
- The trial lets you build and test agents in the test pane, but not publish them. When it expires you can extend it by 30 days.

## 4. One environment, one solution

Check the environment picker (top right) in Power Apps, Power Automate and Copilot Studio and use the **same environment** for everything. Then create a solution:

- **Solutions > New solution**. Display name `Upward Forge Intake`, name `UpwardForgeIntake`.
- New publisher: `Upward Forge`, prefix `uf`.

Build the custom connector, canvas app, cloud flow and agent inside this solution, so you can export the whole project as one zip.

## 5. Already have

- **OpenAI API key** (the one the Vinted assistant uses). Set a monthly spend limit in the OpenAI dashboard. The default model, `gpt-6-luna`, is OpenAI's cheapest current text model.
- **Render** account for hosting the API.
- **Windows laptop** for the desktop flow. Power Automate for desktop is free for attended flows.

## Sources

- [Power Apps Developer Plan retirement notice (MC1515303)](https://mc.merill.net/message/MC1515303)
- [Microsoft 365 Business Basic, UK pricing](https://www.microsoft.com/en-GB/microsoft-365/sharepoint/compare-sharepoint-plans)
- [Power Automate licence types, including the 90-day trial](https://learn.microsoft.com/power-platform/admin/power-automate-licensing/types)
- [Copilot Studio trial](https://learn.microsoft.com/microsoft-copilot-studio/sign-up-individual)
- [Custom connectors need OpenAPI 2.0](https://learn.microsoft.com/connectors/custom-connectors/faq)
- [OpenAI models](https://developers.openai.com/api/docs/models) and [deprecations](https://developers.openai.com/api/docs/deprecations)
