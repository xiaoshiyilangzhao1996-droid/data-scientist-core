#!/usr/bin/env python3
"""
L3 度量引擎 v1.3 - 26个方法（已全部实现并测试）
对标字节3-1/阿里P8数据科学家核心分析能力
"""
import pandas as pd
import numpy as np
from scipy import stats
from scipy.stats import rankdata
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import cross_val_score
from sklearn.metrics import silhouette_score
from statsmodels.formula.api import ols
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tools.tools import add_constant
from typing import Dict, List, Tuple
import math
import warnings
warnings.filterwarnings('ignore')



class Precheck:
    @staticmethod
    def check_missing(df: pd.DataFrame, threshold: float = 0.3) -> Dict:
        missing_pct = df.isnull().sum() / len(df)
        problematic = {col: round(float(pct), 4) for col, pct in missing_pct.items() if pct > threshold}
        return {"pass": len(problematic) == 0, "problematic_columns": problematic,
                "total_missing_cols": len(problematic),
                "message": f"缺失值: {len(problematic)}列超阈值" if problematic else "缺失值检查通过"}

    @staticmethod
    def check_variance(df: pd.DataFrame, numeric_cols: List[str] = None) -> Dict:
        if numeric_cols is None:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        zero_var = [col for col in numeric_cols if col in df.columns and float(df[col].var()) == 0]
        low_var = [col for col in numeric_cols if col in df.columns and not np.isfinite(float(df[col].var()))]
        return {"pass": len(zero_var) == 0, "zero_variance": zero_var, "low_variance": low_var,
                "message": f"零方差列: {zero_var}" if zero_var else "方差检查通过"}

    @staticmethod
    def check_sample_size(df: pd.DataFrame, min_size: int = 30) -> Dict:
        n = len(df)
        return {"pass": n >= min_size, "sample_size": n, "min_required": min_size,
                "message": f"样本量{n}（{"充足" if n >= min_size else f"不足，建议≥{min_size}"})"}

    @staticmethod
    def check_distribution(df: pd.DataFrame, col: str) -> Dict:
        if col not in df.columns:
            return {"pass": False, "error": f"列 {col} 不存在"}
        data = df[col].dropna()
        if len(data) < 8:
            return {"pass": False, "error": f"样本量不足（{len(data)}<8）"}
        skew = float(data.skew()); kurt = float(data.kurtosis())
        return {"pass": True, "skewness": round(skew, 3), "kurtosis": round(kurt, 3),
                "is_approximately_normal": abs(skew) < 1 and abs(kurt) < 3, "n": len(data),
                "message": f"偏度={skew:.2f}, 峰度={kurt:.2f}"}


