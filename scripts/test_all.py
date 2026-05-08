#!/usr/bin/env python3
import os
import sys
import ast
import traceback
from datetime import datetime

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")

np.random.seed(42)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

RESULTS = []


def record(category, name, status, note=""):
    RESULTS.append({"category": category, "name": name, "status": status, "note": str(note)})


def ensure(cond, msg):
    if not cond:
        raise AssertionError(msg)


def run_test(category, name, fn):
    try:
        note = fn()
        record(category, name, "PASS", note or "")
    except Exception as e:
        tb = traceback.format_exc().strip().splitlines()
        last = tb[-1] if tb else ""
        record(category, name, "FAIL", f"{type(e).__name__}: {e}; {last}")


def make_attr_df():
    return pd.DataFrame({
        "channel": ["APP", "APP", "Mini", "Mini", "H5", "H5"],
        "period": ["2026-01", "2026-02", "2026-01", "2026-02", "2026-01", "2026-02"],
        "value": [100, 120, 80, 60, 20, 30],
    })


def make_did_df(n=40):
    return pd.DataFrame({
        "group": ["treatment"] * n + ["treatment"] * n + ["control"] * n + ["control"] * n,
        "period": ["pre"] * n + ["post"] * n + ["pre"] * n + ["post"] * n,
        "outcome": np.concatenate([
            np.random.normal(100, 10, n),
            np.random.normal(116, 10, n),
            np.random.normal(100, 10, n),
            np.random.normal(104, 10, n),
        ])
    })


def make_funnel_df(rows=200):
    view = np.random.binomial(1, 0.95, rows)
    click = view * np.random.binomial(1, 0.7, rows)
    cart = click * np.random.binomial(1, 0.55, rows)
    pay = cart * np.random.binomial(1, 0.65, rows)
    return pd.DataFrame({"view": view, "click": click, "cart": cart, "pay": pay})


