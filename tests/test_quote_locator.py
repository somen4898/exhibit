from exhibit.quote_locator import locate_quote

OPINION = (
    "The plaintiff appealed.\n"
    "We have long held that a claim “hinges on proof of two elements” and nothing more. "
    "When there is no indication that Congress intended a specific meaning, the court may look to dictionaries. "
    "A seizure is a single act, and not a continuous fact — possession is continuous.\n"
    "The standard is settled. The standard is settled."
)


def located(quote):
    span = locate_quote(quote, OPINION)
    return span and OPINION[span[0]:span[1]]


def test_exact_match_returns_offsets_into_the_stored_text():
    assert locate_quote("The plaintiff appealed.", OPINION) == (0, 23)


def test_bracketed_alteration():
    quote = "[w]hen there is no indication that Congress intended a [particular] meaning, the court may look to dictionaries."
    assert located(quote) == (
        "When there is no indication that Congress intended a specific meaning, the court may look to dictionaries"
    )


def test_ellipsis():
    quote = "When there is no indication ... the court may look to dictionaries"
    assert located(quote) == (
        "When there is no indication that Congress intended a specific meaning, the court may look to dictionaries"
    )


def test_differing_quote_characters_dashes_and_whitespace():
    quote = 'a claim "hinges on proof of  two elements" and nothing more'
    assert located(quote) == "a claim “hinges on proof of two elements” and nothing more"
    assert located("not a continuous fact - possession") == "not a continuous fact — possession"
    assert located("The plaintiff appealed. We have long held") == "The plaintiff appealed.\nWe have long held"


def test_quote_that_appears_twice_returns_nothing():
    assert locate_quote("The standard is settled.", OPINION) is None
    assert locate_quote("The standard is [well] settled", OPINION) is None
    # Once exactly and once with a line break in it is still twice.
    assert locate_quote("is old. The rule", "The rule is old. The rule is old.\nThe rule") is None


def test_absent_quote_returns_nothing():
    assert locate_quote("The defendant prevailed below.", OPINION) is None
    assert locate_quote("[...]", OPINION) is None