class Attribution:
    @staticmethod
    def delta_attribution(df: pd.DataFrame, value_col: str, group_col: str,
                          period_col: str, period_values: List = None) -> pd.DataFrame:
        for c in [value_col, group_col, period_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        if period_values is None: period_values = sorted(df[period_col].unique())
        if len(period_values) < 2: raise ValueError("需要至少2个时期")
        before, after = period_values[:2]
        pivot = df.pivot_table(index=group_col, columns=period_col,
                               values=value_col, aggfunc="sum")[[before, after]].dropna()
        total_change = float(pivot[after].sum() - pivot[before].sum())
        if total_change == 0: raise ValueError("总体变化为0，无法计算贡献率")
        pivot["change"] = pivot[after] - pivot[before]
        pivot["contribution_pct"] = (pivot["change"] / total_change * 100).round(2)
        return pivot.reset_index().rename(columns={before: "before", after: "after"}).sort_values("change", ascending=True)

    @staticmethod
    def lmdi_decompose(df: pd.DataFrame, factors: List[str],
                        result_col: str, group_col: str = None) -> pd.DataFrame:
        contributions = {}
        for factor in factors:
            vals = df[[result_col, factor]].dropna().values
            if len(vals) < 2: contributions[factor] = 0.0; continue
            y_vals = vals[:, 0].astype(float); f_vals = vals[:, 1].astype(float)
            y_after, y_before = y_vals[-1], y_vals[0]
            f_after, f_before = f_vals[-1], f_vals[0]
            if min(y_before, y_after, f_before, f_after) <= 0: contributions[factor] = 0.0
            else:
                l_bar = (y_after - y_before) / np.log(y_after / y_before) if y_after != y_before else y_after
                contributions[factor] = float(l_bar * np.log(f_after / f_before))
        return pd.DataFrame({"factor": list(contributions.keys()),
                             "contribution": [round(v, 4) for v in contributions.values()]})

    @staticmethod
    def chain_attribution(df: pd.DataFrame, steps: List[str],
                           conversion_col: str) -> pd.DataFrame:
        for s in steps:
            if s not in df.columns: raise ValueError(f"步骤列不存在: {s}")
        volumes = [float(df[s].sum()) for s in steps]
        n = len(steps)
        dropoffs = [0.0] + [round(max(0.0, volumes[i] - volumes[i+1]), 2) for i in range(n-1)]
        dropoff_rates = ["N/A"] + [round(dropoffs[i+1]/volumes[i]*100, 2) if volumes[i] > 0 else "N/A" for i in range(n-1)]
        bn_idx = max(range(1, n), key=lambda i: dropoffs[i]) if n > 1 else 0
        return pd.DataFrame({"step": steps, "volume": volumes, "dropoff": dropoffs,
                              "dropoff_rate_pct": dropoff_rates,
                              "bottleneck": ["B" if i == bn_idx else "" for i in range(n)]})

    @staticmethod
    def stratified_attribution(df: pd.DataFrame, value_col: str,
                                 strat_col: str, group_col: str,
                                 period_col: str) -> Dict:
        med = float(df[strat_col].median()); res = {}
        for lbl, sdf in [("高价值层", df[df[strat_col] >= med]), ("低价值层", df[df[strat_col] < med])]:
            if len(sdf) < 2: res[lbl] = {"error": "样本不足"}; continue
            try: res[lbl] = Attribution.delta_attribution(sdf, value_col, group_col, period_col).to_dict("records")
            except Exception as e: res[lbl] = {"error": str(e)}
        return res


class FunnelAnalysis:
    @staticmethod
    def funnel_conversion(df: pd.DataFrame, step_cols: List[str],
                           user_col: str = None) -> Dict:
        for s in step_cols:
            if s not in df.columns: raise ValueError(f"步骤列不存在: {s}")
        volumes = [int(df[s].sum()) for s in step_cols]
        n = len(step_cols)
        dropoffs = [0] + [max(0, volumes[i] - volumes[i+1]) for i in range(n-1)]
        dropoff_rates = ["N/A"] + [round(dropoffs[i+1]/volumes[i]*100, 2) if volumes[i] > 0 else "N/A" for i in range(n-1)]
        bn_idx = max(range(1, n), key=lambda i: dropoffs[i]) if n > 1 else 0
        overall = round(volumes[-1]/volumes[0]*100, 2) if volumes[0] > 0 else 0
        return {"funnel": pd.DataFrame({"step": step_cols, "volume": volumes,
                                        "dropoff": dropoffs, "dropoff_rate_pct": dropoff_rates}).to_dict("records"),
                "overall_conversion_rate": overall, "bottleneck_step": step_cols[bn_idx],
                "bottleneck_dropoff_pct": dropoff_rates[bn_idx],
                "message": f"整体转化{overall}%，瓶颈「{step_cols[bn_idx]}」（流失率{dropoff_rates[bn_idx]}%）"}

    @staticmethod
    def retention_cohort(df: pd.DataFrame, user_col: str,
                          activity_col: str, period_col: str) -> pd.DataFrame:
        for c in [user_col, activity_col, period_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        first_active = df.groupby(user_col)[period_col].min()
        df_c = df.copy(); df_c["cohort"] = df_c[user_col].map(first_active)
        counts = df_c.groupby(["cohort", period_col])[user_col].nunique().unstack(fill_value=0)
        sizes = counts.iloc[:, 0]
        retention = pd.DataFrame()
        for i in range(counts.shape[1]):
            retention[f"P{i}"] = (counts.iloc[:, i] / sizes * 100).round(2)
        return retention.fillna(0)


class Comparison:
    @staticmethod
    def ttest_independent(group1, group2, equal_var: bool = False) -> Dict:
        g1 = np.array(group1, dtype=float); g1 = g1[np.isfinite(g1)]
        g2 = np.array(group2, dtype=float); g2 = g2[np.isfinite(g2)]
        if len(g1) < 2 or len(g2) < 2: raise ValueError("每组至少需要2个有效样本")
        t_stat, p_val = stats.ttest_ind(g1, g2, equal_var=equal_var)
        m1, m2 = float(np.mean(g1)), float(np.mean(g2))
        pooled = np.sqrt((float(np.var(g1, ddof=1)) + float(np.var(g2, ddof=1))) / 2)
        d = float((m1 - m2) / pooled) if pooled > 0 else 0.0
        return {"t_statistic": round(float(t_stat), 4), "p_value": round(float(p_val), 4),
                "cohens_d": round(d, 4), "significant": float(p_val) < 0.05,
                "effect_size": "large" if abs(d) >= 0.8 else "medium" if abs(d) >= 0.5 else "small",
                "mean_diff": round(float(m1 - m2), 4), "n1": len(g1), "n2": len(g2),
                "mean1": round(m1, 4), "mean2": round(m2, 4),
                "message": f"t={float(t_stat):.3f}, p={float(p_val):.4f}（{"显著" if p_val<0.05 else "不显著"}），效应{"大" if abs(d)>=0.8 else "中" if abs(d)>=0.5 else "小"}"}

    @staticmethod
    def pareto_analysis(df: pd.DataFrame, value_col: str,
                         category_col: str, threshold: float = 0.8) -> pd.DataFrame:
        grouped = df.groupby(category_col)[value_col].sum().sort_values(ascending=False)
        result = pd.DataFrame({category_col: grouped.index, value_col: grouped.values})
        result["cumsum"] = result[value_col].cumsum()
        result["cumsum_pct"] = (result["cumsum"] / result[value_col].sum() * 100).round(2)
        cond_a = result["cumsum_pct"] <= threshold * 100
        cond_b = (result["cumsum_pct"] > threshold * 100) & (result["cumsum_pct"] <= 95)
        result["abc_class"] = np.select([cond_a, cond_b], ["A", "B"], default="C")
        return result

    @staticmethod
    def stratified_comparison(df: pd.DataFrame, value_col: str,
                                 group_col: str, strat_col: str) -> Dict:
        results = {}
        for strat in df[strat_col].unique():
            sub = df[df[strat_col] == strat]
            groups = sub.groupby(group_col)[value_col].apply(list).to_dict()
            if len(groups) < 2: continue
            keys = list(groups.keys())
            try:
                r = Comparison.ttest_independent(groups[keys[0]], groups[keys[1]])
                results[str(strat)] = {**r, "groups": keys}
            except Exception: pass
        return results

    @staticmethod
    def mann_whitney_u_test(group1, group2) -> Dict:
        g1 = np.array(group1, dtype=float); g1 = g1[np.isfinite(g1)]
        g2 = np.array(group2, dtype=float); g2 = g2[np.isfinite(g2)]
        if len(g1) < 2 or len(g2) < 2: raise ValueError("每组至少需要2个有效样本")
        u_stat, p_val = stats.mannwhitneyu(g1, g2, alternative='two-sided')
        n1, n2 = len(g1), len(g2)
        combined = np.concatenate([g1, g2]); n = len(combined)
        ranks = rankdata(combined)
        r1 = float(ranks[:n1].sum())
        u1 = r1 - n1 * (n1 + 1) / 2
        u = min(u1, n1 * n2 - u1)
        mean_u = n1 * n2 / 2
        _, counts = np.unique(combined, return_counts=True)
        tie_term = float(np.sum(counts**3 - counts))
        if n > 1:
            sigma_u = np.sqrt((n1 * n2 / 12.0) * ((n + 1) - tie_term / (n * (n - 1))))
        else:
            sigma_u = 0.0
        z = float((u - mean_u) / sigma_u) if sigma_u > 0 else 0.0
        effect_r = float(z / np.sqrt(n)) if n > 0 else 0.0
        return {"u_statistic": round(float(u_stat), 4), "p_value": round(float(p_val), 4),
                "effect_size_r": round(effect_r, 4), "significant": float(p_val) < 0.05,
                "message": f"Mann-Whitney U检验p={float(p_val):.4f}（{'显著' if p_val<0.05 else '不显著'}）"}

    @staticmethod
    def kruskal_wallis_test(*groups) -> Dict:
        clean_groups = []
        for g in groups:
            arr = np.array(g, dtype=float); arr = arr[np.isfinite(arr)]
            if len(arr) == 0: continue
            clean_groups.append(arr)
        if len(clean_groups) < 2: raise ValueError("至少需要2组有效样本")
        h_stat, p_val = stats.kruskal(*clean_groups)
        df_val = len(clean_groups) - 1
        return {"h_statistic": round(float(h_stat), 4), "p_value": round(float(p_val), 4),
                "df": int(df_val), "significant": float(p_val) < 0.05,
                "n_groups": len(clean_groups),
                "message": f"Kruskal-Wallis检验H={float(h_stat):.3f}, p={float(p_val):.4f}"}

    @staticmethod
    def anova_oneway(df: pd.DataFrame, value_col: str, group_col: str) -> Dict:
        if value_col not in df.columns or group_col not in df.columns: raise ValueError("列不存在")
        sub = df[[value_col, group_col]].dropna()
        grouped = []
        groups_summary = []
        normality_pass = True
        for g_name, g_df in sub.groupby(group_col):
            values = g_df[value_col].astype(float).values
            if len(values) < 5: raise ValueError(f"分组 {g_name} 样本不足（n={len(values)}，要求>=5）")
            shapiro_p = float(stats.shapiro(values).pvalue)
            normality_pass = normality_pass and (shapiro_p > 0.05)
            grouped.append(values)
            groups_summary.append({
                "group": str(g_name),
                "n": int(len(values)),
                "mean": round(float(np.mean(values)), 4),
                "std": round(float(np.std(values, ddof=1)), 4),
                "shapiro_p": round(shapiro_p, 4)
            })
        if len(grouped) < 2: raise ValueError("至少需要2个分组")
        levene_p = float(stats.levene(*grouped).pvalue)
        f_stat, p_val = stats.f_oneway(*grouped)
        overall_mean = float(sub[value_col].astype(float).mean())
        ss_between = float(sum(len(g) * (float(np.mean(g)) - overall_mean) ** 2 for g in grouped))
        ss_total = float(sum(np.sum((g - overall_mean) ** 2) for g in grouped))
        eta_squared = float(ss_between / ss_total) if ss_total > 0 else 0.0
        return {"f_statistic": round(float(f_stat), 4), "p_value": round(float(p_val), 4),
                "eta_squared": round(eta_squared, 4), "levene_p": round(levene_p, 4),
                "normality_pass": bool(normality_pass), "groups_summary": groups_summary,
                "significant": float(p_val) < 0.05,
                "message": f"单因素ANOVA p={float(p_val):.4f}（{'显著' if p_val<0.05 else '不显著'}），Levene p={levene_p:.4f}"}

    @staticmethod
    def anova_twoway(df: pd.DataFrame, value_col: str, factor_a_col: str, factor_b_col: str) -> Dict:
        for c in [value_col, factor_a_col, factor_b_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[value_col, factor_a_col, factor_b_col]].dropna().copy()
        if len(sub) < 4: raise ValueError("样本量不足")
        def q(col: str) -> str:
            return f'Q("{col.replace(chr(34), chr(92)+chr(34))}")'
        fa = f"C({q(factor_a_col)})"
        fb = f"C({q(factor_b_col)})"
        inter = f"{fa}:{fb}"
        formula = f"{q(value_col)} ~ {fa} + {fb} + {inter}"
        model = ols(formula, data=sub).fit()
        aov = anova_lm(model, typ=2)
        def extract(row_name: str) -> Dict:
            if row_name not in aov.index:
                return {"f": np.nan, "p": np.nan, "significant": False}
            f_val = float(aov.loc[row_name, "F"])
            p_val = float(aov.loc[row_name, "PR(>F)"])
            return {"f": round(f_val, 4), "p": round(p_val, 4), "significant": p_val < 0.05}
        factor_a = extract(fa); factor_b = extract(fb); interaction = extract(inter)
        return {"factor_a": factor_a, "factor_b": factor_b, "interaction": interaction,
                "message": f"双因素ANOVA：A(p={factor_a['p']}), B(p={factor_b['p']}), 交互(p={interaction['p']})"}

    @staticmethod
    def chi_square_independence(df: pd.DataFrame, col_a: str, col_b: str) -> Dict:
        if col_a not in df.columns or col_b not in df.columns: raise ValueError("列不存在")
        sub = df[[col_a, col_b]].dropna()
        table = pd.crosstab(sub[col_a], sub[col_b])
        if table.empty: raise ValueError("交叉表为空")
        chi2, p_val, dof, expected = stats.chi2_contingency(table.values)
        n = int(table.values.sum())
        r, c = table.shape
        denom = n * min(r - 1, c - 1)
        cramers_v = float(np.sqrt(chi2 / denom)) if denom > 0 else 0.0
        return {"chi2": round(float(chi2), 4), "p_value": round(float(p_val), 4),
                "dof": int(dof), "cramers_v": round(cramers_v, 4),
                "expected_freq": np.round(expected, 4).tolist(),
                "significant": float(p_val) < 0.05,
                "message": f"卡方独立性检验p={float(p_val):.4f}（{'相关' if p_val<0.05 else '独立'}）"}

    @staticmethod
    def multiple_comparison_correction(p_values, method: str = 'bh', alpha: float = 0.05) -> Dict:
        p_arr = np.array(p_values, dtype=float)
        if p_arr.ndim != 1 or len(p_arr) == 0: raise ValueError("p_values必须是一维且非空")
        if not np.all(np.isfinite(p_arr)): raise ValueError("p_values包含非数值")
        n_tests = len(p_arr)
        method_l = method.lower()
        if method_l == "bonferroni":
            adj = np.minimum(p_arr * n_tests, 1.0)
        elif method_l == "bh":
            order = np.argsort(p_arr)
            ranks = np.arange(1, n_tests + 1)
            raw_adj = np.minimum(p_arr[order] * n_tests / ranks, 1.0)
            # enforce monotonicity for BH adjusted p-values
            raw_adj = np.minimum.accumulate(raw_adj[::-1])[::-1]
            adj = np.empty_like(raw_adj)
            adj[order] = raw_adj
        else:
            raise ValueError("method仅支持 'bonferroni' 或 'bh'")
        sig = (adj < alpha).tolist()
        return {"method": method_l, "original_p": np.round(p_arr, 6).tolist(),
                "adjusted_p": np.round(adj, 6).tolist(), "significant": sig,
                "n_tests": int(n_tests), "alpha": float(alpha),
                "message": f"多重比较校正完成（{method_l}），显著结果{int(np.sum(sig))}/{n_tests}"}


class CausalInference:
    @staticmethod
    def difference_in_differences(df: pd.DataFrame, outcome_col: str,
                                    group_col: str, period_col: str,
                                    treatment_value: str = "treatment",
                                    control_value: str = "control",
                                    pre_value: str = "pre",
                                    post_value: str = "post") -> Dict:
        for c in [outcome_col, group_col, period_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        try:
            means = df.groupby([group_col, period_col])[outcome_col].mean()
            tpre = float(means[(treatment_value, pre_value)]); tpost = float(means[(treatment_value, post_value)])
            cpre = float(means[(control_value, pre_value)]); cpost = float(means[(control_value, post_value)])
        except KeyError as e:
            raise ValueError(f"数据缺少必要的 group/period 组合: {e}")
        tdiff = tpost - tpre; cdiff = cpost - cpre; did = tdiff - cdiff
        g1 = df[(df[group_col]==treatment_value)&(df[period_col]==pre_value)][outcome_col].dropna()
        g2 = df[(df[group_col]==control_value)&(df[period_col]==pre_value)][outcome_col].dropna()
        pt = stats.ttest_ind(g1, g2)
        return {"did_estimate": round(did, 4), "treatment_diff": round(tdiff, 4),
                "control_diff": round(cdiff, 4),
                "parallel_trend": {"t": round(float(pt.statistic), 4), "p": round(float(pt.pvalue), 4), "pass": float(pt.pvalue) > 0.05},
                "means": {"treat_pre": round(tpre,2), "treat_post": round(tpost,2), "control_pre": round(cpre,2), "control_post": round(cpost,2)},
                "message": f"DID净效果={did:.2f}（{"平行趋势成立" if pt.pvalue>0.05 else "警告：平行趋势不成立"}）"}

    @staticmethod
    def psm_matching(df: pd.DataFrame, treatment_col: str,
                      outcome_col: str, covariate_cols: List[str]) -> Dict:
        from sklearn.linear_model import LogisticRegression
        for c in [treatment_col, outcome_col] + covariate_cols:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[treatment_col, outcome_col] + covariate_cols].dropna()
        if sub[treatment_col].nunique() < 2: raise ValueError("处理组或对照组样本不足")
        X = StandardScaler().fit_transform(sub[covariate_cols])
        y = sub[treatment_col].values
        lr = LogisticRegression(random_state=42, max_iter=500); lr.fit(X, y)
        scores = lr.predict_proba(X)[:, 1]
        t_idx = np.where(y == 1)[0]; c_idx = np.where(y == 0)[0]
        att = 0.0
        for i in t_idx:
            c_scores = scores[c_idx]
            matched = c_idx[np.argmin(np.abs(c_scores - scores[i]))]
            att += float(sub.iloc[i][outcome_col]) - float(sub.iloc[matched][outcome_col])
        att /= len(t_idx)
        return {"att": round(float(att), 4), "n_treated": int(len(t_idx)),
                "n_control": int(len(c_idx)), "n_matched": min(len(t_idx), len(c_idx)),
                "message": f"PSM-ATT={att:.2f}（基于{min(len(t_idx),len(c_idx))}对匹配样本）"}

    @staticmethod
    def uplift_modeling(df: pd.DataFrame, treatment_col: str,
                          outcome_col: str, feature_cols: List[str]) -> Dict:
        from sklearn.ensemble import RandomForestRegressor
        for c in [treatment_col, outcome_col] + feature_cols:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[treatment_col, outcome_col] + feature_cols].dropna()
        X = StandardScaler().fit_transform(sub[feature_cols])
        rf = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1); rf.fit(X, sub[outcome_col])
        pred_all = rf.predict(X)
        sub2 = sub.copy(); sub2[treatment_col] = 0
        X0 = StandardScaler().fit_transform(sub2[feature_cols])
        uplift_arr = pred_all - rf.predict(X0)
        uplift_by_grp = {}
        for lo_pct, hi_pct, lbl in [(0, 20, "D"), (20, 40, "C"), (40, 60, "B"), (60, 100, "A")]:
            lo_v = float(np.percentile(uplift_arr, lo_pct)); hi_v = float(np.percentile(uplift_arr, hi_pct))
            mask = (uplift_arr >= lo_v) & (uplift_arr <= hi_v)
            uplift_by_grp[lbl] = round(float(uplift_arr[mask].mean()), 4) if mask.sum() > 0 else 0
        return {"mean_uplift": round(float(np.mean(uplift_arr)), 4),
                "uplift_by_quartile": uplift_by_grp,
                "top_uplift_users": int((uplift_arr > float(np.percentile(uplift_arr, 80))).sum()),
                "feature_importance": dict(zip(feature_cols, [round(float(x), 4) for x in rf.feature_importances_])),
                "message": f"平均增益={np.mean(uplift_arr):.2f}，A类={uplift_by_grp.get('A', 0):.2f}"}


