# Vapi

Build, test, and manage Vapi voice AI agents from Claude. This plugin pairs the Vapi connector, which lets Claude work in your Vapi account, with skills that teach Claude how to build voice agents the recommended way.

## Install

**Claude (chat and Cowork):** find Vapi in the [Claude directory](https://claude.ai/directory), install the plugin, then connect Vapi under Connectors on the plugin's page.

The Vapi connector is available for US Vapi accounts only. Outside the US, you can still use the skills for guidance and for direct API work with an API key.

**Claude Code:**

    /plugin install vapi --marketplace VapiAI/skills

On Claude Code versions before 2.1.275, add the marketplace first:

    /plugin marketplace add VapiAI/skills
    /plugin install vapi@vapi-skills

## What's included

**Connector:** the Vapi MCP server at `https://mcp.vapi.ai/mcp`. Connect it under Connectors on this plugin's page and sign in to Vapi. Claude can then create and update assistants and tools, run simulations, place outbound calls, review calls and transcripts, get a free US Vapi number and route numbers to assistants, and search Vapi's documentation. For how calls are placed, see Call safeguards below.

**Skills:**

| Skill | What it helps with |
|-------|--------------------|
| setup-api-key | Getting and storing a Vapi API key safely for your own backend code |
| create-assistant | Designing and creating voice assistants: prompts, models, voices, transcribers, tools, and hooks |
| create-structured-output | Extracting structured data from calls after they end |
| vapi-prompt-builder | Writing, improving, and auditing voice agent and squad prompts |
| create-tool | Choosing, creating, and attaching tools such as transfers, end call, and API requests |
| create-call | Placing one-off phone and web calls, one at a time, with an AI disclosure |
| create-squad | Building multi-assistant squads with handoffs |
| create-phone-number | Setting up Vapi numbers and importing numbers from Twilio, Vonage, or Telnyx |
| setup-webhook | Configuring server URLs to receive call events |
| simulations | Designing and running chat and voice simulation tests |

## Call safeguards

Every outbound call reaches a real person.

**Calls through the connector:** before Claude places a call, you approve it, and Claude can't approve it itself. The approval shows the destination number and the assistant. Every call opens with "This is an AI assistant calling on behalf of" the name you give. Vapi adds this disclosure on its servers, and the assistant's settings can't change it.

**What the skills tell Claude to do:** the create-call skill instructs Claude to:

- Place one immediate call at a time, with you present, never a list of numbers or a call set to run later.
- Ask who the call is on behalf of, and place the call only after you approve it.
- Tell the person when a connector call is recorded. Vapi records calls by default and doesn't announce it on its own, so Claude uses the assistant's recording consent message if it has one, or says "This call may be recorded." right after the AI disclosure.

To call a list of contacts or schedule calls for later, use the Vapi dashboard or the Vapi API. This plugin places one call at a time.

## Authentication and data

**Connector (OAuth):** when you connect Vapi, you sign in to your Vapi account and choose an organization. Connector actions need no API key, and the plugin contains no credentials.

**Vapi API (API key):** some tasks go beyond what the connector covers, such as writing code for your own backend or calling the Vapi API directly. These use a private API key from the [Vapi Dashboard](https://dashboard.vapi.ai/org/api-keys). Store it as `VAPI_API_KEY` in your environment or a local env file, and don't paste it into chat. In Claude Code, if `VAPI_API_KEY` is set, some skills have Claude use it to call `https://api.vapi.ai` when you ask, for example to check that the key works or to create an assistant. The plugin doesn't store your key.

**Optional Twilio import in Claude Code:** To let Claude import a number you own, set `VAPI_TWILIO_ACCOUNT_SID`, `VAPI_TWILIO_API_KEY`, and `VAPI_TWILIO_API_SECRET` specifically for this plugin in your environment. After you explicitly confirm the transfer, Claude sends your number, selected route, Twilio Account SID, API key, and API secret to `https://api.vapi.ai/phone-number` so Vapi can import and manage the number. The plugin instructs Claude to use only these dedicated Twilio variables and keep secrets out of chat and logs. You can also [import through the Vapi Dashboard](https://docs.vapi.ai/phone-numbers/import-twilio).

For other carriers and external MCP tools, use existing Vapi credential IDs where supported. Configure any required third-party authentication outside the plugin.

Through the connector or your API key, Claude can read call data in your Vapi account, including recordings, transcripts, and call events. Reading that data is separate from what the person on the call hears; the call safeguards above cover telling them about recording.

The plugin sends data to the Vapi connector at `mcp.vapi.ai` when you connect it, and to `api.vapi.ai` only through the API-key requests above. Some skills also include example API code (cURL, TypeScript, Python) for you to run in your own backend.

For local webhook development, the setup-webhook skill can have you run a local server, the Vapi CLI, and an ngrok tunnel. Vapi then sends call events to the public URL that you set as your server URL. These tools are optional and run only if you choose to use them.

## Already using Vapi MCP?

If you connected the Vapi MCP connector from the Claude directory, this plugin uses the same server, so you'll see one set of tools. If you set up Vapi's MCP server another way, such as a local server or a custom connector with a different URL, remove it after installing the plugin so Claude doesn't load the same tools twice.

## Links

- [Vapi MCP documentation](https://docs.vapi.ai/sdk/mcp-server)
- [Vapi documentation](https://docs.vapi.ai)
- [Support](https://docs.vapi.ai/support)
- [Privacy policy](https://vapi.ai/privacy)
- [Terms of service](https://vapi.ai/terms-of-service)
- [Skill source](https://github.com/VapiAI/skills)

## License

The skills are MIT licensed. The Vapi logo is a proprietary Vapi graphic from Vapi's brand kit and is not covered by the MIT license.
