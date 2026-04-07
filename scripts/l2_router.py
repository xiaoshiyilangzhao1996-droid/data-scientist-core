# -*- coding: utf-8 -*-
"""
l2_router.py — L2 语义路由引擎 v1.0
=====================================
从 analytics-compass 的 26 个分析模式出发，
对用户分析目标做语义匹配，返回置信度排序的方法组合。

设计原则（来自 analytics-compass）：
  第二层只回答"用什么方法"，不执行计算
  与第三层完全解耦：通过方法名（函数签名）而非路径绑定
  前置检查 + 交叉验证是 v2.0 能力，这里先完成路由能力

26 个模式（2026-04-03 确认版）：
  A 归因分析：  A1维度拆解 · A2 LMDI乘法 · A3链式因果 · A4组间组内 · A5分层归因
  B 对比分析：  B1 Welch t检验 · B2 帕累托分析 · B3 分层对比
  C 漏斗分析：  C1路径漏斗 · C2留存漏斗 · C3转化归因
  D 用户研究：  D1 K-Means聚类 · D2 流失建模 · D3 画像对比 · D4 价值分层
  E 因果推断：  E1 DID双重差分 · E2 PSM倾向得分 · E3 Uplift增益
  F 时序分析：  F1 STL趋势分解 · F2 异常检测
  G 经营决策：  G1 杜邦ROE · G2 波士顿矩阵 · G3 盈亏平衡
  H 预测建模：  H1 随机森林 · H2 线性回归+VIF · H3 ROC/AUC

路由算法：BM25 + 层级Boost
  1. 分词 + 词干提取
  2. 对每个 Pattern 计算 BM25(query, pattern_keywords)
  3. 层级 Boost：A/B/C 组（归因/对比/漏斗）> D/E/F 组（用户/因果/时序）> G/H 组（决策/预测）
  4. 超过阈值才返回，防止误路由
  5. 多标签路由：用户问"破损率归因+场地对比" → 同时触发 A1+B1
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field


# ==============================================================================
# 路由模式库（来自 analytics-compass ROUTING_MAP.md）
# ==============================================================================

@dataclass
class Pattern:
    """单个分析模式"""
    code: str          # A1, B2, ...
    name: str          # Delta维度拆解
    group: str         # A归因 B对比 C漏斗 ...
    group_name: str    # 归因分析
    business_keywords: List[str]   # 触发关键词（中英混合，分数最高的词）
    business_examples: List[str]  # 示例问题
    l3_methods: List[str]         # 对应L3方法名列表
    l3_module: str                # 方法所在模块
    pre_check: Optional[str] = None      # 前置检查
    confidence_boost: float = 1.0         # 置信度 Boost
    description: str = ""


PATTERNS: List[Pattern] = [
    # ── A 归因分析 ────────────────────────────────────────────────────────
    Pattern(
        code="A1", name="Delta维度拆解", group="A", group_name="归因分析",
        business_keywords=[
            "归因", "贡献", "责任", "拖累", "最大", "top", "排序", "排名",
            "哪个省", "哪个场地", "哪个组", "谁的责任", "贡献度", "同比恶化",
            "delta", "attribution", "contribution", "breakdown",
            "最高", "最多", "排序", "责任场地",
        ],
        business_examples=[
            "哪个省的理赔最多？",
            "破损率恶化是谁的责任？",
            "华东仓为什么比华南仓差？",
        ],
        l3_methods=["delta_attribution"],
        l3_module="attribution",
        pre_check="dims列完整性 + 缺失率<10%",
        confidence_boost=1.2,
        description="加法型归因，适合总量拆解到维度"
    ),
    Pattern(
        code="A2", name="LMDI乘法因子归因", group="A", group_name="归因分析",
        business_keywords=[
            "量增", "价增", "因子", "驱动", "乘法", "lmdi", "乘积",
            "是量的问题还是价的问题", "收入下降是量还是价",
            "gmv下降原因", "因子分解",
        ],
        business_examples=[
            "收入下降是单量减少还是客单价降低导致的？",
            "理赔增长是件数涨了还是件均涨了？",
        ],
        l3_methods=["lmdi_decompose"],
        l3_module="attribution",
        pre_check="不允许零值，零值替换或改用加法归因",
        description="乘法因子LMDI分解，量化量增/率增各自贡献"
    ),
    Pattern(
        code="A3", name="链式序贯归因", group="A", group_name="归因分析",
        business_keywords=[
            "因果", "链式", "顺序", "先后", "传导", "先什么后什么",
            "chain", "sequential",
            "破损是单量先增还是破损率先恶化",
        ],
        business_examples=[
            "用户流失是一开始就流失还是逐渐流失？",
            "破损增加是单量先涨还是破损率先恶化？",
        ],
        l3_methods=["chain_decompose"],
        l3_module="attribution",
        pre_check="必须有明确因果顺序",
        description="因果序贯归因，因果链替换"
    ),
    Pattern(
        code="A4", name="组间组内分解", group="A", group_name="归因分析",
        business_keywords=[
            "结构", "比率变化", "率变化", "占比变化", "结构效应",
            "是结构问题还是场地自身", "between", "within",
            "破损率上升是结构问题吗",
        ],
        business_examples=[
            "破损率上升是结构问题还是场地自身问题？",
            "利润率下降是产品结构变化还是单品利润恶化？",
        ],
        l3_methods=["between_within_decompose"],
        l3_module="attribution",
        pre_check="需要 period/base/curr 格式",
        description="比率型指标归因，区分结构效应和场地自身效应"
    ),
    Pattern(
        code="A5", name="分层归因", group="A", group_name="归因分析",
        business_keywords=[
            "分层", "高价值", "低价值", "价值分层", "分层归因",
            "stratified",
            "高价值货物差错", "VIP客户分析",
        ],
        business_examples=[
            "高价值货物和普通货物的差错率差异？",
            "高净值用户和普通用户的流失率分层对比？",
        ],
        l3_methods=["delta_attribution"],
        l3_module="attribution",
        description="先分层（value tier）再做归因，适合高价值分层场景"
    ),

    # ── B 对比分析 ────────────────────────────────────────────────────────
    Pattern(
        code="B1", name="Welch t检验", group="B", group_name="对比分析",
        business_keywords=[
            "对比", "差异", "显著", "t检验", "ttest", "两组", "两组差异",
            "华东", "华南", "A组", "B组", "是否显著", "统计显著",
            "control", "treatment", "abtest", "A/B",
            "实验组", "对照组",
        ],
        business_examples=[
            "华东和华南的破损率差异是否显著？",
            "新算法是否比旧算法好？",
        ],
        l3_methods=["ttest_independent", "effect_size_cohens_d"],
        l3_module="statistical",
        pre_check="正态性 + Levene方差齐 + 样本量≥30，n<30用非参数",
        confidence_boost=1.1,
        description="Welch's t检验，互联网A/B首选，不假设方差相等"
    ),
    Pattern(
        code="B2", name="帕累托分析", group="B", group_name="对比分析",
        business_keywords=[
            "帕累托", "二八", "80/20", "重点", "Top", "排序",
            "ABC分类", "重点管", "pareto",
            "哪20%差错占了80%",
        ],
        business_examples=[
            "80%的理赔来自哪20%的场地？",
            "哪些差错类型需要重点管控？",
        ],
        l3_methods=["pareto_analysis"],
        l3_module="business",
        description="80/20法则，ABC分类，重点场地识别"
    ),
    Pattern(
        code="B3", name="分层对比", group="B", group_name="对比分析",
        business_keywords=[
            "分层对比", "率对比", "标准化", "归一化", "消除",
            "高低价值", "新老用户",
            "分层后的比率能直接比吗",
        ],
        business_examples=[
            "高低价值客户的流失率能直接对比吗？",
            "新老用户的转化率如何标准化对比？",
        ],
        l3_methods=["delta_attribution", "ttest_independent"],
        l3_module="statistical",
        description="分层后比比率，消除量纲差异"
    ),

    # ── C 漏斗分析 ────────────────────────────────────────────────────────
    Pattern(
        code="C1", name="线性链路漏斗", group="C", group_name="漏斗分析",
        business_keywords=[
            "漏斗", "链路", "转化", "流失", "流失率",
            "funnel", "conversion",
            "曝光到下单哪里流失最多",
        ],
        business_examples=[
            "用户从浏览到下单哪里流失最严重？",
            "理赔处理链路：提交→审核→付款哪里最慢？",
        ],
        l3_methods=["funnel_analysis"],
        l3_module="statistical",
        description="多层漏斗分解，追踪差错链路"
    ),
    Pattern(
        code="C2", name="分支漏斗", group="C", group_name="漏斗分析",
        business_keywords=[
            "分支", "新老用户", "不同渠道", "新老客",
            "新老用户漏斗差异",
        ],
        business_examples=[
            "新老用户的理赔处理速度有何差异？",
            "不同渠道用户的转化漏斗有何不同？",
        ],
        l3_methods=["funnel_analysis"],
        l3_module="statistical",
        description="分组漏斗，对比不同群体的漏斗"
    ),
    Pattern(
        code="C3", name="正逆向双向漏斗", group="C", group_name="漏斗分析",
        business_keywords=[
            "逆向", "沉默", "活跃", "流失节点",
            "双向漏斗",
            "用户从活跃到沉默的转折点",
        ],
        business_examples=[
            "用户从活跃到沉默的转折点在哪里？",
            "从下单到退货的正逆向链路分析",
        ],
        l3_methods=["funnel_analysis"],
        l3_module="statistical",
        description="正逆向双向漏斗，识别激活和流失节点"
    ),

    # ── D 用户研究 ────────────────────────────────────────────────────────
    Pattern(
        code="D1", name="同期群分析", group="D", group_name="用户研究",
        business_keywords=[
            "同期群", "cohort", "留存", "新用户留存",
            "本月新用户", "对比上月",
            "新用户留存是否比上月好", "分群", "用户分层",
        ],
        business_examples=[
            "本月新增用户的30日留存率是否比上月好？",
            "不同渠道用户的留存差异？",
        ],
        l3_methods=["cohort_analysis"],
        l3_module="statistical",
        description="同期群Cohort分析，留存对比"
    ),
    Pattern(
        code="D2", name="K-Means自然分群", group="D", group_name="用户研究",
        business_keywords=[
            "分群", "聚类", "kmeans", "自然群体", "发现",
            "用户", "用户分层", "分成哪几类", "分为哪几类",
            "用户可以分为几类", "用户画像", "自然分群",
        ],
        business_examples=[
            "用户可以分成哪几类？",
            "基于行为的客户自然分层？",
        ],
        l3_methods=["kmeans_clustering"],
        l3_module="ml",
        description="K-Means聚类，肘部法则自动K"
    ),
    Pattern(
        code="D3", name="流失预测模型", group="D", group_name="用户研究",
        business_keywords=[
            "流失", "流失预警", "流失预测", "即将流失",
            "churn", "流失风险", "流失模型",
            "哪些用户即将流失",
        ],
        business_examples=[
            "哪些用户即将流失？",
            "理赔高峰期后哪些场地面临高流失风险？",
        ],
        l3_methods=["logistic_regression", "random_forest"],
        l3_module="ml",
        description="逻辑回归/随机森林流失预测"
    ),
    Pattern(
        code="D4", name="RFM价值分层", group="D", group_name="用户研究",
        business_keywords=[
            "rfm", "高价值", "价值分层", "客户分层",
            "VIP客户", "高净值",
        ],
        business_examples=[
            "哪些是高价值用户（RFM综合得分Top 20%）？",
            "如何对客户做价值分层？",
        ],
        l3_methods=["kmeans_clustering"],
        l3_module="ml",
        description="RFM×阈值分层"
    ),

    # ── E 因果推断 ────────────────────────────────────────────────────────
    Pattern(
        code="E1", name="A/B测试", group="E", group_name="因果推断",
        business_keywords=[
            "abtest", "ab测试", "A/B", "实验", "显著性",
            "新功能有效吗", "提升多少", "显著提升",
            "随机分组", "对照组", "算法效果",
            "CUPED", "功效", "样本量", "效果评估",
            "新算法", "旧算法",
        ],
        business_examples=[
            "新打包算法能将破损率降低多少？",
            "这个功能上线后有显著提升吗？",
        ],
        l3_methods=["abtest_full_analysis", "CUPED_variance_reduction",
                     "sequential_test", "multiple_testing_correction"],
        l3_module="statistical",
        pre_check="样本量 + 功效预分析，功效<0.8时结论降级",
        confidence_boost=1.3,
        description="A/B一站式分析，CUPED降方差，Sequential防Peeking"
    ),
    Pattern(
        code="E2", name="DID双重差分", group="E", group_name="因果推断",
        business_keywords=[
            "did", "双重差分", "净增量", "无随机分组",
            "大促增量", "政策效果", "活动效果",
            "新场地效果", "无法随机分组", "DID",
            "净效果是多少", "去掉趋势后",
        ],
        business_examples=[
            "大促活动的净增量是多少？",
            "新场地相比老场地能带来多少增量？",
        ],
        l3_methods=["did_estimate"],
        l3_module="causal",
        pre_check="平行趋势检验（干预前p>0.05），趋势被拒→结论偏误",
        confidence_boost=1.2,
        description="DID双重差分，控制时间趋势，剥离净效应"
    ),
    Pattern(
        code="E3", name="PSM倾向得分匹配", group="E", group_name="因果推断",
        business_keywords=[
            "psm", "倾向得分", "匹配", "选择偏差", "校正",
            "VIP效果", "样本偏差",
            "对照组和处理组特征差异大",
        ],
        business_examples=[
            "VIP用户的客单价高是真的还是选样偏差？",
            "参与活动的用户和未参与用户的真实差异？",
        ],
        l3_methods=["ps_match", "ps_weighting"],
        l3_module="causal",
        pre_check="倾向得分分布overlap，无overlap则PSM失效",
        description="PSM最近邻匹配，控制选择偏差"
    ),

    # ── F 时序分析 ────────────────────────────────────────────────────────
    Pattern(
        code="F1", name="STL趋势分解", group="F", group_name="时序分析",
        business_keywords=[
            "趋势", "周期", "STL", "趋势分解", "去掉周期",
            "seasonal", "趋势方向",
            "指标是在持续上升还是周期波动",
        ],
        business_examples=[
            "破损率是持续恶化还是在周期波动？",
            "剔除季节因素后的真实趋势是什么？",
        ],
        l3_methods=["seasonal_decompose"],
        l3_module="time_series",
        pre_check="数据点≥2×周期，n不足无法分解",
        description="STL三成分分解，Trend+Seasonal+Residual"
    ),
    Pattern(
        code="F2", name="异常检测", group="F", group_name="时序分析",
        business_keywords=[
            "异常", "异常点", "突增", "突降", "outlier", "anomaly",
            "有哪些异常日期", "数据异常",
            "哪里有异常",
        ],
        business_examples=[
            "有哪些日期的理赔额出现异常突增？",
            "哪些网点的指标数据异常？",
        ],
        l3_methods=["anomaly_detection"],
        l3_module="time_series",
        pre_check="数据点≥20，n<20异常检测不可靠",
        description="多方法异常检测（3σ/IQR/Z-score/ESD），自动标记异常"
    ),

    # ── G 经营决策 ────────────────────────────────────────────────────────
    Pattern(
        code="G1", name="杜邦ROE拆解", group="G", group_name="经营决策",
        business_keywords=[
            "杜邦", "ROE", "财务", "盈利", "股东回报",
            "净利率", "资产周转", "权益乘数",
            "ROE高是净利率高还是杠杆高",
        ],
        business_examples=[
            "ROE改善的主要驱动是什么？",
            "是净利率提升还是资产周转加速导致的ROE改善？",
        ],
        l3_methods=["dupont_decompose"],
        l3_module="business",
        description="ROE五因子杜邦拆解，定位财务改善杠杆"
    ),
    Pattern(
        code="G2", name="波士顿矩阵", group="G", group_name="经营决策",
        business_keywords=[
            "波士顿", "BCG", "四象限", "资源分配", "优先",
            "业务单元", "优先级", "明星", "金牛",
            "各业务单元优先级怎么排",
        ],
        business_examples=[
            "各一级条线的资源配置优先级？",
            "哪些场地是明星业务哪些是瘦狗？",
        ],
        l3_methods=["boston_matrix"],
        l3_module="business",
        description="四象限资源分配：明星/金牛/问题/瘦狗"
    ),
    Pattern(
        code="G3", name="盈亏平衡", group="G", group_name="经营决策",
        business_keywords=[
            "盈亏", "保本", "安全边际", "新业务",
            "需要多少量才能盈利",
        ],
        business_examples=[
            "新业务的盈亏平衡点是多少？",
            "成本上涨10%后利润影响多大？",
        ],
        l3_methods=["break_even_analysis", "sensitivity_analysis"],
        l3_module="business",
        description="盈亏平衡 + 敏感性分析"
    ),
    Pattern(
        code="G4", name="帕累托ABC经营", group="G", group_name="经营决策",
        business_keywords=[
            "重点管", "20%", "差错治理", "商品管理",
            "ABC分类", "帕累托",
            "应该重点管控哪类差错",
        ],
        business_examples=[
            "应该重点管控哪20%的差错类型？",
            "哪类商品贡献了80%的理赔额？",
        ],
        l3_methods=["pareto_analysis"],
        l3_module="business",
        description="帕累托ABC分类，重点治理"
    ),

    # ── H 预测建模 ────────────────────────────────────────────────────────
    Pattern(
        code="H1", name="随机森林分类", group="H", group_name="预测建模",
        business_keywords=[
            "随机森林", "预测", "分类", "random", "forest",
            "用户会流失吗", "会发生吗",
        ],
        business_examples=[
            "哪些用户最可能流失？",
            "哪些场地最可能发生高破损？",
        ],
        l3_methods=["random_forest"],
        l3_module="ml",
        description="随机森林分类/回归，集成学习"
    ),
    Pattern(
        code="H2", name="线性回归+VIF", group="H", group_name="预测建模",
        business_keywords=[
            "线性回归", "预测", "销售额", "VIF", "共线性",
            "回归", "线性关系",
            "下月GMV预计多少",
        ],
        business_examples=[
            "下月理赔额预计是多少？",
            "哪些因素驱动了理赔额变化？",
        ],
        l3_methods=["linear_regression"],
        l3_module="ml",
        description="线性回归+VIF共线性诊断"
    ),
    Pattern(
        code="H3", name="ROC/AUC评估", group="H", group_name="预测建模",
        business_keywords=[
            "roc", "auc", "AUC", "ROC曲线",
            "模型效果", "区分能力", "最优阈值",
        ],
        business_examples=[
            "流失预测模型的效果如何？最优阈值是多少？",
            "哪个模型的区分能力最强？",
        ],
        l3_methods=["roc_analysis"],
        l3_module="ml",
        description="ROC曲线分析，AUC评估"
    ),
]


# ==============================================================================
# BM25 路由算法
# ==============================================================================

def _text_for_match(text: str) -> str:
    """将文本转为适合关键词匹配的小写形式"""
    return text.lower()


def _tokenize_kw(text: str) -> list:
    """关键词分词：英文小写+数字，保留完整中文词"""
    text = text.lower()
    en = re.findall(r"[a-z0-9]{2,}", text)
    zh = re.findall(r"[\u4e00-\u9fff]+", text)
    return en + zh

def _exact_overlap_score(goal_text: str, pattern: Pattern) -> float:
    """
    精确关键词匹配评分（中文友好版）
    对 pattern.business_keywords 在目标文本中做整词精确匹配
    避免中文 n-gram 碎片化问题
    """
    goal_lower = goal_text.lower()
    hits = 0
    hit_details = []
    for kw in pattern.business_keywords:
        if kw.lower() in goal_lower:
            hits += 1
            hit_details.append(kw)
    # Jaccard-like 评分
    if not pattern.business_keywords:
        return 0.0
    base_score = hits / len(pattern.business_keywords)
    # Exact match bonus: 全匹配额外加 0.5
    exact_bonus = 0.5 if hits == len(pattern.business_keywords) else 0.0
    return base_score + exact_bonus * 0.1

def bm25_score(query_tokens: List[str], doc_tokens: List[str], avg_dl: float, doc_lens: List[int], k1=1.5, b=0.75) -> float:
    """BM25 评分（英文词专用）"""
    doc_set = set(doc_tokens)
    score = 0.0
    for qt in query_tokens:
        if qt in doc_set:
            tf = doc_tokens.count(qt)
            score += (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * len(doc_tokens) / avg_dl))
    return score


class SemanticRouter:
    """
    L2 语义路由引擎
    输入：用户分析目标（自然语言）
    输出：按置信度排序的 Pattern 列表 + 对应 L3 方法组合
    """

    def __init__(self, patterns: List[Pattern] = None):
        self.patterns = patterns or PATTERNS
        # 预计算每个 pattern 的关键词 token
        self._pattern_tokens: Dict[str, List[str]] = {}
        for p in self.patterns:
            tokens = []
            for kw in p.business_keywords:
                tokens.extend(_tokenize_kw(kw))
            self._pattern_tokens[p.code] = tokens

    def route(self, goal: str, top_k: int = 3, threshold: float = 0.15) -> List[Dict]:
        """
        路由主函数

        参数：
            goal: 用户分析目标自然语言
            top_k: 返回前k个最高置信度模式
            threshold: 最低置信度阈值（归一化分数）

        返回：
            [{"pattern": Pattern, "score": float, "l3_methods": [...]}]
        """
        goal_lower = goal.lower()
        goal_tokens = re.findall(r'[a-z0-9]{2,}', goal_lower)
        if not goal_lower:
            return []

        # 计算每个模式的分数：中文精确匹配 + 英文BM25
        scores = []
        avg_doc_len = sum(len(t) for t in self._pattern_tokens.values()) / max(len(self._pattern_tokens), 1)
        doc_lens = [len(t) for t in self._pattern_tokens.values()]

        for p in self.patterns:
            # ── 英文 BM25 ────────────────────────────────
            bm = bm25_score(goal_tokens, self._pattern_tokens[p.code], avg_doc_len, doc_lens)
            # ── 中文精确匹配 ──────────────────────────
            zh_hits = sum(1 for kw in p.business_keywords
                         if ('a' <= kw[0] <= 'z' or 'A' <= kw[0] <= 'Z' or '0' <= kw[0] <= '9') is False  # 非英文
                         and kw.lower() in goal_lower)
            # ── 英文关键词命中 ────────────────────────
            en_hits = sum(1 for kw in p.business_keywords
                         if 'a' <= kw.lower()[0] <= 'z'
                         and kw.lower() in goal_lower)
            # ── 综合分数 ───────────────────────────────
            # 归一化到 [0, 1]：中文命中最重要，英文 BM25 辅助
            zh_score = zh_hits / max(len(p.business_keywords), 1)
            en_score = bm / max(avg_doc_len, 1)  # 归一化
            score = zh_score * 2.0 + en_score * 0.5
            scores.append((p, score))

        # 排序
        scores.sort(key=lambda x: x[1], reverse=True)

        # 归一化
        max_score = scores[0][1] if scores else 1.0
        results = []
        for p, raw_score in scores[:top_k]:
            norm = raw_score / max_score if max_score > 0 else 0
            if norm >= threshold:
                results.append({
                    "pattern": p,
                    "score": round(norm, 3),
                    "raw_score": round(raw_score, 3),
                    "l3_methods": p.l3_methods,
                    "l3_module": p.l3_module,
                    "pre_check": p.pre_check,
                    "description": p.description,
                })

        return results

    def route_group(self, goal: str) -> List[Dict]:
        """
        按组（A/B/C/D/E/F/G/H）聚合的路由结果
        返回每组最高置信度的 Pattern
        """
        all_results = self.route(goal, top_k=len(PATTERNS))
        group_best: Dict[str, Dict] = {}
        for r in all_results:
            g = r["pattern"].group
            if g not in group_best or r["score"] > group_best[g]["score"]:
                group_best[g] = r
        return sorted(group_best.values(), key=lambda x: x["score"], reverse=True)

    def explain(self, goal: str) -> str:
        """生成路由解释"""
        results = self.route(goal, top_k=3)
        if not results:
            return f"未找到匹配的分析模式（目标：{goal}）"
        lines = [f"分析目标：{goal}", ""]
        for r in results:
            p = r["pattern"]
            lines.append(f"  → [{p.code}] {p.group_name} · {p.name}")
            lines.append(f"    置信度：{r['score']:.0%} | L3方法：{', '.join(p.l3_methods)}")
            if p.pre_check:
                lines.append(f"    前置检查：{p.pre_check}")
            lines.append(f"    说明：{p.description}")
        return "\n".join(lines)


# ==============================================================================
# CLI 测试入口
# ==============================================================================

if __name__ == "__main__":
    import sys
    router = SemanticRouter()

    test_goals = [
        "破损率归因分析，定位责任场地",
        "华东和华南的破损率差异是否显著？",
        "哪些场地的理赔额最高？",
        "用户可以分成哪几类？",
        "流失预警：哪些用户即将流失",
        "破损率趋势如何，是持续恶化还是周期波动？",
        "新打包算法的效果评估",
        "大促活动带来的净增量是多少？",
    ]

    print(f"data-scientist L2 语义路由引擎 | {len(PATTERNS)} 个模式")
    print("=" * 60)

    for g in test_goals:
        print(f"\n目标：{g}")
        results = router.route(g, top_k=2)
        for r in results:
            p = r["pattern"]
            print(f"  → [{p.code}] {p.name} (置信度:{r['score']:.0%}) L3:{p.l3_methods}")
        print()
