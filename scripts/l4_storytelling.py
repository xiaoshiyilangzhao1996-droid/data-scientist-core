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
            attribution_df: 归因结果，包含[group_col, contribution, contribution_pct]
            title: 图表标题
            top_n: 显示前N个贡献者
            save_path: 保存路径
        
        返回:
            图片保存路径
        """
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # 左图：贡献量
        df_sorted = attribution_df.head(top_n)
        colors = ['#EF4444' if x < 0 else '#10B981' for x in df_sorted['contribution']]
        
        axes[0].barh(range(len(df_sorted)), df_sorted['contribution'], color=colors)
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
        means = did_result['means']
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        periods = ['pre', 'post']
        treatment_vals = [means['treatment_pre'], means['treatment_post']]
        control_vals = [means['control_pre'], means['control_post']]
        
        # 绘制线条
        ax.plot(periods, treatment_vals, 'o-', label='处理组', color='#3B82F6', linewidth=2, markersize=10)
        ax.plot(periods, control_vals, 's-', label='对照组', color='#94A3B8', linewidth=2, markersize=10)
        
        # 绘制反事实（虚线）
        counterfactual = means['treatment_pre'] + (means['control_post'] - means['control_pre'])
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
        
        # 添加统计信息
        info_text = f"平行趋势检验: p={did_result['parallel_trend_test']['p_value']:.3f} ({'✓成立' if did_result['parallel_trend_test']['pass'] else '✗不成立'})"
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
        ax2.plot(x, pareto_df['cumsum_pct'] * 100, 'r-o', linewidth=2, markersize=4)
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
        total_change = attribution_df['contribution'].sum()
        top_negative = attribution_df.nsmallest(3, 'contribution').iloc[0]
        top_positive = attribution_df.nlargest(3, 'contribution').iloc[0]
        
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
        
        return {
            'core_conclusion': f"整体变化{direction}{abs(total_change):,.0f}，主要驱动因素是{main_driver}",
            'main_driver': main_driver,
            'main_driver_contribution': f"{main_driver_contribution:.1f}%",
            'top_negative_contributors': attribution_df.nsmallest(3, 'contribution').iloc[:, 0].tolist(),
            'top_positive_contributors': attribution_df.nlargest(3, 'contribution').iloc[:, 0].tolist(),
            'action_suggestion': action,
            'full_insight': f"""
【归因洞察】

整体变化：{direction}{abs(total_change):,.0f}

主要驱动因素：{main_driver}（贡献率{main_driver_contribution:.1f}%）

负面贡献TOP3：
{', '.join(attribution_df.nsmallest(3, 'contribution').iloc[:, 0].tolist())}

正面贡献TOP3：
{', '.join(attribution_df.nlargest(3, 'contribution').iloc[:, 0].tolist())}

行动建议：{action}
"""
        }
    
    def generate_insight_did(self, did_result: Dict) -> Dict:
        """
        DID因果推断洞察生成
        """
        did = did_result['did_estimate']
        parallel_pass = did_result['parallel_trend_test']['pass']
        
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

对照组变化：{did_result['control_diff']:.2f}（自然趋势）
处理组变化：{did_result['treatment_diff']:.2f}（含干预效果）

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
            chart_path = self.plot_attribution(result, save_path=os.path.join(save_dir, 'attribution.png'))
            insight = self.generate_insight_attribution(result)
            report['charts'].append(chart_path)
            report['insight'] = insight
            
        elif analysis_type == 'did':
            chart_path = self.plot_did(result, save_path=os.path.join(save_dir, 'did.png'))
            insight = self.generate_insight_did(result)
            report['charts'].append(chart_path)
            report['insight'] = insight
            
        elif analysis_type == 'clustering':
            chart_path = self.plot_clustering(result['summary'], result['feature_cols'],
                                             save_path=os.path.join(save_dir, 'clustering.png'))
            insight = self.generate_insight_clustering(result['summary'], result['feature_cols'])
            report['charts'].append(chart_path)
            report['insight'] = insight
            
        elif analysis_type == 'pareto':
            chart_path = self.plot_pareto(result['df'], result['value_col'], result['category_col'],
                                         save_path=os.path.join(save_dir, 'pareto.png'))
            report['charts'].append(chart_path)
            report['insight'] = {'message': f"A类占比{result['a_pct']:.1f}%，贡献{(result['a_contribution']*100):.1f}%价值"}
        
        return report