class UserResearch:
    @staticmethod
    def kmeans_clustering(df: pd.DataFrame, feature_cols: List[str],
                           n_clusters: int = None, max_k: int = 8,
                           random_state: int = 42) -> Tuple[pd.DataFrame, Dict]:
        for c in feature_cols:
            if c not in df.columns: raise ValueError(f"特征列不存在: {c}")
        X_df = df[feature_cols].dropna(); X = StandardScaler().fit_transform(X_df)
        if n_clusters is None:
            best_k, best_score = 2, -1
            for k in range(2, max_k + 1):
                km = KMeans(n_clusters=k, random_state=random_state, n_init=10)
                labels = km.fit_predict(X)
                if len(set(labels)) < k: continue
                score = silhouette_score(X, labels)
                if score > best_score: best_score, best_k = score, k
            n_clusters = best_k
        km = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
        labels = km.fit_predict(X)
        result_df = df.copy(); result_df["cluster"] = -1
        result_df.loc[X_df.index, "cluster"] = labels
        summary = result_df.groupby("cluster")[feature_cols].mean()
        summary["count"] = result_df.groupby("cluster").size()
        summary["pct"] = (summary["count"] / len(df) * 100).round(2)
        summary_dict = {cid: summary.loc[cid].to_dict() for cid in summary.index if cid >= 0}
        return result_df, summary_dict

    @staticmethod
    def rfm_analysis(df: pd.DataFrame, user_col: str,
                      recency_col: str, frequency_col: str,
                      monetary_col: str, n_bins: int = 5) -> pd.DataFrame:
        for c in [user_col, recency_col, frequency_col, monetary_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[user_col, recency_col, frequency_col, monetary_col]].dropna()
        sub["R"] = pd.qcut(sub[recency_col], n_bins, labels=range(n_bins, 0, -1), duplicates="drop").astype(int)
        sub["F"] = pd.qcut(sub[frequency_col], n_bins, labels=range(1, n_bins+1), duplicates="drop").astype(int)
        sub["M"] = pd.qcut(sub[monetary_col], n_bins, labels=range(1, n_bins+1), duplicates="drop").astype(int)
        sub["RFM_Score"] = sub["R"] + sub["F"] + sub["M"]
        sub["rfm_class"] = sub.apply(lambda x: "高价值" if x["RFM_Score"] >= int(n_bins*2.5) else ("潜力" if x["F"] >= int(n_bins*0.6) else "流失风险"), axis=1)
        return sub[[user_col, "R", "F", "M", "RFM_Score", "rfm_class"]]

    @staticmethod
    def cohort_retention(df: pd.DataFrame, user_col: str, period_col: str) -> pd.DataFrame:
        if user_col not in df.columns or period_col not in df.columns: raise ValueError("列不存在")
        first = df.groupby(user_col)[period_col].min().rename("_cohort")
        merged = df[[user_col, period_col]].join(first, on=user_col)
        sizes = merged.groupby("_cohort")[user_col].nunique()
        periods = sorted(merged[period_col].unique())
        def pidx(row):
            try: return periods.index(row[period_col]) - periods.index(row["_cohort"])
            except (ValueError, TypeError): return -1
        merged["_pidx"] = merged.apply(pidx, axis=1)
        retention = merged[merged["_pidx"] >= 0].groupby(["_cohort", "_pidx"])[user_col].nunique().unstack(fill_value=0)
        return (retention.T / sizes).T.fillna(0) * 100


