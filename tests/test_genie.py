from app.genie import restrictions, yes

def test_only_a_clear_yes():
    assert yes("Yes!") and yes("yes, place it")
    for text in ["yes but make it two", "no", "don't place it", "ok what else"]:
        assert not yes(text)

def test_restrictions_said_in_chat():
    assert restrictions("no peanuts or dairy, I'm vegetarian") == ({"peanut", "dairy"}, "veg")
    assert restrictions("gluten-free jain lunch")[0] == {"gluten"}
    assert restrictions("egg fried rice please") == (set(), None)
