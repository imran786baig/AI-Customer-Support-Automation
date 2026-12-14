# 03 · Prompt Design

The full system prompt, with the reasons behind each choice, is in
[`prompts/support_agent_system_prompt.md`](../prompts/support_agent_system_prompt.md).
The n8n workflow and the Python prototype both read the same text, so the two always behave the same way.

## One call does three jobs

A single ChatGPT call **classifies** the message, scores **sentiment** and **drafts** a grounded reply.
One call keeps the cost and the response time low (one request per message) and keeps the decision and the reply consistent.

## Guardrails

| Risk | Guardrail |
|---|---|
| The AI invents a price or a policy | The prompt allows only facts from the FAQ sheet. Temperature is 0. Escalated tickets get no AI-written reply. |
| The output is not valid JSON | JSON mode (`response_format: json_object`). If parsing still fails, *Parse & Route* escalates the ticket. |
| The AI is overconfident | Hard rules in code, not in the prompt: always-escalate categories, a confidence threshold of 0.70 and negative sentiment. |
| Wrong order information | Order status comes from the Orders sheet, never from the model. |
| An angry customer gets a bot reply | Negative sentiment always goes to a person. |
| The answer cannot be traced | `faq_ids` and `reason` are stored with every ticket. |

## Example

**Input:** `Mera order kab aayega? Order CC-1099`

**Model output (expected shape):**

```json
{"category": "order_status", "confidence": 0.92, "sentiment": "neutral",
 "order_id": "CC-1099", "needs_human": false, "faq_ids": ["FAQ-08"], "reply": ""}
```

**Routing result:** the Orders sheet has no CC-1099, so the ticket is **Escalated** with the reason
*"order ID CC-1099 not found in Orders sheet"*, and the support agent gets an email.
