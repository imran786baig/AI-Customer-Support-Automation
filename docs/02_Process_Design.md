# 02 · Process Design

## As-is process (manual)

```mermaid
flowchart LR
    A[Customer sends message<br/>WhatsApp / Instagram / web form] --> B{Owner free?}
    B -- No --> C[Message waits<br/>minutes to hours]
    C --> B
    B -- Yes --> D[Owner reads and types<br/>or copy-pastes an answer]
    D --> E{Complaint?}
    E -- Yes --> F[Handled when remembered<br/>no record]
    E -- No --> G[Done<br/>no record]
```

**Pain points:** waiting time, repeated typing, no ticket record, and complaints mixed with simple questions.

## To-be process (automated)

```mermaid
flowchart TD
    A[Customer message] --> B[Webhook<br/>Normalize + ticket ID]
    B --> C[Read FAQ sheet]
    C --> D[ChatGPT<br/>classify, sentiment, draft reply]
    D --> E{Routing rules}
    E -- complaint / human_request / other --> X[Escalate]
    E -- negative sentiment --> X
    E -- confidence below 0.70 --> X
    E -- cancel/change a specific order --> X
    E -- order_status with ID --> F[Lookup Orders sheet]
    F -- found --> G[Reply with live status]
    F -- not found --> X
    E -- order_status without ID --> H[Ask for order ID<br/>status: Awaiting customer]
    E -- FAQ question --> I[Reply from FAQ<br/>status: Resolved]
    G --> L[Log in Inquiries sheet]
    H --> L
    I --> L
    X --> L
    L --> M{Escalated?}
    M -- Yes --> N[Email support agent<br/>with ticket + reason]
    N --> R[Reply to customer:<br/>a person will contact you]
    M -- No --> S[Reply to customer<br/>with the answer]
```

## Categories

| Category | Example | Default handling |
|---|---|---|
| delivery | "Do you deliver to Bahria Town?" | Auto (FAQ-01, FAQ-02) |
| timings | "Bakery kab khulti hai?" | Auto (FAQ-03) |
| menu_pricing | "Cupcakes kitne ki hain?" | Auto (FAQ-04, FAQ-05) |
| custom_order | "Can you make a photo cake?" | Auto (FAQ-06): explains lead time and next step |
| payment | "Can I pay with JazzCash?" | Auto (FAQ-07) |
| order_status | "Where is my order CC-1042?" | Auto from the Orders sheet; escalate if the ID is unknown |
| cancellation | "What is your cancellation policy?" | Auto (FAQ-09); **escalate** a request to cancel or change a specific order |
| complaint | "The cake arrived damaged" | Always escalate |
| human_request | "Mujhe manager se baat karni hai" | Always escalate |
| other | "Are you hiring bakers?" | Always escalate |

## Escalation policy

| Rule | Why |
|---|---|
| Complaints, refunds, damaged or wrong orders → person | Money and reputation are involved, and an apology must come from a person. |
| Customer asks for a person → person | Respect the customer's choice. |
| Unknown topic (`other`) → person | The FAQ does not cover it, so the AI must not guess. |
| Negative sentiment → person | An unhappy customer should not get an automated reply. |
| Confidence below 0.70 → person | Errors fail safe. |
| Cancel or change a specific order → person | It needs an action in the order system, not just an answer. |
| Order ID not in the Orders sheet → person | The order may have been typed wrong or not yet entered. |

**Service level:** escalated tickets are answered by the support agent within 30 minutes during opening hours.
The agent updates the ticket **status** in the Inquiries sheet (`Escalated` → `In progress` → `Closed`).

## Inquiry lifecycle (ticket status)

```mermaid
stateDiagram-v2
    [*] --> Resolved: answered automatically
    [*] --> AwaitingCustomer: order ID requested
    [*] --> Escalated: sent to a person
    AwaitingCustomer --> Resolved: customer replies with ID
    Escalated --> InProgress: agent picks it up
    InProgress --> Closed: agent resolves it
    Resolved --> [*]
    Closed --> [*]
```
