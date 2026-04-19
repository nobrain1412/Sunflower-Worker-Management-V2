from src.services.validators import is_valid_id_number, parse_amount_text, parse_date_text


def test_id_number_validation() -> None:
    assert is_valid_id_number("012345678901")
    assert not is_valid_id_number("1234")
    assert not is_valid_id_number("ABC123456789")


def test_parse_date_text() -> None:
    assert parse_date_text("20/04/2026") == "2026-04-20"
    assert parse_date_text("2026-04-20") == "2026-04-20"
    assert parse_date_text("2026/04/20") is None


def test_parse_amount_text() -> None:
    assert parse_amount_text("10000") == 10000
    assert parse_amount_text("10,500") == 10500
    assert parse_amount_text("-1") is None