class Prediction:
    @staticmethod
    def linear_regression_with_vif(df: pd.DataFrame, target_col: str,
                                    feature_cols: List[str]) -> Dict:
        for c in [target_col] + feature_cols:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[target_col] + feature_cols].dropna(); X, y = sub[feature_cols], sub[target_col]
        X_c = add_constant(X)
        vif = pd.DataFrame({"feature": ["const"] + feature_cols,
                             "VIF": [variance_inflation_factor(X_c.values, i) for i in range(X_c.shape[1])]}).iloc[1:]
        lr = LinearRegression(); lr.fit(X, y)
        cv = cross_val_score(lr, X, y, cv=5, scoring="r2")
        return {"coefficients": dict(zip(feature_cols, [round(float(c), 4) for c in lr.coef_])),
                "intercept": round(float(lr.intercept_), 4),
                "r2": round(float(lr.score(X, y)), 4),
                "cv_r2_mean": round(float(cv.mean()), 4), "cv_r2_std": round(float(cv.std()), 4),
                "vif": vif.to_dict("records"),
                "multicollinearity_flags": [r["feature"] for r in vif.to_dict("records") if r["VIF"] > 10],
                "message": f"R2={lr.score(X,y):.2f}, CV={cv.mean():.2f}+/-{cv.std():.2f}"}

    @staticmethod
    def random_forest_with_importance(df: pd.DataFrame, target_col: str,
                                        feature_cols: List[str],
                                        task: str = "regression",
                                        random_state: int = 42) -> Dict:
        for c in [target_col] + feature_cols:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[target_col] + feature_cols].dropna(); X, y = sub[feature_cols], sub[target_col]
        is_class = y.dtype == object or int(y.nunique()) <= 10
        task = "classification" if is_class else task
        if task == "classification":
            m = RandomForestClassifier(n_estimators=100, random_state=random_state, n_jobs=-1); scoring = "accuracy"
        else:
            m = RandomForestRegressor(n_estimators=100, random_state=random_state, n_jobs=-1); scoring = "r2"
        cv = cross_val_score(m, X, y, cv=5, scoring=scoring); m.fit(X, y)
        imp = pd.DataFrame({"feature": feature_cols, "importance": m.feature_importances_}).sort_values("importance", ascending=False)
        return {"cv_score_mean": round(float(cv.mean()), 4), "cv_score_std": round(float(cv.std()), 4),
                "feature_importance": imp.to_dict("records"), "top_features": imp.head(5)["feature"].tolist(), "task": task,
                "message": f"CV {scoring}={cv.mean():.3f}+/-{cv.std():.3f}"}

    @staticmethod
    def logistic_regression(df: pd.DataFrame, target_col: str,
                              feature_cols: List[str]) -> Dict:
        for c in [target_col] + feature_cols:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[target_col] + feature_cols].dropna(); X, y = sub[feature_cols], sub[target_col].values
        if not all(v in [0, 1] for v in y): raise ValueError("target_col必须是0/1二值变量")
        lr = LogisticRegression(random_state=42, max_iter=500); lr.fit(X, y)
        cv = cross_val_score(lr, X, y, cv=5, scoring="roc_auc")
        odds = np.exp(lr.coef_[0])
        return {"coefficients": dict(zip(feature_cols, [round(float(c), 4) for c in lr.coef_[0]])),
                "intercept": round(float(lr.intercept_[0]), 4),
                "odds_ratio": dict(zip(feature_cols, [round(float(o), 4) for o in odds])),
                "cv_auc_mean": round(float(cv.mean()), 4), "cv_auc_std": round(float(cv.std()), 4),
                "message": f"AUC={cv.mean():.3f}+/-{cv.std():.3f}"}


