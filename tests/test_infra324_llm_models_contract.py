"""Contract: Aurora and Keep ask the resident LLM by name (INFRA-324).

Decision (owner, 2026-10-03, INFRA-325): the LLM roles of Aurora and the LLM
steps of Keep name the single resident of the ``llm-tp`` compute profile
directly instead of routing through the ``tooling`` alias. Since INFRA-1798
(2026-12-15) they ask its abstract LiteLLM alias ``local-flash`` (it was
``qwen38-flash-next``), so a model migration is an alias change in LiteLLM.
Exception (INFRA-326): the safety judge used the same resident with reasoning
off (``qwen38-off``); INFRA-1798 retired that alias, so the judge also names
``local-flash`` and LiteLLM turns reasoning off for the ``aurora-rca`` key
(Aurora cannot send ``reasoning_effort: none`` from an env var). The judge
itself stays enabled and fail-closed.
The resident fallback lives in the LiteLLM config (k8s-litellm-pocharlies),
not in these values, and the key allowlists live only in LiteLLM's DB
(INFRA-431). These tests pin the YAML text itself, same pattern as
``test_keep_aurora_dispatch_contract.py``; they run in ``ci.yml`` without
Postgres.

Aurora cases (INFRA-325) are below, Keep cases (INFRA-327) after them:
every ``model:`` of the LLM steps in ``keep/values.yaml`` and both
``OPENAI_MODEL_NAME`` entries == ``local-flash`` (the steps cannot
reference an env var — the litellm provider's ``with:`` takes literals — so
this test, not a comment, is what keeps them one truth), and the
``aurora-report-back`` workflow must not contain the ``hermes-rca`` action
(C5/SC-1432: no second RCA path).
"""

from pathlib import Path
import re
import unittest


REPO = Path(__file__).resolve().parents[1]
AURORA_VALUES = REPO / "aurora" / "values.yaml"
KEEP_VALUES = REPO / "keep" / "values.yaml"

EXPECTED_AURORA_MODEL = "bedrock/local-flash"
# INFRA-326: the safety judge named the SAME resident with reasoning off
# (`qwen38-off`). The judge is a classifier emitting a structured verdict;
# with reasoning on it decoded 600-700 chars before the tool call and blew
# the (then 10 s) fail-closed timeout budget under load (279/329 blocks over
# 7 days). INFRA-1798 (2026-12-15): `qwen38-off` is retired from LiteLLM; the
# judge names `local-flash` (the abstract alias of the resident), LiteLLM
# turns reasoning off for the `aurora-rca` key, and the budget is GUARDRAILS_LLM_TIMEOUT_SECONDS. The judge stays enabled and
# fail-closed.
EXPECTED_GUARDRAIL_MODEL = "bedrock/local-flash"
AURORA_MODEL_KEYS = (
    "MAIN_MODEL",
    "SUMMARIZATION_MODEL",
    "ENRICHMENT_MODEL",
    "RCA_MODEL",
)
ALL_MODEL_KEYS = AURORA_MODEL_KEYS + ("GUARDRAILS_LLM_MODEL",)


class AuroraModelsContract(unittest.TestCase):
    def test_agent_roles_name_the_resident(self):
        """The four agent *_MODEL of aurora/values.yaml are bedrock/local-flash."""
        text = AURORA_VALUES.read_text(encoding="utf-8")
        for key in AURORA_MODEL_KEYS:
            match = re.search(
                r"^  " + key + r":\s*(\S+)", text, re.MULTILINE
            )
            self.assertIsNotNone(
                match, f"{key} missing from aurora/values.yaml"
            )
            self.assertEqual(
                match.group(1),
                EXPECTED_AURORA_MODEL,
                f"{key} must name the resident directly (INFRA-325)",
            )

    def test_guardrail_judge_names_the_resident_alias(self):
        """GUARDRAILS_LLM_MODEL is the resident's abstract alias (INFRA-1798;
        was `qwen38-off`, INFRA-326)."""
        text = AURORA_VALUES.read_text(encoding="utf-8")
        match = re.search(
            r"^  GUARDRAILS_LLM_MODEL:\s*(\S+)", text, re.MULTILINE
        )
        self.assertIsNotNone(
            match, "GUARDRAILS_LLM_MODEL missing from aurora/values.yaml"
        )
        self.assertEqual(
            match.group(1),
            EXPECTED_GUARDRAIL_MODEL,
            "the judge must name the resident alias `local-flash` (INFRA-1798)",
        )

    def test_guardrails_stay_enabled_and_fail_closed(self):
        """INFRA-326 tunes the judge's model, never its existence: guardrails
        and the SigmaHQ layer stay on, and the timeout budget is set."""
        text = AURORA_VALUES.read_text(encoding="utf-8")
        for key, expected in (
            ("GUARDRAILS_ENABLED", '"true"'),
            ("GUARDRAILS_SIGMA_ENABLED", '"true"'),
        ):
            match = re.search(r"^  " + key + r":\s*(\S+)", text, re.MULTILINE)
            self.assertIsNotNone(match, f"{key} missing from aurora/values.yaml")
            self.assertEqual(
                match.group(1), expected, f"{key} must stay on (INFRA-326)"
            )
        match = re.search(
            r"^  GUARDRAILS_LLM_TIMEOUT_SECONDS:\s*(\S+)", text, re.MULTILINE
        )
        self.assertIsNotNone(
            match,
            "GUARDRAILS_LLM_TIMEOUT_SECONDS missing from aurora/values.yaml",
        )
        self.assertGreaterEqual(
            float(match.group(1).strip('"')),
            30,
            "the judge budget must clear the measured 13-22 s judge calls",
        )

    def test_no_residual_tooling_alias_in_model_fields(self):
        """No *_MODEL field still points at the retired `tooling` alias."""
        text = AURORA_VALUES.read_text(encoding="utf-8")
        for key in ALL_MODEL_KEYS:
            match = re.search(
                r"^  " + key + r":\s*(\S+)", text, re.MULTILINE
            )
            if match:
                self.assertNotIn(
                    "tooling",
                    match.group(1),
                    f"{key} still routes through the `tooling` alias",
                )



