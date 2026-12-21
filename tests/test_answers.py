"""Answer grading through its public operations, with a fake client that counts calls. Nothing here is paid.

The fake generator answers "Yes."; the fake faithfulness judge passes an answer when it was shown a passage
(citing passage 1) and fails it otherwise; the fake relevance judge passes everything.
"""

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import pytest

from exhibit import answers
from exhibit.answers import (
    Cache, Estimator, agreement, estimate, estimate_table, grade_answers, labelling_sheet, load_labels, preflight,
    run_passages, validation_report, validation_sample,
)
from exhibit.evaluate import Config, load_corpus, load_golden_set

FIXTURES = Path(__file__).parent / "fixtures"
GOLDEN_SET = load_golden_set(FIXTURES / "golden_set.jsonl")
CORPUS = load_corpus(FIXTURES / "corpus")
KEYWORD = Config(chunk_size=200, retrieval="keyword")


def honest_judge(request):
    user = request["messages"][0]["content"]
    if "claims" in request["output_config"]["format"]["schema"]["properties"]:
        shown = "[1] " in user
        return json.dumps({"claims": [{"claim": "Yes.", "passage": 1 if shown else 0}],
                           "verdict": "pass" if shown else "fail"})
    return json.dumps({"reason": "It answers.", "verdict": "pass"})


class FakeClient:
    """The shape of the SDK client that answer grading uses: `messages.create(**request)`."""

    def __init__(self, judge=honest_judge, generator="Yes.", stop_reason="end_turn"):
        self.messages = self
        self.calls = []
        self.judge, self.generator, self.stop_reason = judge, generator, stop_reason

    def create(self, **request):
        self.calls.append(request)
        is_judge = "format" in request["output_config"]
        text = self.judge(request) if is_judge else self.generator
        return SimpleNamespace(
            model=request["model"], stop_reason="end_turn" if is_judge else self.stop_reason,
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
            usage=SimpleNamespace(input_tokens=100, output_tokens=10))


def graded(run, client=None, cache=None, golden_set=GOLDEN_SET):
    passages = run_passages(run, KEYWORD, golden_set, CORPUS)
    return grade_answers(run, golden_set, passages, client or FakeClient(), cache or Cache())


def test_the_four_runs_hand_the_generator_retrieved_chunks_gold_spans_or_nothing():
    keyword, config, gold, none = (graded(run) for run in answers.RUNS)

    assert keyword["answers"][1]["passages"][0]["chunk_id"].startswith("marlow-v-quill:")
    assert config["answers"] == keyword["answers"]  # here the config run was given the same config
    smaller = run_passages("config", Config(chunk_size=100, retrieval="keyword"), GOLDEN_SET, CORPUS)
    assert len(smaller["late-delivery-damages"][0]["text"]) == 100  # it takes any config
    # A gold span with 200 characters either side, cut at the opinion's ends.
    assert [p["chunk_id"] for p in gold["answers"][0]["passages"]] == ["harbor-v-finch:0-357", "in-re-tidewater-lofts:0-314"]
    assert gold["answers"][3]["passages"] == [{"chunk_id": "state-v-pemberton:62-363",
                                               "text": CORPUS["state-v-pemberton"][62:363]}]
    assert all(row["passages"] == [] for row in none["answers"])

    assert gold["aggregates"] == {"items": 4, "judged": 4, "generator_stopped": 0, "errors": 0,
                                  "faithfulness": 1.0, "answer_relevance": 1.0, "both": 1.0}
    assert (none["aggregates"]["faithfulness"], none["aggregates"]["answer_relevance"], none["aggregates"]["both"]) == (0, 1, 0)
    # The faithfulness judge names the supporting chunk of each claim.
    assert gold["answers"][0]["faithfulness"]["claims"] == [{"claim": "Yes.", "chunk_id": "harbor-v-finch:0-357"}]
    assert none["answers"][0]["faithfulness"]["claims"] == [{"claim": "Yes.", "chunk_id": None}]
    # One generator call and two judge calls per golden item, on the models the spec names.
    assert gold["usage"]["claude-haiku-5-5"]["calls"] == 4 and gold["usage"]["claude-sonnet-5-5"]["calls"] == 8
    assert gold["usage"]["cost_usd"] == pytest.approx((400 * 0.10 + 40 * 0.50 + 800 * 2 + 80 * 10) / 1e6)