class ABTest:
    @staticmethod
    def ab_test_ttest(df: pd.DataFrame, value_col: str, group_col: str,
                       group_a: str = "A", group_b: str = "B") -> Dict:
        if not all(c in df.columns for c in [value_col, group_col]): raise ValueError("列不存在")
        g1 = df[df[group_col] == group_a][value_col].dropna().astype(float)
        g2 = df[df[group_col] == group_b][value_col].dropna().astype(float)
        if len(g1) < 2 or len(g2) < 2: raise ValueError(f"样本量不足: A={len(g1)}, B={len(g2)}")
        t_stat, p_val = stats.ttest_ind(g1, g2, equal_var=False)
        m1, m2 = float(g1.mean()), float(g2.mean()); diff = m1 - m2
        pooled_se = np.sqrt(float(g1.var())/len(g1) + float(g2.var())/len(g2))
        ci = [round(diff - 1.96*pooled_se, 4), round(diff + 1.96*pooled_se, 4)]
        pooled = np.sqrt((float(g1.var(ddof=1)) + float(g2.var(ddof=1))) / 2)
        d = float((m1 - m2) / pooled) if pooled > 0 else 0.0
        lift = float((m1 - m2) / m2 * 100) if m2 != 0 else 0.0
        effect_size = "large" if abs(d) >= 0.8 else "medium" if abs(d) >= 0.5 else "small"
        return {"group_a_mean": round(m1, 4), "group_b_mean": round(m2, 4), "mean_diff": round(diff, 4),
                "t_statistic": round(float(t_stat), 4), "p_value": round(float(p_val), 4),
                "significant": float(p_val) < 0.05, "cohens_d": round(d, 4), "effect_size": effect_size,
                "lift_pct": round(lift, 2), "ci_95": ci, "n_a": len(g1), "n_b": len(g2),
                "message": f"({"显著" if p_val<0.05 else "不显著"}) A={m1:.2f} vs B={m2:.2f}, p={float(p_val):.4f}, lift={lift:.1f}%"}

    @staticmethod
    def ab_test_chisquare(df: pd.DataFrame, conversion_col: str,
                            group_col: str, group_a: str = "A",
                            group_b: str = "B") -> Dict:
        if not all(c in df.columns for c in [conversion_col, group_col]): raise ValueError("列不存在")
        g1 = df[df[group_col] == group_a][conversion_col].dropna()
        g2 = df[df[group_col] == group_b][conversion_col].dropna()
        if not all(v in [0, 1] for v in g1) or not all(v in [0, 1] for v in g2): raise ValueError("conversion_col必须是0/1二值")
        n1s, n1t = int(g1.sum()), len(g1); n2s, n2t = int(g2.sum()), len(g2)
        if n1t == 0 or n2t == 0: raise ValueError("某组样本为空")
        table = [[n1s, n1t - n1s], [n2s, n2t - n2s]]
        chi2, p_val, dof, expected = stats.chi2_contingency(table)
        r1, r2 = n1s/n1t*100, n2s/n2t*100; lift = (r1 - r2)/r2*100 if r2 != 0 else 0.0
        p_pool = (n1s + n2s) / (n1t + n2t)
        se = np.sqrt(p_pool*(1-p_pool)*(1/n1t + 1/n2t))
        z = (r1/100 - r2/100) / se; p_z = 2 * (1 - stats.norm.cdf(abs(z)))
        return {"group_a_rate_pct": round(r1, 4), "group_b_rate_pct": round(r2, 4),
                "chi2_statistic": round(float(chi2), 4), "p_value": round(float(p_val), 4),
                "z_statistic": round(float(z), 4), "z_p_value": round(float(p_z), 4),
                "significant": float(p_val) < 0.05, "lift_pct": round(float(lift), 2),
                "n_a": n1t, "n_b": n2t,
                "message": f"({"显著" if p_val<0.05 else "不显著"}) A={r1:.2f}% vs B={r2:.2f}%, lift={lift:.1f}%"}

    @staticmethod
    def ab_test_power(df: pd.DataFrame, value_col: str, group_col: str,
                       group_a: str = "A", group_b: str = "B",
                       alpha: float = 0.05, power: float = 0.8) -> Dict:
        g1 = df[df[group_col] == group_a][value_col].dropna().astype(float)
        g2 = df[df[group_col] == group_b][value_col].dropna().astype(float)
        n1, n2 = len(g1), len(g2)
        if n1 < 2 or n2 < 2: raise ValueError("样本量不足")
        m1, m2 = float(g1.mean()), float(g2.mean())
        var_pool = ((n1-1)*float(g1.var()) + (n2-1)*float(g2.var())) / (n1+n2-2)
        se = np.sqrt(var_pool * (1/n1 + 1/n2))
        z_alpha = stats.norm.ppf(1 - alpha/2); z_beta = stats.norm.ppf(power)
        mde = float((z_alpha + z_beta) * se)
        obs_effect = float(abs(m1 - m2)); sufficient = obs_effect >= mde
        return {"n_a": n1, "n_b": n2, "group_a_mean": round(m1, 4), "group_b_mean": round(m2, 4),
                "mde": round(mde, 4), "observed_effect": round(obs_effect, 4), "effect_sufficient": sufficient,
                "msg": f"MDE={mde:.4f}, obs_diff={obs_effect:.4f} (充足)" if sufficient else f"MDE={mde:.4f}, obs_diff={obs_effect:.4f} (不足)"}


