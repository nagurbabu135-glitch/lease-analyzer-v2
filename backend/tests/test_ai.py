from types import SimpleNamespace

from app.ai import Finding, Review, review_document

TEXT = "The Tenant cannot leave before 12 months without forfeiting the full deposit."


def fake_client(quote):
    review = Review(findings=[Finding(title="Trap", severity="high", quote=quote,
                                      explanation="x", ask="y")], terms=[])
    reply = SimpleNamespace(stop_reason="end_turn", parsed_output=review)
    return SimpleNamespace(messages=SimpleNamespace(parse=lambda **kwargs: reply))


def test_real_quote_is_verified():
    assert review_document(TEXT, client=fake_client(TEXT))["findings"][0]["verified"]


def test_invented_quote_is_marked():
    result = review_document(TEXT, client=fake_client("Tenant pays a Rs 5,000 penalty."))
    assert not result["findings"][0]["verified"]
