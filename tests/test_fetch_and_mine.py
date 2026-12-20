import hashlib
import io
import json
import zipfile

import pytest

from exhibit.__main__ import main
from exhibit.fetch import fetch, opinion_id
from exhibit.mining import mine, pages_of

SOURCE = "https://static.case.law"

P1 = "A party may not raise on appeal an argument that it failed to present to the district court in the first instance."
P2 = "The burden of showing that an error was harmless rests with the party that benefited from the error below."
P3 = "The majority reads the statute as if its final clause had been written by a different legislature entirely."
P4 = "The benchmark for judging any claim of ineffectiveness must be whether counsel's conduct undermined the process."
P6 = "No court may substitute its own view of the evidence for the view the jury was entitled to take of it."
P5 = "Judicial scrutiny of the performance of counsel must be highly deferential to the choices counsel made."

MAJORITY = f"OPINION\nThe rule is old. {P1} That ends the matter.\nLater we said more. {P2} So be it.\nAs an earlier court put it, “{P6}”"
DISSENT = f"I dissent. {P3}"
SMITH_HTML = (
    '<section class="casebody"><article class="opinion"><p>OPINION</p>'
    f"<p>The rule is old. {P1} That ends the matter.</p>"
    f'<p><a class="page-label" data-label="101">*101</a>Later we said more. {P2} So be it.</p><p>As an earlier court put it, “{P6}”</p></article>'
    f'<article class="opinion"><p><a class="page-label" data-label="102">*102</a>I dissent. {P3}</p></article></section>'
)
STRICKLAND = f"Counsel matters. {P4} And further. {P5}"


def strickland_html(page):
    return f'<p>Counsel matters.<a class="page-label" data-label="{page}">*{page}</a> {P4} And further. {P5}</p>'


def cited(opinion_id, cites, first_page, texts):
    return {
        "id": opinion_id,
        "citations": [{"cite": cite} for cite in cites],
        "first_page": first_page,
        "casebody": {"opinions": [{"text": text} for text in texts]},
    }


def citing(opinion_id, court, cite, cites_to, text):
    return {
        "id": opinion_id,
        "court": {"name": court, "name_abbreviation": court.rsplit(" ", 2)[-2] + " Cir."},
        "citations": [{"cite": cite}],
        "cites_to": cites_to,
        "casebody": {"opinions": [{"text": text}]},
    }


SMITH = {"cite": "500 F.3d 100", "case_paths": ["/f3d/500/0100-01"]}
APPEALS = "United States Court of Appeals for the %s Circuit"
VOLUME_800 = [
    citing(1, APPEALS % "Ninth", "800 F.3d 1", [SMITH], (
        f"We begin. “{P1}” Smith v. Jones, 500 F.3d 100, 100 (9th Cir. 2007). "
        f"And “{P2}” Id. at 105. The dissent said “{P3}” Id. at 102."
    )),
    citing(2, APPEALS % "Second", "800 F.3d 50", [{"cite": "466 U.S. 668", "case_paths": ["/us/466/0668-01"]}], (
        f"The test is familiar: “{P4}” Strickland v. Washington, 466 U.S. 668, 687 (1984)."
    )),
    citing(3, APPEALS % "Second", "800 F.3d 90", [{"cite": "104 S. Ct. 2052", "case_paths": ["/s-ct/104/2052-01"]}], (
        f"And “{P5}” Strickland, 104 S. Ct. at 2064 (quoting an earlier opinion)."
    )),
    citing(4, APPEALS % "Fifth", "800 F.3d 120", [SMITH], f"As ever, “{P1}” Smith v. Jones, 500 F.3d 100, 100."),
    citing(6, APPEALS % "Seventh", "800 F.3d 200", [SMITH], f"Recall that “{P6}” Smith v. Jones, 500 F.3d 100, 101."),
    citing(5, "United States District Court for the District of Maine", "800 F.3d 150", [SMITH], (
        f"We follow “{P2}” Smith v. Jones, 500 F.3d 100, 101."
    )),
]


