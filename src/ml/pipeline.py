"""Machine learning pipeline for predicting flight delays.

Implements a complete ML pipeline including feature preparation, model training,
evaluation, and prediction for both binary (is_delayed) and multiclass
(delay_category) classification tasks.
"""

import logging
import time
from typing import Any

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger(__name__)

TOP_AIRPORTS = 30

NUMERIC_FEATURES: list[str] = [
    "month",
    "dayofweek",
    "dep_hour",
    "distance",
]

BINARY_FEATURES: list[str] = [
    "weekend",
]

CATEGORICAL_FEATURES: list[str] = [
    "airline",
    "origin",
    "dest",
    "season",
    "time_of_day",
]

ALL_FEATURES: list[str] = (
    NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES
)


def _top_n_airports(df: pd.Series, n: int = TOP_AIRPORTS) -> list[str]:
    """Return the top N most frequent values in a column."""
    return df.value_counts().head(n).index.tolist()


def prepare_features(
    df: pd.DataFrame,
    target_col: str = "is_delayed",
) -> tuple[pd.DataFrame, pd.Series, list[str], Pipeline]:
    """Prepare feature matrix X and target vector y from the raw DataFrame.

    Applies feature engineering including one-hot encoding for categorical
    variables, scaling for numerical features, and derives additional features
    such as weekend flag, season, and time_of_day from existing columns.

    Args:
        df: Raw input DataFrame with flight data.
        target_col: Name of the target column. Defaults to ``"is_delayed"``.

    Returns:
        Tuple of (X, y, feature_names, preprocessor) where X is the processed
        feature DataFrame, y is the target vector, feature_names is the list of
        output column names, and preprocessor is the fitted sklearn Pipeline.
    """
    logger.info("Preparing features with target_col='%s'", target_col)

    data = df.copy()

    if target_col not in data.columns:
        raise ValueError(f"Target column '{target_col}' not found in DataFrame")

    data = data.dropna(subset=[target_col])

    if "weekend" not in data.columns:
        data["weekend"] = data.get("dayofweek", pd.Series(dtype="int64")).isin(
            [5, 6]
        ).astype(int)

    if "season" not in data.columns:
        month = data.get("month", pd.Series(dtype="int64"))
        data["season"] = pd.cut(
            month,
            bins=[0, 2, 5, 8, 11, 12],
            labels=["winter", "spring", "summer", "fall", "winter"],
            right=True,
            include_lowest=True,
        ).astype(str)

    if "time_of_day" not in data.columns:
        hour = data.get("dep_hour", pd.Series(dtype="int64"))
        data["time_of_day"] = pd.cut(
            hour,
            bins=[-1, 5, 11, 17, 23],
            labels=["night", "morning", "afternoon", "evening"],
            right=True,
            include_lowest=True,
        ).astype(str)

    for col in NUMERIC_FEATURES:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0)
        else:
            data[col] = 0

    if "origin" in data.columns:
        top_origins = _top_n_airports(data["origin"])
        data["origin"] = data["origin"].where(data["origin"].isin(top_origins), other="other")

    if "dest" in data.columns:
        top_dests = _top_n_airports(data["dest"])
        data["dest"] = data["dest"].where(data["dest"].isin(top_dests), other="other")

    available_numeric = [f for f in NUMERIC_FEATURES if f in data.columns]
    available_binary = [f for f in BINARY_FEATURES if f in data.columns]
    available_categorical = [f for f in CATEGORICAL_FEATURES if f in data.columns]

    for col in available_categorical:
        data[col] = data[col].fillna("unknown").astype(str)

    numeric_transformer = Pipeline(
        steps=[("scaler", StandardScaler())]
    )

    categorical_transformer = Pipeline(
        steps=[
            (
                "onehot",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            )
        ]
    )

    transformers: list[tuple[str, Any, list[str]]] = []
    if available_numeric:
        transformers.append(("num", numeric_transformer, available_numeric))
    if available_categorical:
        transformers.append(("cat", categorical_transformer, available_categorical))

    preprocessor = ColumnTransformer(
        transformers=transformers,
        remainder="passthrough",
    )

    feature_cols = available_numeric + available_binary + available_categorical
    X_raw = data[feature_cols].copy()
    y = data[target_col].copy()

    X_processed = preprocessor.fit_transform(X_raw)

    ohe_feature_names: list[str] = []
    if available_categorical:
        cat_pipeline = preprocessor.named_transformers_["cat"]
        ohe = cat_pipeline.named_steps["onehot"]
        ohe_feature_names = list(ohe.get_feature_names_out(available_categorical))

    feature_names = available_numeric + available_binary + ohe_feature_names

    X = pd.DataFrame(X_processed, columns=feature_names, index=data.index)

    logger.info(
        "Feature preparation complete: %d samples, %d features",
        X.shape[0],
        X.shape[1],
    )

    return X, y, feature_names, preprocessor