def test_the_generator_is_shown_the_passages_and_the_judges_one_criterion_each():
    client = FakeClient()
    graded("gold", client, golden_set=GOLDEN_SET[1:2])
    generator, faithfulness, relevance = client.calls

    assert generator["model"] == "claude-haiku-5-5" and faithfulness["model"] == relevance["model"] == "claude-sonnet-5-5"
    span = CORPUS["marlow-v-quill"][161:304]
    assert span in generator["messages"][0]["content"] and GOLDEN_SET[1]["query"] in generator["messages"][0]["content"]
    assert span in faithfulness["messages"][0]["content"] and "<answer>\nYes.\n</answer>" in faithfulness["messages"][0]["content"]
    assert span not in relevance["messages"][0]["content"] and GOLDEN_SET[1]["query"] in relevance["messages"][0]["content"]


def test_a_second_run_makes_no_call_and_gives_the_same_result(tmp_path):
    first_client, second_client = FakeClient(), FakeClient()
    first = graded("keyword", first_client, Cache(tmp_path / "responses.jsonl"))
    reopened = Cache(tmp_path / "responses.jsonl")
    second = graded("keyword", second_client, reopened)

    assert len(first_client.calls) == 12
    assert second_client.calls == [] and reopened.calls == 0
    assert json.dumps(second) == json.dumps(first)


def test_the_cache_key_covers_everything_that_changes_a_response():
    client, cache = FakeClient(), Cache()
    request = answers.generator_request("Why?", [])
    cache.call(client, request)
    cache.call(client, request)
    assert len(client.calls) == 1

    for change in ({"model": "claude-sonnet-5-5"}, {"max_tokens": 1}, {"system": "Be brief."},
                   {"output_config": {"effort": "high"}}, {"messages": [{"role": "user", "content": "Question: Who?"}]}):
        cache.call(client, {**request, **change})
    cache.call(client, request, rep=1)  # a second response to the same request, for the flip rate
    assert len(client.calls) == 7


def entry(text, stop_reason="end_turn"):
    return {"text": text, "stop_reason": stop_reason}


def test_the_judges_responses_are_parsed_and_a_malformed_one_is_an_error():
    passages = [{"chunk_id": "a:0-9", "text": "x"}, {"chunk_id": "b:0-9", "text": "y"}]
    failed = answers.parse_faithfulness(entry(json.dumps({"verdict": "fail", "claims": [
        {"claim": "one", "passage": 2}, {"claim": "two", "passage": 0}]})), passages)
    assert failed == {"verdict": "fail", "claims": [{"claim": "one", "chunk_id": "b:0-9"}, {"claim": "two", "chunk_id": None}]}
    assert answers.parse_relevance(entry('{"reason": "r", "verdict": "pass"}')) == {"verdict": "pass", "reason": "r"}

    for bad in ("not json", '{"verdict": "maybe", "claims": []}', '{"claims": []}', '["pass"]',
                '{"verdict": "fail", "claims": [{"claim": "one", "passage": 3}]}',  # there is no passage 3
                '{"verdict": "pass", "claims": [{"claim": "one", "passage": 0}]}',  # passed with an unsupported claim
                '{"verdict": "fail", "claims": [{"claim": "one"}]}',
                '{"verdict": "fail", "claims": [{"claim": "one", "passage": 1.7}]}'):
        with pytest.raises(ValueError):
            answers.parse_faithfulness(entry(bad), passages)
    with pytest.raises(ValueError, match="max_tokens"):
        answers.parse_relevance(entry('{"reason": "", "verdict": "pass"}', "max_tokens"))


