# 04 · Google Sheets Setup

One Google Sheet works as the knowledge base, the order list and the inquiry tracker.

## Create the sheet

1. Open Google Sheets and create a blank spreadsheet named **Crumbs & Co. Support**.
2. Choose **File → Import → Upload** and select `google_sheets/Support_Tracker_Template.xlsx`.
   Choose **Replace spreadsheet**. You get four tabs: **FAQ**, **Orders**, **Inquiries**, **Dashboard**.
3. The Inquiries tab in the template contains the 40 rows from the sample test run, so the dashboard has data.
   Before you go live, delete rows 2 and below (keep the header row).
4. Copy the **sheet ID** from the URL:
   `https://docs.google.com/spreadsheets/d/`**`THIS_PART_IS_THE_ID`**`/edit`

You can also create the tabs by hand and import the CSV files in `google_sheets/` one by one
(`FAQ.csv`, `Orders.csv`, `Inquiries.csv`). The tab names must be exactly `FAQ`, `Orders` and `Inquiries`.

## Tabs and columns

### FAQ: knowledge base (edited by the owner)

| Column | Meaning |
|---|---|
| faq_id | Unique ID, e.g. FAQ-04. Returned by the AI so every answer can be traced. |
| category | One of the 10 categories in [02 · Process Design](02_Process_Design.md). |
| question | The customer question this row answers. |
| answer | The approved answer. **This is the only source of facts the AI may use.** |
| keywords | Comma-separated words. Used only by the offline classifier in the prototype. |

To change a price or a policy, edit the **answer** cell. The next message uses the new text, and no workflow change is needed.

### Orders: order status

| Column | Meaning |
|---|---|
| order_id | Format `CC-1234` |
| customer_name, item, delivery_date | Order details |
| status | Confirmed / In the oven / Ready for pickup / Out for delivery / Delivered |
| status_note | One sentence that is sent to the customer |

### Inquiries: ticket log (written by the workflow)

`ticket_id, received_at, channel, customer_name, contact, message, order_id, category, confidence, sentiment,
route, reason, reply, status, assigned_to, classifier`

- **status** has a drop-down: Resolved, Awaiting customer, Escalated, In progress, Closed.
- Escalated rows are shaded red and Awaiting customer rows are shaded yellow (conditional formatting).

### Dashboard

These values are formulas that read the Inquiries tab: total inquiries, auto-answered, escalated, automation rate,
open escalations, negative sentiment and a count by category.
