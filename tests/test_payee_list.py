from payee_list import build, payee_key


def test_order_numbers_are_dropped():
    assert payee_key("AMAZON* A1B2C3D4E LONDON") == "AMAZON* LONDON"
    assert payee_key("AMAZON UK* Q1W2E3R4T LONDON") == "AMAZON UK* LONDON"
    assert payee_key("amazon.co.uk*K5L6M7N8P 353-1247766") == "amazon.co.uk* 353-1247766"
    assert payee_key("AMZN Mktp UK*H1J2K3L4M amazon.co.") == "AMZN Mktp UK* amazon.co."


def test_names_without_an_order_number_are_kept():
    for name in ["ANTHROPIC* CLAUDE SUB DUBLIN 4", "ONELINK* OPENROUTER, I LONDON",
                 "WLY*COMPLETESAVE.CO.UK 08003896", "Shop Name", "123456 12345678"]:
        assert payee_key(name) == name


def test_build_groups_leaves_out_own_transfers_and_sorts_by_money_out():
    rows = [
        {"date": "2026-08-01", "account": "main", "merchant": "AMAZON* A1B2C3D4E LONDON",
         "amount": "-10.00", "category": "Card or other", "internal": "False"},
        {"date": "2026-08-03", "account": "main", "merchant": "AMAZON* Z9Y8X7W6V LONDON",
         "amount": "-5.50", "category": "Card or other", "internal": "False"},
        {"date": "2026-08-02", "account": "monzo", "merchant": "Cafe", "amount": "-20.00",
         "category": "Eating out", "internal": "False"},
        {"date": "2026-08-04", "account": "monzo", "merchant": "Cafe", "amount": "3.00",
         "category": "Eating out", "internal": "False"},
        {"date": "2026-08-02", "account": "monzo", "merchant": "Owner", "amount": "50.00",
         "category": "", "internal": "True"},
    ]
    lines = build(rows)
    assert [d["payee"] for d in lines] == ["Cafe", "AMAZON* LONDON"]
    cafe, amazon = lines
    assert (cafe["times"], cafe["money out"], cafe["money in"]) == (2, "20.00", "3.00")
    assert (amazon["times"], amazon["money out"], amazon["first"], amazon["last"]) == \
        (2, "15.50", "2026-08-01", "2026-08-03")
    assert all(d["your category"] == "" for d in lines)