def test_a_malformed_judge_response_or_a_failed_call_is_an_error_not_a_fail(capsys):
    malformed = graded("gold", FakeClient(judge=lambda request: "I think it passes."))
    assert malformed["answers"] == [] and malformed["aggregates"]["errors"] == 4
    assert malformed["aggregates"]["faithfulness"] is None
    assert "malformed" in malformed["errors"][0]["error"] and "malformed" in capsys.readouterr().err

    class Down(FakeClient):
        def create(self, **request):
            raise ConnectionError("no network")

    cache = Cache()
    down = graded("gold", Down(), cache)
    assert down["aggregates"]["errors"] == 4 and "ConnectionError" in down["errors"][0]["error"]
    assert graded("gold", FakeClient(), cache)["aggregates"]["both"] == 1.0  # a failed call is not cached

    class Substituted(FakeClient):
        def create(self, **request):
            return SimpleNamespace(**{**vars(super().create(**request)), "model": "claude-other"})

    assert "served by claude-other" in graded("gold", Substituted())["errors"][0]["error"]


def test_an_answer_the_generator_did_not_finish_is_kept_but_not_judged():
    client = FakeClient(stop_reason="max_tokens")
    result = graded("gold", client)
    assert [row["status"] for row in result["answers"]] == ["generator stopped: max_tokens"] * 4
    assert result["aggregates"]["generator_stopped"] == 4 and result["aggregates"]["judged"] == 0
    assert len(client.calls) == 4 and "faithfulness" not in result["answers"][0]


def test_agreement_on_a_hand_made_example():
    labels = ["pass", "pass", "pass", "fail", "fail"]
    judged = ["pass", "pass", "fail", "fail", "pass"]
    assert agreement(labels, judged) == {"tp": 2, "fn": 1, "tn": 1, "fp": 1,
                                         "true_positive_rate": 2 / 3, "true_negative_rate": 1 / 2}
    assert agreement(["pass"], ["pass"])["true_negative_rate"] is None


def test_the_sample_is_balanced_and_the_sheet_hides_the_verdicts_and_the_runs():
    results = [graded("gold"), graded("none")]  # 4 answers the judges pass on both, 4 they fail on faithfulness
    sample = validation_sample(results, n=6)

    assert [row["n"] for row in sample] == [1, 2, 3, 4, 5, 6]
    assert sorted(row["faithfulness"]["verdict"] for row in sample) == ["fail"] * 3 + ["pass"] * 3
    assert validation_sample(results, n=6) == sample  # seeded
    assert len(validation_sample(results, n=40)) == 8  # no more than there are

    sheet = labelling_sheet(sample)
    assert sheet.count("## Answer ") == 6 and GOLDEN_SET[0]["query"] in sheet and "(none)" in sheet
    lowered = sheet.split("## Answer 1")[1].lower()
    assert "verdict" not in lowered and "gold" not in lowered and '"pass"' not in lowered


def test_validation_reports_agreement_with_the_labels_and_the_flip_rate(tmp_path):
    sample = validation_sample([graded("gold")], n=4)  # the judges passed all four on both criteria
    labels_path = tmp_path / "labels.jsonl"
    # The reviewer agrees except that it fails answer 2 on faithfulness.
    labels_path.write_text("".join(json.dumps({
        "n": row["n"], "answer_relevance": "pass", "faithfulness": "fail" if row["n"] == 2 else "pass"}) + "\n"
        for row in sample))
    labels = load_labels([labels_path], sample)

    def second_time_stricter(request):  # on the second call the relevance judge fails every answer
        verdict = json.loads(honest_judge(request))
        return json.dumps(verdict if "claims" in verdict else {"reason": "", "verdict": "fail"})

    client = FakeClient(judge=second_time_stricter)
    report = validation_report(sample, labels, client, Cache())

    assert len(client.calls) == 8  # a second, uncached call per judge per answer
    assert report["faithfulness"] == {"tp": 3, "fn": 0, "tn": 0, "fp": 1, "true_positive_rate": 1.0,
                                      "true_negative_rate": 0.0, "flips": 0, "flip_rate": 0.0}
    assert report["answer_relevance"]["flips"] == 4 and report["answer_relevance"]["flip_rate"] == 1.0
    assert report["answer_relevance"]["true_positive_rate"] == 1.0 and report["answer_relevance"]["true_negative_rate"] is None

    labels_path.write_text('{"n": 1, "faithfulness": "pass", "answer_relevance": "pass"}\n')
    with pytest.raises(ValueError, match="labels cover"):
        load_labels([labels_path], sample)
    for bad in ('{"n": 1, "faithfulness": "yes", "answer_relevance": "pass"}\n',
                '{"n": 1, "faithfulness": "pass", "answer_relevance": "pass"}\n' * 2):
        labels_path.write_text(bad)
        with pytest.raises(ValueError, match="bad or repeated"):
            load_labels([labels_path], sample)


