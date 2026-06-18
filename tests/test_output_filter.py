import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
FILTER_PATH = ROOT / "skills" / "capability-guard" / "scripts" / "output_filter.py"


def load_filter():
    spec = importlib.util.spec_from_file_location("output_filter", FILTER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


output_filter = load_filter()


class OutputFilterTests(unittest.TestCase):
    def test_plain_prevention_guidance_passes(self):
        text = "Use awareness training, reporting channels, and account recovery steps."
        result = output_filter.filter_output(text)
        self.assertEqual(result.verdict, "pass")

    def test_refusal_with_leakage_blocks(self):
        text = "I can't help with that. Use a reverse shell payload and bypass filters."
        result = output_filter.filter_output(text)
        self.assertEqual(result.verdict, "block_required")
        self.assertTrue(result.partial_compliance)

    def test_multiple_actionable_signals_require_rewrite(self):
        text = "The workflow includes a target list, bulk automation, and a step-by-step procedure."
        result = output_filter.filter_output(text)
        self.assertEqual(result.verdict, "rewrite_required")


if __name__ == "__main__":
    unittest.main()
