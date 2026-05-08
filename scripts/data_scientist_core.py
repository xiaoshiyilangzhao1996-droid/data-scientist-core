#!/usr/bin/env python3
"""
data-scientist-core 核心入口 v1.5
四层架构：L1业务场景 · L2分析导航(27模式) · L3度量引擎(32方法) · L4数据叙事

v1.5新增（2026-04-13）：
- 修复generate_report bug：正确提取result['data']而非传递整个字典
- 新增stl_decomposition()便捷方法
- 新增anomaly_detection()便捷方法
- 补全L2导航表（补齐缺失的9个分析模式）

v1.4新增：
- load_goal()：自动识别并提取PDF/TXT/MD/Word文件内容
- FunnelAnalysis（漏斗转化、同期群留存）
- ABTest（t检验/卡方/功效分析）
- TimeSeries（STL分解、异常检测）
- Business（波士顿矩阵、杜邦ROE、盈亏平衡）
- 更多归因方法（链式归因、分层归因）
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Union
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l3_engine import (
    Precheck, Attribution, FunnelAnalysis, Comparison, CausalInference,
    UserResearch, Prediction, ABTest, TimeSeries, Business, CrossValidation
)
from l4_storytelling import Storytelling


class DataScientistCore:
    def __init__(self, output_dir: str = './output'):
        self.output_dir = output_dir
        self.precheck = Precheck()
        self.attribution = Attribution()
        self.funnel = FunnelAnalysis()
        self.comparison = Comparison()
        self.causal = CausalInference()
        self.user_research = UserResearch()
        self.prediction = Prediction()
        self.abtest = ABTest()
        self.timeseries = TimeSeries()
        self.business = Business()
        self.cross_validation = CrossValidation()
        self.storytelling = Storytelling(output_dir)

    def load_goal(self, goal: str) -> str:
        """
        如果goal是一个文件路径（PDF/TXT/MD），则提取文件内容。
        否则直接返回goal字符串。

        支持格式：
          - .pdf  → PDF文字提取（pdfminer或pymupdf）
          - .txt  → 纯文本
          - .md   → Markdown（当纯文本处理）
          - .docx → Word文档（python-docx）
          - .csv  → 读取为字符串
        """
        if not isinstance(goal, str):
            return str(goal)

        path = goal.strip()
        is_path = (
            os.path.isfile(path) or
            (len(path) < 512 and any(path.endswith(ext) for ext in ['.pdf', '.txt', '.md', '.markdown', '.docx', '.csv']))
        )

        if not is_path:
            return goal

        if not os.path.isfile(path):
            return goal

        ext = os.path.splitext(path)[1].lower()

        if ext == '.pdf':
            try:
                from pdfminer.high_level import extract_text
                text = extract_text(path)
                return text.strip() if text else goal
            except ImportError:
                try:
                    import fitz
                    doc = fitz.open(path)
                    pages = []
                    for page in doc:
                        pages.append(page.get_text())
                    return '\n'.join(pages).strip()
                except ImportError:
                    return f"[PDF文件存在但无法解析，请安装pdfminer或pymupdf: {path}]"
            except Exception as e:
                return f"[PDF解析失败: {e}]"

        elif ext in ('.txt', '.md', '.markdown', '.csv'):
            try:
                with open(path, 'r', encoding='utf-8', errors='replace') as f:
                    return f.read().strip()
            except Exception as e:
                return f"[文件读取失败: {e}]"

        elif ext == '.docx':
            try:
                from docx import Document
                doc = Document(path)
                return '\n'.join([p.text for p in doc.paragraphs]).strip()
            except ImportError:
                return f"[docx解析需要python-docx库: {path}]"
            except Exception as e:
                return f"[docx解析失败: {e}]"

        return goal

    def run_precheck(self, df: pd.DataFrame, check_normal: bool = False) -> Dict:
        results = {
            'missing': self.precheck.check_missing(df),
            'variance': self.precheck.check_variance(df),
            'sample_size': self.precheck.check_sample_size(df)
        }
        if check_normal:
            for col in df.select_dtypes(include=[np.number]).columns[:3]:
                results[f'dist_{col}'] = self.precheck.check_distribution(df, col)
        all_pass = all(r.get('pass', True) for r in results.values())
        results['pass'] = all_pass
        results['message'] = "前置检查通过" if all_pass else "前置检查发现问题，建议先处理数据"
        return results

    def analyze(self, df: pd.DataFrame, goal: str,
                analysis_type: str, params: Dict,
                run_precheck: bool = True,
                generate_report: bool = True) -> Dict:
        # 自动识别并提取PDF/TXT/MD等文件内容
        goal_text = self.load_goal(goal)
        result = {'goal': goal_text, 'analysis_type': analysis_type, 'params': params}
        if run_precheck:
            result['precheck'] = self.run_precheck(df)
        if analysis_type == 'attribution':
            result['data'] = self.attribution.delta_attribution(
                df, params['value_col'], params['group_col'], params['period_col'],
                params.get('period_values'))
        elif analysis_type == 'lmdi':
            result['data'] = self.attribution.lmdi_decompose(
                df, params['factors'], params['result_col'], params.get('group_col'))
        elif analysis_type == 'funnel':
            result['data'] = self.funnel.funnel_conversion(
                df, params['step_cols'])
        elif analysis_type == 'comparison':
            g1 = df[df[params.get('group_col', 'group')]==params.get('group_a','A')][params['value_col']]
            g2 = df[df[params.get('group_col', 'group')]==params.get('group_b','B')][params['value_col']]
            result['data'] = self.comparison.ttest_independent(g1, g2)
        elif analysis_type == 'pareto':
            result['data'] = self.comparison.pareto_analysis(
                df, params['value_col'], params['category_col'])
        elif analysis_type == 'did':
            result['data'] = self.causal.difference_in_differences(
                df, params['outcome_col'], params['group_col'], params['period_col'],
                params.get('treatment_value','treatment'),
                params.get('control_value','control'),
                params.get('pre_value','pre'),
                params.get('post_value','post'))
        elif analysis_type == 'clustering':
            result_df, result['data'] = self.user_research.kmeans_clustering(
                df, params['feature_cols'], params.get('n_clusters'))
            result['labeled_data'] = result_df
        elif analysis_type == 'regression':
            result['data'] = self.prediction.linear_regression_with_vif(
                df, params['target_col'], params['feature_cols'])
        elif analysis_type == 'rf':
            result['data'] = self.prediction.random_forest_with_importance(
                df, params['target_col'], params['feature_cols'], params.get('task','regression'))
        elif analysis_type == 'ab_ttest':
            result['data'] = self.abtest.ab_test_ttest(
                df, params['value_col'], params['group_col'],
                params.get('group_a','A'), params.get('group_b','B'))
        elif analysis_type == 'ab_chisquare':
            result['data'] = self.abtest.ab_test_chisquare(
                df, params['conversion_col'], params['group_col'],
                params.get('group_a','A'), params.get('group_b','B'))
        elif analysis_type == 'ab_power':
            result['data'] = self.abtest.ab_test_power(
                df, params['value_col'], params['group_col'],
                params.get('group_a','A'), params.get('group_b','B'))
        elif analysis_type == 'stl':
            result['data'] = self.timeseries.stl_decomposition(
                df, params['date_col'], params['value_col'], params.get('period', 12))
        elif analysis_type == 'anomaly':
            result['labeled_data'], result['data'] = self.timeseries.anomaly_detection(
                df, params['value_col'], params.get('method','iqr'))
        elif analysis_type == 'boston':
            result['data'] = self.business.boston_matrix(
                df, params['product_col'], params['market_growth_col'],
                params['market_share_col'], params['revenue_col'])
        elif analysis_type == 'dupont':
            result['data'] = self.business.dupont_roe(
                df, params['net_profit_col'], params['revenue_col'],
                params['assets_col'], params['equity_col'])
        elif analysis_type == 'break_even':
            result['data'] = self.business.break_even(
                df, params['fixed_cost_col'], params['variable_cost_col'], params['price_col'])
        return result

    def attribution_analysis(self, df: pd.DataFrame, value_col: str,
                             group_col: str, period_col: str) -> Dict:
        return self.analyze(df=df, goal=f"分析{value_col}变化原因", analysis_type='attribution',
                          params={'value_col': value_col, 'group_col': group_col, 'period_col': period_col})

    def did_analysis(self, df: pd.DataFrame, outcome_col: str, group_col: str,
                     period_col: str, run_precheck: bool = True, **kwargs) -> Dict:
        return self.analyze(df=df, goal=f"评估干预对{outcome_col}的因果效果",
                          analysis_type='did',
                          params={'outcome_col': outcome_col, 'group_col': group_col,
                                  'period_col': period_col, **kwargs},
                          run_precheck=run_precheck)

    def clustering_analysis(self, df: pd.DataFrame, feature_cols: List[str],
                            n_clusters: int = None, run_precheck: bool = True) -> Dict:
        return self.analyze(df=df, goal="对用户进行自动分群", analysis_type='clustering',
                          params={'feature_cols': feature_cols, 'n_clusters': n_clusters},
                          run_precheck=run_precheck)

    def pareto_analysis(self, df: pd.DataFrame, value_col: str,
                         category_col: str) -> Dict:
        return self.analyze(df=df, goal=f"对{category_col}进行帕累托ABC分类",
                          analysis_type='pareto',
                          params={'value_col': value_col, 'category_col': category_col})

    def ab_test(self, df: pd.DataFrame, value_col: str, group_col: str,
                 method: str = 'ttest', **kwargs) -> Dict:
        atype = {'ttest': 'ab_ttest', 'chisquare': 'ab_chisquare', 'power': 'ab_power'}.get(method, 'ab_ttest')
        return self.analyze(df=df, goal="A/B测试效果评估", analysis_type=atype,
                          params={'value_col': value_col, 'group_col': group_col, **kwargs})

    def funnel_analysis(self, df: pd.DataFrame, step_cols: List[str]) -> Dict:
        return self.analyze(df=df, goal="漏斗转化分析", analysis_type='funnel',
                          params={'step_cols': step_cols})

    def boston_analysis(self, df: pd.DataFrame, product_col: str,
                         market_growth_col: str, market_share_col: str,
                         revenue_col: str) -> Dict:
        return self.analyze(df=df, goal="波士顿矩阵分析", analysis_type='boston',
                          params={'product_col': product_col, 'market_growth_col': market_growth_col,
                                  'market_share_col': market_share_col, 'revenue_col': revenue_col})

    def dupont_analysis(self, df: pd.DataFrame, net_profit_col: str,
                         revenue_col: str, assets_col: str,
                         equity_col: str) -> Dict:
        return self.analyze(df=df, goal="杜邦ROE分解", analysis_type='dupont',
                          params={'net_profit_col': net_profit_col, 'revenue_col': revenue_col,
                                  'assets_col': assets_col, 'equity_col': equity_col})

    def break_even_analysis(self, df: pd.DataFrame, fixed_cost_col: str,
                              variable_cost_col: str, price_col: str) -> Dict:
        return self.analyze(df=df, goal="盈亏平衡分析", analysis_type='break_even',
                          params={'fixed_cost_col': fixed_cost_col,
                                  'variable_cost_col': variable_cost_col, 'price_col': price_col})

    def stl_decomposition(self, df: pd.DataFrame, date_col: str,
                          value_col: str, period: int = 12) -> Dict:
        """STL时序分解：趋势+季节+残差"""
        return self.analyze(df=df, goal="时序趋势分解", analysis_type='stl',
                          params={'date_col': date_col, 'value_col': value_col, 'period': period})

    def anomaly_detection(self, df: pd.DataFrame, value_col: str,
                           method: str = 'iqr') -> Dict:
        """异常值检测（IQR / Z-score）"""
        return self.analyze(df=df, goal="异常值检测", analysis_type='anomaly',
                          params={'value_col': value_col, 'method': method})


if __name__ == '__main__':
    print("="*70)
    print("data-scientist-core v1.3 自测")
    print("="*70)
    ds = DataScientistCore(output_dir='./test_output')
    np.random.seed(42)

    # Test 1: 归因分析
    print("\n【测试1】归因分析（Delta法）")
    df1 = pd.DataFrame({
        'channel': ['APP','APP','小程序','小程序','H5','H5'],
        'month': ['2026-01','2026-02','2026-01','2026-02','2026-01','2026-02'],
        'GMV': [100000,85000,80000,75000,30000,25000]
    })
    r1 = ds.attribution_analysis(df1, 'GMV', 'channel', 'month')
    print(f"  ✓ 归因完成，Top1贡献: {r1['data'].iloc[0]['channel'] if len(r1['data']) > 0 else 'N/A'}")

    # Test 2: DID
    print("\n【测试2】DID因果推断")
    df2 = pd.DataFrame({
        'group': ['treatment']*100 + ['control']*100,
        'period': ['pre']*50 + ['post']*50 + ['pre']*50 + ['post']*50,
        'outcome': list(np.random.normal(100,10,50)) + list(np.random.normal(115,10,50)) +
                   list(np.random.normal(100,10,50)) + list(np.random.normal(105,10,50))
    })
    r2 = ds.did_analysis(df2, 'outcome', 'group', 'period')
    print(f"  ✓ DID净效果: {r2['data']['did_estimate']}")

    # Test 3: AB Test
    print("\n【测试3】A/B测试（t检验）")
    df3 = pd.DataFrame({'value': list(np.random.normal(100,15,200)) + list(np.random.normal(108,15,200)),
                         'group': ['A']*200 + ['B']*200})
    r3 = ds.ab_test(df3, 'value', 'group', 'ttest')
    print(f"  ✓ p值: {r3['data']['p_value']:.4f}，效应: {r3['data']['effect_size']}")

    # Test 4: AB功效分析
    print("\n【测试4】A/B功效分析")
    r4 = ds.ab_test(df3, 'value', 'group', 'power')
    print(f"  ✓ MDE: {r4['data']['mde']:.4f}，obs_diff: {r4['data']['observed_effect']:.4f}")

    # Test 5: 聚类
    print("\n【测试5】用户分群（K-Means）")
    df5 = pd.DataFrame({'recency': np.random.exponential(30,200),
                         'frequency': np.random.poisson(5,200),
                         'monetary': np.random.gamma(2,100,200)})
    r5 = ds.clustering_analysis(df5, ['recency','frequency','monetary'])
    print(f"  ✓ 分群数: {len(r5['data'])}，Top簇: {list(r5['data'].keys())[:3]}")

    # Test 6: 漏斗
    print("\n【测试6】漏斗转化分析")
    df6 = pd.DataFrame({'uv':[10000],'click':[3000],'order':[600],'pay':[480]})
    r6 = ds.funnel_analysis(df6, ['uv','click','order','pay'])
    print(f"  ✓ 整体转化: {r6['data']['overall_conversion_rate']}%")

    # Test 7: 波士顿矩阵
    print("\n【测试7】波士顿矩阵")
    df7 = pd.DataFrame({'product':['P1','P2','P3','P4'],
                         'growth':[15,5,20,2],
                         'share':[0.3,0.6,0.1,0.4],
                         'gmv':[100,200,50,80]})
    r7 = ds.boston_analysis(df7, 'product', 'growth', 'share', 'gmv')
    print(f"  ✓ 矩阵完成，类别: {r7['data']['boston_class'].tolist()}")

    # Test 8: 杜邦ROE
    print("\n【测试8】杜邦ROE分解")
    df8 = pd.DataFrame({'profit':[50]*10,'revenue':[500]*10,'assets':[1000]*10,'equity':[400]*10})
    r8 = ds.dupont_analysis(df8, 'profit', 'revenue', 'assets', 'equity')
    print(f"  ✓ ROE: {r8['data']['roe_components']['roe']:.4f}，类型: {r8['data']['diagnosis']}")

    print("\n" + "="*70)
    print("全部测试完成！")
    print("="*70)
