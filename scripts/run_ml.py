#!/usr/bin/env python3
"""Run the ML pipeline: train models, evaluate, and save artifacts."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.collector import load_dataframe
from src.ml.pipeline import run_pipeline
from src.utils.config import settings
from src.utils.logging import setup_logging
from src.visualization.charts import (
    plot_confusion_matrices,
    plot_feature_importance,
    plot_ml_results,
)


def main():
    parser = argparse.ArgumentParser(description="ML pipeline for delay prediction")
    parser.add_argument("--target", type=str, default="is_delayed", help="Target column")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test set fraction")
    parser.add_argument("--sample", type=int, help="Subsample rows for faster training")
    parser.add_argument("--output-dir", type=str, default=None, help="Directory for model artifacts")
    args = parser.parse_args()

    logger = setup_logging("ml")
    logger.info("Loading processed data...")
    try:
        df = load_dataframe("flights_processed")
    except FileNotFoundError:
        logger.error("No processed data found. Run the pipeline first (run_pipeline.py).")
        sys.exit(1)

    if args.sample and len(df) > args.sample:
        df = df.sample(n=args.sample, random_state=42)
        logger.info("Subsampled to %d rows", len(df))

    logger.info("Running ML pipeline (target='%s')...", args.target)
    results = run_pipeline(df, target_col=args.target, test_size=args.test_size)

    logger.info("Model Comparison:")
    logger.info("-" * 70)
    logger.info("%-25s  %8s  %8s  %8s  %8s  %8s", "Model", "Accuracy", "Prec", "Recall", "F1", "AUC")
    logger.info("-" * 70)
    for m in results["models"]:
        logger.info(
            "%-25s  %8.4f  %8.4f  %8.4f  %8.4f  %8.4f",
            m["model_name"], m["accuracy"], m["precision"],
            m["recall"], m["f1"], m["roc_auc"],
        )
    logger.info("-" * 70)
    logger.info("Best model: %s (ROC AUC=%.4f)", results["best_model"], results["best_model_roc_auc"])
    logger.info(
        "Cross-validation: %.4f (+/- %.4f)",
        results["cross_validation"]["mean_score"],
        results["cross_validation"]["std_score"],
    )

    out_dir = Path(args.output_dir) if args.output_dir else settings.MODELS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        metrics_path = out_dir / "model_metrics.json"
        serializable_metrics = [
            {k: v for k, v in m.items() if k != "confusion_matrix"}
            for m in results["models"]
        ]
        with open(metrics_path, "w") as f:
            json.dump({
                "models": serializable_metrics,
                "best_model": results["best_model"],
                "best_model_roc_auc": results["best_model_roc_auc"],
                "cross_validation": results["cross_validation"],
                "n_features": results["n_features"],
                "n_samples": results["n_samples"],
            }, f, indent=2, default=str)
        logger.info("Saved model metrics to %s", metrics_path)
    except (OSError, TypeError, ValueError) as e:
        logger.error("Failed to save metrics: %s", e)

    try:
        metrics_dict = {m["model_name"]: m for m in results["models"]}
        plot_ml_results(metrics_dict)
        logger.info("Generated ML results comparison chart")
    except Exception as e:  # noqa: BLE001
        logger.error("Failed to generate ML results chart: %s", e)

    try:
        plot_confusion_matrices(metrics_dict)
        logger.info("Generated confusion matrices chart")
    except Exception as e:  # noqa: BLE001
        logger.error("Failed to generate confusion matrices: %s", e)

    try:
        best_name = results["best_model"]
        if best_name in results["feature_importances"]:
            plot_feature_importance(results["feature_importances"][best_name], model_name=best_name)
            logger.info("Generated feature importance chart for %s", best_name)
    except Exception as e:  # noqa: BLE001
        logger.error("Failed to generate feature importance chart: %s", e)

    logger.info("ML pipeline complete. Artifacts saved to %s", out_dir)


if __name__ == "__main__":
    main()