def source():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for n, case in enumerate(VOLUME_800):
            z.writestr(f"json/{n:04}-01.json", json.dumps(case))
    files = {
        "/f3d/800.zip": archive.getvalue(),
        "/f3d/500/cases/0100-01.json": json.dumps(cited(100, ["500 F.3d 100"], "100", [MAJORITY, DISSENT])),
        "/f3d/500/html/0100-01.html": SMITH_HTML,
        # The same opinion under two reporters, with a different case id in each.
        "/us/466/cases/0668-01.json": json.dumps(cited(200, ["466 U.S. 668", "104 S. Ct. 2052"], "668", [STRICKLAND])),
        "/us/466/html/0668-01.html": strickland_html(687),
        "/s-ct/104/cases/2052-01.json": json.dumps(cited(201, ["104 S. Ct. 2052", "466 U.S. 668"], "2052", [STRICKLAND])),
        "/s-ct/104/html/2052-01.html": strickland_html(2064),
    }
    return {SOURCE + path: body.encode() if isinstance(body, str) else body for path, body in files.items()}


@pytest.fixture
def data_dir(tmp_path):
    fetch(tmp_path, tmp_path / "manifest.json", volumes=(800, 800), get=source().__getitem__)
    return tmp_path


def test_fetch_stores_each_opinion_once_as_one_text_with_a_checksum(data_dir):
    manifest = json.loads((data_dir / "manifest.json").read_text())
    stored = (data_dir / "opinions" / "100.txt").read_bytes()
    assert stored.decode() == MAJORITY + "\n" + DISSENT
    assert manifest["100"]["sha256"] == hashlib.sha256(stored).hexdigest()
    # Parallel reporters are one opinion, not two.
    assert sorted(manifest) == ["100", "201"]
    assert sorted(p.name for p in (data_dir / "opinions").iterdir()) == ["100.txt", "201.txt"]


def test_fetch_never_downloads_a_file_it_already_has(data_dir):
    requests = []
    assert fetch(data_dir, data_dir / "manifest.json", volumes=(800, 800), get=requests.append) == 0
    assert requests == []


def test_fetch_fails_loudly_on_a_checksum_mismatch(data_dir):
    (data_dir / "opinions" / "100.txt").write_text("tampered")
    with pytest.raises(SystemExit, match="checksum mismatch for opinion 100"):
        fetch(data_dir, data_dir / "manifest.json", get=source().__getitem__)


def test_fetch_writes_no_text_that_fails_its_checksum(tmp_path):
    (tmp_path / "committed.json").write_text(json.dumps({"100": {"path": "/f3d/500/0100-01", "sha256": "0" * 64}}))
    with pytest.raises(SystemExit, match="checksum mismatch for opinion 100"):
        fetch(tmp_path / "data", tmp_path / "committed.json", get=source().__getitem__)
    assert not (tmp_path / "data" / "opinions" / "100.txt").exists()


def test_opinions_that_start_on_the_same_page_are_not_one_opinion():
    manifest = {"100": {"path": "/f3d/500/0100-01", "cites": ["500 F.3d 100"]}}
    same_page = cited(101, ["500 F.3d 100"], "100", ["A short order."])
    assert opinion_id(manifest, same_page, "/f3d/500/0100-02") is None
    assert opinion_id(manifest, same_page, "/br/300/0100-01") == "100"


def test_fetch_from_a_manifest_gets_exactly_the_opinions_it_lists(data_dir, tmp_path_factory):
    entry = json.loads((data_dir / "manifest.json").read_text())["100"]
    fresh = tmp_path_factory.mktemp("clone")
    (fresh / "committed.json").write_text(json.dumps({"100": entry}))
    requests = []

    def get(url):
        requests.append(url)
        return source()[url]

    fetch(fresh / "data", fresh / "committed.json", get=get)
    assert requests == [SOURCE + "/f3d/500/cases/0100-01.json"]
    assert (fresh / "data" / "opinions" / "100.txt").read_text() == MAJORITY + "\n" + DISSENT