def make_user_period_df(users=80, periods=6):
    rows = []
    for u in range(users):
        first = np.random.randint(0, periods // 2 + 1)
        for p in range(first, periods):
            if np.random.rand() < 0.75:
                rows.append((f"u{u}", p, 1))
    return pd.DataFrame(rows, columns=["user", "period", "active"])


def make_reg_df(n=180):
    x1 = np.random.normal(0, 1, n)
    x2 = np.random.normal(0, 1, n)
    x3 = np.random.normal(0, 1, n)
    y = 2.5 * x1 - 1.2 * x2 + 0.7 * x3 + np.random.normal(0, 0.4, n)
    y_bin = (y > np.median(y)).astype(int)
    return pd.DataFrame({"x1": x1, "x2": x2, "x3": x3, "y": y, "y_bin": y_bin})


def make_ab_df(n=220):
    a = np.random.normal(100, 12, n)
    b = np.random.normal(105, 12, n)
    conv_a = np.random.binomial(1, 0.18, n)
    conv_b = np.random.binomial(1, 0.23, n)
    return pd.DataFrame({
        "group": ["A"] * n + ["B"] * n,
        "value": np.concatenate([a, b]),
        "conversion": np.concatenate([conv_a, conv_b]),
    })


def make_ts_df(n=36):
    dates = pd.date_range("2023-01-01", periods=n, freq="MS")
    trend = np.linspace(100, 140, n)
    seasonal = 8 * np.sin(np.arange(n) * 2 * np.pi / 12)
    noise = np.random.normal(0, 2, n)
    vals = trend + seasonal + noise
    vals[5] += 30
    vals[20] -= 28
    return pd.DataFrame({"date": dates, "value": vals})


def make_business_df():
    return pd.DataFrame({
        "product": ["A", "B", "C", "D", "E"],
        "growth": [0.25, 0.05, 0.20, 0.03, 0.10],
        "share": [0.40, 0.55, 0.20, 0.10, 0.35],
        "revenue": [1200, 2200, 800, 500, 900],
        "net_profit": [120, 260, 70, 30, 95],
        "assets": [900, 1200, 700, 600, 800],
        "equity": [450, 600, 350, 280, 400],
        "fixed_cost": [50000, 52000, 51000, 49500, 50500],
        "variable_cost": [30, 31, 29, 30, 30],
        "price": [65, 65, 65, 65, 65],
    })


def build_tests():
    import importlib
    import l3_engine
    from l3_engine import (
        Precheck, Attribution, FunnelAnalysis, Comparison, CausalInference,
        UserResearch, Prediction, ABTest, TimeSeries, Business, CrossValidation
    )
    from l2_router import SemanticRouter, METHOD_MAP
    from l4_storytelling import Storytelling
    from data_scientist_core import DataScientistCore

    # 1. imports
    run_test("Imports", "import l2_router", lambda: importlib.import_module("l2_router") and "ok")
    run_test("Imports", "import l3_engine", lambda: importlib.import_module("l3_engine") and "ok")
    run_test("Imports", "import l4_storytelling", lambda: importlib.import_module("l4_storytelling") and "ok")
    run_test("Imports", "import data_scientist_core", lambda: importlib.import_module("data_scientist_core") and "ok")

    # 2. L3 all 32 methods
    run_test("L3", "Precheck.check_missing", lambda: (
        ensure(Precheck.check_missing(pd.DataFrame({"a": [1, np.nan, 3], "b": [1, 2, 3]}), threshold=0.5)["pass"], "normal should pass"),
        ensure(not Precheck.check_missing(pd.DataFrame({"a": [np.nan, np.nan, 3]}), threshold=0.3)["pass"], "high missing should fail"),
        "normal+threshold"
    )[-1])

    run_test("L3", "Precheck.check_variance", lambda: (
        ensure(Precheck.check_variance(pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}))["pass"], "normal variance"),
        ensure("c" in Precheck.check_variance(pd.DataFrame({"c": [5, 5, 5]}))["zero_variance"], "zero variance detect"),
        "normal+zero"
    )[-1])

    run_test("L3", "Precheck.check_sample_size", lambda: (
        ensure(Precheck.check_sample_size(pd.DataFrame({"a": range(100)}))["pass"], "n=100 pass"),
        ensure(not Precheck.check_sample_size(pd.DataFrame({"a": range(5)}), min_size=30)["pass"], "n=5 fail"),
        "n=100+n=5"
    )[-1])

    run_test("L3", "Precheck.check_distribution", lambda: (
        ensure(Precheck.check_distribution(pd.DataFrame({"x": np.random.normal(size=300)}), "x")["pass"], "normal"),
        ensure(Precheck.check_distribution(pd.DataFrame({"x": np.random.exponential(size=300)}), "x")["pass"], "skewed"),
        "normal+skewed"
    )[-1])

    run_test("L3", "Attribution.delta_attribution", lambda: (
        (lambda out: ensure(abs(float(out["contribution_pct"].sum()) - 100.0) < 0.1, "sum ~100"))(Attribution.delta_attribution(make_attr_df(), "value", "channel", "period", ["2026-01", "2026-02"])),
        "sum≈100"
    )[-1])

    run_test("L3", "Attribution.lmdi_decompose", lambda: (
        (lambda out: ensure(set(out["factor"]) == {"qty", "price"}, "factor names"))(Attribution.lmdi_decompose(pd.DataFrame({"result": [100, 120], "qty": [10, 12], "price": [10, 10]}), ["qty", "price"], "result")),
        "2 factors"
    )[-1])

    run_test("L3", "Attribution.chain_attribution", lambda: (
        (lambda out: ensure("bottleneck" in out.columns and len(out) == 4, "shape"))(Attribution.chain_attribution(make_funnel_df(120), ["view", "click", "cart", "pay"], "conversion")),
        "4-step"
    )[-1])

    run_test("L3", "Attribution.stratified_attribution", lambda: (
        (lambda d: ensure("高价值层" in d and "低价值层" in d, "2 strata"))(Attribution.stratified_attribution(pd.DataFrame({
            "value": [100, 120, 80, 70, 90, 110, 40, 60],
            "strat": [10, 10, 9, 9, 2, 2, 1, 1],
            "group": ["A", "A", "B", "B", "A", "A", "B", "B"],
            "period": ["pre", "post", "pre", "post", "pre", "post", "pre", "post"]
        }), "value", "strat", "group", "period")),
        "strata attribution"
    )[-1])

    run_test("L3", "FunnelAnalysis.funnel_conversion", lambda: (
        (lambda d: ensure("overall_conversion_rate" in d and d["overall_conversion_rate"] >= 0, "has overall"))(FunnelAnalysis.funnel_conversion(make_funnel_df(220), ["view", "click", "cart", "pay"])),
        "overall conversion"
    )[-1])

    run_test("L3", "FunnelAnalysis.retention_cohort", lambda: (
        (lambda out: ensure(isinstance(out, pd.DataFrame) and not out.empty, "retention df"))(FunnelAnalysis.retention_cohort(make_user_period_df(60, 5), "user", "active", "period")),
        "cohort retention"
    )[-1])

    run_test("L3", "Comparison.ttest_independent", lambda: (
        (lambda d: ensure("t_statistic" in d and "p_value" in d, "ttest keys"))(Comparison.ttest_independent(np.random.normal(0, 1, 80), np.random.normal(0.3, 1, 90))),
        "ttest keys"
    )[-1])

    run_test("L3", "Comparison.pareto_analysis", lambda: (
        (lambda out: ensure(set(out["abc_class"]).issubset({"A", "B", "C"}), "ABC"))(Comparison.pareto_analysis(pd.DataFrame({"cat": list("ABCDEFGHIJ"), "v": [100, 90, 80, 70, 60, 50, 40, 30, 20, 10]}), "v", "cat")),
        "ABC classification"
    )[-1])

    run_test("L3", "Comparison.stratified_comparison", lambda: (
        (lambda out: ensure(isinstance(out, dict), "dict output"))(Comparison.stratified_comparison(pd.DataFrame({
            "value": np.concatenate([np.random.normal(10, 1, 80), np.random.normal(11, 1, 80)]),
            "group": ["A"] * 80 + ["B"] * 80,
            "strat": ["S1"] * 40 + ["S2"] * 40 + ["S1"] * 40 + ["S2"] * 40
        }), "value", "group", "strat")),
        "stratified compare"
    )[-1])

    run_test("L3", "CausalInference.difference_in_differences", lambda: (
        (lambda d: ensure(d.get("did_estimate") is not None, "did_estimate exists"))(CausalInference.difference_in_differences(make_did_df(35), "outcome", "group", "period")),
        "DID"
    )[-1])

    run_test("L3", "CausalInference.psm_matching", lambda: (
        (lambda d: ensure("att" in d and d["n_treated"] > 0 and d["n_control"] > 0, "psm keys"))(CausalInference.psm_matching(pd.DataFrame({
            "treatment": np.random.binomial(1, 0.45, 260),
            "outcome": np.random.normal(12, 2, 260),
            "age": np.random.normal(35, 8, 260),
            "income": np.random.normal(5000, 1200, 260),
            "score": np.random.normal(0, 1, 260),
        }), "treatment", "outcome", ["age", "income", "score"])),
        "PSM"
    )[-1])

    run_test("L3", "CausalInference.uplift_modeling", lambda: (
        (lambda d: ensure("mean_uplift" in d and "uplift_by_quartile" in d, "uplift keys"))(CausalInference.uplift_modeling(pd.DataFrame({
            "treatment": np.random.binomial(1, 0.5, 220),
            "outcome": np.random.normal(20, 5, 220),
            "f1": np.random.normal(0, 1, 220),
            "f2": np.random.normal(0, 1, 220),
            "f3": np.random.normal(0, 1, 220),
        }), "treatment", "outcome", ["f1", "f2", "f3"])),
        "uplift"
    )[-1])

    run_test("L3", "UserResearch.kmeans_clustering", lambda: (
        (lambda out: (ensure(isinstance(out[0], pd.DataFrame), "df"), ensure(isinstance(out[1], dict), "dict")))(UserResearch.kmeans_clustering(pd.DataFrame({
            "recency": np.random.exponential(30, 240),
            "frequency": np.random.poisson(5, 240),
            "monetary": np.random.gamma(2, 90, 240)
        }), ["recency", "frequency", "monetary"], n_clusters=None, max_k=6)),
        "auto-k"
    )[-1])

    run_test("L3", "UserResearch.rfm_analysis", lambda: (
        (lambda out: ensure(set(["R", "F", "M", "RFM_Score", "rfm_class"]).issubset(set(out.columns)), "rfm cols"))(UserResearch.rfm_analysis(pd.DataFrame({
            "user": [f"u{i}" for i in range(150)],
            "recency": np.random.randint(1, 120, 150),
            "frequency": np.random.randint(1, 20, 150),
            "monetary": np.random.uniform(10, 600, 150)
        }), "user", "recency", "frequency", "monetary")),
        "rfm"
    )[-1])

    run_test("L3", "UserResearch.cohort_retention", lambda: (
        (lambda out: ensure(isinstance(out, pd.DataFrame), "cohort df"))(UserResearch.cohort_retention(make_user_period_df(75, 6), "user", "period")),
        "cohort retention"
    )[-1])

    run_test("L3", "Prediction.linear_regression_with_vif", lambda: (
        (lambda d: ensure("r2" in d and "vif" in d, "regression keys"))(Prediction.linear_regression_with_vif(make_reg_df(), "y", ["x1", "x2", "x3"])),
        "linear+vif"
    )[-1])

    run_test("L3", "Prediction.random_forest_with_importance(regression)", lambda: (
        (lambda d: ensure(d["task"] in {"regression", "classification"}, "task"))(Prediction.random_forest_with_importance(make_reg_df(), "y", ["x1", "x2", "x3"], task="regression")),
        "rf regression"
    )[-1])

    run_test("L3", "Prediction.random_forest_with_importance(classification)", lambda: (
        (lambda d: ensure(d["task"] == "classification", "forced classification"))(Prediction.random_forest_with_importance(make_reg_df(), "y_bin", ["x1", "x2", "x3"], task="classification")),
        "rf classification"
    )[-1])

    run_test("L3", "Prediction.logistic_regression", lambda: (
        (lambda d: ensure("cv_auc_mean" in d and "odds_ratio" in d, "logit keys"))(Prediction.logistic_regression(make_reg_df(), "y_bin", ["x1", "x2", "x3"])),
        "logit"
    )[-1])

    run_test("L3", "ABTest.ab_test_ttest", lambda: (
        (lambda d: ensure("p_value" in d and "lift_pct" in d, "ab ttest keys"))(ABTest.ab_test_ttest(make_ab_df(), "value", "group")),
        "ab ttest"
    )[-1])

    run_test("L3", "ABTest.ab_test_chisquare", lambda: (
        (lambda d: ensure("chi2_statistic" in d and "z_statistic" in d, "chisquare keys"))(ABTest.ab_test_chisquare(make_ab_df(), "conversion", "group")),
        "ab chisquare"
    )[-1])

    run_test("L3", "ABTest.ab_test_power", lambda: (
        (lambda d: ensure("mde" in d and "observed_effect" in d, "power keys"))(ABTest.ab_test_power(make_ab_df(), "value", "group")),
        "ab power"
    )[-1])

    run_test("L3", "TimeSeries.stl_decomposition", lambda: (
        (lambda d: ensure("trend_direction" in d and "seasonal_amplitude" in d, "stl keys"))(TimeSeries.stl_decomposition(make_ts_df(36), "date", "value", period=12)),
        "stl"
    )[-1])

    run_test("L3", "TimeSeries.anomaly_detection(iqr+zscore)", lambda: (
        (lambda out1, out2: (ensure("n_anomalies" in out1[1], "iqr"), ensure("n_anomalies" in out2[1], "zscore")))(
            TimeSeries.anomaly_detection(make_ts_df(60), "value", method="iqr"),
            TimeSeries.anomaly_detection(make_ts_df(60), "value", method="zscore", threshold=2.5)
        ),
        "iqr+zscore"
    )[-1])

    run_test("L3", "Business.boston_matrix", lambda: (
        (lambda out: ensure("boston_class" in out.columns and len(out) == 5, "boston cols"))(Business.boston_matrix(make_business_df(), "product", "growth", "share", "revenue")),
        "boston"
    )[-1])

    run_test("L3", "Business.dupont_roe", lambda: (
        (lambda d: ensure("roe_components" in d and "roe" in d["roe_components"], "dupont keys"))(Business.dupont_roe(make_business_df(), "net_profit", "revenue", "assets", "equity")),
        "dupont"
    )[-1])

    run_test("L3", "Business.break_even", lambda: (
        (lambda d: ensure("bep_volume" in d and d["bep_volume"] > 0, "break_even keys"))(Business.break_even(make_business_df(), "fixed_cost", "variable_cost", "price")),
        "break-even"
    )[-1])

    run_test("L3", "CrossValidation.validate_attribution", lambda: (
        (lambda d: ensure("sum_contribution_pct" in d, "validation keys"))(CrossValidation.validate_attribution(Attribution.delta_attribution(make_attr_df(), "value", "channel", "period", ["2026-01", "2026-02"]))),
        "validate attribution"
    )[-1])

    run_test("L3", "CrossValidation.validate_clustering", lambda: (
        (lambda d: ensure("cluster_sizes" in d and "n_clusters" in d, "validate clustering keys"))(CrossValidation.validate_clustering(UserResearch.kmeans_clustering(pd.DataFrame({
            "recency": np.random.exponential(30, 120),
            "frequency": np.random.poisson(4, 120),
            "monetary": np.random.gamma(2, 80, 120)
        }), ["recency", "frequency", "monetary"], n_clusters=3)[0], cluster_col="cluster", min_cluster_size=5)),
        "validate clustering"
    )[-1])

    # 3. L2 routing
    def test_l2_route_and_explain():
        router = SemanticRouter()
        goals = [
            "哪个省的理赔最多，贡献最大？",
            "A/B实验B组是否显著更高？",
            "用户从浏览到支付哪里流失最大？",
            "本月新用户留存是否比上月更好？",
            "收入下降是量还是价导致？",
        ]
        import l3_engine as l3
        for g in goals:
            routes = router.route(g, top_k=3)
            ensure(len(routes) > 0, f"route empty: {g}")
            for r in routes:
                for m in r.get("matched_methods", []):
                    ensure(m in METHOD_MAP, f"unmapped method: {m}")
                for resolved in r.get("l3_resolved", []):
                    if isinstance(resolved, dict):
                        cls, mth = resolved["class"], resolved["method"]
                    elif isinstance(resolved, str) and "." in resolved:
                        cls, mth = resolved.split(".", 1)
                    else:
                        raise AssertionError(f"unknown l3_resolved format: {resolved}")
                    ensure(hasattr(getattr(l3, cls), mth), f"resolved not callable {cls}.{mth}")
            txt = router.explain(g)
            ensure(isinstance(txt, str) and len(txt.strip()) > 0, "explain empty")
        return "5 goals validated"

    run_test("L2", "SemanticRouter route/explain/METHOD_MAP", test_l2_route_and_explain)

    # 4. L4 storytelling
    out_dir = os.path.join(SCRIPT_DIR, "test_output", "test_all_l4")
    os.makedirs(out_dir, exist_ok=True)
    story = Storytelling(output_dir=out_dir)

    run_test("L4", "plot_attribution", lambda: (
        (lambda p: ensure(os.path.exists(p), "attribution chart missing"))(story.plot_attribution(Attribution.delta_attribution(make_attr_df(), "value", "channel", "period", ["2026-01", "2026-02"]), save_path=os.path.join(out_dir, "plot_attr.png"))),
        "ok"
    )[-1])

    run_test("L4", "plot_did(parallel_trend)", lambda: (
        (lambda p: ensure(os.path.exists(p), "did chart missing"))(story.plot_did({
            "did_estimate": 7.2,
            "means": {"treatment_pre": 100, "treatment_post": 118, "control_pre": 101, "control_post": 112},
            "parallel_trend": {"p": 0.21, "pass": True}
        }, save_path=os.path.join(out_dir, "plot_did_parallel_trend.png"))),
        "parallel_trend key"
    )[-1])

    run_test("L4", "plot_did(parallel_trend_test)", lambda: (
        (lambda p: ensure(os.path.exists(p), "did2 chart missing"))(story.plot_did({
            "did_estimate": 4.5,
            "means": {"treatment_pre": 100, "treatment_post": 110, "control_pre": 98, "control_post": 103},
            "parallel_trend_test": {"p_value": 0.12, "pass": True}
        }, save_path=os.path.join(out_dir, "plot_did_parallel_trend_test.png"))),
        "parallel_trend_test key"
    )[-1])

    def test_plot_pareto_not_double_100():
        dfp = pd.DataFrame({
            "cat": ["A", "B", "C", "D"],
            "value": [40, 30, 20, 10],
            "cumsum": [40, 70, 90, 100],
            "cumsum_pct": [40.0, 70.0, 90.0, 100.0],
            "abc_class": ["A", "A", "B", "C"]
        })
        before = dfp["cumsum_pct"].copy()
        p = story.plot_pareto(dfp, "value", "cat", save_path=os.path.join(out_dir, "plot_pareto.png"))
        ensure(os.path.exists(p), "pareto chart missing")
        ensure((dfp["cumsum_pct"] == before).all(), "cumsum_pct mutated")
        ensure(float(dfp["cumsum_pct"].max()) <= 100.0, "cumsum_pct exceeded 100")
        return "no duplicated *100"

    run_test("L4", "plot_pareto(cumsum_pct check)", test_plot_pareto_not_double_100)

    run_test("L4", "plot_clustering", lambda: (
        (lambda p: ensure(os.path.exists(p), "cluster chart missing"))(story.plot_clustering({
            0: {"recency": 10, "frequency": 8, "monetary": 300, "count": 40, "pct": 40},
            1: {"recency": 55, "frequency": 3, "monetary": 120, "count": 35, "pct": 35},
            2: {"recency": 80, "frequency": 1, "monetary": 60, "count": 25, "pct": 25},
        }, ["recency", "frequency", "monetary"], save_path=os.path.join(out_dir, "plot_cluster.png"))),
        "cluster chart"
    )[-1])

    run_test("L4", "generate_report(attribution)", lambda: (
        (lambda r: ensure(len(r["charts"]) >= 1 and r["insight"] is not None, "report attr"))(story.generate_report("attribution", {"data": Attribution.delta_attribution(make_attr_df(), "value", "channel", "period", ["2026-01", "2026-02"])}, save_dir=out_dir)),
        "ok"
    )[-1])

    run_test("L4", "generate_report(did)", lambda: (
        (lambda r: ensure(len(r["charts"]) >= 1 and r["insight"] is not None, "report did"))(story.generate_report("did", {
            "did_estimate": 3.3,
            "treatment_diff": 9,
            "control_diff": 5,
            "means": {"treatment_pre": 100, "treatment_post": 109, "control_pre": 100, "control_post": 105},
            "parallel_trend": {"p": 0.2, "pass": True}
        }, save_dir=out_dir)),
        "ok"
    )[-1])

    run_test("L4", "generate_report(clustering)", lambda: (
        (lambda r: ensure(r["insight"] is not None, "report clustering"))(story.generate_report("clustering", {
            "summary": {
                0: {"recency": 20, "frequency": 7, "monetary": 250, "count": 45, "pct": 45},
                1: {"recency": 70, "frequency": 2, "monetary": 80, "count": 55, "pct": 55},
            },
            "feature_cols": ["recency", "frequency", "monetary"]
        }, save_dir=out_dir)),
        "ok"
    )[-1])

    run_test("L4", "generate_report(pareto)", lambda: (
        (lambda r: ensure(len(r["charts"]) >= 1 and r["insight"] is not None, "report pareto"))(story.generate_report("pareto", {
            "df": pd.DataFrame({
                "cat": ["A", "B", "C", "D"],
                "value": [40, 30, 20, 10],
                "cumsum": [40, 70, 90, 100],
                "cumsum_pct": [40.0, 70.0, 90.0, 100.0],
                "abc_class": ["A", "A", "B", "C"]
            }),
            "value_col": "value",
            "category_col": "cat"
        }, save_dir=out_dir)),
        "ok"
    )[-1])

    # 5. Integration tests for each analysis_type in DataScientistCore.analyze
    ds = DataScientistCore(output_dir=os.path.join(SCRIPT_DIR, "test_output", "test_all_core"))

    integration_cases = [
        ("attribution", make_attr_df(), {"value_col": "value", "group_col": "channel", "period_col": "period"}),
        ("lmdi", pd.DataFrame({"result": [100, 120, 130], "f1": [10, 12, 13], "f2": [10, 10, 10]}), {"factors": ["f1", "f2"], "result_col": "result"}),
        ("funnel", make_funnel_df(180), {"step_cols": ["view", "click", "cart", "pay"]}),
        ("comparison", make_ab_df(), {"value_col": "value", "group_col": "group", "group_a": "A", "group_b": "B"}),
        ("pareto", pd.DataFrame({"cat": list("ABCDE"), "value": [50, 20, 15, 10, 5]}), {"value_col": "value", "category_col": "cat"}),
        ("did", make_did_df(30), {"outcome_col": "outcome", "group_col": "group", "period_col": "period"}),
        ("clustering", pd.DataFrame({"f1": np.random.normal(size=160), "f2": np.random.normal(size=160), "f3": np.random.normal(size=160)}), {"feature_cols": ["f1", "f2", "f3"], "n_clusters": 3}),
        ("regression", make_reg_df(), {"target_col": "y", "feature_cols": ["x1", "x2", "x3"]}),
        ("rf", make_reg_df(), {"target_col": "y", "feature_cols": ["x1", "x2", "x3"], "task": "regression"}),
        ("ab_ttest", make_ab_df(), {"value_col": "value", "group_col": "group"}),
        ("ab_chisquare", make_ab_df(), {"conversion_col": "conversion", "group_col": "group"}),
        ("ab_power", make_ab_df(), {"value_col": "value", "group_col": "group"}),
        ("stl", make_ts_df(36), {"date_col": "date", "value_col": "value", "period": 12}),
        ("anomaly", make_ts_df(48), {"value_col": "value", "method": "iqr"}),
        ("boston", make_business_df(), {"product_col": "product", "market_growth_col": "growth", "market_share_col": "share", "revenue_col": "revenue"}),
        ("dupont", make_business_df(), {"net_profit_col": "net_profit", "revenue_col": "revenue", "assets_col": "assets", "equity_col": "equity"}),
        ("break_even", make_business_df(), {"fixed_cost_col": "fixed_cost", "variable_cost_col": "variable_cost", "price_col": "price"}),
    ]

    for atype, df_case, params in integration_cases:
        run_test("Integration", f"DataScientistCore.analyze({atype})", lambda atype=atype, df_case=df_case, params=params: (
            (lambda r: ensure("data" in r, f"missing data key for {atype}"))(ds.analyze(df_case, goal=f"test {atype}", analysis_type=atype, params=params, run_precheck=False, generate_report=False)),
            "has data"
        )[-1])

    # 6. STL dead-code check
    def stl_dead_code_check():
        target = os.path.join(SCRIPT_DIR, "l3_engine.py")
        with open(target, "r", encoding="utf-8") as f:
            code = f.read()
        tree = ast.parse(code)
        stl_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "stl_decomposition":
                stl_node = node
                break
        ensure(stl_node is not None, "stl_decomposition not found")
        return_idxs = [i for i, stmt in enumerate(stl_node.body) if isinstance(stmt, ast.Return)]
        ensure(len(return_idxs) >= 1, "no return in stl_decomposition")
        ensure(return_idxs[0] == len(stl_node.body) - 1, "found executable statements after first return")
        return "return is final statement"

    run_test("BugFix", "STL dead code removed", stl_dead_code_check)


