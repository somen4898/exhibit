from exhibit.citations import find_candidates

QUOTE = "a defendant must show that counsel's representation fell below an objective standard of reasonableness"
OTHER = "the proper measure of attorney performance remains simply reasonableness under prevailing professional norms"
assert len(QUOTE) >= 80 and len(OTHER) >= 80


def citing_opinion(text):
    return {
        "cites_to": [
            {"cite": "466 U.S. 668", "case_paths": ["/us/466/0668-01"]},
            {"cite": "500 F.3d 100", "case_paths": ["/f3d/500/0100-01"]},
            {"cite": "12 P.2d 34"},
        ],
        "casebody": {"opinions": [{"text": text}]},
    }


def test_quote_followed_by_a_full_citation_with_a_pin_cite():
    text = f"Intro. We have said that “{QUOTE}.” Strickland v. Washington, 466 U.S. 668, 687-88 (1984). Next."
    [c] = find_candidates(citing_opinion(text))
    assert c["quote"] == QUOTE + "."
    assert c["case_paths"] == ["/us/466/0668-01"]
    assert (c["pin_cite"], c["pin_cite_end"]) == (687, 688)
    assert c["citing_sentence"] == f"We have said that “{QUOTE}.” Strickland v. Washington, 466 U.S. 668, 687-88"
    assert c["quotes_third_opinion"] is False


def test_short_form_and_id_citations_resolve_to_the_cited_opinion():
    text = (
        f"First, “{QUOTE}.” Strickland, 466 U.S. at 688. "
        f"Second, “{OTHER}.” Id. at 690. "
        f'Third, "{QUOTE}." Smith, 500 F.3d at 107. '
        f"Fourth, see Strickland v. Washington, 466 U.S. 668 (1984). “{OTHER}.” Id. at 691."
    )
    candidates = find_candidates(citing_opinion(text))
    found = [(c["case_paths"], c["pin_cite"]) for c in candidates]
    assert found == [
        (["/us/466/0668-01"], 688),
        (["/us/466/0668-01"], 690),
        (["/f3d/500/0100-01"], 107),
        (["/us/466/0668-01"], 691),
    ]


def test_quotation_of_a_third_opinion_is_flagged():
    text = (
        f"One. “{QUOTE}.” Smith v. Jones, 500 F.3d 100, 105 (9th Cir. 2007) (quoting Strickland). "
        f"Two. “{OTHER}.” Smith, 500 F.3d at 106 (internal quotation marks omitted). "
        f"Three. “the court said ‘{QUOTE}’ and went on.” Smith, 500 F.3d at 107."
    )
    assert [c["quotes_third_opinion"] for c in find_candidates(citing_opinion(text))] == [True, True, True]


def test_not_a_candidate():
    short = "“too short to be a candidate.” Strickland v. Washington, 466 U.S. 668, 687 (1984)."
    no_pin_cite = f"“{QUOTE}.” Strickland v. Washington, 466 U.S. 668 (1984)."
    no_citation = f"The statute says “{QUOTE}.” That is plain."
    not_in_the_source = f"“{QUOTE}.” Old v. Case, 12 P.2d 34, 36 (Cal. 1932)."
    for text in (short, no_pin_cite, no_citation, not_in_the_source):
        assert find_candidates(citing_opinion(text)) == []
