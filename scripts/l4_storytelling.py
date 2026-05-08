#!/usr/bin/env python3
"""
L4 数据叙事 - 自动可视化与洞察生成
对标字节3-1/阿里P8数据科学家输出标准
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from typing import Dict, List, Optional, Union
import os

# 中文字体配置
NOTO_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if os.path.exists(NOTO_FONT):
    plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False


class Storytelling:
    """数据叙事引擎"""
    
    def __init__(self, output_dir: str = './output'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.font_prop = fm.FontProperties(fname=NOTO_FONT) if os.path.exists(NOTO_FONT) else None
    
    # ============================================================
    # 可视化方法
    # ============================================================
    
    def plot_attribution(self, 
                         attribution_df: pd.DataFrame,
                         title: str = "归因分析结果",
                         top_n: int = 10,
                         save_path: str = None) -> str:
        """
        归因结果可视化（水平条形图）
        
        参数:
            attribution_df: 归因结果，包含[group_col, change, contribution_pct]
            title: 图表标题
            top_n: 显示前N个贡献者
            save_path: 保存路径
        
        返回:
            图片保存路径
        """
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # 左图：贡献量
        df_sorted = attribution_df.head(top_n)
        colors = ['#EF4444' if x < 0 else '#10B981' for x in df_sorted['change']]

        axes[0].barh(range(len(df_sorted)), df_sorted['change'], color=colors)
        axes[0].set_yticks(range(len(df_sorted)))
        axes[0].set_yticklabels(df_sorted.iloc[:, 0], fontproperties=self.font_prop)
        axes[0].set_xlabel('贡献量', fontproperties=self.font_prop)
        axes[0].set_title('贡献量排序', fontproperties=self.font_prop, fontsize=12, fontweight='bold')
        axes[0].axvline(x=0, color='gray', linestyle='--', alpha=0.5)
        axes[0].grid(axis='x', alpha=0.3)
        
        # 右图：贡献率
        colors_pct = ['#EF4444' if x < 0 else '#10B981' for x in df_sorted['contribution_pct']]
        bars = axes[1].barh(range(len(df_sorted)), df_sorted['contribution_pct'], color=colors_pct)
        axes[1].set_yticks(range(len(df_sorted)))
        axes[1].set_yticklabels(df_sorted.iloc[:, 0], fontproperties=self.font_prop)
        axes[1].set_xlabel('贡献率 (%)', fontproperties=self.font_prop)
        axes[1].set_title('贡献率占比', fontproperties=self.font_prop, fontsize=12, fontweight='bold')
        axes[1].axvline(x=0, color='gray', linestyle='--', alpha=0.5)
        axes[1].grid(axis='x', alpha=0.3)
        
        # 添加数值标签
        for i, (bar, val) in enumerate(zip(bars, df_sorted['contribution_pct'])):
            axes[1].text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                        f'{val:.1f}%', va='center', fontsize=9)
        
        fig.suptitle(title, fontproperties=self.font_prop, fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'attribution_result.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return save_path
    
    def plot_did(self,
                 did_result: Dict,
                 title: str = "DID双重差分结果",
                 save_path: str = None) -> str:
        """
        DID结果可视化（平行趋势图）
        """
        means = did_result.get('means', {})
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        periods = ['pre', 'post']
        # 兼容 L3 两种命名：treat_pre / treatment_pre
        treatment_vals = [means.get('treatment_pre', means.get('treat_pre', 0)),
                          means.get('treatment_post', means.get('treat_post', 0))]
        control_vals = [means.get('control_pre', 0), means.get('control_post', 0)]
        
        # 绘制线条
        ax.plot(periods, treatment_vals, 'o-', label='处理组', color='#3B82F6', linewidth=2, markersize=10)
        ax.plot(periods, control_vals, 's-', label='对照组', color='#94A3B8', linewidth=2, markersize=10)
        
        # 绘制反事实（虚线）
        counterfactual = treatment_vals[0] + (control_vals[1] - control_vals[0])
        ax.plot(['post'], [counterfactual], 'o', color='#3B82F6', alpha=0.3, markersize=10)
        ax.axhline(y=counterfactual, color='#3B82F6', linestyle='--', alpha=0.3, xmin=0.5)
        
        # 标注DID效果
        ax.annotate('', xy=('post', means['treatment_post']), xytext=('post', counterfactual),
                   arrowprops=dict(arrowstyle='<->', color='#EF4444', lw=2))
        ax.text(1.1, (means['treatment_post'] + counterfactual) / 2,
               f'DID={did_result["did_estimate"]:.1f}',
               fontsize=11, color='#EF4444', fontproperties=self.font_prop)
        
        ax.set_xlabel('时期', fontproperties=self.font_prop)
        ax.set_ylabel('结果变量', fontproperties=self.font_prop)
        ax.set_title(title, fontproperties=self.font_prop, fontsize=14, fontweight='bold')
        ax.legend(prop=self.font_prop)
        ax.grid(alpha=0.3)
        
        # 添加统计信息（兼容 parallel_trend 和 parallel_trend_test 两种命名）
        pt = did_result.get('parallel_trend_test', did_result.get('parallel_trend', {}))
        p_val = pt.get('p_value', pt.get('p', 0))
        pt_pass = pt.get('pass', False)
        info_text = f"平行趋势检验: p={p_val:.3f} ({'✓成立' if pt_pass else '✗不成立'})"
        ax.text(0.02, 0.98, info_text, transform=ax.transAxes, fontsize=10,
               verticalalignment='top', fontproperties=self.font_prop,
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'did_result.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return save_path
    
    def plot_clustering(self,
                        cluster_summary: Dict,
                        feature_cols: List[str],
                        title: str = "用户分群结果",
                        save_path: str = None) -> str:
        """
        聚类结果可视化（雷达图）
        """
        n_clusters = len(cluster_summary)
        
        # 准备数据
        angles = np.linspace(0, 2 * np.pi, len(feature_cols), endpoint=False).tolist()
        angles += angles[:1]  # 闭合
        
        fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(polar=True))
        
        colors = plt.cm.Set2(np.linspace(0, 1, n_clusters))
        
        for i, (cluster_id, data) in enumerate(cluster_summary.items()):
            values = [data.get(f, 0) for f in feature_cols]
            # 标准化到0-1
            max_val = max(abs(v) for v in values) if max(abs(v) for v in values) > 0 else 1
            values_norm = [v / max_val for v in values]
            values_norm += values_norm[:1]
            
            ax.plot(angles, values_norm, 'o-', linewidth=2, label=f'簇{cluster_id} ({data.get("count", 0)}人)', color=colors[i])
            ax.fill(angles, values_norm, alpha=0.1, color=colors[i])
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(feature_cols, fontproperties=self.font_prop)
        ax.set_title(title, fontproperties=self.font_prop, fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0), prop=self.font_prop)
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'clustering_result.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return save_path
    
    def plot_pareto(self,
                    pareto_df: pd.DataFrame,
                    value_col: str,
                    category_col: str,
                    title: str = "帕累托分析（ABC分类）",
                    save_path: str = None) -> str:
        """
        帕累托图（双轴：柱状图+累计曲线）
        """
        fig, ax1 = plt.subplots(figsize=(12, 6))
        
        x = range(len(pareto_df))
        
        # 柱状图
        colors = {'A': '#10B981', 'B': '#F59E0B', 'C': '#94A3B8'}
        bar_colors = [colors.get(c, '#94A3B8') for c in pareto_df['abc_class']]
        ax1.bar(x, pareto_df[value_col], color=bar_colors, alpha=0.8)
        ax1.set_xlabel(category_col, fontproperties=self.font_prop)
        ax1.set_ylabel('数值', fontproperties=self.font_prop)
        
        # 累计曲线
        ax2 = ax1.twinx()
        ax2.plot(x, pareto_df['cumsum_pct'], 'r-o', linewidth=2, markersize=4)
        ax2.axhline(y=80, color='red', linestyle='--', alpha=0.5)
        ax2.set_ylabel('累计占比 (%)', fontproperties=self.font_prop, color='red')
        ax2.tick_params(axis='y', labelcolor='red')
        
        # 设置x轴标签
        ax1.set_xticks(x)
        ax1.set_xticklabels(pareto_df[category_col], rotation=45, ha='right', fontproperties=self.font_prop)
        
        ax1.set_title(title, fontproperties=self.font_prop, fontsize=14, fontweight='bold')
        
        # 图例
        from matplotlib.patches import Patch
        legend_elements = [Patch(facecolor=colors['A'], label='A类（核心）'),
                          Patch(facecolor=colors['B'], label='B类（次要）'),
                          Patch(facecolor=colors['C'], label='C类（长尾）')]
        ax1.legend(handles=legend_elements, loc='upper right', prop=self.font_prop)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'pareto_result.png')
        plt.savefig(save_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return save_path
    
    # ============================================================
    # 洞察生成方法
    # ============================================================
    
    def generate_insight_attribution(self, attribution_df: pd.DataFrame) -> Dict:
        """
        归因分析洞察生成
        
        返回:
            结构化洞察报告
        """
        total_change = attribution_df['change'].sum()
        top_negative = attribution_df.nsmallest(3, 'change').iloc[0]
        top_positive = attribution_df.nlargest(3, 'change').iloc[0]

        # 核心结论
        if total_change < 0:
            main_driver = top_negative.iloc[0]
            main_driver_contribution = abs(top_negative['contribution_pct'])
            direction = "下降"
            action = f"重点排查{main_driver}的问题，其贡献了{main_driver_contribution:.1f}%的下降"
        else:
            main_driver = top_positive.iloc[0]
            main_driver_contribution = abs(top_positive['contribution_pct'])
            direction = "增长"
            action = f"{main_driver}是主要增长点，贡献了{main_driver_contribution:.1f}%的提升"

        # 智能格式化：绝对值>100用{,.0f}，<0.01用科学计数，否则保留合理小数位
        def _fmt(v):
            av = abs(v)
            if av == 0: return "0"
            if av >= 100: return f"{av:,.0f}"
            if av >= 1: return f"{av:,.2f}"
            if av >= 0.001: return f"{av:.4f}"
            return f"{av:.2e}"

        tc_str = _fmt(total_change)

        return {
            'core_conclusion': f"整体变化{direction}{tc_str}，主要驱动因素是{main_driver}",
            'main_driver': main_driver,
            'main_driver_contribution': f"{main_driver_contribution:.1f}%",
            'top_negative_contributors': attribution_df.nsmallest(3, 'change').iloc[:, 0].tolist(),
            'top_positive_contributors': attribution_df.nlargest(3, 'change').iloc[:, 0].tolist(),
            'action_suggestion': action,
            'full_insight': f"""
