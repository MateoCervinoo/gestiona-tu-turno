def test_exact_economic_states():
    from decimal import Decimal
    from types import SimpleNamespace

    from apps.registrations.payments import payment_state, terms

    snapshot = {
        "policy": "Política ficticia",
        "unit": "player",
        "competitions": [{"id": 1, "effective_price": 9007199254740993}],
    }
    entry = SimpleNamespace(
        competition=1, agreed_publication=SimpleNamespace(snapshot=snapshot)
    )
    assert terms(entry)[0] == Decimal("180143985094819.86")
    for total, validated, expected in [
        (0, 0, "FREE"),
        (10, 0, "UNPAID"),
        (10, 5, "PARTIAL"),
        (10, 10, "PAID"),
        (10, 11, "OVERPAID"),
    ]:
        assert (
            payment_state(
                dict(
                    total=total,
                    validated=validated,
                    pending=max(0, total - validated),
                    excess=max(0, validated - total),
                )
            )
            == expected
        )
