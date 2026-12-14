# 01 · Problem Statement and Requirements

## Business context

**Crumbs & Co.** (fictional) is a small home bakery in Lahore run by the owner and two staff members. Orders and
questions arrive on **WhatsApp, Instagram DMs and a website form**. One person answers all of them by hand between
baking and deliveries.

## Problem

| # | Problem | Effect |
|---|---|---|
| P1 | About 60–70% of messages repeat the same questions (delivery areas, prices, timings, payment methods). | Hours a day go to copy-pasting answers. |
| P2 | Messages are answered only when someone is free. | Customers wait, and some order elsewhere. |
| P3 | There is no record of who asked what or whether it was resolved. | Complaints are forgotten, and there is no data to improve service. |
| P4 | Complaints and urgent order questions sit in the same queue as simple FAQs. | Angry customers wait the longest. |

## Goal

Design and prototype an AI-based workflow that:

1. **answers** repeated questions instantly from an approved FAQ,
2. **classifies** every inquiry and **logs** it as a trackable ticket,
3. **escalates** anything sensitive or uncertain to a person, with full context.

## Scope

| In scope | Out of scope |
|---|---|
| Query classification into 10 categories | Taking payments or creating orders |
| Automated FAQ replies grounded in a Google Sheet | Direct WhatsApp/Instagram API integration (the webhook accepts messages from any channel tool) |
| Order status lookup by order ID | Voice calls |
| Inquiry tracking (ticket log, status, owner) | Training a custom model |
| Escalation to a human by email with context | Production hosting, monitoring and security review |

## Stakeholders

| Stakeholder | Interest |
|---|---|
| Owner | Less time on repeated questions, happier customers, visibility of complaints |
| Support agent (part-time) | Gets only the inquiries that need a person, with context |
| Customers | Fast, correct answers, and a person when something goes wrong |

## Functional requirements

| ID | Requirement | Where it is implemented |
|---|---|---|
| FR-01 | Accept an inquiry (message, customer name, contact, channel) through a single endpoint. | n8n *Customer Inquiry (Webhook)* · `support_bot.handle_inquiry()` |
| FR-02 | Reject requests with no message. | n8n *Normalize Inquiry* |
| FR-03 | Give every inquiry a unique ticket ID and timestamp. | *Normalize Inquiry* · `next_ticket_id()` |
| FR-04 | Classify the inquiry into one of 10 categories, with confidence and sentiment. | *Classify & Draft (ChatGPT)* · `classify_llm()` / `classify_offline()` |
| FR-05 | Answer FAQ questions only from facts in the FAQ sheet. | System prompt rule 6 · `best_faq()` |
| FR-06 | Look up order status by order ID (CC-1234) in the Orders sheet. | *Lookup Order*, *Add Order Status* · `route()` |
| FR-07 | Ask for the order ID when a status question has none. | *Parse & Route* · `route()` |
| FR-08 | Escalate complaints, requests for a person, unknown topics, negative sentiment, low confidence (< 0.70), unknown order IDs and requests to cancel or change a specific order. | *Parse & Route*, *Finalize Ticket* · `route()` |
| FR-09 | Log every inquiry (answered or escalated) in the Inquiries sheet with category, route, reason, reply, status and owner. | *Log Inquiry (Google Sheets)* · CSV log |
| FR-10 | Email the support agent for every escalation, with the ticket and the reason. | *Notify Support Agent (Gmail)* |
| FR-11 | Return a reply to the calling channel (answer, or "a person will contact you"). | *Reply to Customer* |

## Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | The FAQ is editable by a non-technical owner (Google Sheet), with no change to the workflow. |
| NFR-02 | The assistant must never invent prices, dates or policies (grounded prompt, temperature 0). |
| NFR-03 | When unsure, fail safe: escalate rather than guess. |
| NFR-04 | Every automated answer is traceable (FAQ IDs, reason, classifier mode). |
| NFR-05 | Escalated customers get an acknowledgement promising a reply within 30 minutes during opening hours. |
| NFR-06 | Customer data stays in the business's own Google account. Only the message text is sent to the AI API. |

## Success measures (KPIs)

| KPI | Target for the pilot | Prototype result (offline baseline) |
|---|---|---|
| Inquiries answered automatically | ≥ 50% | 57.5% (see the [Test Report](06_Test_Report.md)) |
| Automatic answers in the correct category | ≥ 95% | 100% |
| Inquiries that needed a person and reached one | 100% | 100% |
| Inquiries logged with a ticket ID | 100% | 100% |