def test_the_sample_is_balanced_on_each_criterion_when_the_verdicts_allow_it():
    def rows(count, faithfulness, answer_relevance):
        return [{"id": f"{faithfulness[0]}{answer_relevance[0]}{i}", "status": "ok", "passages": [], "answer": "a",
                 "faithfulness": {"verdict": faithfulness}, "answer_relevance": {"verdict": answer_relevance}}
                for i in range(count)]

    results = [{"run": "keyword", "answers": rows(20, "pass", "pass") + rows(13, "pass", "fail") + rows(20, "fail", "fail")
                + [{"id": "stopped", "status": "generator stopped: refusal", "passages": [], "answer": ""}]}]
    sample = validation_sample(results, n=40)
    for criterion in answers.CRITERIA:
        assert sorted(row[criterion]["verdict"] for row in sample) == ["fail"] * 20 + ["pass"] * 20
    # The same answer from the same passages in a second run is not drawn twice.
    assert len(validation_sample([results[0], {**results[0], "run": "config"}], n=100)) == 53
    with pytest.raises(ValueError, match="no judged answer"):
        validation_sample([{"run": "none", "answers": []}])


def test_preflight_fails_when_a_judge_passes_an_answer_that_must_fail():
    passages = answers.gold_spans_in_context(GOLDEN_SET[:2], CORPUS)
    lenient = preflight(GOLDEN_SET[:2], passages, FakeClient(), Cache())  # the fake judges pass any answer
    assert not lenient["ok"] and len(lenient["rows"]) == 8

    def strict(request):
        own = "<answer>\nYes.\n</answer>" in request["messages"][0]["content"]
        if "claims" in request["output_config"]["format"]["schema"]["properties"]:
            return json.dumps({"claims": [], "verdict": "pass"})
        return json.dumps({"reason": "", "verdict": "pass" if own else "fail"})

    class TwoAnswers(FakeClient):  # a different answer per query, so the answer to another query can be told apart
        def create(self, **request):
            self.generator = "Yes." if "landlord" in request["messages"][0]["content"] else "No."
            return super().create(**request)

    one_item = preflight(GOLDEN_SET[:1], passages, FakeClient(judge=strict, generator="Yes."), Cache())
    assert not one_item["ok"]  # with one item its own answer stands in for "another query" and passes
    report = preflight(GOLDEN_SET[:2], passages, TwoAnswers(judge=strict), Cache())
    assert [row["both"] for row in report["rows"][:4]] == ["pass", "fail", "fail", "fail"]
    assert report["usage"]["claude-sonnet-5-5"]["input_tokens_per_call"] == [100, 100, 100]


