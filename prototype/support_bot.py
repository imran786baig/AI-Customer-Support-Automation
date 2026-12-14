"""
Crumbs & Co. customer support automation: local prototype.

This script runs the same logic as the n8n workflow (n8n/customer_support_workflow.json),
using CSV files in place of the Google Sheets tabs:

    google_sheets/FAQ.csv        -> "FAQ" sheet (knowledge base)
    google_sheets/Orders.csv     -> "Orders" sheet (order status lookup)
    Inquiries CSV (output)       -> "Inquiries" sheet (inquiry tracker)

Two classifier modes:
    * LLM mode      - used when the OPENAI_API_KEY environment variable is set.
                      Calls the OpenAI Chat Completions API with the prompt in
                      prompts/support_agent_system_prompt.md.
    * Offline mode  - a keyword classifier (English + Roman Urdu). Needs no API key,
                      so anyone can run the prototype and the test suite.

Usage:
    python prototype/support_bot.py "Do you deliver to Bahria Town?"
    python prototype/support_bot.py "Where is my order CC-1042?" --name Bilal --channel WhatsApp

Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAQ_PATH = ROOT / "google_sheets" / "FAQ.csv"
ORDERS_PATH = ROOT / "google_sheets" / "Orders.csv"
PROMPT_PATH = ROOT / "prompts" / "support_agent_system_prompt.md"
DEFAULT_LOG = ROOT / "results" / "Inquiries_log.csv"

CATEGORIES = [
    "delivery", "timings", "menu_pricing", "custom_order", "payment",
    "order_status", "cancellation", "complaint", "human_request", "other",
]

# ---- Routing rules (identical to the "Parse & Route" node in n8n) -----------------
CONFIDENCE_THRESHOLD = 0.70
ALWAYS_ESCALATE = {"complaint", "human_request", "other"}
SUPPORT_AGENT = "Support Agent (Hamza)"

INQUIRY_COLUMNS = [
    "ticket_id", "received_at", "channel", "customer_name", "contact", "message",
    "order_id", "category", "confidence", "sentiment", "route", "reason", "reply",
    "status", "assigned_to", "classifier",
]

ORDER_ID_RE = re.compile(r"\bCC[-\s]?(\d{4})\b", re.IGNORECASE)

# ---- Offline keyword classifier ------------------------------------------------------
KEYWORDS: dict[str, list[str]] = {
    "delivery": ["deliver", "delivery", "area", "areas", "charges", "delivery fee", "bahria",
                 "dha", "gulberg", "johar", "model town", "garden town", "same day", "kitni der",
                 "location", "shipping"],
    "timings": ["open", "opening", "hours", "timing", "timings", "closed", "monday",
                "khulta", "khulti", "band hota", "band hai"],
    "menu_pricing": ["price", "prices", "how much", "cost", "rate", "rates", "menu", "kitne ka", "kitne ki",
                     "kitna", "eggless", "sugar free", "sugar-free", "cupcake", "cupcakes",
                     "flavour", "flavours", "flavor", "flavors"],
    "custom_order": ["custom", "theme", "design", "wedding", "photo cake", "customised",
                     "customized", "tier", "fondant"],
    "payment": ["pay", "payment", "jazzcash", "easypaisa", "cash on delivery", "cod",
                "bank transfer", "card", "advance"],
    "order_status": ["track", "status", "where is my order", "kahan hai", "kahan tak",
                     "kab aayega", "kab ayega", "kab aaye ga", "not arrived yet", "on the way"],
    "cancellation": ["cancel", "cancellation", "change my order", "change the order",
                     "postpone", "reschedule"],
    "complaint": ["damaged", "broken", "wrong", "stale", "worst", "terrible", "refund",
                  "not happy", "disappointed", "kharab", "bekaar", "bakwas", "melted", "missing",
                  "complaint", "rude", "hair in", "spoiled", "too late", "very late"],
    "human_request": ["human", "real person", "agent", "manager", "call me", "talk to",
                      "speak to", "baat karni", "baat karwa", "representative", "owner"],
}
STRONG = {"complaint": 2.0, "human_request": 2.0}
NEGATIVE_WORDS = ["worst", "terrible", "angry", "disappointed", "ridiculous", "kharab", "bekaar",
                  "bakwas", "unacceptable", "never again", "pathetic", "!!!", "fraud", "useless"]
POSITIVE_WORDS = ["thanks", "thank you", "shukriya", "love", "great", "amazing", "delicious", "jazakallah"]


def _contains(text: str, phrase: str) -> bool:
    if " " in phrase or not phrase.isalnum():
        return phrase in text
    return re.search(rf"\b{re.escape(phrase)}\b", text) is not None


def load_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def extract_order_id(message: str) -> str | None:
    m = ORDER_ID_RE.search(message)
    return f"CC-{m.group(1)}" if m else None


def best_faq(category: str, message: str, faq: list[dict]) -> list[dict]:
    """FAQ rows of the category that best match the message (two rows when they tie)."""
    rows = [r for r in faq if r["category"] == category]
    if not rows:
        return []
    text = message.lower()

    def score(row: dict) -> int:
        return sum(_contains(text, k.strip().lower()) for k in row["keywords"].split(",") if k.strip())

    ranked = sorted(rows, key=score, reverse=True)
    if len(ranked) > 1 and score(ranked[0]) > 0 and score(ranked[0]) == score(ranked[1]):
        return ranked[:2]
    return ranked[:1]


def classify_offline(message: str, faq: list[dict]) -> dict:
    text = message.lower()
    scores = {}
    for cat, words in KEYWORDS.items():
        # "cash on delivery" is a payment method, not a delivery question
        scan = text.replace("cash on delivery", "") if cat == "delivery" else text
        hits = sum(_contains(scan, w) for w in words)
        scores[cat] = hits * STRONG.get(cat, 1.0)

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    (top_cat, top), (_, second) = ranked[0], ranked[1]
    order_id = extract_order_id(message)

    if top == 0:
        category, confidence = "other", 0.40
    else:
        category = top_cat
        confidence = 0.60 if top == second else min(0.95, 0.70 + 0.10 * (top - second))

    # A message that only gives an order ID ("CC-1042?") is an order status question.
    if category == "other" and order_id:
        category, confidence = "order_status", 0.75

    neg = sum(_contains(text, w) for w in NEGATIVE_WORDS)
    pos = sum(_contains(text, w) for w in POSITIVE_WORDS)
    sentiment = "negative" if neg > pos else "positive" if pos > neg else "neutral"

    needs_human = category in ALWAYS_ESCALATE or (category == "cancellation" and order_id is not None)
    faq_rows = [] if needs_human else best_faq(category, message, faq)
    if not faq_rows and category not in ALWAYS_ESCALATE and category != "order_status":
        needs_human = True

    return {
        "category": category,
        "confidence": round(confidence, 2),
        "sentiment": sentiment,
        "order_id": order_id,
        "needs_human": needs_human,
        "faq_ids": [r["faq_id"] for r in faq_rows],
        "reply": " ".join(r["answer"] for r in faq_rows) if not needs_human else "",
    }


def build_system_prompt(faq: list[dict]) -> str:
    md = PROMPT_PATH.read_text(encoding="utf-8")
    prompt = md.split("```text", 1)[1].split("```", 1)[0].strip()
    faq_text = "\n".join(f"{r['faq_id']} | {r['category']} | {r['question']} | {r['answer']}" for r in faq)
    return prompt.replace("{{FAQ}}", faq_text)


def classify_llm(message: str, faq: list[dict]) -> dict:
    body = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": build_system_prompt(faq)},
            {"role": "user", "content": message},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        content = json.load(resp)["choices"][0]["message"]["content"]
    result = json.loads(content)
    if result.get("category") not in CATEGORIES:
        result["category"] = "other"
    result["order_id"] = result.get("order_id") or extract_order_id(message)
    return result


def route(result: dict, orders: list[dict], faq: list[dict]) -> dict:
    """Hard routing rules applied after the classifier. Mirrors the n8n Code nodes."""
    category = result["category"]
    confidence = float(result.get("confidence", 0))
    reply = result.get("reply", "") or ""
    reasons = []

    if category in ALWAYS_ESCALATE:
        reasons.append(f"category '{category}' always goes to a person")
    if result.get("needs_human"):
        reasons.append("classifier flagged that a person is needed")
    if confidence < CONFIDENCE_THRESHOLD:
        reasons.append(f"confidence {confidence:.2f} below {CONFIDENCE_THRESHOLD:.2f}")
    if result.get("sentiment") == "negative":
        reasons.append("negative sentiment")

    status = "Resolved"
    if not reasons and category == "order_status":
        oid = result.get("order_id")
        if not oid:
            faq_row = next((r for r in faq if r["faq_id"] == "FAQ-08"), None)
            reply = faq_row["answer"] if faq_row else "Please share your order ID."
            status = "Awaiting customer"
        else:
            order = next((o for o in orders if o["order_id"].upper() == oid.upper()), None)
            if order:
                reply = (f"Hi {order['customer_name'].split()[0]}, your order {order['order_id']} "
                         f"({order['item']}) is: {order['status']}. {order['status_note']}")
            else:
                reasons.append(f"order ID {oid} not found in Orders sheet")

    if not reasons and not reply:
        reasons.append("no FAQ answer available")

    if reasons:
        return {"route": "escalate", "reason": "; ".join(reasons), "status": "Escalated",
                "assigned_to": SUPPORT_AGENT,
                "reply": "Thank you for contacting Crumbs & Co. A member of our team will get back "
                         "to you within 30 minutes during opening hours."}
    return {"route": "auto", "reason": "answered from FAQ/Orders sheet", "status": status,
            "assigned_to": "AI assistant", "reply": reply}


def next_ticket_id(log_path: Path) -> str:
    count = 0
    if log_path.exists():
        with open(log_path, newline="", encoding="utf-8") as f:
            count = max(0, sum(1 for _ in f) - 1)
    return f"TKT-{1001 + count}"


def handle_inquiry(message: str, customer_name: str = "", contact: str = "", channel: str = "Web form",
                   log_path: Path = DEFAULT_LOG, use_llm: bool | None = None,
                   received_at: str | None = None) -> dict:
    faq, orders = load_csv(FAQ_PATH), load_csv(ORDERS_PATH)
    if use_llm is None:
        use_llm = bool(os.environ.get("OPENAI_API_KEY"))
    result = classify_llm(message, faq) if use_llm else classify_offline(message, faq)
    decision = route(result, orders, faq)

    row = {
        "ticket_id": next_ticket_id(log_path),
        "received_at": received_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "channel": channel,
        "customer_name": customer_name,
        "contact": contact,
        "message": message,
        "order_id": result.get("order_id") or "",
        "category": result["category"],
        "confidence": result.get("confidence", ""),
        "sentiment": result.get("sentiment", ""),
        "route": decision["route"],
        "reason": decision["reason"],
        "reply": decision["reply"],
        "status": decision["status"],
        "assigned_to": decision["assigned_to"],
        "classifier": "llm" if use_llm else "offline-keywords",
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not log_path.exists()
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=INQUIRY_COLUMNS)
        if new_file:
            w.writeheader()
        w.writerow(row)
    return row


def main() -> None:
    p = argparse.ArgumentParser(description="Handle one customer inquiry.")
    p.add_argument("message")
    p.add_argument("--name", default="")
    p.add_argument("--contact", default="")
    p.add_argument("--channel", default="Web form")
    p.add_argument("--offline", action="store_true", help="force the keyword classifier")
    p.add_argument("--log", default=str(DEFAULT_LOG))
    a = p.parse_args()
    row = handle_inquiry(a.message, a.name, a.contact, a.channel, Path(a.log),
                         use_llm=False if a.offline else None)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(row, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
