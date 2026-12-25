from app.guardrails import block_reason, needs_extra_confirmation

def dish(veg="veg", jain=True, allergens=()):
    return {"veg_type": veg, "jain_friendly": jain, "allergens": list(allergens)}

def test_allergen_blocked_any_case():
    assert block_reason(dish(allergens=["peanut"]), "veg", ["Peanut"])

def test_veg_cannot_get_egg_or_meat():
    assert block_reason(dish("egg"), "veg", [])
    assert block_reason(dish("nonveg"), "veg", [])

def test_eggetarian():
    assert block_reason(dish("egg"), "eggetarian", []) is None
    assert block_reason(dish("nonveg"), "eggetarian", [])

def test_egg_allergy_blocks_egg_dish():
    assert block_reason(dish("egg"), "nonveg", ["egg"])

def test_jain():
    assert block_reason(dish(jain=False), "jain", [])
    assert block_reason(dish(), "jain", []) is None

def test_unknown_diet_fails_closed():
    assert block_reason(dish(), "keto", [])

def test_high_value_limit():
    assert not needs_extra_confirmation(2000)
    assert needs_extra_confirmation(2001)

def test_everyday_words_for_allergens():
    assert block_reason(dish(allergens=["peanut"]), "veg", ["peanuts"])
    assert block_reason(dish(allergens=["tree_nut"]), "veg", ["nuts"])
    assert block_reason(dish(allergens=["dairy"]), "veg", ["milk"])

def test_unknown_allergen_fails_closed():
    assert block_reason(dish(), "veg", ["mustard"])