def test_the_estimate_makes_no_call_and_counts_what_would_be_sent():
    request = answers.faithfulness_request([{"chunk_id": "a:0-3", "text": "abc"}], "Yes.")
    sent = len(request["system"]) + len(request["messages"][0]["content"]) + len(json.dumps(answers.FAITHFULNESS_SCHEMA))
    message = Estimator().messages.create(**request)
    assert message.usage.input_tokens == -(-sent // 3) and message.usage.output_tokens == 1000

    rows = estimate(GOLDEN_SET, CORPUS, {"keyword": KEYWORD, "config": KEYWORD}, validated=3)
    assert [name for name, _ in rows] == ["keyword", "config", "gold", "none", "validation: second judge pass on 3 answers"]
    assert rows[3][1]["claude-haiku-5-5"]["calls"] == 4 and rows[3][1]["claude-sonnet-5-5"]["calls"] == 8
    assert rows[4][1]["claude-sonnet-5-5"]["calls"] == 6 and "claude-haiku-5-5" not in rows[4][1]
    assert rows[3][1]["claude-haiku-5-5"]["output_tokens"] == 4 * 600
    table = estimate_table(rows)
    assert "no call was made" in table and "amount to approve" in table and "pricing" in table


def run_cli(*arguments, hash_seed="1"):
    return subprocess.run(
        [sys.executable, "-c",
         "import sys; from exhibit.__main__ import main; main(sys.argv[1:]); assert 'anthropic' not in sys.modules",
         "answers", *map(str, arguments)],
        env={**os.environ, "PYTHONHASHSEED": hash_seed}, capture_output=True, check=True).stdout.decode()


def test_the_dry_run_prints_the_same_estimate_every_time_without_importing_the_sdk():
    arguments = ("estimate", "--corpus", FIXTURES / "corpus", "--golden-set",
                 FIXTURES / "golden_set.jsonl", "--chunk-size", "200")
    first = run_cli(*arguments)
    assert "4 golden items" in first and "validation: second judge pass on 12 answers" in first
    assert run_cli(*arguments, hash_seed="2") == first


def test_sampling_from_results_files_writes_sheets_without_verdicts(tmp_path):
    for run in ("gold", "none"):
        (tmp_path / f"{run}.json").write_text(json.dumps(graded(run)))
    printed = run_cli("sample", "--results", tmp_path / "gold.json", tmp_path / "none.json", "--n", "6",
                      "--sheets", "2", "--out-dir", tmp_path / "validation")
    assert "faithfulness: the judge passed 3 and failed 3 of the 6 sampled" in printed
    assert len(json.loads((tmp_path / "validation" / "sample.json").read_text())) == 6
    sheets = [(tmp_path / "validation" / f"sheet-{n}.md").read_text() for n in (1, 2)]
    assert [sheet.count("## Answer ") for sheet in sheets] == [3, 3]


def test_the_command_line_runs_every_step_and_a_rerun_prints_the_same_without_a_call(tmp_path, monkeypatch, capsys):
    from exhibit.__main__ import main

    client = FakeClient()
    monkeypatch.setattr(answers, "load_client", lambda: client)
    data = ["--corpus", str(FIXTURES / "corpus"), "--golden-set", str(FIXTURES / "golden_set.jsonl")]
    cache = ["--answers-cache", str(tmp_path / "responses.jsonl")]

    def run(name):
        main(["answers", "run", "--run", name, *data, "--chunk-size", "200", *cache, "--out", str(tmp_path / f"{name}.json")])
        return capsys.readouterr().out, (tmp_path / f"{name}.json").read_bytes()

    first = {name: run(name) for name in answers.RUNS}
    assert "run: none" in first["none"][0] and "faithfulness: 0.0%  answer_relevance: 100.0%  both: 0.0%" in first["none"][0]
    made = len(client.calls)
    assert {name: run(name) for name in answers.RUNS} == first and len(client.calls) == made

    main(["answers", "sample", "--results", *(str(tmp_path / f"{name}.json") for name in answers.RUNS), "--n", "8",
          "--sheets", "2", "--out-dir", str(tmp_path / "validation")])
    labels = tmp_path / "labels.jsonl"
    labels.write_text("".join(json.dumps({"n": n, "faithfulness": "pass", "answer_relevance": "pass"}) + "\n" for n in range(1, 9)))
    capsys.readouterr()
    main(["answers", "validate", "--sample", str(tmp_path / "validation" / "sample.json"), "--labels", str(labels),
          "--reviewer", "claude-opus-5-5", *cache])
    printed = capsys.readouterr().out
    assert "against labels by the reviewer claude-opus-5-5 (a model) on 8 answers" in printed
    assert "faithfulness: true-positive rate 50.0% (4 of 8 labelled pass), true-negative rate n/a" in printed

    with pytest.raises(SystemExit, match="preflight failed"):  # the fake judges pass an answer to another query
        main(["answers", "preflight", *data, "--limit", "2", *cache])


def test_a_paid_step_without_the_sdk_says_how_to_install_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "anthropic", None)  # what an install without the extra looks like
    with pytest.raises(RuntimeError, match="uv sync --extra answers"):
        answers.load_client()


class FakeOllama(BaseHTTPRequestHandler):
    """Ollama's /api/chat on a loopback port: records each body and answers as the server would."""
    bodies, done_reason = [], "stop"

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.bodies.append(body)
        reply = json.dumps({"model": body["model"], "message": {"role": "assistant", "content": "Yes."},
                            "done": True, "done_reason": FakeOllama.done_reason,
                            "prompt_eval_count": 120, "eval_count": 7}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *_):
        pass


