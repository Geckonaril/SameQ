from app.normalization.normalize import extract_numbers, normalize_text, tokens, turkish_lower


def test_whitespace_and_newlines_collapse():
    assert normalize_text("Aşağıdakilerden   hangisi\n\nbir  memelidir ?") == "aşağıdakilerden hangisi bir memelidir?"


def test_turkish_lowercase():
    assert turkish_lower("IŞIK İSTANBUL") == "ışık istanbul"


def test_numbers_and_operators_are_preserved():
    t = normalize_text("25 + 30 = ? ve 3,5 kg")
    assert "25 + 30 =" in t and "3,5" in t
    assert tokens(t)[:4] == ["25", "+", "30", "="]


def test_blank_markers_are_unified():
    assert normalize_text("teknikler ---- araştıran") == normalize_text("teknikler ___ araştıran")
    assert normalize_text("hızla ---\n- bir") == normalize_text("hızla ---- bir")


def test_bullets_removed_and_hyphenation_joined():
    assert normalize_text("• Davies eği-\ntimi") == "davies eğitimi"


def test_extract_numbers():
    assert extract_numbers("120 kitabın %25'i ve 1/3'ü, 3,5 ve 1.000") == ["120", "25", "1", "3", "3.5", "1000"]
