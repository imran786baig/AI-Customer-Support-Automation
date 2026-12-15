# 05 · n8n Setup Guide

Workflow file: [`n8n/customer_support_workflow.json`](../n8n/customer_support_workflow.json) (15 nodes).

![Workflow nodes](../n8n/workflow_overview.png)

## What you need

- n8n (n8n Cloud, or self-hosted with `npx n8n`)
- An OpenAI API key (ChatGPT, model `gpt-4o-mini`)
- A Google account with the sheet from [04 · Google Sheets Setup](04_Google_Sheets_Setup.md)
- A Gmail account to send escalation emails

## Steps

1. **Import:** in n8n, choose **Workflows → Import from File** and select `customer_support_workflow.json`.
2. **Credentials:**
   - *Classify & Draft (ChatGPT)*: create an **OpenAI** credential with your API key.
   - *Read FAQ*, *Lookup Order*, *Log Inquiry*: create a **Google Sheets OAuth2** credential.
   - *Notify Support Agent (Gmail)*: create a **Gmail OAuth2** credential.
3. **Sheet ID:** in the three Google Sheets nodes, replace `YOUR_GOOGLE_SHEET_ID` with your sheet ID.
4. **Support email:** in *Notify Support Agent (Gmail)*, replace `support@example.com` with the agent's address.
5. **Test:** click **Test workflow** and send a request to the test URL:

   ```bash
   curl -X POST "https://<your-n8n>/webhook-test/customer-support" \
     -H "Content-Type: application/json" \
     -d '{"message":"Where is my order CC-1042?","customer_name":"Bilal","contact":"0300-0000000","channel":"WhatsApp"}'
   ```

   Expected response:

   ```json
   {"ticket_id":"TKT-…","status":"Resolved","reply":"Hi Bilal, your order CC-1042 (Red velvet cupcakes (box of 6)) is: Out for delivery. …"}
   ```

   A new row appears in the **Inquiries** tab.
6. **Activate** the workflow and connect your channel to the production URL `/webhook/customer-support`
   (for example a website form, a WhatsApp Business tool that can call a webhook, or a Google Form + Apps Script).

## Node by node

| # | Node | What it does |
|---|---|---|
| 1 | Customer Inquiry (Webhook) | `POST /customer-support` with `message`, `customer_name`, `contact`, `channel` |
| 2 | Normalize Inquiry | Rejects empty messages, creates the ticket ID and timestamp, and finds an order ID with a regex |
| 3 | Read FAQ | Reads the FAQ tab (once per run) |
| 4 | Build ChatGPT Request | Inserts the FAQ rows into the [system prompt](../prompts/support_agent_system_prompt.md) |
| 5 | Classify & Draft (ChatGPT) | OpenAI Chat Completions API, JSON mode, temperature 0, retries 3 times |
| 6 | Parse & Route | Parses the JSON (a malformed answer is escalated) and applies the hard routing rules |
| 7 | Order Lookup Needed? | True when this is an order status question with an order ID |
| 8 | Lookup Order | Finds the row in the Orders tab |
| 9 | Add Order Status | Writes the status reply, or escalates if the ID is unknown |
| 10 | Finalize Ticket | Final route, status and owner, in the shape of the Inquiries columns |
| 11 | Log Inquiry (Google Sheets) | Appends the ticket to the Inquiries tab |
| 12 | Escalate? | Branches on the route |
| 13 | Notify Support Agent (Gmail) | Emails the ticket, the reason and the message |
| 14 | Reply to Customer | Returns `{ticket_id, status, reply}` to the channel |

## How it was tested

- `node tests/test_n8n_code_nodes.js` runs the JavaScript of every Code node with mocked ChatGPT responses and the CSV copies of the sheets.
  It covers 8 cases: FAQ answer, order found, order not found, order without ID, complaint, low confidence, malformed AI output and an empty message. All 8 pass.
- The workflow file was imported into n8n 2.50.12 with `n8n import:workflow` ("Successfully imported 1 workflow"). All 15 node types and versions exist in that n8n release.
- The code inside each Code node is syntax-checked with Node.js.
- A live run needs your own OpenAI, Google and Gmail credentials, so it is not part of the automated tests.