def write_report():
    total = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")
    skipped = sum(1 for r in RESULTS if r["status"] == "SKIP")

    by_cat = {}
    for r in RESULTS:
        by_cat.setdefault(r["category"], []).append(r)

    did_ok = any(r["name"] == "plot_did(parallel_trend)" and r["status"] == "PASS" for r in RESULTS) and any(
        r["name"] == "plot_did(parallel_trend_test)" and r["status"] == "PASS" for r in RESULTS
    )
    pareto_ok = any(r["name"] == "plot_pareto(cumsum_pct check)" and r["status"] == "PASS" for r in RESULTS)
    stl_ok = any(r["name"] == "STL dead code removed" and r["status"] == "PASS" for r in RESULTS)
    l2_ok = any(r["name"] == "SemanticRouter route/explain/METHOD_MAP" and r["status"] == "PASS" for r in RESULTS)

    desired_path = os.path.join(ROOT_DIR, "TEST_REPORT.md")
    fallback_path = os.path.join(SCRIPT_DIR, "TEST_REPORT.md")
    report_path = desired_path
    try:
        fp = open(report_path, "w", encoding="utf-8")
    except OSError:
        report_path = fallback_path
        fp = open(report_path, "w", encoding="utf-8")

    with fp as f:
        f.write("# 测试报告\n\n")
        f.write("## 测试概要\n")
        f.write(f"- 测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"- 通过/失败/跳过：{passed}/{failed}/{skipped}\n\n")

        def write_table(title, key):
            f.write(f"### {title}\n")
            f.write("| 方法 | 状态 | 备注 |\n")
            f.write("|------|------|------|\n")
            for r in by_cat.get(key, []):
                s = "✅" if r["status"] == "PASS" else "❌" if r["status"] == "FAIL" else "⏭️"
                note = r["note"].replace("|", "\\|")
                f.write(f"| {r['name']} | {s} | {note} |\n")
            f.write("\n")

        f.write("## 详细结果\n\n")
        write_table("导入测试", "Imports")
        write_table("L3 引擎测试", "L3")
        write_table("L2 路由测试", "L2")
        write_table("L4 叙事测试", "L4")
        write_table("集成测试", "Integration")
        write_table("Bug 修复验证测试", "BugFix")

        f.write("## Bug 修复验证\n")
        f.write(f"- [{'x' if did_ok else ' '}] DID 字段兼容性\n")
        f.write(f"- [{'x' if pareto_ok else ' '}] 帕累托 cumsum_pct 不重复乘100\n")
        f.write(f"- [{'x' if stl_ok else ' '}] STL 死代码已清理\n")
        f.write(f"- [{'x' if l2_ok else ' '}] L2→L3 映射完整\n")

    return report_path, total, passed, failed, skipped


def main():
    build_tests()
    report_path, total, passed, failed, skipped = write_report()

    print("=" * 80)
    print("TEST_ALL SUMMARY")
    print("=" * 80)
    print(f"Total: {total}")
    print(f"Pass : {passed}")
    print(f"Fail : {failed}")
    print(f"Skip : {skipped}")
    print(f"Report: {report_path}")
    if failed > 0:
        print("\nFailed tests:")
        for r in RESULTS:
            if r["status"] == "FAIL":
                print(f"- [{r['category']}] {r['name']}: {r['note']}")


if __name__ == "__main__":
    main()

# ============================================================
# v1.9 经营体检系统冒烟测试
# ============================================================

def test_v19_svg_charts():
    """测试 SVG 可视化引擎"""
    from l4_storytelling import Storytelling
    s = Storytelling(output_dir='/tmp/v19_test')

    # line chart
    svg = s.svg_line_chart(data={'月':['1月','2月','3月'], '值':[10,20,15]}, x_col='月', y_col='值')
    assert '<svg' in svg

    # bar chart
    df = pd.DataFrame({'类别':['A','B','C'], '数量':[10,20,15]})
    svg = s.svg_bar_chart(data=df, category_col='类别', value_col='数量')
    assert '<svg' in svg

    # heatmap
    svg = s.svg_heatmap(data_matrix=[[1,2],[3,4]], row_labels=['R1','R2'], col_labels=['C1','C2'])
    assert '<svg' in svg

    # funnel
    svg = s.svg_funnel_chart(steps=[100,50,20], labels=['A','B','C'])
    assert '<svg' in svg

    print('  ✅ SVG charts (4/4)')

def test_v19_health_check_report():
    """测试综合经营报告"""
    from l4_storytelling import Storytelling
    s = Storytelling(output_dir='/tmp/v19_test')

    np.random.seed(42)
    n = 50
    df_cur = pd.DataFrame({
        '条线': np.random.choice(['分拣','接货'], n),
        '省区': np.random.choice(['华东','华南','华北'], n),
        '场地': ['V'+str(i) for i in range(n)],
        '月份': '2026-03',
        '单位成本': np.random.uniform(2, 5, n),
    })
    df_prev = df_cur.copy()
    df_prev['月份'] = '2026-02'
    df_prev['单位成本'] *= np.random.uniform(0.9, 1.1, n)
    full = pd.concat([df_cur, df_prev])

    config = {
        'dimensions': ['条线', '省区', '场地'],
        'metrics': ['单位成本'],
        'period_col': '月份', 'current_period': '2026-03', 'prev_period': '2026-02',
        'red_light_rules': [{'metric': '单位成本', 'direction': 'up', 'threshold': 0.05}],
    }
    result = s.generate_health_check_report(data=full, config=config)
    assert 'html_content' in result
    assert len(result['html_content']) > 1000
    print('  ✅ Health check report')

def test_v19_process_diagnosis():
    """测试过程指标诊断"""
    from l3_engine import ProcessDiagnosis
    np.random.seed(42)
    n = 30
    main_df = pd.DataFrame({'code': ['E'+str(i) for i in range(n)], 'cost': np.random.uniform(2, 6, n)})
    proc_df = pd.DataFrame({'code': ['E'+str(i) for i in range(n)], 'eff': np.random.uniform(50, 200, n), 'rate': np.random.uniform(0.7, 1.0, n)})

    pd_engine = ProcessDiagnosis()
    result = pd_engine.process_diagnosis(main_df=main_df, process_df=proc_df, main_key='code', process_key='code', main_metric='cost', process_metrics=['eff', 'rate'])
    assert 'entity_diagnosis' in result
    print('  ✅ Process diagnosis')

def test_v19_tail_ranking():
    """测试末位排名亮灯"""
    from l4_storytelling import Storytelling
    s = Storytelling(output_dir='/tmp/v19_test')

    np.random.seed(42)
    n = 30
    df = pd.DataFrame({
        '省区': np.random.choice(['华东','华南','华北','华中','西南'], n),
        '月份': ['2026-03']*15 + ['2026-02']*15,
        '单位成本': np.random.uniform(2, 5, n),
    })
    result = s.tail_ranking_with_light(data=df, dimension='省区', metric='单位成本', current_period='2026-03', prev_period='2026-02', period_col='月份')
    assert 'rankings' in result
    assert len(result['rankings']) > 0

    html = s.render_tail_ranking(ranking_result=result)
    assert '<table' in html
    print('  ✅ Tail ranking with light')

def test_v19_route_keywords():
    """测试路由关键词增强"""
    from l2_router import SemanticRouter
    router = SemanticRouter()

    # 之前失败的3个case
    r1 = router.route("分析单位成本变化原因", top_k=1)
    assert len(r1) > 0 and r1[0]['pattern'].code == 'A1', f"Expected A1, got {r1[0]['pattern'].code if r1 else 'none'}"

    r2 = router.route("各组织的单位成本对比", top_k=1)
    assert len(r2) > 0 and r2[0]['pattern'].code == 'B3', f"Expected B3, got {r2[0]['pattern'].code if r2 else 'none'}"

    r3 = router.route("成本科目占比分析", top_k=1)
    assert len(r3) > 0 and r3[0]['pattern'].code == 'B2', f"Expected B2, got {r3[0]['pattern'].code if r3 else 'none'}"

    print('  ✅ Route keywords (3/3 fixed)')

if __name__ == '__main__':
    print("\n=== v1.9 经营体检系统测试 ===")
    test_v19_svg_charts()
    test_v19_health_check_report()
    test_v19_process_diagnosis()
    test_v19_tail_ranking()
    test_v19_route_keywords()
    print("\n✅ v1.9 ALL TESTS PASSED\n")
