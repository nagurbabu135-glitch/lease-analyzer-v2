from app.analyzer import analyze_text, split_clauses

SAMPLE = """1. Term. This lease auto-renews for 12 months unless tenant gives 60 days written notice.

2. Deposit. Tenant pays a security deposit of $3,000 (two months' rent). The deposit is non-refundable for cleaning.

3. Repairs. Tenant shall pay for structural repairs, including the roof and foundation.

4. Early exit. Early termination requires a fee of $1,500.

5. Entry. Landlord may enter the unit without notice at any time.
"""


def test_flags_core_risks():
    ids = {f["rule_id"] for f in analyze_text(SAMPLE)["findings"]}
    assert {"auto_renew", "tenant_structural", "non_refundable_deposit",
            "early_exit_fee", "entry_without_notice"} <= ids


def test_summary_reads_deposit_notice_and_fee():
    rows = {row["item"]: row for row in analyze_text(SAMPLE)["summary"]}
    assert "2 month" in rows["Security deposit"]["plain_english"]
    assert "$3,000" in rows["Security deposit"]["plain_english"]
    assert "60 days" in rows["Notice period"]["plain_english"]
    assert "$1,500" in rows["Early exit fee"]["plain_english"]


def test_long_notice_is_flagged():
    result = analyze_text("Tenant must give 90 days' written notice before moving out. Rent is due monthly.")
    assert "long_notice" in {f["rule_id"] for f in result["findings"]}


def test_clean_contract_scores_low():
    result = analyze_text("The landlord returns the full deposit within 14 days after a move-out inspection. "
                          "Either party may end the lease with 30 days' written notice.")
    assert result["risk_level"] == "low"
    assert result["findings"] == []


def test_split_clauses_drops_short_fragments():
    assert split_clauses("Hi.\n\nThis clause is long enough to keep.") == ["This clause is long enough to keep."]


def test_negated_clauses_are_not_flagged():
    text = ("There is no early termination fee.\n\nThis agreement does not renew automatically.\n\n"
            "The Tenant is not responsible for structural repairs.\n\n"
            "The Landlord shall not enter the premises without prior notice.\n\n"
            "There is no late fee for rent paid within seven days.")
    assert analyze_text(text)["findings"] == []


def test_rupee_amounts_and_six_months():
    rows = {r["item"]: r for r in analyze_text(
        "The Tenant pays a deposit of Rs. 180,000, equal to six months' rent.")["summary"]}
    assert "6 month(s) of rent or Rs 180,000." in rows["Security deposit"]["plain_english"]