class TimeSeries:
    @staticmethod
    def stl_decomposition(df: pd.DataFrame, date_col: str,
                           value_col: str, period: int = 12) -> Dict:
        if not all(c in df.columns for c in [date_col, value_col]): raise ValueError("列不存在")
        sub = df[[date_col, value_col]].copy()
        sub[date_col] = pd.to_datetime(sub[date_col], errors="coerce")
        sub = sub.dropna().sort_values(date_col)
        if len(sub) < period * 2: raise ValueError(f"样本量不足，需要>={period*2}个，当前{len(sub)}")
        try:
            from statsmodels.tsa.seasonal import STL
            series = sub.set_index(date_col)[value_col]
            stl = STL(series, period=period, robust=True); result = stl.fit()
            trend = result.trend; seasonal = result.seasonal; resid = result.resid
        except Exception:
            s = sub.set_index(date_col)[value_col]
            trend = s.rolling(period, center=True, min_periods=1).mean()
            seasonal = s - trend; resid = s - trend - seasonal
        trend_dir = "上升" if trend.iloc[-1] > trend.iloc[0] else "下降"
        return {"trend_direction": trend_dir,
                "trend_range": [round(float(trend.min()), 4), round(float(trend.max()), 4)],
                "seasonal_amplitude": round(float(seasonal.max() - seasonal.min()), 4),
                "residual_std": round(float(resid.std()), 4),
                "message": f"趋势{trend_dir}，季节波动={seasonal.max()-seasonal.min():.2f}"}

    @staticmethod
    def anomaly_detection(df: pd.DataFrame, value_col: str,
                          method: str = "iqr", threshold: float = 3.0) -> Tuple[pd.DataFrame, Dict]:
        if value_col not in df.columns: raise ValueError(f"列不存在: {value_col}")
        data = df.copy(); data[value_col] = pd.to_numeric(data[value_col], errors="coerce")
        data = data.dropna(subset=[value_col])
        if method == "iqr":
            q1, q3 = data[value_col].quantile(0.25), data[value_col].quantile(0.75)
            iqr = q3 - q1
            data["lower_bound"] = q1 - 1.5 * iqr; data["upper_bound"] = q3 + 1.5 * iqr
            data["is_anomaly"] = (data[value_col] < data["lower_bound"]) | (data[value_col] > data["upper_bound"])
        elif method == "zscore":
            z = np.abs(stats.zscore(data[value_col], nan_policy="omit"))
            data["z_score"] = z; data["is_anomaly"] = z > threshold
        else:
            raise ValueError(f"未知方法: {method}，支持 iqr / zscore")
        n_anom = int(data["is_anomaly"].sum())
        return data, {"n_anomalies": n_anom, "anomaly_pct": round(n_anom / len(data) * 100, 2),
                      "anomaly_values": data[data["is_anomaly"]][value_col].tolist()[:10],
                      "message": f"发现{n_anom}个异常值（{n_anom/len(data)*100:.1f}%）"}