def workflow_block(text: str, wf_id: str) -> str:
    """Return the YAML body of one workflow (same helper as
    test_keep_aurora_dispatch_contract.py)."""
    match = re.search(
        r"^      - id: " + re.escape(wf_id) + r"\n(?P<block>.*?)(?=^      - id: |\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if not match:
        raise AssertionError(f"{wf_id} workflow not found")
    return match.group("block")


EXPECTED_KEEP_MODEL = "local-flash"


class KeepModelsContract(unittest.TestCase):
    def test_llm_steps_name_the_resident(self):
        """Every ``model:`` of the LLM steps in keep/values.yaml is
        local-flash — the only step left after INFRA-912 retired the
        Telegram lanes is ``llm-rca`` (aurora-report-back); ``llm-summary``
        (incident-summary) went with them."""
        models = re.findall(
            r"^\s+model:\s*(\S+)\s*$",
            KEEP_VALUES.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        self.assertEqual(
            len(models), 1, f"expected the single LLM step, found {models}"
        )
        for model in models:
            self.assertEqual(
                model,
                EXPECTED_KEEP_MODEL,
                "LLM steps must name the resident directly (INFRA-327)",
            )

    def test_openai_model_name_is_one_truth(self):
        """backend.env and frontend.env both carry OPENAI_MODEL_NAME ==
        local-flash (the two appearances of the architect's condition
        2, located by name, not by line number)."""
        values = re.findall(
            r"- name: OPENAI_MODEL_NAME\n"
            r"(?:\s*#.*\n)*"
            r"\s*value:\s*(\S+)",
            KEEP_VALUES.read_text(encoding="utf-8"),
        )
        self.assertEqual(
            len(values), 2,
            f"expected OPENAI_MODEL_NAME in backend and frontend, found {values}",
        )
        for value in values:
            self.assertEqual(
                value,
                EXPECTED_KEEP_MODEL,
                "OPENAI_MODEL_NAME must match the step models (INFRA-327)",
            )

    def test_no_residual_tooling_alias_in_keep(self):
        """No step ``model:`` nor ``OPENAI_MODEL_NAME`` still points at the
        retired ``tooling`` alias."""
        text = KEEP_VALUES.read_text(encoding="utf-8")
        for model in re.findall(r"^\s+model:\s*(\S+)\s*$", text, re.MULTILINE):
            self.assertNotIn("tooling", model, "step still uses the `tooling` alias")
        for value in re.findall(
            r"- name: OPENAI_MODEL_NAME\n(?:\s*#.*\n)*\s*value:\s*(\S+)", text
        ):
            self.assertNotIn("tooling", value, "OPENAI_MODEL_NAME still uses `tooling`")

    def test_aurora_report_back_has_no_hermes_rca(self):
        """C5 / SC-1432: the second RCA path (the ``hermes-rca`` action that
        POSTed to the sre-devops webhook) must not come back. Since INFRA-912
        the workflow publishes nothing either way: the RCA stays in the
        execution and in Aurora."""
        block = workflow_block(KEEP_VALUES.read_text(encoding="utf-8"), "aurora-report-back")
        self.assertNotIn("hermes-rca", block)


if __name__ == "__main__":
    unittest.main()
