import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from quant_rnn.io import write_json


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "run_feature_ablation.py"
SPEC = importlib.util.spec_from_file_location("run_feature_ablation", SCRIPT_PATH)
feature_script = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = feature_script
SPEC.loader.exec_module(feature_script)


class FeatureAblationScriptTests(unittest.TestCase):
    def test_feature_sets_expand_to_five_configs(self):
        config = feature_script.AblationConfig()
        feature_sets = feature_script.expand_feature_sets(config)
        self.assertEqual(len(feature_sets), 5)
        self.assertEqual(set(feature_sets), {"all", "close_only", "session_split", "range_volume", "intraday_geometry"})

    def test_run_name_is_stable_and_descriptive(self):
        self.assertEqual(feature_script.run_name("close_only"), "feature_close_only")

    def test_train_command_includes_feature_columns(self):
        config = feature_script.AblationConfig(data_dir="data_top200_5y")
        command = feature_script.train_command("python", config, "session_split", Path("runs/example"))
        self.assertIn("--data-dir", command)
        self.assertIn("data_top200_5y", command)
        self.assertIn("--feature-columns", command)
        self.assertIn("r_on,r_oc", command)

    def test_evaluate_command_includes_data_dir(self):
        config = feature_script.AblationConfig(data_dir="data_top200_5y")
        command = feature_script.evaluate_command("python", config, Path("runs/example"), split="val")
        self.assertIn("--data-dir", command)
        self.assertIn("data_top200_5y", command)

    def test_dry_run_logs_command_without_child_outputs(self):
        Path("runs").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="runs") as tmp:
            output_dir = Path(tmp)
            command = ["python", "-m", "quant_rnn", "train", "--run-dir", str(output_dir / "child")]
            feature_script.run_command(command, dry_run=True, output_dir=output_dir)
            self.assertTrue((output_dir / "commands.log").exists())
            self.assertFalse((output_dir / "child").exists())

    def test_ablation_config_records_data_dir(self):
        Path("runs").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="runs") as tmp:
            output_dir = Path(tmp)
            config = feature_script.AblationConfig(data_dir="data_top200_5y")
            feature_script.write_ablation_config(output_dir, config)
            text = (output_dir / "feature_ablation_config.json").read_text(encoding="utf-8")
            self.assertIn("data_top200_5y", text)

    def test_aggregate_validation_summary_joins_training_metadata(self):
        Path("runs").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="runs") as tmp:
            output_dir = Path(tmp)
            config = feature_script.AblationConfig(feature_sets=("close_only",))
            child = output_dir / feature_script.run_name("close_only")
            validation = child / "validation"
            validation.mkdir(parents=True)
            pd.DataFrame(
                [
                    {
                        "model": "lstm",
                        "strategy": "zscore",
                        "mse": 0.1,
                        "daily_ic": 0.2,
                        "monotonic_spread": 0.03,
                        "sharpe": 0.4,
                    }
                ]
            ).to_csv(validation / "evaluation_summary.csv", index=False)
            write_json(
                child / "training_summary.json",
                {
                    "lstm": {
                        "best_epoch": 3,
                        "stopped_epoch": 8,
                        "early_stopped": True,
                        "selection_metric": "val_daily_ic",
                        "best_selection_value": 0.2,
                        "best_val_mse": 0.1,
                        "best_val_daily_ic": 0.2,
                        "best_val_rank_long_short_sharpe": 0.1,
                        "best_val_zscore_sharpe": 0.4,
                    }
                },
            )
            summary = feature_script.aggregate_validation_summary(output_dir, config)
            self.assertEqual(len(summary), 1)
            self.assertEqual(summary.iloc[0]["feature_set"], "close_only")
            self.assertEqual(summary.iloc[0]["feature_columns"], "r_cc")
            self.assertTrue((output_dir / "feature_ablation_validation_summary.csv").exists())


if __name__ == "__main__":
    unittest.main()