【归因洞察】

整体变化：{direction}{tc_str}

主要驱动因素：{main_driver}（贡献率{main_driver_contribution:.1f}%）

负面贡献TOP3：
{', '.join(attribution_df.nsmallest(3, 'change').iloc[:, 0].tolist())}

正面贡献TOP3：
{', '.join(attribution_df.nlargest(3, 'change').iloc[:, 0].tolist())}

行动建议：{action}
"""
        }
    
    def generate_insight_did(self, did_result: Dict) -> Dict:
        """
        DID因果推断洞察生成
        """
        did = did_result.get('did_estimate', 0)
        pt = did_result.get('parallel_trend_test', did_result.get('parallel_trend', {}))
        parallel_pass = pt.get('pass', False)
        
        if did > 0:
            effect_direction = "正向效果"
            action = "建议继续推广或优化"
        elif did < 0:
            effect_direction = "负向效果"
            action = "建议停止或调整策略"
        else:
            effect_direction = "无显著效果"
            action = "建议重新评估方案"
        
        confidence = "高" if parallel_pass else "中（平行趋势假设存疑）"
        
        return {
            'core_conclusion': f"干预的净效果为{did:.2f}，属于{effect_direction}",
            'effect_size': did,
            'effect_direction': effect_direction,
            'confidence': confidence,
            'parallel_trend_pass': parallel_pass,
            'action_suggestion': action,
            'full_insight': f"""
【因果推断洞察】

净效果：{did:.2f}（{effect_direction}）

置信度：{confidence}

平行趋势检验：{'✓ 通过' if parallel_pass else '✗ 未通过'}

对照组变化：{did_result.get('control_diff', 'N/A')}（自然趋势）
处理组变化：{did_result.get('treatment_diff', 'N/A')}（含干预效果）

