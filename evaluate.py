"""Measure accuracy on labelled clauses. True = a reviewer should flag it. Add your own real clauses."""
import os
import sys
sys.path.insert(0, "backend")
from app.ai import review_document
from app.analyzer import analyze_text

CASES = [
    ("The Tenant cannot leave before 12 months without forfeiting the full deposit.", True),
    ("The Landlord may visit the flat whenever he likes and need not tell the Tenant.", True),
    ("All repairs of any kind, however caused, are at the Tenant's expense.", True),
    ("Rent may be revised by the owner as and when he decides.", True),
    ("This lease rolls over for another year unless cancelled three months ahead.", True),
    ("The Tenant shall pay for structural repairs, including the roof.", True),
    ("The deposit is non-refundable deposit money under all circumstances.", True),
    ("The Client may request changes as many times as it wishes at no extra cost.", True),
    ("The Landlord shall not enter the premises without prior notice.", False),
    ("There is no early termination fee for either party.", False),
    ("The deposit is returned within 30 days, less documented damage.", False),
    ("Either party may end this agreement with 30 days' written notice.", False),
    ("The Landlord pays for all structural and roof repairs.", False),
    ("The Tenant will not be charged a cleaning fee.", False),
]


def run(name, predict):
    results = [(text, truth, predict(text)) for text, truth in CASES]
    tp = sum(t and p for _, t, p in results)
    fp = sum(p and not t for _, t, p in results)
    fn = sum(t and not p for _, t, p in results)
    correct = sum(t == p for _, t, p in results)
    print(f"\n{name}: {correct}/{len(results)} correct, caught {tp}/{tp + fn} risks, {fp} false alarms")
    for text, truth, pred in results:
        if truth != pred:
            print(f"  {'MISSED' if truth else 'FALSE ALARM'}: {text}")


def ai_predict(text):
    result = review_document(text)
    if not result["mode"].startswith("AI"):
        raise SystemExit(result["mode"])
    return bool(result["findings"])


run("Rules only", lambda text: bool(analyze_text(text)["findings"]))
if os.getenv("ANTHROPIC_API_KEY"):
    run("AI review", ai_predict)
else:
    print("\nSet ANTHROPIC_API_KEY to score the AI review.")
