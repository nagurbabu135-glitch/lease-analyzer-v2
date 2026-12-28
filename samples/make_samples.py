"""Create three sample contracts for testing. Run: python make_samples.py (needs reportlab)."""
from pathlib import Path
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

SAMPLES = {
"1_risky_lease": ("Residential Lease", [
 "Premises. The Landlord lets Flat 4B to the Tenant at a monthly rent of Rs. 30,000.",
 "Rent review. The Landlord may increase the rent at any time at its sole discretion.",
 "Security deposit. The Tenant shall pay a security deposit of Rs. 180,000, equal to six months' rent. The deposit includes a non-refundable deposit component of Rs. 30,000.",
 "Lock-in. The Tenant agrees to a lock-in period of 11 months.",
 "Renewal. This agreement shall automatically renew for a further 11 months unless the Tenant gives 90 days' written notice.",
 "Leaving early. An early termination fee of Rs. 60,000 applies.",
 "Repairs. The Tenant shall bear the cost of all repairs, including structural, roof and plumbing work.",
 "Access. The Landlord may enter the premises without prior notice.",
 "Late payment. A late fee of Rs. 500 per day applies to overdue rent.",
 "Move-out. A cleaning fee of Rs. 8,000 is deducted regardless of the condition of the flat.",
 "Liability. The Tenant shall indemnify and hold harmless the Landlord against all claims.",
]),
"2_fair_lease": ("Residential Lease", [
 "Premises. The Landlord lets Flat 2A to the Tenant at a monthly rent of Rs. 30,000.",
 "Security deposit. The Tenant pays a deposit of Rs. 60,000, equal to two months' rent, refunded within 30 days less itemised damage.",
 "Notice. Either party may end this agreement with 30 days' written notice. There is no early termination fee.",
 "Renewal. This agreement does not renew automatically.",
 "Repairs. The Tenant is not responsible for structural or roof repairs, which the Landlord pays for.",
 "Access. The Landlord shall not enter the premises without prior notice.",
 "Late payment. There is no late fee for rent paid within seven days of the due date.",
]),
"3_freelance_contract": ("Service Agreement", [
 "Scope. The Contractor will design a website for the Client for a fee of Rs. 120,000.",
 "Ownership. The Contractor assigns all intellectual property in every draft and deliverable to the Client.",
 "Revisions. The Client is entitled to unlimited revisions until satisfied.",
 "Payment. Invoices are payable net 90 from the date of receipt.",
 "Term. This agreement will auto-renew every year.",
 "Liability. The Contractor shall indemnify the Client against any loss.",
]),
}

style = getSampleStyleSheet()
here = Path(__file__).parent
for name, (title, clauses) in SAMPLES.items():
    story = [Paragraph(title, style["Title"])]
    story += [Paragraph(f"{i}. {text}", style["BodyText"]) for i, text in enumerate(clauses, 1)]
    SimpleDocTemplate(str(here / f"{name}.pdf")).build(story)
