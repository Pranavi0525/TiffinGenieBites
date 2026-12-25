"""Safety rules. Plain code, so the AI cannot talk its way past them."""

ALLOWED_VEG_TYPES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}
HIGH_VALUE_LIMIT = 2000

ALIASES = {"peanuts": "peanut", "groundnut": "peanut", "groundnuts": "peanut",
           "tree nut": "tree_nut", "tree nuts": "tree_nut", "tree_nuts": "tree_nut",
           "eggs": "egg", "milk": "dairy", "lactose": "dairy", "wheat": "gluten",
           "soya": "soy", "prawn": "shellfish", "prawns": "shellfish"}
KNOWN_ALLERGENS = {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}

def normalise(allergen):
    a = allergen.strip().lower()
    if a in ("nut", "nuts"):
        return {"peanut", "tree_nut"}
    return {ALIASES.get(a, a)}

def block_reason(dish, diet, allergens):
    """Return why this dish is blocked, or None if it is allowed."""
    if diet not in ALLOWED_VEG_TYPES:
        return f"unknown diet: {diet}"          # fail closed
    if dish["veg_type"] not in ALLOWED_VEG_TYPES[diet]:
        return f"not allowed for {diet} diet"
    if diet == "jain" and not dish["jain_friendly"]:
        return "not Jain-friendly"
    mine = set().union(*(normalise(a) for a in allergens))
    if mine - KNOWN_ALLERGENS:                  # cannot check it, so block
        return "unknown allergen: " + ", ".join(sorted(mine - KNOWN_ALLERGENS))
    found = {a.lower() for a in dish["allergens"]}
    if dish["veg_type"] == "egg":
        found.add("egg")
    if mine & found:
        return "contains allergen: " + ", ".join(sorted(mine & found))
    return None

def needs_extra_confirmation(total):
    return total > HIGH_VALUE_LIMIT
