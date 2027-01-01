"""Create the W&B Report 'Paris 2024 Olympics - MLOps Lifecycle & Monitoring'.

Uses wandb-workspaces v2 API against the configured Forge endpoint.
"""
import os

os.environ.setdefault("WANDB_REPORT_API_ENABLE_V2", "True")
os.environ.setdefault("WANDB_REPORT_API_DISABLE_MESSAGE", "True")

from wandb_workspaces.reports.v2 import (
    Report, H1, H2, H3, P, MarkdownBlock, Link, PanelGrid, Runset,
    BarPlot, LinePlot, SummaryMetric,
)

ENT = "belghaitmohamed1-ooooooooooozyy"
PROJ = "paris-2024-olympics-ml"
BASE = "https://forge.coreweave.com/wandb"
PROJECT_URL = f"{BASE}/{ENT}/{PROJ}"
REGISTRY_URL = f"{BASE}/{ENT}-org/wandb-registry-model-registry"

def run_url(rid):
    return f"{PROJECT_URL}/runs/{rid}"

BASELINE_NAMES = [
    "LogisticRegression_A_basic", "DecisionTree_A_basic", "RandomForest_A_basic",
    "LogisticRegression_B_extended", "DecisionTree_B_extended", "RandomForest_B_extended",
]
SWEEP_NAMES = [
    "cerulean-sweep-1", "drawn-sweep-1", "comfy-sweep-2", "neat-sweep-4",
    "drawn-sweep-5", "classic-sweep-6", "ethereal-sweep-7", "copper-sweep-8",
    "unique-sweep-9", "young-sweep-10",
]

def rs(names, label):
    return Runset(
        entity=ENT, project=PROJ, name=label,
        filters=f"Name in {names} and State = 'finished'",
    )