class Business:
    @staticmethod
    def boston_matrix(df: pd.DataFrame, product_col: str,
                       market_growth_col: str, market_share_col: str,
                       revenue_col: str) -> pd.DataFrame:
        for c in [product_col, market_growth_col, market_share_col, revenue_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[product_col, market_growth_col, market_share_col, revenue_col]].dropna()
        med_g = sub[market_growth_col].median()
        max_s = sub[market_share_col].max()
        sub["relative_share"] = sub[market_share_col] / max_s
        sub["growth_cat"] = np.where(sub[market_growth_col] >= med_g, "高", "低")
        sub["share_cat"] = np.where(sub["relative_share"] >= 0.5, "高", "低")
        conditions = [(sub["growth_cat"]=="高")&(sub["share_cat"]=="高"),
                       (sub["growth_cat"]=="低")&(sub["share_cat"]=="高"),
                       (sub["growth_cat"]=="高")&(sub["share_cat"]=="低")]
        labels = ["明星", "现金牛", "问题"]
        sub["boston_class"] = np.select(conditions, labels, default="瘦狗")
        return sub

    @staticmethod
    def dupont_roe(df: pd.DataFrame, net_profit_col: str,
                     revenue_col: str, assets_col: str,
                     equity_col: str) -> Dict:
        for c in [net_profit_col, revenue_col, assets_col, equity_col]:
            if c not in df.columns: raise ValueError(f"列不存在: {c}")
        sub = df[[net_profit_col, revenue_col, assets_col, equity_col]].dropna()
        sub["net_margin"] = sub[net_profit_col] / sub[revenue_col]
        sub["asset_turnover"] = sub[revenue_col] / sub[assets_col]
        sub["equity_multiplier"] = sub[assets_col] / sub[equity_col]
        sub["roe"] = sub["net_margin"] * sub["asset_turnover"] * sub["equity_multiplier"]
        diag = "高净利率型" if sub["net_margin"].mean() > 0.1 else "高周转型" if sub["asset_turnover"].mean() > 2 else "高杠杆型"
        return {"roe_components": {"net_margin_pct": round(float(sub["net_margin"].mean())*100, 2),
                                  "asset_turnover": round(float(sub["asset_turnover"].mean()), 4),
                                  "equity_multiplier": round(float(sub["equity_multiplier"].mean()), 4),
                                  "roe": round(float(sub["roe"].mean()), 4)},
                "diagnosis": diag, "message": f"平均ROE={sub['roe'].mean():.2%}"}

    @staticmethod
    def break_even(df: pd.DataFrame, fixed_cost_col: str,
                     variable_cost_col: str, price_col: str) -> Dict:
        for c in [fixed_cost_col, variable_cost_col, price_col]:
            if c not in df.columns: raise ValueError(f"列不存在")
        sub = df[[fixed_cost_col, variable_cost_col, price_col]].dropna()
        unit_var = float(sub[variable_cost_col].mean()); unit_price = float(sub[price_col].mean())
        fixed = float(sub[fixed_cost_col].mean())
        if unit_price <= unit_var: raise ValueError(f"单价({unit_price})必须大于单位可变成本({unit_var})")
        bep_v = fixed / (unit_price - unit_var); bep_r = bep_v * unit_price
        cm = unit_price - unit_var; cm_ratio = cm / unit_price
        return {"bep_volume": round(bep_v, 2), "bep_revenue": round(bep_r, 2),
                "unit_contribution_margin": round(cm, 2), "cm_ratio_pct": round(cm_ratio * 100, 2),
                "fixed_cost": round(fixed, 2),
                "message": f"盈亏平衡：{bep_v:.0f}单位（收入{bep_r:.0f}），边际贡献率={cm_ratio*100:.1f}%"}


class CrossValidation:
    @staticmethod
    def validate_attribution(attr_df: pd.DataFrame) -> Dict:
        if "contribution_pct" not in attr_df.columns: raise ValueError("需要包含 contribution_pct 列")
        total = float(attr_df["contribution_pct"].sum())
        chg = float(attr_df["change"].sum()) if "change" in attr_df.columns else None
        return {"pass": abs(total - 100) < 1.5, "sum_contribution_pct": round(total, 2),
                "total_change": round(chg, 2) if chg is not None else None,
                "valid": abs(total - 100) < 1.5,
                "message": f"贡献率总和={total:.1f}%（{'正常' if abs(total-100)<1.5 else '异常，超过1.5%偏差'}）"}

    @staticmethod
    def validate_clustering(df: pd.DataFrame, cluster_col: str = "cluster",
                              min_cluster_size: int = 10) -> Dict:
        if cluster_col not in df.columns: raise ValueError(f"cluster_col={cluster_col} 不存在")
        sizes = df[cluster_col].value_counts()
        n_clusters = int(sizes.nunique()); min_size = int(sizes.min())
        feat_cols = [c for c in df.columns if c != cluster_col and df[c].dtype in [np.float64, np.int64]]
        sil = None
        if len(feat_cols) >= 2 and n_clusters > 1:
            try:
                scaler = StandardScaler()
                X = scaler.fit_transform(df[feat_cols].dropna())
                labels = df.loc[X.index, cluster_col]
                sil = float(silhouette_score(X, labels))
            except Exception: pass
        return {"pass": min_size >= min_cluster_size, "n_clusters": n_clusters,
                "min_cluster_size": min_size, "silhouette_score": round(sil, 4) if sil is not None else None,
                "cluster_sizes": sizes.to_dict(),
                "message": f"簇数={n_clusters}，最小簇={min_size}（{'正常' if min_size>=min_cluster_size else '不足'}）"}