def test_mining_keeps_one_clean_candidate_per_citing_opinion(data_dir):
    result = mine(data_dir, (800, 800))
    by_citing = {c["citing_opinion"]: c for c in result["sample"]}
    # 3 says it is quoting a third opinion, and so does the cited opinion where 6 quotes it;
    # 4 quotes a passage another citing opinion quotes too, which also rules that passage
    # out for 1; 5 is not a court of appeals.
    assert sorted(by_citing) == ["1", "2"]

    dissent = by_citing["1"]
    stored = (data_dir / "opinions" / "100.txt").read_text()
    assert dissent["cited_opinion"] == "100"
    assert stored[dissent["start"]:dissent["end"]] == P3 == dissent["quote"]
    assert dissent["context_before"] == stored[: dissent["start"]][-200:]
    assert dissent["context_after"] == ""
    assert dissent["citing_sentence"] == f"The dissent said “{P3}” Id. at 102"
    assert (dissent["court"], dissent["pin_cite"]) == ("Ninth Cir.", 102)

    # Cited by its U.S. page, found in the one stored copy of the opinion.
    assert by_citing["2"]["cited_opinion"] == "201"
    assert STRICKLAND[by_citing["2"]["start"]:by_citing["2"]["end"]] == P4


def test_mining_counts_the_funnel_and_the_courts(data_dir):
    result = mine(data_dir, (800, 800))
    assert result["funnel"] == {
        "citing opinions": 5,
        "candidates": 7,
        "located": 7,
        "on page": 6,  # P2 is on page 101, not the pin-cited 105
        "clean": 2,
        "citing opinions with a clean candidate": 2,
        "sampled": 2,
    }
    assert result["courts"] == {
        "Fifth Cir.": {"citing opinions": 1, "with a clean candidate": 0, "sampled": 0},
        "Ninth Cir.": {"citing opinions": 1, "with a clean candidate": 1, "sampled": 1},
        "Second Cir.": {"citing opinions": 2, "with a clean candidate": 1, "sampled": 1},
        "Seventh Cir.": {"citing opinions": 1, "with a clean candidate": 0, "sampled": 0},
    }


def test_mine_command_writes_the_candidates_file_and_prints_the_funnel(data_dir, capsys):
    out = data_dir / "golden" / "candidates.jsonl"
    with pytest.raises(SystemExit, match="fewer than 200"):
        main(["mine", "--data-dir", str(data_dir), "--volumes", "800", "800", "--out", str(out)])
    candidates = [json.loads(line) for line in out.read_text().splitlines()]
    assert [c["citing_opinion"] for c in candidates] == ["1", "2"]
    assert set(candidates[0]) == {
        "citing_opinion", "citing_cite", "court", "citing_sentence", "quote", "cited_opinion", "cited_cite",
        "pin_cite", "pin_cite_end", "start", "end", "context_before", "context_after",
    }
    printed = capsys.readouterr().out
    assert "candidates: 7" in printed and "clean: 2" in printed and "Ninth Cir." in printed


def test_page_of_a_passage_comes_from_the_page_labels_and_is_unknown_inside_a_footnote(tmp_path):
    html = tmp_path / "opinion.html"
    html.write_text(
        "<p>Alpha beta gamma.</p>"
        '<aside class="footnote"><p>Footnote words here.</p></aside><aside><p>A sidebar.</p></aside>'
        '<p>Delta epsilon.<a class="page-label" data-label="11">*11</a> Zeta eta.</p>'
    )
    assert pages_of("Alpha beta", html, "10") == (10, 10)
    assert pages_of("Footnote words", html, "10") is None
    assert pages_of("Delta epsilon", html, "10") == (10, 10)
    assert pages_of("epsilon. Zeta", html, "10") == (10, 11)
    assert pages_of("Not in the opinion", html, "10") is None
