# Provider API Procedures

Read the relevant section only after choosing a provider. Revalidate every field against the current public OpenAPI before a live request.

## Contents

- [Common live procedure](#common-live-procedure)
- [Vapi-hosted US PSTN](#vapi-hosted-us-pstn)
- [SIP](#sip)
- [Twilio](#twilio)
- [Vonage and Telnyx](#vonage-and-telnyx)
- [BYO carrier or SIP trunk](#byo-carrier-or-sip-trunk)
- [Routing update](#routing-update)

## Common Live Procedure

For Twilio, skip this entire section and follow [Twilio](#twilio).

1. Resolve the assistant or squad and read existing phone numbers.
2. Assemble the provider-specific request without secrets in files or terminal output.
3. Show the exact mutation and obtain explicit confirmation.
4. Send one request and capture its status and body without verbose credential output.
5. Re-fetch the returned ID and verify provider, route, and number or SIP URI.

```bash
curl --fail-with-body -X POST https://api.vapi.ai/phone-number \
  -H "Authorization: Bearer $VAPI_API_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @phone-number-payload.json
```

Do not put a secret-bearing carrier import body in a persistent payload file.

## Vapi-Hosted US PSTN

With no preference, let Vapi choose an available US number without asking for an area code. Hosted MCP `create_phone_number` needs only `assistantId`. Direct REST and SDK requests must specify `"any"` for automatic selection where enabled:

```json
{
  "provider": "vapi",
  "numberDesiredAreaCode": "any",
  "assistantId": "<verified-assistant-id>",
  "name": "Main Support Line"
}
```

If the user requests a specific area code, send that three-digit string instead. If unavailable, ask before using another code or `"any"`. Confirm the selection and route immediately before provisioning.

## SIP

Use only for an explicit SIP request. The public Vapi phone-number schema accepts `sipUri`, but an external agent must not invent the Vapi realm or claim that an arbitrary URI can be provisioned. Use an exact supported URI from the user or current public API documentation; otherwise stop and state the missing prerequisite.

## Twilio

For a requested live import of an owned number in Claude Code, use the direct Vapi API with `VAPI_API_KEY`. Never pass Twilio credentials through the connector. For drafts, use placeholders only. If consent, dedicated variables, or safe execution are unavailable, stop before sending anything and offer the Vapi Dashboard import guide below.

1. Resolve routing and check inventory. Use only these environment variables explicitly set by the user for this plugin:
   - `VAPI_TWILIO_ACCOUNT_SID` for `twilioAccountSid`
   - `VAPI_TWILIO_API_KEY` for `twilioApiKey`
   - `VAPI_TWILIO_API_SECRET` for `twilioApiSecret`

   Never search for or fall back to ambient Twilio credentials, auth tokens, files, or CLI profiles. Never request or accept secrets in chat.
2. Before each attempt, including retries, show the owned number, route, and possible charges. Explain that Vapi will receive the Twilio Account SID, API key, and API secret to import and manage this number. Ask for explicit confirmation of both the import and this transfer to Vapi. An import request or configured variables alone do not grant consent.
3. Only after confirmation, have a local process read the variables directly and check that all are nonempty. Build JSON in memory with `provider: "twilio"`, the number, approved route, and mapped fields. Send once to `POST https://api.vapi.ai/phone-number` without following redirects. Disable tracing and verbose output. Keep secrets out of command arguments, chat, files, and logs. Never print or log request or response bodies, headers, or raw errors.
4. Re-fetch the returned ID to verify the import. Report only sanitized status and verified number, ID, and route.

## Vonage and Telnyx

The current public schemas use an existing Vapi credential object:

```json
{
  "provider": "telnyx",
  "number": "+14155550123",
  "credentialId": "<verified-vapi-credential-id>",
  "squadId": "<verified-squad-id>",
  "name": "Support Line"
}
```

Vonage uses the same `credentialId` pattern with `provider: "vonage"`. Never invent or expose the underlying provider credential.

## BYO Carrier or SIP Trunk

Use `provider: "byo-phone-number"` only with an existing `byo-sip-trunk` credential ID and a number shape accepted by the current schema. Keep the default E.164 validation unless the user has a documented advanced reason to disable it.

## Routing Update

Read the current object first, then send a provider-specific partial update. For example, route a Telnyx number to a verified assistant with the documented fields:

```json
{
  "provider": "telnyx",
  "assistantId": "<verified-assistant-id>"
}
```

Preserve hooks, server, fallback destination, name, SMS behavior, SIP settings, and other provider-specific configuration. Re-fetch and verify that exactly the intended route is active. If clearing an old destination requires a representation not present in the current public schema, stop and use current official guidance instead of inventing `null` semantics.

## Public Sources

- [Create Phone Number API](https://docs.vapi.ai/api-reference/phone-numbers/create)
- [Phone calling](https://docs.vapi.ai/phone-calling)
- [Import a Twilio number](https://docs.vapi.ai/phone-numbers/import-twilio)
