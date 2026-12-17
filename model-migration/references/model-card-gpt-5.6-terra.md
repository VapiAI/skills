# Model card: gpt-5.6-terra

- **Target model:** `gpt-5.6-terra`
- **Starting model:** GPT-4.1
- **Last updated:** 2026-12-16
- **Evidence:** GPT-4.1 and Terra on the same simulated scenarios across several real-world assistants (support, collections, applications and scheduling, including a multi-assistant squad), each on its unchanged prompt. The examples below are fictional.

This card is a starting point. It covers the main patterns we saw when we tested 5.6 Terra against GPT-4.1 on several real assistants. Your assistant may behave differently in ways our tests didn't show, so test your own key scenarios before you switch.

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
  "model": "gpt-5.6-terra",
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

- According to benchmarks the Vapi team ran, Terra has good intelligence and costs much less than GPT-4.1. In our tests it responded more slowly per turn than GPT-4.1, so confirm latency and cost per minute on your own assistant (step 8 of the skill).
- Rule adherence matched or beat GPT-4.1 on every assistant we tested, before any prompt change.
- The more literal of the two 5.6 models: the stronger of them at following stated rules and counted steps.
- It sounds more neutral than GPT-4.1. Plan the tone work in [Fixes](fixes.md#tone-and-warmth) from the start, and include upset-caller scenarios so the comparison shows the gap.

## How to use this card

Apply these changes while building the gpt-5.6-terra copy, so the first version tested is already adapted:

1. For each pattern below, check the prompt and tools for the shape under **In the prompt**. Only apply the **Change** where that shape is there; leave everything else as it is.
2. Preserve the team's existing rules. Ask the owner about gaps or conflicting instructions before changing them. Never paste the example text.
3. Follow each **Don't**: these are variants that made things worse in our tests or common mistakes with this pattern.
4. Show the user the list of changes you made (pattern, where, one line each) in `review.md`, then build the copy. No approval step.
5. Adapt the **Check with** scenarios to the assistant. Test both the intended behavior and a similar case that should stay unchanged. During the comparison runs, watch for the **In transcripts** signals; if one still shows, treat it as a step 7 fix.

## Behaviors compared with GPT-4.1

### Point each eligible branch to your closing steps

- **In the prompt:** branches, failures included, that end with their own "close the call" line, and closing steps (a closing question, a link) written somewhere else.
- **Change:** write the closing steps once, including when to call the end-call tool. Point each eligible branch, including failure paths, to those steps. Name any exceptions, such as a transfer.
  - *Before:* "If the send fails, say so and close the call."
  - *After:* "If the send fails, say so. Then follow # Closing."
- **Don't:** copy the full closing steps and their exceptions into every branch; in our tests repeating them added nothing, and it leaves the same rule in several places.
- **In transcripts:** a branch that closes the call without the closing question or link, most often after the caller turns down an offer.
- **Check with:** a declined offer, a failed send, a normal close, and a transfer. If the policy counts requests for a person, test the request just before the threshold and the one that reaches it.

### Match names exactly and describe triggers by meaning

- **In the prompt:** a trigger written as a single keyword, such as a language name, or a tool, step or value named differently from the configuration.
- **Change:** describe triggers by meaning. Use the exact tool names, result fields, and values in the steps that refer to them.
  - *Before:* "If the caller asks for Spanish, reply in Spanish."
  - *After:* "Switch to Spanish if the caller speaks Spanish or asks to use it."
- **Don't:** answer this with a longer list of trigger words; describe what the caller means instead.
- **In transcripts:** English replies to a caller who speaks Spanish without asking for it, or a step left undone because a name doesn't match.
- **Check with:** a caller speaking Spanish, one asking to switch partway through, and one asking in English about Spanish classes.

### Say what the available data supports

- **In the prompt:** a common request from the flow map has no guidance on which facts the assistant can give.
- **Change:** put the answer and the fallback for missing information together in the step that handles the request.
  - *Before:* "Help with delivery questions."
  - *After:* "Give the shipping date from the order. If there's no delivery estimate, offer to check tracking."
- **Don't:** insert an exception between an unrelated rule and its fallback. In our tests that prevented transfers for nearby requests.
- **In transcripts:** a transfer or callback for a question the assistant could answer.
- **Check with:** a known shipping date, an unknown delivery date, and a request that should still reach a person.

### Make tool descriptions agree with the prompt

- **In the prompt and tools:** a tool or parameter description that disagrees with the prompt or leaves a format open, or a tool whose description invites a call the prompt forbids.
- **Change:** say when to call each tool and where each input comes from, including its format. Check the general rules, task instructions, tool descriptions, and instructions in tool results for conflicts.
  - *Before:* parameter `phone`: "The caller's phone number."
  - *After:* parameter `phone`: "The phone number from # Caller details, exactly as written there, including the country code."
- **Don't:** fix a disagreement in the prompt only; change the description too, since the description can win.
- **In transcripts:** a reformatted argument, such as a dropped country code, or a tool called where the prompt says not to.
- **Check with:** calls that pass each formatted parameter, and the paths where the prompt says not to call a tool.

### Tell Terra when to acknowledge the caller

- **In the prompt:** broad bans on acknowledgments or apologies, or refusal lines with no reason or next step.
- **Change:** allow a brief acknowledgment when the caller describes a problem. For a refusal, give the reason and an available alternative.
  - *Before:* "Keep replies short. Never apologize."
  - *After:* "Acknowledge a failed attempt briefly, then offer the next option. Answer routine status questions directly."
- **Don't:** rely on a general "be warm" line; it made no difference in earlier tests.
- **In transcripts:** plain refusals with no reason or next step, or no acknowledgment when the caller shares bad news.
- **Check with:** an upset caller, a routine question, and a request the assistant has to decline.

### Offer a next step the caller can use

- **In the prompt:** a reply leaves the caller's request open or jumps straight to "anything else?"
- **Change:** give one available next step that addresses the open request.
  - *Before:* "Tell the caller if the requested time is unavailable."
  - *After:* "If the requested time is unavailable, offer the closest available slot and ask if it works."
- **Don't:** offer a slot the tool didn't return or start closing before the caller answers.
- **In transcripts:** the assistant reports the problem and waits, or repeats the same suggestion.
- **Check with:** a request with an available alternative and one where no slots remain.

### Give each tool outcome a next step

- **In the prompt:** a tool has no failure instructions, or the same fallback covers both a rejection and a timeout.
- **Change:** distinguish confirmed success, a pending result, a rejection, and an unknown outcome. Use the existing recovery steps for each.
  - *Before:* "If the booking fails, offer another time."
  - *After:* "If the booking is rejected, offer another available time. If the request times out, check the booking status before confirming or trying again."
- **Don't:** assume a timeout means nothing was booked. If the outcome remains unknown, explain the uncertainty and follow the prompt's fallback.
- **In transcripts:** the assistant stops after reporting an error or repeats an action that may already have succeeded.
- **Check with:** a confirmed booking, a pending one, a rejection, and a timeout after the booking went through. Check for a duplicate booking attempt.

### Mark lines that must be said exactly

- **In the prompt:** a single sample line for something that should vary, or required lines that another rule contradicts.
- **Change:** mark required lines with "Say exactly" and keep each script in one place. For flexible replies, describe the facts to convey or give several clearly labeled examples.
  - *Before:* "Close with: 'Thanks for calling. Bye.'"
  - *After:* "Close with a short goodbye that ends in 'Bye'. Examples, vary them: 'Alright, take care. Bye.' / 'You're all set. Have a good day. Bye.'"
- **Don't:** give a single sample line for something that should vary. Terra may repeat it on every call.
- **In transcripts:** the same sample line on every call, or a required script reworded.
- **Check with:** several normal closes, and the scenarios that reach each required line.

### Attach only the tools you need

- **In the prompt and tools:** attached tools the prompt never names, or tools it says never to call.
- **Change:** detach a tool from the copy only if no path uses it. For tools used on some paths, say when to call them and when to skip them.
  - *Before:* a `finish` tool attached, and "Never call `finish`." in the prompt.
  - *After:* `finish` detached; the line about it removed.
- **Don't:** keep a forbidden tool attached and rely on a "never call" line; the tool's own description can win.
- **In transcripts:** calls to tools the prompt never mentions.
- **Check with:** the paths that used to reach the detached tool. For a conditional lookup, test a general question and one about the caller's own order.

### Pair required actions with what the caller should hear

- **In the prompt and tools:** a spoken line and its tool call appear in separate steps, or the first lookup runs in silence.
- **Change:** check the tool's `request-start` message first. If the assistant needs to generate the line, put it in the same instruction as the action. Give the first lookup an explicit line when the caller needs one.
  - *Before:* "Tell the caller you're checking." Later, "Look up the order."
  - *After:* "When the caller asks about an order and you have the order number, call `lookup_order` and say you're checking it in the same response."
- **Don't:** repeat a line the tool already plays.
- **In transcripts:** a silent lookup or an announcement without the tool call.
- **Check with:** the first lookup and each transfer path. Check that the action runs and the caller hears the line once.

## How this changes your prompt

Give each tool result a next step and point each eligible branch to the shared closing steps. Check the first lookup for silence and the last turn for a missed closing question. If a difference persists in the comparison runs, see [Fixes](fixes.md).

A structure that helped 5.6 Luna in our tests, and that you can try with Terra: one short conversation-state section that the rest of the prompt points to.

- **Open request:** keep the caller's oldest unresolved request through side questions; "okay" or "thanks" doesn't close it.
- **Next action:** after each kind of answer or tool result, the specific next step, before any generic "anything else?".
- **Refusals:** every "no" gives the reason, one alternative and the next step; follow the existing retry policy and avoid asking again for information the caller already gave.
- **Truthfulness:** claim an action only after a tool confirms it.
- **Introduce yourself once per call.**