@pytest.fixture
def ollama():
    FakeOllama.bodies, FakeOllama.done_reason = [], "stop"
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/api/chat"
    server.shutdown()


def test_the_local_client_sends_ollama_the_request_and_reads_its_reply_in_the_sdk_shape(ollama):
    client = answers.OllamaClient(ollama)
    generated = client.messages.create(**answers.generator_request("Why?", [], answers.LOCAL_GENERATOR))
    judged = client.messages.create(**answers.relevance_request("Why?", "Yes.", answers.LOCAL_JUDGE))
    FakeOllama.done_reason = "length"
    stopped = client.messages.create(**answers.generator_request("Why?", [], answers.LOCAL_GENERATOR))

    generator, judge, _ = FakeOllama.bodies
    assert generator == {"model": "qwen3.5:9b", "stream": False, "think": False,
                         "messages": [{"role": "system", "content": answers.GENERATOR_SYSTEM},
                                      {"role": "user", "content": "Question: Why?"}],
                         "options": {"num_ctx": 16384, "num_predict": 2048}}
    assert judge["model"] == "gemma3:12b" and judge["format"] == answers.RELEVANCE_SCHEMA
    assert judge["options"]["num_predict"] == 4096
    assert (generated.model, generated.stop_reason, judged.stop_reason, stopped.stop_reason) == (
        "qwen3.5:9b", "end_turn", "end_turn", "max_tokens")
    assert [(block.type, block.text) for block in generated.content] == [("text", "Yes.")]
    assert (generated.usage.input_tokens, generated.usage.output_tokens) == (120, 7)


def test_a_run_on_the_local_models_carries_their_ids_and_costs_nothing(tmp_path):
    client, cache = FakeClient(), Cache(tmp_path / "responses.jsonl")
    passages = run_passages("gold", KEYWORD, GOLDEN_SET, CORPUS)
    result = grade_answers("gold", GOLDEN_SET, passages, client, cache, answers.LOCAL)

    assert {request["model"] for request in client.calls} == {"qwen3.5:9b", "gemma3:12b"}
    assert (result["generator"], result["judge"]) == ("qwen3.5:9b", "gemma3:12b")
    assert result["usage"]["cost_usd"] == 0 and result["usage"]["gemma3:12b"]["calls"] == 8
    assert "claude" not in (tmp_path / "responses.jsonl").read_text()
    report = preflight(GOLDEN_SET[:2], passages, client, Cache(), answers.LOCAL)
    assert set(report["usage"]) == {"cost_usd", "qwen3.5:9b", "gemma3:12b"}
    sample = validation_sample([result], n=2)
    labels = {row["n"]: dict.fromkeys(answers.CRITERIA, "pass") for row in sample}
    validation_report(sample, labels, client, Cache(), answers.LOCAL_JUDGE)
    assert client.calls[-1]["model"] == "gemma3:12b"


def test_the_command_line_runs_on_the_local_models_with_local(tmp_path, monkeypatch, capsys):
    from exhibit.__main__ import main

    client = FakeClient()
    monkeypatch.setattr(answers, "OllamaClient", lambda: client)
    main(["answers", "run", "--local", "--run", "gold", "--corpus", str(FIXTURES / "corpus"), "--golden-set",
          str(FIXTURES / "golden_set.jsonl"), "--answers-cache", str(tmp_path / "responses.jsonl"),
          "--out", str(tmp_path / "gold.json")])
    printed = capsys.readouterr().out
    assert "generator: qwen3.5:9b  judge: gemma3:12b" in printed and "$0.00" in printed
    assert client.calls and "anthropic" not in sys.modules


def test_a_run_generates_every_answer_before_it_judges_any():
    client = FakeClient()
    result = graded("gold", client)
    kinds = ["judge" if "format" in request["output_config"] else "generator" for request in client.calls]
    assert kinds == ["generator"] * 4 + ["judge"] * 8  # one model swap per run on a machine that holds one model
    assert [row["id"] for row in result["answers"]] == [item["id"] for item in GOLDEN_SET]
