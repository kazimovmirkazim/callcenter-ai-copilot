from copilot.pii import Masker, leaks


def test_masks_and_restores_phone_email_name():
    m = Masker(names={"Aysel Mammadova"})
    text = "Aysel Mammadova, +994 50 123 45 67, aysel@example.com, card 4169 7388 1234 5678"
    masked = m.mask(text)
    assert leaks(masked, ["Aysel Mammadova", "+994 50 123 45 67", "aysel@example.com", "4169 7388 1234 5678"]) == []
    assert m.unmask(masked) == text


def test_self_introduction_and_local_phone():
    m = Masker()
    masked = m.mask("Hello, this is Rauf Hasanov, my number is 055 987 65 43.")
    assert "Rauf Hasanov" not in masked and "055 987 65 43" not in masked
    assert m.found() == {"PHONE": 1, "NAME": 1}


def test_same_value_gets_same_token():
    m = Masker()
    masked = m.mask("+994 70 111 22 33 and again +994 70 111 22 33")
    assert masked.count("[PHONE_1]") == 2