行动建议：{action}
"""
        }
    
    def generate_insight_clustering(self, 
                                    cluster_summary: Dict,
                                    feature_cols: List[str]) -> Dict:
        """
        聚类分群洞察生成
        """
        insights = {}
        cluster_profiles = {}
        
        for cluster_id, data in cluster_summary.items():
            # 判断用户类型
            avg_values = {f: data.get(f, 0) for f in feature_cols}
            
            # 简单规则判断（可根据业务调整）
            recency = avg_values.get('recency', avg_values.get('最近购买天数', 0))
            frequency = avg_values.get('frequency', avg_values.get('购买频次', 0))
            monetary = avg_values.get('monetary', avg_values.get('消费金额', 0))
            
            if recency < 30 and frequency > 5 and monetary > 200:
                label = "高价值核心用户"
                strategy = "重点维护，提供VIP服务"
            elif recency < 30 and frequency > 3:
                label = "活跃普通用户"
                strategy = "提升客单价，推荐高价值商品"
            elif recency > 60:
                label = "流失风险用户"
                strategy = "召回激活，提供优惠券"
            else:
                label = "潜力用户"
                strategy = "提升活跃度，培养购买习惯"
            
            cluster_profiles[cluster_id] = {
                'label': label,
                'size': data.get('count', 0),
                'pct': data.get('pct', 0),
                'avg_values': avg_values,
                'strategy': strategy
            }
        
        # 找出最大簇和最小簇
        max_cluster = max(cluster_profiles.items(), key=lambda x: x[1]['size'])
        
        insights = {
            'cluster_profiles': cluster_profiles,
            'dominant_cluster': max_cluster[0],
            'dominant_label': max_cluster[1]['label'],
            'dominant_pct': max_cluster[1]['pct'],
            'full_insight': self._format_clustering_insight(cluster_profiles)
        }
        
        return insights
    
    def _format_clustering_insight(self, profiles: Dict) -> str:
        """格式化聚类洞察文本"""
        lines = ["【用户分群洞察】\n"]
        
        for cluster_id, data in profiles.items():
            lines.append(f"簇{cluster_id}：{data['label']}")
            lines.append(f"  规模：{data['size']}人 ({data['pct']}%)")
            lines.append(f"  策略：{data['strategy']}\n")
        
        return '\n'.join(lines)
    
    # ============================================================
    # 综合报告生成
    # ============================================================
    
    def generate_report(self,
                        analysis_type: str,
                        result: Dict,
                        df: pd.DataFrame = None,
                        save_dir: str = None) -> Dict:
        """
        生成综合分析报告
        
        参数:
            analysis_type: 分析类型 ('attribution', 'did', 'clustering', 'pareto')
            result: 分析结果
            save_dir: 保存目录
        
        返回:
            报告信息（含图表路径和洞察文本）
        """
        if save_dir is None:
            save_dir = self.output_dir
        
        report = {
            'analysis_type': analysis_type,
            'charts': [],
            'insight': None
        }
        
        if analysis_type == 'attribution':
            # 修复bug：result可能是{'data': DataFrame, ...}，需要提取data字段
            attribution_df = result.get('data', result) if isinstance(result, dict) else result
            chart_path = self.plot_attribution(attribution_df, save_path=os.path.join(save_dir, 'attribution.png'))
            insight = self.generate_insight_attribution(attribution_df)
            report['charts'].append(chart_path)
            report['insight'] = insight
            
        elif analysis_type == 'did':
            chart_path = self.plot_did(result, save_path=os.path.join(save_dir, 'did.png'))
            insight = self.generate_insight_did(result)
            report['charts'].append(chart_path)
            report['insight'] = insight
            
        elif analysis_type == 'clustering':
            # 兼容多种返回结构
            summary = result.get('summary', result.get('data', result))
            feature_cols = result.get('feature_cols', [])
            if not feature_cols and isinstance(summary, dict):
                # 从第一个簇的数据中提取特征列名
                first_cluster = next(iter(summary.values()), {})
                feature_cols = [k for k in first_cluster.keys() if k not in ('count', 'pct')]
            if isinstance(summary, dict) and summary:
                chart_path = self.plot_clustering(summary, feature_cols,
                                                 save_path=os.path.join(save_dir, 'clustering.png'))
                insight = self.generate_insight_clustering(summary, feature_cols)
                report['charts'].append(chart_path)
                report['insight'] = insight
            else:
                report['insight'] = {'message': '聚类结果格式不支持自动可视化'}
            
        elif analysis_type == 'pareto':
            # 兼容：result 可能是 DataFrame 或 dict
            pareto_df = result.get('df', result.get('data', result))
            if isinstance(pareto_df, dict):
                report['insight'] = {'message': '帕累托结果需要 DataFrame 格式'}
            else:
                value_col = result.get('value_col', pareto_df.columns[1] if len(pareto_df.columns) > 1 else 'value')
                category_col = result.get('category_col', pareto_df.columns[0])
                chart_path = self.plot_pareto(pareto_df, value_col, category_col,
                                             save_path=os.path.join(save_dir, 'pareto.png'))
                report['charts'].append(chart_path)
                a_class = pareto_df[pareto_df['abc_class'] == 'A']
                a_pct = len(a_class) / len(pareto_df) * 100 if len(pareto_df) > 0 else 0
                a_val = a_class[value_col].sum() / pareto_df[value_col].sum() * 100 if pareto_df[value_col].sum() > 0 else 0
                report['insight'] = {'message': f"A类占比{a_pct:.1f}%，贡献{a_val:.1f}%价值"}
        
        return report

    # ============================================================
    # SVG可视化方法 (v1.9)
    # ============================================================

    def svg_line_chart(self, data, x_col, y_col, title="趋势图", width=800, height=400) -> str:
        """生成纯SVG折线图"""
        font_family = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif'
        palette = ['#3B82F6', '#10B981', '#EF4444', '#F59E0B', '#8B5CF6']

        def esc(v):
            return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        x_values = []
        series_map = {}

        if hasattr(data, 'columns'):
            x_values = list(data[x_col])
            series_map[str(y_col)] = list(data[y_col])
        elif isinstance(data, dict):
            x_values = list(data.get(x_col, []))
            for k, vals in data.items():
                if k == x_col:
                    continue
                if isinstance(vals, list):
                    numeric_vals = []
                    ok = True
                    for v in vals:
                        try:
                            numeric_vals.append(float(v))
                        except (TypeError, ValueError):
                            ok = False
                            break
                    if ok:
                        series_map[str(k)] = numeric_vals
            if not series_map and y_col in data and isinstance(data[y_col], list):
                series_map[str(y_col)] = [float(v) for v in data[y_col]]

        if not x_values and series_map:
            first_key = next(iter(series_map.keys()))
            x_values = list(range(1, len(series_map[first_key]) + 1))

        if not x_values or not series_map:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        min_len = len(x_values)
        for vals in series_map.values():
            min_len = min(min_len, len(vals))
        x_values = x_values[:min_len]
        for k in list(series_map.keys()):
            series_map[k] = series_map[k][:min_len]

        all_y = []
        for vals in series_map.values():
            all_y.extend(vals)
        y_min = min(all_y) if all_y else 0.0
        y_max = max(all_y) if all_y else 1.0
        if y_max == y_min:
            y_max = y_min + 1.0
        y_pad = (y_max - y_min) * 0.1
        y_min -= y_pad
        y_max += y_pad

        margin_left, margin_right, margin_top, margin_bottom = 70, 180, 50, 55
        plot_w = max(10, width - margin_left - margin_right)
        plot_h = max(10, height - margin_top - margin_bottom)

        def y_to_px(v):
            return margin_top + (y_max - float(v)) * plot_h / (y_max - y_min)

        def x_to_px(i):
            if min_len <= 1:
                return margin_left + plot_w / 2
            return margin_left + i * plot_w / (min_len - 1)

        svg = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>',
            f'<text x="{width/2}" y="28" text-anchor="middle" font-size="18" font-weight="700" '
            f'font-family=\'{font_family}\' fill="#111827">{esc(title)}</text>'
        ]

        tick_count = 5
        for i in range(tick_count + 1):
            y_val = y_min + (y_max - y_min) * i / tick_count
            y_px = y_to_px(y_val)
            svg.append(f'<line x1="{margin_left}" y1="{y_px:.2f}" x2="{margin_left + plot_w}" y2="{y_px:.2f}" stroke="#E5E7EB" stroke-width="1"/>')
            svg.append(f'<text x="{margin_left - 10}" y="{y_px + 4:.2f}" text-anchor="end" font-size="11" '
                       f'font-family=\'{font_family}\' fill="#4B5563">{y_val:.2f}</text>')

        svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_h}" stroke="#9CA3AF" stroke-width="1.2"/>')
        svg.append(f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" y2="{margin_top + plot_h}" stroke="#9CA3AF" stroke-width="1.2"/>')

        x_label_step = max(1, min_len // 8)
        for i, xv in enumerate(x_values):
            if i % x_label_step != 0 and i != min_len - 1:
                continue
            x_px = x_to_px(i)
            svg.append(f'<text x="{x_px:.2f}" y="{margin_top + plot_h + 22}" text-anchor="middle" font-size="11" '
                       f'font-family=\'{font_family}\' fill="#4B5563">{esc(xv)}</text>')

        for s_idx, (name, vals) in enumerate(series_map.items()):
            color = palette[s_idx % len(palette)]
            path_parts = []
            for i, v in enumerate(vals):
                x_px = x_to_px(i)
                y_px = y_to_px(v)
                cmd = 'M' if i == 0 else 'L'
                path_parts.append(f'{cmd} {x_px:.2f} {y_px:.2f}')
            svg.append(f'<path d="{" ".join(path_parts)}" fill="none" stroke="{color}" stroke-width="2.5"/>')
            for i, v in enumerate(vals):
                x_px = x_to_px(i)
                y_px = y_to_px(v)
                svg.append(f'<circle cx="{x_px:.2f}" cy="{y_px:.2f}" r="3.6" fill="{color}">'
                           f'<title>{esc(name)} | {esc(x_values[i])}: {float(v):.2f}</title></circle>')

        legend_x = margin_left + plot_w + 15
        legend_y = margin_top + 8
        svg.append(f'<rect x="{legend_x - 8}" y="{legend_y - 16}" width="{margin_right - 20}" height="{24 * len(series_map) + 12}" '
                   f'rx="6" fill="#F9FAFB" stroke="#E5E7EB"/>')
        for i, name in enumerate(series_map.keys()):
            color = palette[i % len(palette)]
            yy = legend_y + i * 24
            svg.append(f'<line x1="{legend_x}" y1="{yy}" x2="{legend_x + 18}" y2="{yy}" stroke="{color}" stroke-width="3"/>')
            svg.append(f'<circle cx="{legend_x + 9}" cy="{yy}" r="3.5" fill="{color}"/>')
            svg.append(f'<text x="{legend_x + 26}" y="{yy + 4}" font-size="12" font-family=\'{font_family}\' fill="#111827">{esc(name)}</text>')

        svg.append('</svg>')
        return ''.join(svg)

    def svg_bar_chart(self, data, category_col, value_col, title="柱状图", group_col=None, horizontal=False, width=800, height=400) -> str:
        """生成纯SVG柱状图（支持分组/水平）"""
        font_family = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif'
        palette = ['#3B82F6', '#10B981', '#EF4444', '#F59E0B', '#8B5CF6']

        def esc(v):
            return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        if hasattr(data, 'to_dict'):
            rows = data.to_dict('records')
        elif isinstance(data, list):
            rows = data
        else:
            rows = []

        rows = [r for r in rows if isinstance(r, dict) and category_col in r and value_col in r]
        if not rows:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        categories = []
        groups = ['__single__']
        if group_col:
            groups = []
        values = {}

        for r in rows:
            cat = str(r.get(category_col, ''))
            grp = str(r.get(group_col, '__single__')) if group_col else '__single__'
            try:
                val = float(r.get(value_col, 0))
            except (TypeError, ValueError):
                continue
            if cat not in categories:
                categories.append(cat)
            if group_col and grp not in groups:
                groups.append(grp)
            values[(cat, grp)] = values.get((cat, grp), 0.0) + val

        if not categories or not groups:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        max_val = max(values.values()) if values else 1.0
        if max_val <= 0:
            max_val = 1.0
        axis_max = max_val * 1.15
        tick_count = 5

        margin_left, margin_right, margin_top, margin_bottom = 70, 30, 55, 65
        if horizontal:
            margin_left, margin_right, margin_top, margin_bottom = 120, 40, 55, 45
        if group_col:
            margin_right = 150
        plot_w = max(10, width - margin_left - margin_right)
        plot_h = max(10, height - margin_top - margin_bottom)

        svg = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>',
            f'<text x="{width/2}" y="28" text-anchor="middle" font-size="18" font-weight="700" '
            f'font-family=\'{font_family}\' fill="#111827">{esc(title)}</text>'
        ]

        if horizontal:
            for i in range(tick_count + 1):
                val = axis_max * i / tick_count
                x = margin_left + plot_w * i / tick_count
                svg.append(f'<line x1="{x:.2f}" y1="{margin_top}" x2="{x:.2f}" y2="{margin_top + plot_h}" stroke="#E5E7EB"/>')
                svg.append(f'<text x="{x:.2f}" y="{margin_top + plot_h + 20}" text-anchor="middle" font-size="11" '
                           f'font-family=\'{font_family}\' fill="#4B5563">{val:.2f}</text>')
            svg.append(f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" y2="{margin_top + plot_h}" stroke="#9CA3AF" stroke-width="1.2"/>')

            cat_h = plot_h / len(categories)
            inner_pad = cat_h * 0.16
            bar_h = (cat_h - inner_pad * 2) / len(groups)

            for ci, cat in enumerate(categories):
                y_base = margin_top + ci * cat_h + inner_pad
                svg.append(f'<text x="{margin_left - 10}" y="{y_base + (cat_h-inner_pad*2)/2 + 4:.2f}" text-anchor="end" '
                           f'font-size="12" font-family=\'{font_family}\' fill="#111827">{esc(cat)}</text>')
                for gi, grp in enumerate(groups):
                    val = values.get((cat, grp), 0.0)
                    bw = plot_w * val / axis_max
                    y = y_base + gi * bar_h
                    color = palette[gi % len(palette)]
                    svg.append(f'<rect x="{margin_left}" y="{y:.2f}" width="{bw:.2f}" height="{max(1.0, bar_h - 2):.2f}" fill="{color}"/>')
                    svg.append(f'<text x="{margin_left + bw + 6:.2f}" y="{y + bar_h/2 + 3:.2f}" font-size="11" '
                               f'font-family=\'{font_family}\' fill="#374151">{val:.2f}</text>')
        else:
            for i in range(tick_count + 1):
                val = axis_max * i / tick_count
                y = margin_top + plot_h - plot_h * i / tick_count
                svg.append(f'<line x1="{margin_left}" y1="{y:.2f}" x2="{margin_left + plot_w}" y2="{y:.2f}" stroke="#E5E7EB"/>')
                svg.append(f'<text x="{margin_left - 10}" y="{y + 4:.2f}" text-anchor="end" font-size="11" '
                           f'font-family=\'{font_family}\' fill="#4B5563">{val:.2f}</text>')
            svg.append(f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" y2="{margin_top + plot_h}" stroke="#9CA3AF" stroke-width="1.2"/>')

            cat_w = plot_w / len(categories)
            inner_pad = cat_w * 0.16
            bar_w = (cat_w - inner_pad * 2) / len(groups)

            for ci, cat in enumerate(categories):
                x_base = margin_left + ci * cat_w + inner_pad
                svg.append(f'<text x="{margin_left + ci * cat_w + cat_w/2:.2f}" y="{margin_top + plot_h + 22}" text-anchor="middle" '
                           f'font-size="12" font-family=\'{font_family}\' fill="#111827">{esc(cat)}</text>')
                for gi, grp in enumerate(groups):
                    val = values.get((cat, grp), 0.0)
                    bh = plot_h * val / axis_max
                    x = x_base + gi * bar_w
                    y = margin_top + plot_h - bh
                    color = palette[gi % len(palette)]
                    svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(1.0, bar_w - 2):.2f}" height="{bh:.2f}" fill="{color}"/>')
                    svg.append(f'<text x="{x + bar_w/2:.2f}" y="{y - 6:.2f}" text-anchor="middle" font-size="11" '
                               f'font-family=\'{font_family}\' fill="#374151">{val:.2f}</text>')

        if group_col:
            lg_x = margin_left + plot_w + 15
            lg_y = margin_top + 8
            svg.append(f'<rect x="{lg_x - 8}" y="{lg_y - 16}" width="{margin_right - 20}" height="{24 * len(groups) + 12}" '
                       f'rx="6" fill="#F9FAFB" stroke="#E5E7EB"/>')
            for i, grp in enumerate(groups):
                yy = lg_y + i * 24
                color = palette[i % len(palette)]
                svg.append(f'<rect x="{lg_x}" y="{yy - 8}" width="14" height="14" fill="{color}"/>')
                svg.append(f'<text x="{lg_x + 22}" y="{yy + 3}" font-size="12" font-family=\'{font_family}\' fill="#111827">{esc(grp)}</text>')

        svg.append('</svg>')
        return ''.join(svg)

    def svg_heatmap(self, data_matrix, row_labels, col_labels, title="热力图", width=800, height=400) -> str:
        """生成纯SVG热力图"""
        font_family = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif'

        def esc(v):
            return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        if not data_matrix or not isinstance(data_matrix, list):
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        matrix = []
        for row in data_matrix:
            if isinstance(row, (list, tuple)):
                matrix.append([float(v) for v in row])
        if not matrix:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        n_rows = len(matrix)
        n_cols = len(matrix[0]) if matrix[0] else 0
        if n_cols == 0:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        min_val = min(min(row) for row in matrix)
        max_val = max(max(row) for row in matrix)
        mid_val = (min_val + max_val) / 2.0

        def color_of(v):
            if max_val == min_val:
                return '#FFFFFF'
            if v <= mid_val:
                den = (mid_val - min_val) if (mid_val - min_val) != 0 else 1.0
                t = (v - min_val) / den
                r = int(59 + (255 - 59) * t)
                g = int(130 + (255 - 130) * t)
                b = int(246 + (255 - 246) * t)
            else:
                den = (max_val - mid_val) if (max_val - mid_val) != 0 else 1.0
                t = (v - mid_val) / den
                r = int(255 + (239 - 255) * t)
                g = int(255 + (68 - 255) * t)
                b = int(255 + (68 - 255) * t)
            return f'#{r:02X}{g:02X}{b:02X}'

        margin_left, margin_right, margin_top, margin_bottom = 120, 30, 70, 35
        plot_w = max(10, width - margin_left - margin_right)
        plot_h = max(10, height - margin_top - margin_bottom)
        cell_w = plot_w / n_cols
        cell_h = plot_h / n_rows

        svg = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>',
            f'<text x="{width/2}" y="28" text-anchor="middle" font-size="18" font-weight="700" '
            f'font-family=\'{font_family}\' fill="#111827">{esc(title)}</text>'
        ]

        for c in range(n_cols):
            label = col_labels[c] if c < len(col_labels) else f'列{c+1}'
            x = margin_left + c * cell_w + cell_w / 2
            svg.append(f'<text x="{x:.2f}" y="{margin_top - 12}" text-anchor="middle" font-size="12" '
                       f'font-family=\'{font_family}\' fill="#111827">{esc(label)}</text>')

        for r in range(n_rows):
            label = row_labels[r] if r < len(row_labels) else f'行{r+1}'
            y = margin_top + r * cell_h + cell_h / 2 + 4
            svg.append(f'<text x="{margin_left - 10}" y="{y:.2f}" text-anchor="end" font-size="12" '
                       f'font-family=\'{font_family}\' fill="#111827">{esc(label)}</text>')
            for c in range(n_cols):
                val = matrix[r][c]
                x = margin_left + c * cell_w
                y0 = margin_top + r * cell_h
                fill = color_of(val)
                svg.append(f'<rect x="{x:.2f}" y="{y0:.2f}" width="{cell_w:.2f}" height="{cell_h:.2f}" fill="{fill}" stroke="#E5E7EB"/>')
                text_color = '#111827' if abs(val - mid_val) < (max_val - min_val) * 0.35 else '#FFFFFF'
                svg.append(f'<text x="{x + cell_w/2:.2f}" y="{y0 + cell_h/2 + 4:.2f}" text-anchor="middle" font-size="11" '
                           f'font-family=\'{font_family}\' fill="{text_color}">{val:.2f}</text>')

        svg.append('</svg>')
        return ''.join(svg)

    def svg_funnel_chart(self, steps, labels, title="漏斗图", width=800, height=400) -> str:
        """生成纯SVG漏斗图"""
        font_family = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif'
        palette = ['#3B82F6', '#10B981', '#EF4444', '#F59E0B', '#8B5CF6']

        def esc(v):
            return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        if not steps or not labels:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"><text x="20" y="30">无有效数据</text></svg>'

        n = min(len(steps), len(labels))
        vals = []
        for i in range(n):
            try:
                vals.append(float(steps[i]))
            except (TypeError, ValueError):
                vals.append(0.0)
        labs = [str(labels[i]) for i in range(n)]

        max_val = max(vals) if vals else 1.0
        if max_val <= 0:
            max_val = 1.0

        margin_left, margin_right, margin_top, margin_bottom = 80, 80, 55, 35
        plot_w = max(10, width - margin_left - margin_right)
        plot_h = max(10, height - margin_top - margin_bottom)

        gap_ratio = 0.40
        block_h = plot_h / (n + (n - 1) * gap_ratio) if n > 0 else plot_h
        gap_h = block_h * gap_ratio
        cx = margin_left + plot_w / 2

        svg = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>',
            f'<text x="{width/2}" y="28" text-anchor="middle" font-size="18" font-weight="700" '
            f'font-family=\'{font_family}\' fill="#111827">{esc(title)}</text>'
        ]

        for i in range(n):
            y0 = margin_top + i * (block_h + gap_h)
            y1 = y0 + block_h
            top_w = plot_w * (vals[i] / max_val)
            if i < n - 1:
                bottom_w = plot_w * (vals[i + 1] / max_val)
            else:
                bottom_w = max(plot_w * 0.18, top_w * 0.65)

            points = [
                f'{cx - top_w/2:.2f},{y0:.2f}',
                f'{cx + top_w/2:.2f},{y0:.2f}',
                f'{cx + bottom_w/2:.2f},{y1:.2f}',
                f'{cx - bottom_w/2:.2f},{y1:.2f}'
            ]
            color = palette[i % len(palette)]
            svg.append(f'<polygon points="{" ".join(points)}" fill="{color}" fill-opacity="0.88" stroke="white" stroke-width="1.2"/>')

            svg.append(f'<text x="{cx:.2f}" y="{y0 + block_h/2 + 4:.2f}" text-anchor="middle" font-size="13" font-weight="600" '
                       f'font-family=\'{font_family}\' fill="white">{esc(labs[i])} | {vals[i]:.0f}</text>')

            if i < n - 1:
                rate = (vals[i + 1] / vals[i] * 100.0) if vals[i] > 0 else 0.0
                y_rate = y1 + gap_h / 2 + 4
                svg.append(f'<text x="{cx:.2f}" y="{y_rate:.2f}" text-anchor="middle" font-size="12" '
                           f'font-family=\'{font_family}\' fill="#374151">转化率 {rate:.1f}%</text>')

        svg.append('</svg>')
        return ''.join(svg)

    # ============================================================
    # 综合经营报告生成器 (v1.9)
    # ============================================================

    def generate_health_check_report(self, data, config, save_dir=None) -> Dict:
        """生成综合经营体检报告（HTML）"""
        if data is None or not isinstance(data, pd.DataFrame) or data.empty:
            raise ValueError("data 必须是非空 DataFrame")
        if not isinstance(config, dict):
            raise ValueError("config 必须是 dict")

        dimensions = config.get('dimensions', [])
        metrics = config.get('metrics', [])
        period_col = config.get('period_col')
        current_period = config.get('current_period')
        prev_period = config.get('prev_period')

        if not dimensions or not metrics or not period_col:
            raise ValueError("config 至少需要 dimensions / metrics / period_col")
        if current_period is None or prev_period is None:
            raise ValueError("config 需要 current_period 和 prev_period")

        cfg = dict(config)
        cfg['entity_col'] = cfg.get('entity_col') or dimensions[-1]

        sections = [
            ('条线总览', self._render_section_overview(data=data, config=cfg)),
            ('末位分析', self._render_section_tail_analysis(data=data, config=cfg)),
            ('横向对标', self._render_section_benchmark(data=data, config=cfg)),
            ('预警清单', self._render_section_alerts(data=data, config=cfg)),
        ]

        title = cfg.get('title', f"综合经营体检报告（{current_period}）")
        html_content = self._build_html_report(sections_html=sections, title=title, config=cfg)

        target_dir = save_dir or self.output_dir
        os.makedirs(target_dir, exist_ok=True)
        html_path = os.path.join(target_dir, 'health_check_report.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return {
            'html_path': html_path,
            'html_content': html_content,
            'sections': [s[0] for s in sections],
        }

    def _render_section_overview(self, data, config) -> str:
        """Section 1: 条线总览"""
        dimensions = config.get('dimensions', [])
        metrics = config.get('metrics', [])
        period_col = config.get('period_col')
        current_period = config.get('current_period')
        prev_period = config.get('prev_period')
        line_col = dimensions[0]

        def fmt_num(v):
            if pd.isna(v):
                return '-'
            v = float(v)
            return f"{v:,.0f}" if abs(v) > 100 else f"{v:.2f}"

        def metric_is_cost(metric_name):
            n = str(metric_name)
            return ('成本' in n) or ('费用' in n)

        def trend_html(delta_pct, metric_name):
            if pd.isna(delta_pct):
                return '<span class="delta neutral">-</span>'
            is_cost = metric_is_cost(metric_name)
            up_bad = is_cost
            is_up = delta_pct > 0
            color_cls = 'bad' if (is_up and up_bad) or ((not is_up) and (not up_bad)) else 'good'
            arrow = '↑' if is_up else ('↓' if delta_pct < 0 else '→')
            return f'<span class="delta {color_cls}">{arrow} {delta_pct * 100:.2f}%</span>'

        cur = data[data[period_col] == current_period]
        prev = data[data[period_col] == prev_period]

        cur_grp = cur.groupby(line_col, dropna=False)[metrics].sum(numeric_only=True)
        prev_grp = prev.groupby(line_col, dropna=False)[metrics].sum(numeric_only=True)
        merged = cur_grp.join(prev_grp, how='outer', lsuffix='_cur', rsuffix='_prev').fillna(0.0)

        rows = []
        for idx, row in merged.iterrows():
            entity = str(idx)
            tds = [f'<td class="sticky-left">{entity}</td>']
            for m in metrics:
                cur_v = float(row.get(f'{m}_cur', 0.0))
                prev_v = float(row.get(f'{m}_prev', 0.0))
                delta_pct = ((cur_v - prev_v) / prev_v) if prev_v != 0 else np.nan
                tds.append(f'<td>{fmt_num(cur_v)}</td>')
                tds.append(f'<td>{fmt_num(prev_v)}</td>')
                tds.append(f'<td>{trend_html(delta_pct, m)}</td>')
            rows.append('<tr>' + ''.join(tds) + '</tr>')

        cards = []
        cur_total = cur[metrics].sum(numeric_only=True)
        prev_total = prev[metrics].sum(numeric_only=True)
        for m in metrics:
            cur_v = float(cur_total.get(m, 0.0))
            prev_v = float(prev_total.get(m, 0.0))
            delta_pct = ((cur_v - prev_v) / prev_v) if prev_v != 0 else np.nan
            cards.append(
                '<div class="kpi-card">'
                f'<div class="kpi-name">{m}</div>'
                f'<div class="kpi-value">{fmt_num(cur_v)}</div>'
                f'<div class="kpi-delta">{trend_html(delta_pct, m)}</div>'
                '</div>'
            )

        headers = ['<th>条线</th>']
        for m in metrics:
            headers.extend([f'<th>{m}(当期)</th>', f'<th>{m}(上期)</th>', f'<th>{m}(环比)</th>'])

        # SVG bar chart for overview — metrics by line
        chart_html = ''
        if len(merged) > 0 and len(metrics) > 0:
            try:
                bar_data = []
                for idx, row in merged.iterrows():
                    rec = {dimensions[0]: str(idx)}
                    for m in metrics:
                        rec[m] = float(row.get(f'{m}_cur', 0.0))
                    bar_data.append(rec)
                chart_svg = self.svg_bar_chart(
                    data=bar_data,
                    category_col=dimensions[0],
                    value_col=metrics[0],
                    title=f'{metrics[0]}各条线当期对比'
                )
                chart_html = f'<div class="chart-wrap">{chart_svg}</div>'
            except Exception:
                chart_html = ''

        return (
            '<div class="section-block">'
            '<h2>1. 条线总览</h2>'
            '<div class="kpi-grid">' + ''.join(cards) + '</div>'
            + chart_html +
            '<div class="table-wrap"><table>'
            '<thead><tr>' + ''.join(headers) + '</tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody>'
            '</table></div>'
            '</div>'
        )

    def _render_section_tail_analysis(self, data, config) -> str:
        """Section 2: 末位分析"""
        dimensions = config.get('dimensions', [])
        metrics = config.get('metrics', [])
        period_col = config.get('period_col')
        current_period = config.get('current_period')
        prev_period = config.get('prev_period')
        top_n = int(config.get('top_n', 5))
        primary_metric = metrics[0]

        def fmt_num(v):
            if pd.isna(v):
                return '-'
            v = float(v)
            return f"{v:,.0f}" if abs(v) > 100 else f"{v:.2f}"

        def is_cost(metric_name):
            n = str(metric_name)
            return ('成本' in n) or ('费用' in n)

        def rank_ascending(metric_name):
            return not is_cost(metric_name)

        cur = data[data[period_col] == current_period]
        prev = data[data[period_col] == prev_period]
        html_parts = ['<div class="section-block"><h2>2. 末位分析</h2>']

        for dim in dimensions:
            cur_grp = cur.groupby(dim, dropna=False)[primary_metric].sum(numeric_only=True).rename('cur_v')
            prev_grp = prev.groupby(dim, dropna=False)[primary_metric].sum(numeric_only=True).rename('prev_v')
            df = pd.concat([cur_grp, prev_grp], axis=1).fillna(0.0).reset_index().rename(columns={dim: 'entity'})
            if df.empty:
                continue
            mean_v = float(df['cur_v'].mean()) if len(df) else 0.0
            if mean_v == 0:
                df['dev_pct'] = np.nan
            else:
                df['dev_pct'] = (df['cur_v'] - mean_v) / mean_v
            df['ring'] = np.where(df['prev_v'] != 0, (df['cur_v'] - df['prev_v']) / df['prev_v'], np.nan)

            sort_asc = rank_ascending(primary_metric)
            tail = df.sort_values('cur_v', ascending=sort_asc).head(top_n).copy()

            lights = []
            for _, r in tail.iterrows():
                d = abs(float(r['dev_pct'])) if not pd.isna(r['dev_pct']) else 0.0
                if d < 0.10:
                    lights.append('🟢')
                elif d <= 0.20:
                    lights.append('🟡')
                else:
                    lights.append('🔴')
            tail['light'] = lights

            rows = []
            for i, (_, r) in enumerate(tail.iterrows(), start=1):
                ring_txt = '-' if pd.isna(r['ring']) else f"{r['ring'] * 100:.2f}%"
                dev_txt = '-' if pd.isna(r['dev_pct']) else f"{r['dev_pct'] * 100:.2f}%"
                rows.append(
                    '<tr>'
                    f'<td>{i}</td><td class="sticky-left">{r["entity"]}</td>'
                    f'<td>{fmt_num(r["cur_v"])}</td><td>{ring_txt}</td><td>{dev_txt}</td><td>{r["light"]}</td>'
                    '</tr>'
                )

            html_parts.append(
                f'<h3>{dim} 末位 Top {top_n}（指标：{primary_metric}）</h3>'
                '<div class="table-wrap"><table>'
                '<thead><tr>'
                '<th>排名</th><th>实体</th><th>当期值</th><th>环比</th><th>vs均值偏离</th><th>灯色</th>'
                '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
            )

        html_parts.append('</div>')
        return ''.join(html_parts)

    def _render_section_benchmark(self, data, config) -> str:
        """Section 3: 横向对标"""
        benchmark_col = config.get('benchmark_col')
        entity_col = config.get('entity_col') or config.get('dimensions', [])[-1]
        metrics = config.get('metrics', [])
        period_col = config.get('period_col')
        current_period = config.get('current_period')

        if not benchmark_col or benchmark_col not in data.columns:
            return (
                '<div class="section-block">'
                '<h2>3. 横向对标</h2>'
                '<p class="muted">未配置 benchmark_col，跳过横向对标。</p>'
                '</div>'
            )

        def fmt_num(v):
            if pd.isna(v):
                return '-'
            v = float(v)
            return f"{v:,.0f}" if abs(v) > 100 else f"{v:.2f}"

        def is_cost(metric_name):
            n = str(metric_name)
            return ('成本' in n) or ('费用' in n)

        primary_metric = metrics[0]
        cur = data[data[period_col] == current_period].copy()
        agg = cur.groupby([benchmark_col, entity_col], dropna=False)[metrics].sum(numeric_only=True).reset_index()
        if agg.empty:
            return '<div class="section-block"><h2>3. 横向对标</h2><p class="muted">当期无数据。</p></div>'

        rows = []
        bar_rows = []
        for grp, gdf in agg.groupby(benchmark_col, dropna=False):
            if gdf.empty:
                continue
            ascending = is_cost(primary_metric)
            bench_idx = gdf[primary_metric].idxmin() if ascending else gdf[primary_metric].idxmax()
            bench = gdf.loc[bench_idx]
            bench_entity = bench[entity_col]

            for _, r in gdf.iterrows():
                if r[entity_col] == bench_entity:
                    continue
                gap = float(r[primary_metric] - bench[primary_metric])
                gap_abs = abs(gap)

                contrib = {}
                total_diff = 0.0
                for m in metrics:
                    d = abs(float(r[m] - bench[m]))
                    contrib[m] = d
                    total_diff += d
                if total_diff > 0:
                    contrib_pct = {k: (v / total_diff) for k, v in contrib.items()}
                else:
                    contrib_pct = {k: 0.0 for k in contrib}

                contrib_txt = ' / '.join([f'{k}:{v * 100:.1f}%' for k, v in contrib_pct.items()])
                rows.append(
                    '<tr>'
                    f'<td>{grp}</td><td>{r[entity_col]}</td><td>{bench_entity}</td>'
                    f'<td>{fmt_num(r[primary_metric])}</td><td>{fmt_num(bench[primary_metric])}</td>'
                    f'<td>{fmt_num(gap)}</td><td>{contrib_txt}</td>'
                    '</tr>'
                )
                bar_rows.append({benchmark_col: str(grp), 'gap': gap_abs})

        bar_html = ''
        if bar_rows:
            bar_df = pd.DataFrame(bar_rows)
            if not bar_df.empty:
                bar_df = bar_df.groupby(benchmark_col, as_index=False)['gap'].mean()
                bar_html = self.svg_bar_chart(
                    data=bar_df,
                    category_col=benchmark_col,
                    value_col='gap',
                    title='组别平均差距（vs标杆）',
                    group_col=None,
                    horizontal=False,
                    width=900,
                    height=360,
                )

        return (
            '<div class="section-block">'
            '<h2>3. 横向对标</h2>'
            '<div class="chart-wrap">' + bar_html + '</div>'
            '<div class="table-wrap"><table>'
            '<thead><tr><th>分组</th><th>实体</th><th>标杆</th><th>实体值</th><th>标杆值</th><th>差距</th><th>差距分解</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody>'
            '</table></div>'
            '</div>'
        )

    def _render_section_alerts(self, data, config) -> str:
        """Section 4: 预警清单"""
        dimensions = config.get('dimensions', [])
        entity_col = config.get('entity_col') or (dimensions[-1] if dimensions else None)
        metrics = config.get('metrics', [])
        period_col = config.get('period_col')
        current_period = config.get('current_period')
        prev_period = config.get('prev_period')
        rules = config.get('red_light_rules', [])

        def fmt_num(v):
            if pd.isna(v):
                return '-'
            v = float(v)
            return f"{v:,.0f}" if abs(v) > 100 else f"{v:.2f}"

        if not entity_col or entity_col not in data.columns:
            return '<div class="section-block"><h2>4. 预警清单</h2><p class="muted">缺少实体列，无法生成预警。</p></div>'

        cur = data[data[period_col] == current_period].copy()
        prev = data[data[period_col] == prev_period].copy()
        cur_agg = cur.groupby(entity_col, dropna=False)[metrics].sum(numeric_only=True)
        prev_agg = prev.groupby(entity_col, dropna=False)[metrics].sum(numeric_only=True)
        merged = cur_agg.join(prev_agg, how='left', lsuffix='_cur', rsuffix='_prev').fillna(0.0)

        alerts = []
        for entity, row in merged.iterrows():
            for rule in rules:
                metric = rule.get('metric')
                direction = rule.get('direction', 'up')
                threshold = float(rule.get('threshold', 0.0))
                if metric not in metrics:
                    continue
                cur_v = float(row.get(f'{metric}_cur', 0.0))
                prev_v = float(row.get(f'{metric}_prev', 0.0))
                if prev_v == 0:
                    continue
                delta = (cur_v - prev_v) / prev_v

                hit = (delta >= threshold) if direction == 'up' else (delta <= -threshold)
                if not hit:
                    continue

                sev = abs(delta)
                if sev >= 0.20:
                    level = '高'
                    action = '立即定位异常环节并制定限期改善方案'
                elif sev >= 0.10:
                    level = '中'
                    action = '一周内复盘关键流程并跟踪整改'
                else:
                    level = '低'
                    action = '持续观察并纳入日常监控'

                alerts.append({
                    'entity': str(entity),
                    'metric': metric,
                    'cur_v': cur_v,
                    'prev_v': prev_v,
                    'delta': delta,
                    'severity': sev,
                    'level': level,
                    'action': action,
                })

        alerts = sorted(alerts, key=lambda x: x['severity'], reverse=True)

        if not alerts:
            return '<div class="section-block"><h2>4. 预警清单</h2><p class="muted">未触发红灯规则。</p></div>'

        details_html = []
        for i, a in enumerate(alerts, start=1):
            details_html.append(
                '<details class="alert-item" open="open">' if i == 1 else '<details class="alert-item">'
            )
            details_html.append(
                f'<summary>#{i} [{a["level"]}] {a["entity"]} / {a["metric"]} / 偏离 {a["delta"] * 100:.2f}%</summary>'
                '<div class="alert-body">'
                f'<p><b>实体：</b>{a["entity"]}</p>'
                f'<p><b>触发指标：</b>{a["metric"]}</p>'
                f'<p><b>实际值 vs 基准：</b>{fmt_num(a["cur_v"])} vs {fmt_num(a["prev_v"])}</p>'
                f'<p><b>偏离幅度：</b>{a["delta"] * 100:.2f}%</p>'
                f'<p><b>建议行动：</b>{a["action"]}</p>'
                '</div>'
            )
            details_html.append('</details>')

        return (
            '<div class="section-block">'
            '<h2>4. 预警清单</h2>'
            '<div class="alerts-wrap">' + ''.join(details_html) + '</div>'
            '</div>'
        )

    def _build_html_report(self, sections_html, title, config) -> str:
        """组装完整 HTML 报告（暖色极简 + 亮暗主题切换）"""
        rendered = []
        for item in sections_html:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                rendered.append(str(item[1]))
            else:
                rendered.append(str(item))

        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    :root {{
      --bg: #FFF7ED;
      --surface: #FFFFFF;
      --text: #1F2937;
      --muted: #6B7280;
      --primary: #F97316;
      --good: #16A34A;
      --bad: #DC2626;
      --line: #FED7AA;
      --shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    }}
    body.dark {{
      --bg: #1C1917;
      --surface: #292524;
      --text: #F5F5F4;
      --muted: #D6D3D1;
      --primary: #FB923C;
      --good: #4ADE80;
      --bad: #F87171;
      --line: #57534E;
      --shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
      transition: background .2s ease, color .2s ease;
    }}
    .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
    .header {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 16px 20px;
      box-shadow: var(--shadow);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .title {{ margin: 0; font-size: 24px; font-weight: 700; color: var(--primary); }}
    .toggle-btn {{
      border: none;
      background: var(--primary);
      color: #fff;
      border-radius: 8px;
      padding: 8px 14px;
      cursor: pointer;
      font-weight: 600;
    }}
    .section-block {{
      margin-top: 16px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px;
      box-shadow: var(--shadow);
    }}
    h2 {{ margin: 0 0 10px 0; color: var(--primary); }}
    h3 {{ margin: 12px 0 8px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-bottom: 12px;
    }}
    .kpi-card {{
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      box-shadow: var(--shadow);
      background: var(--surface);
    }}
    .kpi-name {{ color: var(--muted); font-size: 13px; }}
    .kpi-value {{ font-size: 30px; font-weight: 700; margin: 6px 0; }}
    .delta.good {{ color: var(--good); font-weight: 700; }}
    .delta.bad {{ color: var(--bad); font-weight: 700; }}
    .delta.neutral {{ color: var(--muted); }}
    .table-wrap {{ width: 100%; overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ border: 1px solid var(--line); padding: 8px 10px; white-space: nowrap; }}
    th {{ background: rgba(249, 115, 22, 0.12); }}
    tbody tr:nth-child(even) {{ background: rgba(249, 115, 22, 0.05); }}
    tbody tr:hover {{ background: rgba(249, 115, 22, 0.14); }}
    .sticky-left {{ position: sticky; left: 0; background: inherit; }}
    .chart-wrap {{ width: 100%; overflow-x: auto; }}
    .alert-item {{ margin: 8px 0; border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; }}
    .alert-item summary {{ cursor: pointer; font-weight: 600; }}
    .alert-body p {{ margin: 6px 0; }}
    .muted {{ color: var(--muted); }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1 class="title">{title}</h1>
      <button id="themeToggle" class="toggle-btn">切换亮/暗主题</button>
    </div>
    {''.join(rendered)}
  </div>
  <script>
    (function () {{
      var btn = document.getElementById('themeToggle');
      btn.addEventListener('click', function () {{
        document.body.classList.toggle('dark');
      }});
    }})();
  </script>
</body>
</html>'''

    def render_process_diagnosis(self, result, save_dir=None) -> str:
        """渲染过程诊断 Section（热力图 + 实体卡片 + 行动优先级）"""
        entity_rows = result.get('entity_diagnosis', []) if isinstance(result, dict) else []
        action_rows = result.get('action_priorities', []) if isinstance(result, dict) else []
        global_findings = result.get('global_findings', '') if isinstance(result, dict) else ''

        def esc(v):
            return str(v).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        metric_names = []
        if entity_rows:
            metric_names = list(entity_rows[0].get('correlation_with_main', {}).keys())

        corr_vals = []
        for metric in metric_names:
            vals = []
            for row in entity_rows:
                v = row.get('correlation_with_main', {}).get(metric, 0.0)
                try:
                    vals.append(float(v))
                except (TypeError, ValueError):
                    vals.append(0.0)
            corr_vals.append(round(float(np.mean(vals)) if vals else 0.0, 4))

        if metric_names:
            heatmap_svg = self.svg_heatmap(
                data_matrix=[corr_vals],
                row_labels=['与主指标相关性'],
                col_labels=metric_names,
                title='过程指标相关性热力图',
                width=980,
                height=280
            )
        else:
            heatmap_svg = '<div class="muted">无相关性数据</div>'

        card_html = []
        for row in entity_rows:
            proc = row.get('process_metrics', {})
            corr = row.get('correlation_with_main', {})
            top_metric = None
            top_corr = 0.0
            for m, v in corr.items():
                try:
                    fv = float(v)
                except (TypeError, ValueError):
                    fv = 0.0
                if top_metric is None or abs(fv) > abs(top_corr):
                    top_metric = m
                    top_corr = fv

            proc_items = []
            for m, v in proc.items():
                try:
                    fv = float(v)
                except (TypeError, ValueError):
                    fv = 0.0
                proc_items.append(f'<li>{esc(m)}: {fv:.4f}</li>')
            proc_lines = ''.join(proc_items)
            card_html.append(
                '<div class="kpi-card" style="min-width:260px;">'
                f'<div class="kpi-name">实体</div><div class="kpi-value" style="font-size:20px;">{esc(row.get("entity", ""))}</div>'
                f'<div class="kpi-name">主指标值</div><div>{float(row.get("main_metric_value", 0.0)):.4f}</div>'
                f'<div class="kpi-name">根因候选</div><div>{esc(top_metric) if top_metric else "N/A"} (r={top_corr:.3f})</div>'
                f'<ul style="margin:8px 0 0 18px; padding:0;">{proc_lines}</ul>'
                f'<p style="margin:8px 0 0 0;">{esc(row.get("diagnosis", ""))}</p>'
                '</div>'
            )

        sev_rank = {'high': 3, 'medium': 2, 'low': 1, '高': 3, '中': 2, '低': 1}
        action_rows_sorted = sorted(action_rows, key=lambda x: sev_rank.get(str(x.get('severity', '')).lower(), sev_rank.get(str(x.get('severity', '')), 0)), reverse=True)
        table_rows = []
        for r in action_rows_sorted:
            table_rows.append(
                '<tr>'
                f'<td>{esc(r.get("entity", ""))}</td>'
                f'<td>{esc(r.get("metric", ""))}</td>'
                f'<td>{esc(r.get("direction", ""))}</td>'
                f'<td>{esc(r.get("severity", ""))}</td>'
                f'<td>{esc(r.get("suggestion", ""))}</td>'
                '</tr>'
            )
        table_html = (
            '<table><thead><tr>'
            '<th>实体</th><th>过程指标</th><th>方向</th><th>优先级</th><th>建议</th>'
            '</tr></thead><tbody>'
            + (''.join(table_rows) if table_rows else '<tr><td colspan="5">无行动项</td></tr>')
            + '</tbody></table>'
        )

        cards_section = ''.join(card_html) if card_html else '<p class="muted">无实体诊断数据</p>'
        html = (
            '<div class="section-block">'
            '<h2>过程指标诊断</h2>'
            f'<p>{esc(global_findings) if global_findings else "暂无全局结论"}</p>'
            '<h3>1. 相关性矩阵热力图</h3>'
            f'<div class="chart-wrap">{heatmap_svg}</div>'
            '<h3>2. 实体诊断卡片</h3>'
            f'<div class="kpi-grid">{cards_section}</div>'
            '<h3>3. 行动优先级</h3>'
            f'<div class="table-wrap">{table_html}</div>'
            '</div>'
        )

        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            out_path = os.path.join(save_dir, 'process_diagnosis_section.html')
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(html)

        return html

    def tail_ranking_with_light(self, data, dimension, metric, current_period, prev_period, period_col='月份', rules=None, top_n=5) -> dict:
        """末位排名亮灯：按偏离基准的程度输出末位实体及灯色。"""
        if rules is None:
            rules = [
                {'max_pct': 10, 'color': '🟢', 'label': '正常'},
                {'max_pct': 20, 'color': '🟡', 'label': '需关注'},
                {'max_pct': 999, 'color': '🔴', 'label': '严重偏离'},
            ]

        df = data.copy()
        cur_df = df[df[period_col] == current_period]
        prev_df = df[df[period_col] == prev_period]

        cur_g = cur_df.groupby(dimension, dropna=False)[metric].mean().reset_index(name='value')
        prev_g = prev_df.groupby(dimension, dropna=False)[metric].mean().reset_index(name='prev_value')
        merged = cur_g.merge(prev_g, on=dimension, how='left')

        benchmark = float(cur_df[metric].mean()) if len(cur_df) > 0 else 0.0

        if benchmark != 0:
            merged['deviation_pct'] = (merged['value'] - benchmark) / benchmark * 100
        else:
            merged['deviation_pct'] = 0.0

        def calc_change_pct(row):
            pv = row.get('prev_value', np.nan)
            cv = row.get('value', np.nan)
            if pd.isna(pv) or pv == 0:
                return np.nan
            return (cv - pv) / pv * 100

        merged['change_pct'] = merged.apply(calc_change_pct, axis=1)
        merged = merged.sort_values(by='deviation_pct', ascending=True).head(int(top_n)).reset_index(drop=True)

        def match_light(deviation_pct):
            dev_abs = abs(float(deviation_pct))
            for rule in rules:
                if dev_abs <= float(rule.get('max_pct', 999)):
                    return rule.get('color', '🟢'), rule.get('label', '正常')
            return '🟢', '正常'

        rankings = []
        for idx, row in merged.iterrows():
            light, light_label = match_light(row['deviation_pct'])
            prev_value = row['prev_value']
            rankings.append({
                'rank': int(idx + 1),
                'entity': str(row[dimension]),
                'value': float(row['value']) if not pd.isna(row['value']) else np.nan,
                'prev_value': float(prev_value) if not pd.isna(prev_value) else np.nan,
                'change_pct': float(row['change_pct']) if not pd.isna(row['change_pct']) else np.nan,
                'deviation_pct': float(row['deviation_pct']) if not pd.isna(row['deviation_pct']) else np.nan,
                'light': str(light),
                'light_label': str(light_label),
            })

        return {
            'dimension': str(dimension),
            'metric': str(metric),
            'benchmark': float(benchmark),
            'rankings': rankings,
        }

    def render_tail_ranking(self, ranking_result) -> str:
        """渲染末位排名亮灯 HTML 表格。"""
        import html

        def esc(v):
            return html.escape(str(v))

        def fmt_num(v):
            try:
                if pd.isna(v):
                    return '-'
                fv = float(v)
                if abs(fv) > 100:
                    return f'{fv:,.0f}'
                return f'{fv:.2f}'
            except (TypeError, ValueError):
                return '-'

        def fmt_pct(v):
            try:
                if pd.isna(v):
                    return '-'
                fv = float(v)
                if abs(fv) > 100:
                    return f'{fv:,.0f}%'
                return f'{fv:.2f}%'
            except (TypeError, ValueError):
                return '-'

        light_bg = {
            '🟢': '#D1FAE5',
            '🟡': '#FEF3C7',
            '🔴': '#FEE2E2',
        }

        rows = ranking_result.get('rankings', []) if isinstance(ranking_result, dict) else []
        rows = sorted(rows, key=lambda x: x.get('rank', 999999))

        body_rows = []
        for r in rows:
            change = r.get('change_pct', np.nan)
            change_color = '#DC2626' if (not pd.isna(change) and float(change) > 0) else '#059669'
            light = r.get('light', '🟢')
            light_label = r.get('light_label', '正常')
            body_rows.append(
                '<tr>'
                f'<td>{int(r.get("rank", 0))}</td>'
                f'<td>{esc(r.get("entity", ""))}</td>'
                f'<td>{fmt_num(r.get("value", np.nan))}</td>'
                f'<td>{fmt_num(r.get("prev_value", np.nan))}</td>'
                f'<td style="color:{change_color};font-weight:700;">{fmt_pct(change)}</td>'
                f'<td>{fmt_pct(r.get("deviation_pct", np.nan))}</td>'
                f'<td style="background:{light_bg.get(light, "#F3F4F6")};font-weight:700;">{esc(light)} {esc(light_label)}</td>'
                '</tr>'
            )

        table_html = (
            '<table style="width:100%;border-collapse:collapse;font-size:13px;">'
            '<thead><tr>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">排名</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">实体名</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">当期值</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">上期值</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">环比变化</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">偏离度</th>'
            '<th style="border:1px solid #E5E7EB;padding:8px 10px;">灯色</th>'
            '</tr></thead><tbody>'
            + (''.join(body_rows) if body_rows else '<tr><td colspan="7" style="border:1px solid #E5E7EB;padding:8px 10px;">无数据</td></tr>')
            + '</tbody></table>'
        )

        benchmark = ranking_result.get('benchmark', np.nan) if isinstance(ranking_result, dict) else np.nan
        dimension = ranking_result.get('dimension', '') if isinstance(ranking_result, dict) else ''
        metric = ranking_result.get('metric', '') if isinstance(ranking_result, dict) else ''

        return (
            '<div class="section-block">'
            f'<h3>末位排名亮灯（{esc(dimension)} / {esc(metric)}）</h3>'
            f'<p style="margin:6px 0 10px 0;color:#4B5563;">基准均值：{fmt_num(benchmark)}</p>'
            f'{table_html}'
            '</div>'
        )
