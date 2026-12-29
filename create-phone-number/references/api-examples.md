# Phone Number API Examples

These direct REST examples assume no area-code preference and an organization that supports automatic selection. Send `numberDesiredAreaCode: "any"` explicitly for REST and SDK requests. Only hosted MCP `create_phone_number` defaults an omitted code to `"any"` and takes just `assistantId` in this case.

If the user requests a specific US area code, replace `"any"` with that three-digit string. If it is unavailable, ask before changing it or allowing automatic selection. Verify the route and schema, disclose possible charges, and obtain final confirmation immediately before provisioning.

## Conceptual JSON

```json
{
  "provider": "vapi",
  "numberDesiredAreaCode": "any",
  "assistantId": "<verified-assistant-id>",
  "name": "Main Support Line"
}
```

## TypeScript REST

```typescript
const phoneNumberPayload = {
  provider: "vapi",
  numberDesiredAreaCode: "any",
  assistantId: process.env.VAPI_ASSISTANT_ID!,
  name: "Main Support Line",
};

const response = await fetch("https://api.vapi.ai/phone-number", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${process.env.VAPI_API_KEY}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify(phoneNumberPayload),
});

if (!response.ok) throw new Error(await response.text());
const phoneNumber = await response.json();
```

## Python REST

```python
import os
import requests

phone_number_payload = {
    "provider": "vapi",
    "numberDesiredAreaCode": "any",
    "assistantId": os.environ["VAPI_ASSISTANT_ID"],
    "name": "Main Support Line",
}

response = requests.post(
    "https://api.vapi.ai/phone-number",
    headers={"Authorization": f"Bearer {os.environ['VAPI_API_KEY']}"},
    json=phone_number_payload,
    timeout=30,
)
response.raise_for_status()
phone_number = response.json()
```

## cURL

Write the validated payload to `phone-number-payload.json`, then send it only after final provisioning confirmation:

```bash
curl --fail-with-body -X POST https://api.vapi.ai/phone-number \
  -H "Authorization: Bearer $VAPI_API_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @phone-number-payload.json
```

## Public Sources

- [Create Phone Number API](https://docs.vapi.ai/api-reference/phone-numbers/create)
- [Phone quickstart](https://docs.vapi.ai/quickstart/phone)
- [Server SDK quickstart](https://docs.vapi.ai/quickstart/web)
