import pandas as pd
import numpy as np
from scipy import stats
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'Noto Sans CJK TC']
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.unicode_minus'] = False
_FONT_PATH = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'


def _infer_column_type(s):
    if pd.api.types.is_bool_dtype(s):
        return 'boolean'
    if pd.api.types.is_numeric_dtype(s):
        return 'numeric'
    if pd.api.types.is_datetime64_any_dtype(s):
        return 'datetime'

    non_na = s.dropna()
    if non_na.empty:
        return 'categorical'

    # Try datetime inference for object-like columns.
    parsed_dt = pd.to_datetime(non_na, errors='coerce')
    if parsed_dt.notna().mean() >= 0.8:
        return 'datetime'

    nunique = non_na.nunique(dropna=True)
    total = len(non_na)
    avg_len = non_na.astype(str).str.len().mean()

    if nunique <= min(20, max(5, total // 10)):
        return 'categorical'
    if avg_len >= 30:
        return 'text'
    if nunique / max(total, 1) <= 0.5:
        return 'categorical'
    return 'text'


def _detect_datetime_columns(df):
    cols = []
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_datetime64_any_dtype(s):
            cols.append(col)
            continue
        if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
            non_na = s.dropna()
            if len(non_na) == 0:
                continue
            sample = non_na if len(non_na) <= 1000 else non_na.sample(1000, random_state=42)
            parsed = pd.to_datetime(sample, errors='coerce')
            if parsed.notna().mean() >= 0.8:
                cols.append(col)
    return cols


def profile_data(df):
    result = {
        'shape': (int(df.shape[0]), int(df.shape[1])),
        'columns': {},
        'memory_mb': float(df.memory_usage(deep=True).sum() / (1024 ** 2)),
        'duplicate_rows': int(df.duplicated().sum()),
    }

    for col in df.columns:
        s = df[col]
        col_type = _infer_column_type(s)
        col_info = {
            'type': col_type,
            'missing_count': int(s.isna().sum()),
            'missing_pct': float(s.isna().mean()),
            'unique_count': int(s.nunique(dropna=True)),
        }

        if col_type == 'numeric':
            num = pd.to_numeric(s, errors='coerce').dropna()
            if len(num) > 0:
                col_info.update(
                    {
                        'mean': float(num.mean()),
                        'median': float(num.median()),
                        'std': float(num.std(ddof=1)) if len(num) > 1 else 0.0,
                        'min': float(num.min()),
                        'max': float(num.max()),
                        'q1': float(num.quantile(0.25)),
                        'q3': float(num.quantile(0.75)),
                        'skewness': float(num.skew()) if len(num) > 2 else 0.0,
                        'kurtosis': float(num.kurt()) if len(num) > 3 else 0.0,
                    }
                )
            else:
                col_info.update(
                    {
                        'mean': np.nan,
                        'median': np.nan,
                        'std': np.nan,
                        'min': np.nan,
                        'max': np.nan,
                        'q1': np.nan,
                        'q3': np.nan,
                        'skewness': np.nan,
                        'kurtosis': np.nan,
                    }
                )
        elif col_type in ('categorical', 'boolean', 'text'):
            vc = s.astype(str).where(~s.isna(), other=np.nan).dropna().value_counts().head(5)
            col_info['top5'] = [(idx, int(cnt)) for idx, cnt in vc.items()]

        result['columns'][col] = col_info

    return result


def detect_outliers_eda(df, threshold=1.5):
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    outlier_columns = []
    clean_columns = []

    for col in numeric_cols:
        s = pd.to_numeric(df[col], errors='coerce').dropna()
        n = len(s)
        if n == 0:
            clean_columns.append(col)
            continue

        q1 = s.quantile(0.25)
        q3 = s.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            iqr_mask = pd.Series(False, index=s.index)
        else:
            lower = q1 - threshold * iqr
            upper = q3 + threshold * iqr
            iqr_mask = (s < lower) | (s > upper)

        std = s.std(ddof=0)
        if std == 0:
            z_mask = pd.Series(False, index=s.index)
        else:
            zscores = np.abs((s - s.mean()) / std)
            z_mask = zscores > 3

        iqr_outliers = int(iqr_mask.sum())
        z_outliers = int(z_mask.sum())
        iqr_pct = float(iqr_outliers / n)
        z_pct = float(z_outliers / n)
        max_pct = max(iqr_pct, z_pct)

        if max_pct > 0.05:
            severity = 'high'
        elif max_pct > 0.02:
            severity = 'medium'
        else:
            severity = 'low'

        if iqr_outliers > 0 or z_outliers > 0:
            outlier_columns.append(
                {
                    'column': col,
                    'iqr_outliers': iqr_outliers,
                    'iqr_pct': iqr_pct,
                    'zscore_outliers': z_outliers,
                    'zscore_pct': z_pct,
                    'severity': severity,
                }
            )
        else:
            clean_columns.append(col)

    summary = f"{len(outlier_columns)}/{len(numeric_cols)} 列存在异常值"

    return {
        'outlier_columns': outlier_columns,
        'clean_columns': clean_columns,
        'summary': summary,
    }


def suggest_analysis(df, goal=None):
    recommendations = []

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = _detect_datetime_columns(df)
    obj_like = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()

    low_card_group_cols = [
        c
        for c in obj_like
        if df[c].nunique(dropna=True) >= 2 and df[c].nunique(dropna=True) <= max(2, min(50, len(df) // 5 if len(df) > 0 else 2))
    ]

    period_cols = [c for c in df.columns if 'period' in str(c).lower()]
    group_cols = [c for c in df.columns if 'group' in str(c).lower() or c in low_card_group_cols]
    step_cols = [c for c in df.columns if 'step' in str(c).lower()]

    goal_text = (goal or '').lower()

    def _confidence(base, keywords):
        bonus = 0.0
        for kw in keywords:
            if kw in goal_text:
                bonus += 0.08
        return float(min(1.0, base + bonus))

    if datetime_cols and numeric_cols:
        recommendations.append(
            {
                'analysis_type': 'time_series_trend_stl',
                'reason': '检测到时间列和数值列，适合进行趋势/季节性分解与时间序列分析。',
                'required_cols': [datetime_cols[0], numeric_cols[0]],
                'missing_cols': [],
                'confidence': _confidence(0.78, ['trend', 'stl', 'time', 'forecast', '时序', '趋势']),
            }
        )

    if low_card_group_cols and numeric_cols:
        test_type = 'anova' if any(df[c].nunique(dropna=True) > 2 for c in low_card_group_cols) else 'ttest'
        recommendations.append(
            {
                'analysis_type': test_type,
                'reason': '检测到分组列和数值列，可比较组间均值差异。',
                'required_cols': [low_card_group_cols[0], numeric_cols[0]],
                'missing_cols': [],
                'confidence': _confidence(0.75, ['ttest', 'anova', 'group', 'experiment', '差异', '显著']),
            }
        )

    if len(numeric_cols) >= 2:
        recommendations.append(
            {
                'analysis_type': 'correlation_regression',
                'reason': '存在多个数值列，适合相关性分析与回归建模。',
                'required_cols': numeric_cols[:2],
                'missing_cols': [],
                'confidence': _confidence(0.8, ['correlation', 'regression', '关系', '相关', '回归']),
            }
        )

    if period_cols and group_cols and numeric_cols:
        recommendations.append(
            {
                'analysis_type': 'did',
                'reason': '检测到 period 列与 group 列，具备双重差分（DID）分析的典型结构。',
                'required_cols': [period_cols[0], group_cols[0], numeric_cols[0]],
                'missing_cols': [],
                'confidence': _confidence(0.82, ['did', 'policy', 'treatment', 'intervention', '双重差分']),
            }
        )

    funnel_added = False
    for c in step_cols:
        if c in numeric_cols:
            s = pd.to_numeric(df[c], errors='coerce').dropna()
            if len(s) >= 2:
                diffs = np.diff(s.values)
                if len(diffs) > 0 and (diffs <= 0).mean() >= 0.7:
                    recommendations.append(
                        {
                            'analysis_type': 'funnel',
                            'reason': '检测到 step 递减数值特征，适合漏斗分析。',
                            'required_cols': [c],
                            'missing_cols': [],
                            'confidence': _confidence(0.76, ['funnel', 'conversion', 'dropoff', '漏斗', '转化']),
                        }
                    )
                    funnel_added = True
                    break
    if not funnel_added and step_cols and not numeric_cols:
        recommendations.append(
            {
                'analysis_type': 'funnel',
                'reason': '检测到 step 列，但缺少可量化的数值步骤指标。',
                'required_cols': [step_cols[0]],
                'missing_cols': ['numeric_step_value'],
                'confidence': _confidence(0.45, ['funnel', 'conversion', '漏斗']),
            }
        )

    if not recommendations:
        recommendations.append(
            {
                'analysis_type': 'descriptive_summary',
                'reason': '未检测到明确的高级分析结构，建议先进行描述统计与可视化探索。',
                'required_cols': [],
                'missing_cols': [],
                'confidence': _confidence(0.5, ['overview', 'summary', '描述']),
            }
        )

    recommendations = sorted(recommendations, key=lambda x: x['confidence'], reverse=True)
    return recommendations


def check_data_quality(df):
    total_cells = max(df.shape[0] * df.shape[1], 1)

    missing_rate = float(df.isna().sum().sum() / total_cells)
    completeness_score = float(max(0.0, 100.0 * (1.0 - missing_rate)))

    if len(df) == 0:
        dup_rate = 0.0
    else:
        dup_rate = float(df.duplicated().mean())
    uniqueness_score = float(max(0.0, 100.0 * (1.0 - dup_rate)))

    mixed_ratio_list = []
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
            non_na = s.dropna()
            if len(non_na) == 0:
                mixed_ratio_list.append(0.0)
                continue
            type_tokens = non_na.map(lambda x: type(x).__name__).value_counts(normalize=True)
            mixed_ratio = 1.0 - float(type_tokens.iloc[0])
            mixed_ratio_list.append(mixed_ratio)
    avg_mixed = float(np.mean(mixed_ratio_list)) if mixed_ratio_list else 0.0
    consistency_score = float(max(0.0, 100.0 * (1.0 - avg_mixed)))

    datetime_cols = _detect_datetime_columns(df)
    if not datetime_cols:
        timeliness_score = 70.0
        timeliness_detail = '未检测到日期列，时效性按中性分处理。'
    else:
        spans = []
        future_ratios = []
        for col in datetime_cols:
            parsed = pd.to_datetime(df[col], errors='coerce').dropna()
            if len(parsed) == 0:
                continue
            span_days = (parsed.max() - parsed.min()).days
            spans.append(max(span_days, 0))
            future_ratios.append(float((parsed > pd.Timestamp.now()).mean()))

        if spans:
            avg_span = float(np.mean(spans))
            avg_future = float(np.mean(future_ratios)) if future_ratios else 0.0
            span_score = min(100.0, avg_span / 365.0 * 100.0)
            future_penalty = min(40.0, avg_future * 100.0)
            timeliness_score = float(max(0.0, span_score - future_penalty))
            timeliness_detail = f'日期列平均跨度 {avg_span:.1f} 天，未来日期占比 {avg_future:.2%}。'
        else:
            timeliness_score = 60.0
            timeliness_detail = '日期列无法有效解析，时效性得分偏低。'

    total_score = float(
        0.35 * completeness_score
        + 0.25 * uniqueness_score
        + 0.2 * consistency_score
        + 0.2 * timeliness_score
    )

    if total_score >= 90:
        grade = 'A'
    elif total_score >= 80:
        grade = 'B'
    elif total_score >= 70:
        grade = 'C'
    elif total_score >= 60:
        grade = 'D'
    else:
        grade = 'F'

    suggestions = []
    if missing_rate > 0.1:
        suggestions.append('缺失率较高，建议优先处理缺失值并评估缺失机制。')
    if dup_rate > 0.05:
        suggestions.append('重复记录较多，建议增加主键校验并去重。')
    if avg_mixed > 0.1:
        suggestions.append('存在类型混合列，建议统一字段类型和取值规范。')
    if datetime_cols and timeliness_score < 60:
        suggestions.append('日期字段时效性较弱，建议检查时间范围与未来日期异常。')
    if not suggestions:
        suggestions.append('数据质量整体良好，建议进入建模或深入分析阶段。')

    return {
        'total_score': total_score,
        'completeness': {
            'score': completeness_score,
            'detail': f'整体缺失率 {missing_rate:.2%}。',
        },
        'uniqueness': {
            'score': uniqueness_score,
            'detail': f'重复率 {dup_rate:.2%}。',
        },
        'consistency': {
            'score': consistency_score,
            'detail': f'对象列平均类型混合度 {avg_mixed:.2%}。',
        },
        'timeliness': {
            'score': timeliness_score,
            'detail': timeliness_detail,
        },
        'grade': grade,
        'suggestions': suggestions,
    }


def auto_clean(df, strategy='medium'):
    cleaned = df.copy()
    log = {
        'strategy': strategy,
        'actions': [],
        'dropped_columns': [],
        'filled_columns': {},
        'datetime_converted': [],
        'encoded_columns': [],
        'standardized_columns': [],
        'dropped_duplicates': 0,
    }

    if strategy not in ('light', 'medium', 'aggressive'):
        raise ValueError("strategy must be one of: 'light', 'medium', 'aggressive'")

    if strategy == 'light':
        before = len(cleaned)
        cleaned = cleaned.dropna(how='all')
        removed = before - len(cleaned)
        log['actions'].append('drop_all_null_rows')
        log['removed_all_null_rows'] = int(removed)
        return cleaned, log

    null_col_ratio = cleaned.isna().mean()
    drop_cols = null_col_ratio[null_col_ratio > 0.5].index.tolist()
    if drop_cols:
        cleaned = cleaned.drop(columns=drop_cols)
        log['actions'].append('drop_high_missing_columns')
        log['dropped_columns'] = drop_cols

    datetime_candidates = _detect_datetime_columns(cleaned)
    for col in datetime_candidates:
        parsed = pd.to_datetime(cleaned[col], errors='coerce')
        if parsed.notna().sum() > 0:
            cleaned[col] = parsed
            log['datetime_converted'].append(col)
    if log['datetime_converted']:
        log['actions'].append('convert_datetime_columns')

    for col in cleaned.columns:
        s = cleaned[col]
        if s.isna().sum() == 0:
            continue

        if pd.api.types.is_numeric_dtype(s):
            med = s.median()
            fill_value = 0.0 if pd.isna(med) else med
            cleaned[col] = s.fillna(fill_value)
            log['filled_columns'][col] = {'method': 'median', 'value': float(fill_value)}
        else:
            mode = s.mode(dropna=True)
            if len(mode) > 0:
                fill_value = mode.iloc[0]
            else:
                fill_value = 'UNKNOWN'
            cleaned[col] = s.fillna(fill_value)
            log['filled_columns'][col] = {'method': 'mode', 'value': str(fill_value)}

    if log['filled_columns']:
        log['actions'].append('fill_missing_values')

    before_dup = len(cleaned)
    cleaned = cleaned.drop_duplicates()
    dropped_dup = before_dup - len(cleaned)
    log['dropped_duplicates'] = int(dropped_dup)
    if dropped_dup > 0:
        log['actions'].append('drop_duplicates')

    if strategy == 'aggressive':
        obj_cols = cleaned.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()
        for col in obj_cols:
            cleaned[col] = cleaned[col].astype('category').cat.codes
            log['encoded_columns'].append(col)
        if log['encoded_columns']:
            log['actions'].append('encode_categorical_columns')

        num_cols = cleaned.select_dtypes(include=[np.number]).columns.tolist()
        for col in num_cols:
            std = cleaned[col].std(ddof=0)
            if std is None or std == 0 or pd.isna(std):
                continue
            mean = cleaned[col].mean()
            cleaned[col] = (cleaned[col] - mean) / std
            log['standardized_columns'].append(col)
        if log['standardized_columns']:
            log['actions'].append('standardize_numeric_columns')

    return cleaned, log


def correlation_matrix(df, method='pearson', plot=True, save_path=None):
    valid_methods = {'pearson', 'spearman', 'kendall'}
    if method not in valid_methods:
        raise ValueError("method must be one of: 'pearson', 'spearman', 'kendall'")

    numeric_df = df.select_dtypes(include=[np.number])
    corr_df = numeric_df.corr(method=method)

    output_path = save_path if save_path is not None else f'correlation_matrix_{method}.png'

    if plot:
        if corr_df.shape[0] == 0:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.text(0.5, 0.5, '无可用数值列', ha='center', va='center', fontsize=12)
            ax.axis('off')
            fig.tight_layout()
            fig.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close(fig)
        else:
            n = corr_df.shape[0]
            fig_size = max(6, min(16, n * 0.8))
            fig, ax = plt.subplots(figsize=(fig_size, fig_size))
            v = corr_df.values
            im = ax.imshow(v, cmap='coolwarm', vmin=-1, vmax=1)

            ax.set_xticks(np.arange(n))
            ax.set_yticks(np.arange(n))
            ax.set_xticklabels(corr_df.columns, rotation=45, ha='right')
            ax.set_yticklabels(corr_df.index)
            ax.set_title(f'相关系数矩阵 ({method})')

            for i in range(n):
                for j in range(n):
                    val = v[i, j]
                    txt_color = 'white' if abs(val) >= 0.5 else 'black'
                    ax.text(j, i, f'{val:.2f}', ha='center', va='center', color=txt_color, fontsize=8)

            cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar.ax.set_ylabel('相关系数', rotation=90)
            fig.tight_layout()

            try:
                fp = matplotlib.font_manager.FontProperties(fname=_FONT_PATH)
                for label in ax.get_xticklabels() + ax.get_yticklabels():
                    label.set_fontproperties(fp)
                ax.title.set_fontproperties(fp)
                cbar.ax.yaxis.label.set_fontproperties(fp)
            except Exception:
                pass

            fig.savefig(output_path, dpi=180, bbox_inches='tight')
            plt.close(fig)

    return corr_df, output_path


def distribution_analysis(df, cols=None):
    if cols is None:
        cols = df.select_dtypes(include=[np.number]).columns.tolist()[:20]
    else:
        cols = [c for c in cols if c in df.columns]

    results = {}

    for col in cols:
        s = pd.to_numeric(df[col], errors='coerce').dropna()
        n = len(s)
        if n < 3:
            results[col] = {
                'n': int(n),
                'test': 'insufficient',
                'statistic': np.nan,
                'p_value': np.nan,
                'normal': False,
                'skewness': np.nan,
                'kurtosis': np.nan,
                'distribution_type': 'insufficient_data',
            }
            continue

        skewness = float(stats.skew(s, bias=False)) if n > 2 else 0.0
        kurtosis = float(stats.kurtosis(s, fisher=True, bias=False)) if n > 3 else 0.0

        if n < 5000:
            test_name = 'shapiro'
            sample = s if n <= 5000 else s.sample(5000, random_state=42)
            stat, p = stats.shapiro(sample)
        else:
            test_name = 'dagostino'
            stat, p = stats.normaltest(s)

        normal = bool(p >= 0.05)

        if normal:
            dist_type = 'normal'
        else:
            if skewness > 0.5:
                dist_type = 'right_skewed'
            elif skewness < -0.5:
                dist_type = 'left_skewed'
            elif kurtosis > 1:
                dist_type = 'heavy_tailed'
            elif kurtosis < -1:
                dist_type = 'light_tailed'
            else:
                dist_type = 'non_normal'

        results[col] = {
            'n': int(n),
            'test': test_name,
            'statistic': float(stat),
            'p_value': float(p),
            'normal': normal,
            'skewness': skewness,
            'kurtosis': kurtosis,
            'distribution_type': dist_type,
        }

    return results


def segment_overview(df, segment_col, value_cols=None):
    if segment_col not in df.columns:
        raise ValueError(f'segment_col not found: {segment_col}')

    if value_cols is None:
        value_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    else:
        value_cols = [c for c in value_cols if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]

    group = df.groupby(segment_col, dropna=False)

    if value_cols:
        agg_df = group[value_cols].agg(['count', 'mean', 'median', 'std', 'min', 'max'])
    else:
        seg_counts = group.size().rename('count')
        agg_df = seg_counts.to_frame()
        agg_df.columns = pd.MultiIndex.from_tuples([('segment', 'count')])

    total = len(df)
    segment_counts = group.size().astype(float)
    share = (segment_counts / total) if total > 0 else segment_counts

    share_col = pd.DataFrame({('segment', 'share'): share})
    result = agg_df.join(share_col, how='left')

    if isinstance(result.columns, pd.MultiIndex):
        share_position = [c for c in result.columns if c == ('segment', 'share')]
        if share_position:
            cols = [c for c in result.columns if c != ('segment', 'share')] + [('segment', 'share')]
            result = result[cols]
    else:
        result.columns = pd.MultiIndex.from_tuples([(str(c), '') for c in result.columns])

    return result


__all__ = [
    'profile_data',
    'detect_outliers_eda',
    'suggest_analysis',
    'check_data_quality',
    'auto_clean',
    'correlation_matrix',
    'distribution_analysis',
    'segment_overview',
]