def split_data(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    random_state: int = 42,
    stratify: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split data into training and test sets.

    Args:
        X: Feature matrix.
        y: Target vector.
        test_size: Fraction of data for the test set. Defaults to ``0.2``.
        random_state: Random seed for reproducibility. Defaults to ``42``.
        stratify: Whether to stratify by target. Defaults to ``True``.

    Returns:
        Tuple of (X_train, X_test, y_train, y_test).
    """
    logger.info(
        "Splitting data: test_size=%.2f, random_state=%d, stratify=%s",
        test_size,
        random_state,
        stratify,
    )

    stratify_param = y if stratify else None

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=stratify_param,
    )

    logger.info(
        "Split complete: train=%d samples, test=%d samples",
        len(X_train),
        len(X_test),
    )

    return X_train, X_test, y_train, y_test


def train_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int = 42,
) -> dict[str, Any]:
    """Train all four models with predefined hyperparameters.

    Models trained:
    - Logistic Regression
    - Random Forest
    - HistGradientBoosting (sklearn)
    - XGBoost

    Args:
        X_train: Training feature matrix.
        y_train: Training target vector.
        random_state: Random seed. Defaults to ``42``.

    Returns:
        Dictionary mapping model names to fitted model objects.
    """
    logger.info("Training models on %d samples with %d features", *X_train.shape)

    models: dict[str, Any] = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000,
            random_state=random_state,
            n_jobs=-1,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            random_state=random_state,
            n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            random_state=random_state,
            max_iter=200,
        ),
        "XGBoost": xgb.XGBClassifier(
            eval_metric="logloss",
            random_state=random_state,
            n_jobs=-1,
        ),
    }

    trained: dict[str, Any] = {}
    for name, model in models.items():
        logger.info("Training %s...", name)
        start = time.perf_counter()
        model.fit(X_train, y_train)
        elapsed = time.perf_counter() - start
        trained[name] = model
        logger.info("%s trained in %.2f seconds", name, elapsed)

    logger.info("All %d models trained successfully", len(trained))
    return trained


def evaluate_models(
    models: dict[str, Any],
    X_test: pd.DataFrame,
    y_test: pd.Series,
) -> list[dict[str, Any]]:
    """Evaluate all trained models on the test set.

    Args:
        models: Dictionary of model_name -> trained model.
        X_test: Test feature matrix.
        y_test: Test target vector.

    Returns:
        List of dictionaries, each containing metrics for one model:
        model_name, accuracy, precision, recall, f1, roc_auc,
        confusion_matrix, training_time. All values are JSON-serializable.
    """
    logger.info("Evaluating %d models on %d test samples", len(models), len(X_test))

    results: list[dict[str, Any]] = []

    for name, model in models.items():
        logger.info("Evaluating %s...", name)

        start = time.perf_counter()
        y_pred = model.predict(X_test)
        predict_time = time.perf_counter() - start

        accuracy = float(accuracy_score(y_test, y_pred))
        precision = float(precision_score(y_test, y_pred, zero_division=0))
        recall = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))

        try:
            y_proba = model.predict_proba(X_test)[:, 1]
            roc_auc = float(roc_auc_score(y_test, y_proba))
        except (AttributeError, IndexError):
            roc_auc = 0.0

        cm = confusion_matrix(y_test, y_pred).tolist()

        result: dict[str, Any] = {
            "model_name": name,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "roc_auc": roc_auc,
            "confusion_matrix": cm,
            "training_time": round(predict_time, 4),
        }
        results.append(result)

        logger.info(
            "%s - accuracy=%.4f, f1=%.4f, roc_auc=%.4f",
            name,
            accuracy,
            f1,
            roc_auc,
        )

    logger.info("Evaluation complete for %d models", len(results))
    return results


def get_feature_importance(
    model: Any,
    feature_names: list[str],
    model_name: str,
) -> list[dict[str, Any]]:
    """Extract feature importance from a trained model.

    For tree-based models (Random Forest, Gradient Boosting, XGBoost) uses
    ``feature_importances_``. For Logistic Regression uses absolute
    coefficient values.

    Args:
        model: A trained scikit-learn or XGBoost model.
        feature_names: List of feature names matching the model's input.
        model_name: Name of the model (for logging).

    Returns:
        List of dicts ``[{feature, importance}]`` sorted by importance
        descending.
    """
    logger.info("Extracting feature importance for %s", model_name)

    importances: np.ndarray | None = None

    if hasattr(model, "feature_importances_"):
        importances = np.array(model.feature_importances_)
    elif hasattr(model, "coef_"):
        coef = model.coef_
        if coef.ndim > 1:
            importances = np.mean(np.abs(coef), axis=0)
        else:
            importances = np.abs(coef)
    else:
        logger.warning(
            "Model %s does not expose feature_importances_ or coef_", model_name
        )
        return []

    if len(importances) != len(feature_names):
        logger.warning(
            "Importance length (%d) != feature names length (%d) for %s",
            len(importances),
            len(feature_names),
            model_name,
        )
        feature_names = feature_names[: len(importances)]

    pairs = list(zip(feature_names, importances.tolist()))
    pairs.sort(key=lambda x: x[1], reverse=True)

    result = [{"feature": name, "importance": imp} for name, imp in pairs]

    logger.info(
        "Top feature for %s: %s (%.4f)",
        model_name,
        result[0]["feature"],
        result[0]["importance"],
    )

    return result


def predict_delay(
    model: Any,
    features_dict: dict[str, Any],
    preprocessor: Pipeline,
) -> dict[str, Any]:
    """Predict delay for a single flight given as a dictionary.

    Args:
        model: A trained classifier.
        features_dict: Dictionary of feature name -> value for one flight.
        preprocessor: The fitted sklearn preprocessor pipeline.

    Returns:
        Dictionary with keys ``prediction`` (int), ``probability``
        (float or None), and ``is_delayed`` (bool).
    """
    logger.info("Predicting delay for single flight: %s", features_dict)

    input_df = pd.DataFrame([features_dict])

    for col in NUMERIC_FEATURES:
        if col in input_df.columns:
            input_df[col] = pd.to_numeric(input_df[col], errors="coerce").fillna(0)
        else:
            input_df[col] = 0

    if "weekend" not in input_df.columns:
        input_df["weekend"] = 0

    if "season" not in input_df.columns:
        input_df["season"] = "unknown"

    if "time_of_day" not in input_df.columns:
        input_df["time_of_day"] = "unknown"

    for col in CATEGORICAL_FEATURES:
        if col in input_df.columns:
            input_df[col] = input_df[col].fillna("unknown").astype(str)
        else:
            input_df[col] = "unknown"

    available_features = (
        NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES
    )
    input_df = input_df[available_features]

    X_processed = preprocessor.transform(input_df)

    prediction = int(model.predict(X_processed)[0])

    probability: float | None = None
    try:
        proba = model.predict_proba(X_processed)
        probability = float(proba[0][1])
    except (AttributeError, IndexError):
        pass

    result: dict[str, Any] = {
        "prediction": prediction,
        "probability": probability,
        "is_delayed": bool(prediction == 1),
    }

    logger.info(
        "Prediction: is_delayed=%s (probability=%.4f)",
        result["is_delayed"],
        probability if probability is not None else 0.0,
    )

    return result


def cross_validate_model(
    model: Any,
    X: pd.DataFrame,
    y: pd.Series,
    cv: int = 5,
) -> dict[str, Any]:
    """Perform stratified k-fold cross-validation on a model.

    Args:
        model: An unfitted or cloneable model instance.
        X: Full feature matrix.
        y: Full target vector.
        cv: Number of folds. Defaults to ``5``.

    Returns:
        Dictionary with keys ``mean_score``, ``std_score``, ``scores``
        (list of per-fold scores), ``scoring_metric``, ``n_folds``.
    """
    logger.info("Cross-validating model with %d folds", cv)

    skf = StratifiedKFold(n_splits=cv, shuffle=True, random_state=42)

    scoring = "roc_auc"
    try:
        scores = cross_val_score(
            model, X, y, cv=skf, scoring=scoring, n_jobs=-1
        )
    except ValueError:
        scoring = "accuracy"
        scores = cross_val_score(
            model, X, y, cv=skf, scoring=scoring, n_jobs=-1
        )

    result: dict[str, Any] = {
        "mean_score": float(scores.mean()),
        "std_score": float(scores.std()),
        "scores": scores.tolist(),
        "scoring_metric": scoring,
        "n_folds": cv,
    }

    logger.info(
        "CV complete: mean=%.4f (+/- %.4f) using %s",
        result["mean_score"],
        result["std_score"],
        result["scoring_metric"],
    )

    return result


def run_pipeline(
    df: pd.DataFrame,
    target_col: str = "is_delayed",
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """Orchestrate the full ML pipeline end-to-end.

    Steps: prepare features, split data, train all models, evaluate, extract
    feature importance, and cross-validate the best model.

    Args:
        df: Raw input DataFrame.
        target_col: Target column name. Defaults to ``"is_delayed"``.
        test_size: Test set fraction. Defaults to ``0.2``.
        random_state: Random seed. Defaults to ``42``.

    Returns:
        Dictionary containing:
            - ``feature_names``: list of feature names.
            - ``n_features``: number of features.
            - ``n_samples``: number of samples after preparation.
            - ``models``: evaluation results list.
            - ``feature_importances``: dict of model_name -> importance list.
            - ``best_model``: name of best model by ROC AUC.
            - ``best_model_roc_auc``: ROC AUC of the best model.
            - ``cross_validation``: CV results for the best model.
            - ``preprocessor``: fitted preprocessor (not JSON-serializable).
            - ``trained_models``: dict of trained models (not JSON-serializable).
    """
    logger.info("Running full ML pipeline with target_col='%s'", target_col)

    X, y, feature_names, preprocessor = prepare_features(df, target_col)

    X_train, X_test, y_train, y_test = split_data(
        X, y, test_size=test_size, random_state=random_state
    )

    trained_models = train_models(X_train, y_train, random_state=random_state)

    evaluation = evaluate_models(trained_models, X_test, y_test)

    feature_importances: dict[str, list[dict[str, Any]]] = {}
    for name, model in trained_models.items():
        feature_importances[name] = get_feature_importance(
            model, feature_names, name
        )

    best_result = max(evaluation, key=lambda r: r["roc_auc"])
    best_model_name = best_result["model_name"]
    best_model = trained_models[best_model_name]

    cv_results = cross_validate_model(best_model, X, y)

    output: dict[str, Any] = {
        "feature_names": feature_names,
        "n_features": len(feature_names),
        "n_samples": len(X),
        "models": evaluation,
        "feature_importances": feature_importances,
        "best_model": best_model_name,
        "best_model_roc_auc": best_result["roc_auc"],
        "cross_validation": cv_results,
        "preprocessor": preprocessor,
        "trained_models": trained_models,
    }

    logger.info(
        "Pipeline complete. Best model: %s (ROC AUC=%.4f)",
        best_model_name,
        best_result["roc_auc"],
    )

    return output
