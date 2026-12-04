# Custom connector: Upward Forge Intake

Lets Power Automate, Power Apps and Copilot Studio call the triage API as a normal action called **Triage an enquiry**. Custom connectors are a premium feature, so the Power Automate or Power Apps trial is needed.

`apiDefinition.swagger.json` is generated from the API's Pydantic models by `scripts/build_connector.py`, so the connector always matches the code. Power Platform only accepts OpenAPI 2.0 (Swagger) files for custom connectors, which is why it isn't FastAPI's own OpenAPI 3 output.

## Create it

1. Deploy the API first (see the main README) and note its host name, for example `upward-forge-intake.onrender.com`.
2. If your host name is different, regenerate the file:
   ```bash
   python scripts/build_connector.py --host your-host.onrender.com
   ```
3. In [make.powerautomate.com](https://make.powerautomate.com), open the **Upward Forge Intake** solution, then **New > Automation > Custom connector**.
4. Choose **Import an OpenAPI file**, name it `Upward Forge Intake`, and select `apiDefinition.swagger.json`.
5. Check the **General** tab: scheme HTTPS and your host. On **Security**, authentication type is **API Key**, parameter label `API key`, name `X-API-Key`, location Header. These come from the file.
6. Select **Create connector**.
7. On the **Test** tab, select **New connection**, paste the `INTAKE_API_KEY` value from Render, then run **TriageEnquiry** with a sample body:
   ```json
   {
     "name": "Sarah Jones",
     "email": "sarah@example.com",
     "company": "Jones Dental",
     "budget": "£2,000 to £5,000",
     "message": "We copy booking emails into a spreadsheet every day. Could AI automate this?",
     "source": "Connector test"
   }
   ```
   A 200 response with `category`, `lead_score` and `reply_body_html` means it works.

## Notes

- The API key lives in the connection, never in the flow.
- Render's free plan sleeps after a period of no traffic, so the first call after a quiet spell can take up to about a minute. The connector waits for it.
- Option: `pac connector create --api-definition-file apiDefinition.swagger.json --api-properties-file apiProperties.json --solution-unique-name UpwardForgeIntake` creates the same connector from the Power Platform CLI.
