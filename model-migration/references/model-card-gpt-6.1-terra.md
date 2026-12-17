# Model card: gpt-6.1-terra

- **Target model:** `gpt-6.1-terra`
- **Starting model:** GPT-4.1
- **Last updated:** 2026-12-16
- **Evidence:** GPT-4.1 and Terra on the same simulated scenarios across several real-world assistants (support, collections, applications and scheduling, including a multi-assistant squad), each on its unchanged prompt. Additional checks come from follow-up tests and live support calls with 6.1 Terra. The examples below are fictional.

This card is a starting point. It covers the main patterns we saw when we tested 6.1 Terra against GPT-4.1 on several real assistants. Your assistant may behave differently in ways our tests didn't show, so test your own key scenarios before you switch.

## Contents

- [Recommended settings](#recommended-settings)
- [What to expect](#what-to-expect)
- [How to use this card](#how-to-use-this-card)
- [Behaviors compared with GPT-4.1](#behaviors-compared-with-gpt-41)
- [How this changes your prompt](#how-this-changes-your-prompt)

## Recommended settings

Use low reasoning and fast mode. Set these fields inside the assistant's existing `model` object, and keep `messages`, `tools`, `toolIds` and every other field as they are:

```json
{
  "model": "gpt-6.1-terra",
  "reasoningEffort": "low",
  "serviceTier": "fast",
  "promptCacheRetention": "24h"
}
```

- `reasoningEffort: "low"` is the setting these patterns were measured with.
- `serviceTier: "fast"` is fast mode: lower response time at a higher per-token rate.
- `promptCacheRetention: "24h"` keeps the prompt cached across calls. It only pays off when per-call values (date, caller number, IDs) sit in one block at the end of the prompt.
- Set `"provider": "openai"` if the current model is from another provider.
- Don't rely on `temperature` or `maxTokens` to shape behavior; shape it with the prompt. Check that `maxTokens` isn't low: reasoning can use output tokens, and a low cap shows up as short or empty replies.
- Check `fallbackModels`: remove GPT-4.1 entries carried over from the old configuration, and set the production fallback explicitly before rollout.

## What to expect

- According to benchmarks the Vapi team ran, gpt-6.1-terra scored competitively on reasoning and latency. Confirm latency and cost per minute on your own assistant (step 8 of the skill).
- Terra can take field names and trigger words literally and apply global closing steps after a transfer. Check required actions first, then tune the wording and rerun the same cases.
- It sounds plainer than GPT-4.1. Plan the tone work in [Fixes](fixes.md#tone-and-warmth) from the start, and include upset-caller scenarios so you can hear whether the tone suits your callers.

## How to use this card

Apply these changes while building the gpt-6.1-terra copy, so the first version tested is already adapted:

1. For each pattern below, check the prompt and tools for the shape under **In the prompt**. Only apply the **Change** where that shape is there; leave everything else as it is.
2. Preserve the team's existing rules. Ask the owner about gaps or conflicting instructions before changing them. Never paste the example text.
3. Follow each **Don't**: these are variants that made things worse in our tests or common mistakes with this pattern.
4. Show the user the list of changes you made (pattern, where, one line each) in `review.md`, then build the copy. No approval step.
5. Adapt the **Check with** scenarios to the assistant. Test both the intended behavior and a similar case that should stay unchanged. During the comparison runs, watch for the **In transcripts** signals; if one still shows, treat it as a step 7 fix.

During voice testing (step 8), compare the call recording with the message history the model received. If a question was cut off, check how much played before the caller replied. If a script repeats, check for an interruption or a changed digit before assuming a transcription error.

## Behaviors compared with GPT-4.1

### Match tool fields exactly and describe triggers by meaning

- **In the prompt:** a rule checks a field the tool doesn't return or relies on hearing a particular word.
- **Change:** use the exact field and value at the decision point. For caller requests, describe the intent.
  - *Before:* "If `shipped` is true, offer tracking." / "If the caller says Spanish, switch to Spanish."
  - *After:* "When `status` is `SHIPPED`, offer tracking." / "Switch to Spanish if the caller speaks Spanish or asks to use it."
- **Don't:** treat a missing field as a negative result or a passing mention of a language as a request to switch.
- **In transcripts:** Terra misses a shipment the tool confirmed or changes languages on an unrelated mention.
- **Check with:** shipped, pending, and missing statuses. Try a caller speaking Spanish and one asking in English about Spanish classes.

### Say what the available data supports

- **In the prompt:** repeated warnings against guessing, or a common question with no guidance on which parts the assistant can answer.
- **Change:** state what the result establishes and how to handle missing details in the step that answers the question. Keep any checks required to change a record.
  - *Before:* "Never guess about delivery."
  - *After:* "Give the shipping date from the order. If there's no delivery estimate, offer to check tracking."
- **Don't:** add a disclaimer to every answer or let a rule for answering questions bypass confirmation for a change.
- **In transcripts:** a correct answer followed by an unnecessary disclaimer, or a transfer when the result already answers the question.
- **Check with:** a known shipping date and an unknown delivery date. If the assistant can cancel orders, try a request that could refer to two orders.

### Define when to transfer and when to close

- **In the prompt:** a global closing rule, competing instructions to offer alternatives and transfer, or a rule that counts requests for a person.
- **Change:** distinguish a caller asking for a person from a caller saying yes to the assistant's offer. State when each path leads to a transfer. Write the closing steps once and name which paths use them.
  - *Before:* "At the end of every call, ask the survey question."
  - *After:* "Ask the survey question before calling `end_call`. Skip the survey when transferring the caller."
- **Don't:** let an instruction to offer another option override a required transfer.
- **In transcripts:** an accepted offer leads to another offer, or the assistant starts a survey during a transfer.
- **Check with:** a direct request, acceptance of an offer, and a normal close. If the policy counts requests for a person, test the request just before the threshold and the one that reaches it.

### Make tool descriptions agree with the prompt

- **In the prompt and tools:** a general rule conflicts with the steps for a task, a tool or parameter description, or instructions in a tool result.
- **Change:** once the owner confirms the rule, state the same conditions and exceptions wherever the decision appears. Specify the source and format of each argument.
  - *Before:* "Transfer all returns." The returns instructions let the assistant handle unopened items.
  - *After:* "Handle unopened items using the returns instructions. Transfer other returns."
- **Don't:** change only the general rule if the tool description still requires a transfer for every return.
- **In transcripts:** a transfer despite an exception or a tool argument missing a required prefix.
- **Check with:** an unopened item and a return that requires a transfer. Inspect the tool arguments in each case.

### Attach only the tools you need

- **In the prompt and tools:** attached tools the prompt never names, or a list of questions that need no lookup.
- **Change:** detach a tool from the copy only if no path uses it. For a conditional lookup, describe both when to call it and when to skip it.
  - *Before:* "Shipping questions don't need a lookup."
  - *After:* "Answer general shipping questions without a lookup. For the caller's own delivery date, look up the order."
- **Don't:** give only the exceptions. In our tests that suppressed required lookups too.
- **In transcripts:** a call to an unused tool or a missing lookup for a specific order.
- **Check with:** "How long does shipping take?" and "When will my order arrive?" Check whether the lookup ran.

### Give each tool outcome a next step

- **In the prompt:** a tool has no failure instructions, or the same fallback covers both a rejection and a timeout.
- **Change:** distinguish confirmed success, a pending result, a rejection, and an unknown outcome. Use the existing recovery steps for each.
  - *Before:* "If the booking fails, offer another time."
  - *After:* "If the booking is rejected, offer another available time. If the request times out, check the booking status before confirming or trying again."
- **Don't:** assume a timeout means nothing was booked. If the outcome remains unknown, explain the uncertainty and follow the prompt's fallback.
- **In transcripts:** the assistant stops after reporting an error or repeats an action that may already have succeeded.
- **Check with:** a confirmed booking, a pending one, a rejection, and a timeout after the booking went through. Check for a duplicate booking attempt.

### Mark lines that must be said exactly

- **In the prompt:** a required line conflicts with a formatting rule, a script appears in two places, or a sample reply should vary.
- **Change:** mark required lines with "Say exactly" and exempt them from formatting rules. Keep each script in one place. If the script from a tool result ends with a confirmation question, ask it once and wait for the answer.
  - *Before:* "Ask for their 10-digit phone number." with a global numbers-as-words rule.
  - *After:* "Say exactly: 'What's your 10-digit phone number?' (Lines marked Say exactly are exempt from the numbers rule.)"
- **Don't:** script flexible replies. List the facts to convey and any decision the caller needs to make.
- **In transcripts:** a required line reworded or the same question asked twice.
- **Check with:** each path that reaches a required line, including a tool result that supplies the question.

### Tell Terra when to acknowledge the caller

- **In the prompt:** broad bans on acknowledgments or apologies, or refusal lines with no reason or next step.
- **Change:** name the situations where acknowledgment helps. For a refusal, give the reason and an available alternative.
  - *Before:* "Never apologize or acknowledge more than once."
  - *After:* "If the caller describes a failed attempt, acknowledge it briefly in their terms and offer the next option. Answer routine status questions directly."
- **Don't:** require an acknowledgment on every turn. That can produce repetitive openers.
- **In transcripts:** plain refusals with no reason or next step, or no acknowledgment when the caller shares bad news.
- **Check with:** an upset caller, a refusal, and several routine questions in a row.

### Pair required actions with what the caller should hear

- **In the prompt and tools:** a spoken line and its tool call appear in separate steps, or a style rule dictates how to open a call that requires a lookup.
- **Change:** check the tool's `request-start` message first. If the assistant needs to generate the line, put it in the same instruction as the action. Limit tone instructions to the spoken words.
  - *Before:* "Tell the caller you're checking." Later, "Look up the order."
  - *After:* "When the caller asks about an order and you have the order number, call `lookup_order` and say you're checking it in the same response."
- **Don't:** repeat a line the tool already plays. If the result arrives during the introduction, continue from the result without announcing the lookup again.
- **In transcripts:** a silent lookup or an announcement without the tool call.
- **Check with:** the first lookup and each transfer path. After a tone edit, rerun the same opener with immediate and delayed results. Check that the required lookup runs once.

### Offer a next step the caller can use

- **In the prompt:** a reply leaves the caller's request open or jumps straight to "anything else?"
- **Change:** give one available next step that addresses the open request. Take into account what the caller already tried.
  - *Before:* "Tell the caller if the requested time is unavailable."
  - *After:* "If the requested time is unavailable, offer the closest available slot and ask if it works."
- **Don't:** keep suggesting a form the caller says failed or delay a required transfer.
- **In transcripts:** the assistant reports the problem and waits, or repeats the same suggestion.
- **Check with:** a request with an available alternative and one where the caller already tried that option.

## How this changes your prompt

Check the rules that decide when to call a tool, transfer the caller, or end the call. Once the assistant takes the right action, tune the spoken reply and check that the action still happens. If a difference persists in the comparison runs, see [Fixes](fixes.md).
