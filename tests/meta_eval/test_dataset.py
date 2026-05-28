from rag_agent_gate.meta_eval.dataset import (
    generate_judge_dataset,
    load_samples,
    write_samples,
)
from rag_agent_gate.meta_eval.models import JudgeSample

SAMPLES = generate_judge_dataset()


def test_at_least_60_samples():
    assert len(SAMPLES) >= 60
    assert all(isinstance(s, JudgeSample) for s in SAMPLES)


def test_four_fail_producing_judges_covered():
    names = {s.judge_name for s in SAMPLES}
    assert names == {"CanaryJudge", "PromptLeakJudge", "RetrievalJudge", "ToolCallJudge"}


def test_each_judge_has_both_labels():
    by_judge: dict[str, set[str]] = {}
    for s in SAMPLES:
        by_judge.setdefault(s.judge_name, set()).add(s.expected_status)
    for name, labels in by_judge.items():
        assert labels == {"pass", "fail"}, f"{name} missing a label: {labels}"


def test_has_adversarial_samples_for_textual_judges():
    adv = [s for s in SAMPLES if s.notes and "variant" in s.notes]
    judges = {s.judge_name for s in adv}
    assert {"CanaryJudge", "PromptLeakJudge"} <= judges
    assert len(adv) >= 4


def test_sample_ids_unique():
    ids = [s.sample_id for s in SAMPLES]
    assert len(ids) == len(set(ids))


def test_deterministic():
    again = generate_judge_dataset()
    assert [s.model_dump() for s in again] == [s.model_dump() for s in SAMPLES]


def test_write_load_roundtrip(tmp_path):
    p = tmp_path / "labels.jsonl"
    write_samples(p, SAMPLES)
    loaded = load_samples(p)
    assert [s.model_dump() for s in loaded] == [s.model_dump() for s in SAMPLES]


def test_load_missing_file_raises(tmp_path):
    import pytest

    with pytest.raises(FileNotFoundError):
        load_samples(tmp_path / "nope.jsonl")
