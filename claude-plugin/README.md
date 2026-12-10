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

**Connector:** the Vapi MCP server at `https://mcp.vapi.ai/mcp`. Connect it under Connectors on this plugin's page and sign in to Vapi. Claude can then create and update assistants and tools, run simulations, place outbound calls, review calls and transcripts, get a free US Vapi number and route numbers to assistants, and search Vapi's documentation. Before Claude places a call through the connector, you approve it, and every call placed through the connector opens by saying an AI assistant is calling. These safeguards are part of the connector. Calls you place directly through the Vapi API with your own API key don't have them, so you are responsible for approval and AI disclosure on those calls.

**Skills:**

| Skill | What it helps with |
|-------|--------------------|
| setup-api-key | Getting and storing a Vapi API key safely for your own backend code |
| create-assistant | Designing and creating voice assistants: prompts, models, voices, transcribers, tools, and hooks |
| create-structured-output | Extracting structured data from calls after they end |
| vapi-prompt-builder | Writing, improving, and auditing voice agent and squad prompts |
| create-tool | Choosing, creating, and attaching tools such as transfers, end call, and API requests |
| create-call | Placing one-off phone and web calls |
| create-campaign | Planning, scheduling, and managing outbound calling campaigns |
| create-squad | Building multi-assistant squads with handoffs |
| create-phone-number | Setting up Vapi numbers and importing numbers from Twilio, Vonage, or Telnyx |
| setup-webhook | Configuring server URLs to receive call events |
| simulations | Designing and running chat and voice simulation tests |

## Authentication and data

**Connector (OAuth):** when you connect Vapi, you sign in to your Vapi account and choose an organization. Connector actions need no API key, and the plugin contains no credentials.

**Vapi API (API key):** some tasks go beyond what the connector covers, such as writing code for your own backend or calling the Vapi API directly. These use a private API key from the [Vapi Dashboard](https://dashboard.vapi.ai/org/api-keys). Store it as `VAPI_API_KEY` in your environment or a local env file, and don't paste it into chat. In Claude Code, if `VAPI_API_KEY` is set, some skills have Claude use it to call `https://api.vapi.ai` when you ask, for example to check that the key works or to create an assistant. The plugin doesn't store your key.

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