class ProcessDiagnosis:
    @staticmethod
    def _pearson_r(x, y) -> float:
        n = len(x)
        if n < 3:
            return 0.0
        mx = sum(x) / n
        my = sum(y) / n
        dx = [xi - mx for xi in x]
        dy = [yi - my for yi in y]
        num = sum(a * b for a, b in zip(dx, dy))
        den = (sum(a * a for a in dx) ** 0.5) * (sum(b * b for b in dy) ** 0.5)
        return float(num / den) if den > 0 else 0.0

    @staticmethod
    def _p_value_from_r(r: float, n: int) -> float:
        if n < 4:
            return 1.0
        r_clip = max(min(float(r), 0.999999), -0.999999)
        z = 0.5 * np.log((1.0 + r_clip) / (1.0 - r_clip)) * np.sqrt(max(n - 3, 1))
        return float(math.erfc(abs(float(z)) / np.sqrt(2.0)))

    def process_correlation_analysis(self, main_df, process_df, key_col, main_metric, process_metrics) -> Dict:
        if key_col not in main_df.columns or key_col not in process_df.columns:
            raise ValueError(f"关联键不存在: {key_col}")
        if main_metric not in main_df.columns:
            raise ValueError(f"主指标不存在: {main_metric}")

        miss_metrics = [m for m in process_metrics if m not in process_df.columns]
        if miss_metrics:
            raise ValueError(f"过程指标不存在: {miss_metrics}")

        merged = pd.merge(
            main_df[[key_col, main_metric]],
            process_df[[key_col] + process_metrics],
            on=key_col,
            how="inner"
        )
        res = {}
        for metric in process_metrics:
            sub = merged[[main_metric, metric]].dropna()
            x = sub[metric].astype(float).tolist()
            y = sub[main_metric].astype(float).tolist()
            r = self._pearson_r(x, y)
            p = self._p_value_from_r(r, len(x))
            res[metric] = {
                "correlation": round(float(r), 4),
                "p_value": round(float(p), 6),
                "significant": bool(p < 0.05)
            }
        return res

    def process_decompose_gap(self, entity_data, benchmark_data, metrics) -> Dict:
        out = {}
        abs_gaps = []
        for metric in metrics:
            cur = float(entity_data.get(metric, 0.0))
            base = float(benchmark_data.get(metric, 0.0))
            gap = cur - base
            gap_pct = (gap / base) if base != 0 else 0.0
            out[metric] = {"gap": float(gap), "gap_pct": float(gap_pct), "contribution": 0.0}
            abs_gaps.append(abs(gap))

        total_abs_gap = sum(abs_gaps)
        for metric in metrics:
            gap_abs = abs(out[metric]["gap"])
            out[metric]["contribution"] = round(float(gap_abs / total_abs_gap), 4) if total_abs_gap > 0 else 0.0
            out[metric]["gap"] = round(float(out[metric]["gap"]), 4)
            out[metric]["gap_pct"] = round(float(out[metric]["gap_pct"]), 4)
        return out

    def process_diagnosis(self, main_df, process_df, main_key, process_key,
                          main_metric, process_metrics, target_entity=None) -> Dict:
        if main_key not in main_df.columns or process_key not in process_df.columns:
            raise ValueError(f"关联键不存在: main_key={main_key}, process_key={process_key}")
        if main_metric not in main_df.columns:
            raise ValueError(f"主指标不存在: {main_metric}")
        miss_metrics = [m for m in process_metrics if m not in process_df.columns]
        if miss_metrics:
            raise ValueError(f"过程指标不存在: {miss_metrics}")

        merged = pd.merge(
            main_df[[main_key, main_metric]],
            process_df[[process_key] + process_metrics],
            left_on=main_key,
            right_on=process_key,
            how="inner"
        )
        if target_entity is not None:
            merged = merged[merged[main_key] == target_entity]

        if merged.empty:
            return {
                "entity_diagnosis": [],
                "global_findings": "未找到可诊断数据（关联后为空）。",
                "action_priorities": []
            }

        corr_process_df = process_df if main_key == process_key else process_df.rename(columns={process_key: main_key})
        corr_map = self.process_correlation_analysis(
            main_df=main_df,
            process_df=corr_process_df,
            key_col=main_key,
            main_metric=main_metric,
            process_metrics=process_metrics
        )
        corr_values = {k: float(v.get("correlation", 0.0)) for k, v in corr_map.items()}
        agg_df = merged.groupby(main_key, dropna=False)[[main_metric] + process_metrics].mean(numeric_only=True).reset_index()

        metric_medians = {m: float(agg_df[m].median()) for m in process_metrics if m in agg_df.columns}
        main_mean = float(agg_df[main_metric].mean())
        main_std = float(agg_df[main_metric].std()) if len(agg_df) > 1 else 0.0

        entity_diagnosis = []
        action_priorities = []
        severity_rank = {"high": 3, "medium": 2, "low": 1}

        for _, row in agg_df.iterrows():
            entity = str(row[main_key])
            main_val = float(row[main_metric])
            entity_proc = {m: round(float(row[m]), 4) for m in process_metrics}

            candidate_metric = max(process_metrics, key=lambda m: abs(corr_values.get(m, 0.0))) if process_metrics else None
            candidate_corr = corr_values.get(candidate_metric, 0.0) if candidate_metric else 0.0
            candidate_val = float(row[candidate_metric]) if candidate_metric else 0.0
            candidate_med = metric_medians.get(candidate_metric, candidate_val) if candidate_metric else candidate_val
            main_bad = main_val > main_mean

            if candidate_metric is None or abs(candidate_corr) < 1e-8:
                diag_text = f"{entity}：过程指标与{main_metric}相关性较弱，建议补充样本后复核。"
                direction = "观察"
                severity = "low"
            else:
                if candidate_corr >= 0:
                    if candidate_val > candidate_med:
                        diag_text = f"{entity}：{candidate_metric}偏高且与{main_metric}正相关，疑似推升{main_metric}。"
                        direction = "降低"
                    else:
                        diag_text = f"{entity}：{candidate_metric}偏低且与{main_metric}正相关，当前对{main_metric}压力有限。"
                        direction = "保持"
                else:
                    if candidate_val < candidate_med:
                        diag_text = f"{entity}：{candidate_metric}偏低且与{main_metric}负相关，疑似推升{main_metric}。"
                        direction = "提升"
                    else:
                        diag_text = f"{entity}：{candidate_metric}偏高且与{main_metric}负相关，当前对{main_metric}有缓冲作用。"
                        direction = "保持"

                z = abs(main_val - main_mean) / (main_std + 1e-9)
                if z >= 1.5 and main_bad:
                    severity = "high"
                elif z >= 0.8 and main_bad:
                    severity = "medium"
                else:
                    severity = "low"

            entity_diagnosis.append({
                "entity": entity,
                "main_metric_value": round(main_val, 4),
                "process_metrics": entity_proc,
                "correlation_with_main": {k: round(float(v), 4) for k, v in corr_values.items()},
                "diagnosis": diag_text
            })

            suggestion = (
                f"优先围绕{candidate_metric}制定整改动作并按周复盘。"
                if candidate_metric else "先补齐过程指标数据，再做针对性动作。"
            )
            action_priorities.append({
                "entity": entity,
                "metric": candidate_metric if candidate_metric else "",
                "direction": direction,
                "severity": severity,
                "suggestion": suggestion
            })

        action_priorities = sorted(
            action_priorities,
            key=lambda x: (severity_rank.get(x["severity"], 0), x["entity"]),
            reverse=True
        )

        sorted_corr = sorted(corr_values.items(), key=lambda x: abs(x[1]), reverse=True)
        top_msgs = [f"{m}(r={v:.2f})" for m, v in sorted_corr[:2]]
        global_findings = (
            f"与{main_metric}相关性最高的过程指标：{', '.join(top_msgs)}。"
            if top_msgs else f"未识别到与{main_metric}稳定相关的过程指标。"
        )

        return {
            "entity_diagnosis": entity_diagnosis,
            "global_findings": global_findings,
            "action_priorities": action_priorities
        }
