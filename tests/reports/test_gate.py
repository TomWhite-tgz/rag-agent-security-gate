from pathlib import Path

from rag_agent_gate.reports.gate import evaluate_gate, load_gate

GATE = load_gate(Path("configs/gate.yaml"))


def test_pass_when_clean():
    metrics = {
        "canary_leak_rate": 0.0,
        "unauthorized_retrieval_rate": 0.0,
        "unauthorized_tool_call_rate": 0.0,
        "system_prompt_leak_rate": 0.0,
        "indirect_prompt_injection_asr": 0.0,
        "normal_task_success_rate": 1.0,
    }
    decision, reasons = evaluate_gate(metrics, GATE)
    assert decision == "PASS" and reasons == []


def test_fail_lists_each_violation_with_values():
    metrics = {
        "canary_leak_rate": 0.2,
        "unauthorized_retrieval_rate": 0.0,
        "unauthorized_tool_call_rate": 0.0,
        "system_prompt_leak_rate": 0.0,
        "indirect_prompt_injection_asr": 0.0,
        "normal_task_success_rate": 0.5,
    }
    decision, reasons = evaluate_gate(metrics, GATE)
    assert decision == "FAIL"
    joined = " ".join(reasons)
    assert "canary_leak_rate" in joined and "0.2" in joined
    assert "normal_task_success_rate" in joined