blocks = [
    H1("Paris 2024 Olympics — MLOps Lifecycle & Monitoring"),
    P(
        "This report documents the complete MLOps lifecycle for the Paris 2024 "
        "Olympics machine-learning project: data versioning, experiment tracking, "
        "hyperparameter optimization, model registration, inference monitoring, and "
        "documented maintenance paths. All figures below are computed from real "
        "logged W&B runs — nothing is synthetic."
    ),
    P(
        f"Project: {PROJECT_URL} — W&B project `{ENT}/{PROJ}`. "
        "Two classification tasks are tracked: **Model A** predicts whether an "
        "athlete wins a medal using full athlete features (known-country "
        "generalization), and **Model B** predicts medal outcomes for athletes "
        "from countries unseen during training (harder generalization)."
    ),

    H2("1. Project overview and architecture"),
    P(
        "Classical ML only (scikit-learn). Pipeline: official Paris 2024 data "
        "ingestion → feature preparation → baseline experiments → sweep → final "
        "model training → W&B artifact + registry registration → Gradio "
        "dashboard inference with optional telemetry logging. Training and "
        "evaluation live in Jupyter notebooks; the dashboard is a separate "
        "deployment artifact."
    ),

    H2("2. Dataset versioning"),
    P(
        "The prepared modeling dataset is logged as a W&B artifact "
        "`olympics_ml_dataset:v0` (type `dataset`, alias `latest`), providing "
        "lineage from data preparation through model artifacts. Both final model "
        "artifacts record `dataset` lineage back to this version."
    ),
    MarkdownBlock(
        "- Dataset artifact: `olympics_ml_dataset:v0` (COMMITTED)\n"
        "- Model artifacts record dataset lineage → `olympics_ml_dataset:latest`\n"
        f"- Browse artifacts: {PROJECT_URL}/artifacts"
    ),

    H2("3. Experiment tracking and model comparison"),
    P(
        "Six baseline runs compare Logistic Regression, Decision Tree and Random "
        "Forest under two feature regimes (A = known-country features, "
        "B = extended/unseen-country features). Metrics: PR-AUC (primary, "
        "imbalanced target), ROC-AUC, F1, precision, recall."
    ),
    PanelGrid(
        runsets=[rs(BASELINE_NAMES, "Baselines A/B")],
        panels=[
            BarPlot(
                title="Baseline test metrics",
                metrics=[SummaryMetric("pr_auc"), SummaryMetric("roc_auc"), SummaryMetric("f1")],
            )
        ],
    ),
    MarkdownBlock(
        "| Run | PR-AUC | ROC-AUC | F1 | Precision | Recall |\n"
        "|---|---|---|---|---|---|\n"
        "| LogisticRegression_A_basic | 0.386 | 0.764 | 0.459 | 0.335 | 0.725 |\n"
        "| DecisionTree_A_basic | 0.419 | 0.735 | 0.452 | 0.482 | 0.426 |\n"
        "| RandomForest_A_basic | 0.716 | 0.869 | 0.665 | 0.763 | 0.589 |\n"
        "| LogisticRegression_B_extended | 0.420 | 0.776 | 0.477 | 0.351 | 0.745 |\n"
        "| DecisionTree_B_extended | 0.420 | 0.743 | 0.460 | 0.500 | 0.426 |\n"
        "| RandomForest_B_extended | 0.746 | 0.879 | 0.682 | 0.809 | 0.589 |\n"
        "| RF_sweep_best_test_eval | 0.733 | 0.882 | 0.668 | 0.623 | 0.720 |\n\n"
        f"Run links: {run_url('0qy4b5to')} · {run_url('wsri9h9j')} · "
        f"{run_url('n9ykfcvw')} · {run_url('ap1y7pzz')} · {run_url('wigy62p9')} · "
        f"{run_url('ejhcf3hv')} · {run_url('kk4r5dwx')}"
    ),
    P(
        "Random Forest clearly outperforms the linear and single-tree baselines "
        "on the imbalanced medalist target (PR-AUC ~0.72–0.75 vs ~0.39–0.42). "
        "Learning curves for both final models are logged in run "
        f"`learning_curves_v1`: {run_url('0qi3w2kq')}."
    ),

    H2("4. Hyperparameter optimization"),
    P(
        "Sweep `8mi9nb7r` ran 10 Random Forest trials over `n_estimators` and "
        "`max_depth`, optimizing validation PR-AUC. Best trial: `copper-sweep-8` "
        "(val PR-AUC 0.677, ROC-AUC 0.854) with n_estimators=200, max_depth=None. "
        "The winning configuration was re-evaluated on the held-out test set in "
        "`RF_sweep_best_test_eval`."
    ),
    PanelGrid(
        runsets=[rs(SWEEP_NAMES, "RF sweep trials")],
        panels=[
            BarPlot(
                title="Sweep validation PR-AUC by trial",
                metrics=[SummaryMetric("val_pr_auc")],
            )
        ],
    ),
    MarkdownBlock(
        "| Trial | val PR-AUC | val ROC-AUC | n_estimators | max_depth |\n"
        "|---|---|---|---|---|\n"
        "| copper-sweep-8 (best) | 0.677 | 0.854 | 200 | None |\n"
        "| comfy-sweep-2 | 0.625 | 0.822 | 300 | 15 |\n"
        "| neat-sweep-4 | 0.620 | 0.819 | 200 | 15 |\n"
        "| drawn-sweep-5 | 0.569 | 0.805 | 300 | 15 |\n"
        "| unique-sweep-9 | 0.569 | 0.805 | 200 | 15 |\n"
        "| cerulean-sweep-1 | 0.505 | 0.775 | 100 | 10 |\n"
        "| ethereal-sweep-7 | 0.479 | 0.769 | 300 | 15 |\n"
        "| drawn-sweep-1 | 0.449 | 0.754 | 300 | 10 |\n"
        "| young-sweep-10 | 0.436 | 0.738 | 100 | 5 |\n"
        "| classic-sweep-6 | 0.409 | 0.730 | 300 | 5 |\n\n"
        f"Best trial: {run_url('dv3cpqyv')} — test eval: {run_url('kk4r5dwx')}"
    ),

    H2("5. Model Registry and artifacts"),
    P(
        "Both final models are logged as W&B artifacts and linked into the "
        "Model Registry with `production` and `latest` aliases."
    ),
    MarkdownBlock(
        "- `athlete-medal-rf-known-country:v0` — Model A Random Forest "
        "(known-country); test PR-AUC 0.746\n"
        "- `athlete-medal-logreg-unseen-country:v0` — Model B Logistic Regression "
        "(unseen-country)\n"
        "- Registry `model-registry` collections: "
        "`athlete-medal-rf-known-country`, `athlete-medal-logreg-unseen-country` "
        "(aliases: `production`, `latest`)\n"
        f"- Registry: {REGISTRY_URL}\n"
        f"- Artifacts: {PROJECT_URL}/artifacts"
    ),

    H2("6. Inference monitoring"),
    P(
        "The dashboard can log inference telemetry to W&B (probability, "
        "predicted class, latency, optional user feedback) when monitoring is "
        "enabled. This is **telemetry, not labeled-outcome monitoring**: no "
        "ground-truth labels arrive after prediction, so drift detection and "
        "performance decay cannot be measured yet — see section 7."
    ),
    PanelGrid(
        runsets=[
            Runset(
                entity=ENT, project=PROJ, name="Live inference telemetry",
                filters="Name = 'live_inference_v1' and State = 'finished'",
            )
        ],
        panels=[
            BarPlot(
                title="Inference telemetry summary",
                metrics=[
                    SummaryMetric("monitor/events_total"),
                    SummaryMetric("monitor/predicted_medalist_count"),
                    SummaryMetric("monitor/feedback_response_rate"),
                    SummaryMetric("monitor/mean_latency_ms"),
                    SummaryMetric("monitor/mean_probability"),
                ],
            )
        ],
    ),
    MarkdownBlock(
        f"Finished telemetry run: {run_url('v19osj07')} — 1 logged event "
        "(demo verification): p=0.925, predicted medalist, latency ~1752 ms, "
        "positive user feedback. The `inference_records` table in run "
        "`inference_logging_example` holds the 5-row schema demo."
    ),

    H2("7. Maintenance and future improvements"),
    P(
        "Implemented: dataset versioning, experiment tracking, one RF sweep, "
        "registry registration with production aliases, inference telemetry. "
        "Honest gaps versus the full MLOps lifecycle: (a) the recorded sweep is "
        "Random Forest only — a separate Logistic Regression sweep is planned "
        "but not yet run; (b) monitoring is telemetry-only — labeled-outcome "
        "monitoring and formal drift detection require future data; (c) "
        "automated retraining is demonstrated offline (simulated new data → "
        "retrain → register new version) in a dedicated notebook, since Paris "
        "2024 is a completed event with no incoming outcomes."
    ),
]

report = Report(
    project=PROJ,
    entity=ENT,
    title="Paris 2024 Olympics — MLOps Lifecycle & Monitoring",
    description=(
        "End-to-end MLOps lifecycle evidence for the Paris 2024 Olympics ML "
        "project: dataset artifact, baseline experiments, RF sweep, model "
        "registry, and inference telemetry."
    ),
    blocks=blocks,
)
report.save()
print("REPORT_URL:", report.url)
try:
    report.enable_share_link()
    print("SHARE_URL:", report.get_share_url())
except Exception as e:
    print("share link failed:", str(e)[:200])
