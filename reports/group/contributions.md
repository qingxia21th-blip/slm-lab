# 成员贡献与交叉复现

本表依据成员报告、运行记录和已提交成果整理，A—D 分别为郭凌峰、林欣怡、李青霞、梁译匀。共同基线、数据读取、模型服务、推理接口和评分程序属于小组共享项目；各成员在此基础上负责自己的研究问题、实验对照和结果分析。

## 个人实验贡献

| 成员与方向 | 已完成的实际工作 | 代码与分析依据 |
| --- | --- | --- |
| A 郭凌峰：提示改进 | 根据 V1 联调问题修订 Prompt V2，加入知识点、关键条件与选项辨析要求；完成 200 题，分析格式修复、选项纠错、退步题及额外输出成本。 | [methods/prompt.py](../../methods/prompt.py)、[tests/test_prompt.py](../../tests/test_prompt.py)、[正式报告](../member-a-prompt/Prompt_V2正式实验报告.md) |
| B 林欣怡：少样本示例 | 复用已有少样本实现，固定示例来源与顺序，完成 1／3 示例各 200 题；新增逐题对齐、指标核验与分析报告，比较示例数量、格式变化、纠错和退步。 | [methods/fewshot.py](../../methods/fewshot.py)、[tools/analyze_b_fewshot.py](../../tools/analyze_b_fewshot.py)、[运行前计划](../member-b-fewshot/experiment_plan.md)、[实验报告](../member-b-fewshot/B_少样本实验报告.md) |
| C 李青霞：自检修正 | 在两轮自检流程中加入“复核格式无效时保留有效初答”的规则；完成 200 题、400 次调用，分析 25 题错改对、5 题对改错，并区分格式修复和有效选项纠错。 | [methods/selfcheck.py](../../methods/selfcheck.py)、[实验说明](../member-c-selfcheck/README.md) |
| D 梁译匀：采样投票 | 使用项目已有投票实现，完成 200 题、600 次采样；以首个候选作为单次采样对照，分析投票收益与成本，协同核对两次超时恢复记录，归档原始调用与失败案例。 | [methods/vote.py](../../methods/vote.py)、[个人分析](../member-d-vote/D-个人实验分析.md) |

## 正式实验编号

| 成员 | 原始运行记录 |
| --- | --- |
| A 郭凌峰 | [A-prompt-eval-200-v2](../member-a-prompt/runs/A-prompt-eval-200-v2/) |
| B 林欣怡 | [B-fewshot1-eval200-20261124](../member-b-fewshot/runs/B-fewshot1-eval200-20261124/)、[B-fewshot3-eval200-20261124](../member-b-fewshot/runs/B-fewshot3-eval200-20261124/) |
| C 李青霞 | [20261125-160618-188559-selfcheck](../member-c-selfcheck/runs/20261125-160618-188559-selfcheck/) |
| D 梁译匀 | [D-vote](../member-d-vote/runs/D-vote/) |

成果提交可追溯至 [A：eeb068d](https://github.com/qingxia21th-blip/slm-lab/commit/eeb068d036035231b50c5d5589ed7b051d6b8ffe)、[B：f03f553](https://github.com/qingxia21th-blip/slm-lab/commit/f03f55337c9e7108774276ee9603d1fbfe6c5618)、[C 合并归档：2f2a08a](https://github.com/qingxia21th-blip/slm-lab/commit/2f2a08a67cad45a59eb0bd247c9989c1b50bc133)、[D 归档：eda5b9d](https://github.com/qingxia21th-blip/slm-lab/commit/eda5b9d47234879eb981c10c3960625163378e44)。实际运行版本及未提交修改状态以各次 run.json 为准，成果提交时间不等同于实验运行时间。

## 交叉复现贡献

| 复现人 | 独立运行及核对工作 | 正式运行编号 |
| --- | --- | --- |
| 郭凌峰（A）→ 李青霞（C） | 完成两轮自检复现，核对 200 个最终答案及 400 段输出，保留超时续跑与环境差异。[复现报告](../reproduction/A-reproduce-C/README.md) | [A-repro-C-eval-200-20261125](../reproduction/A-reproduce-C/runs/A-repro-C-eval-200-20261125/) |
| 林欣怡（B）→ 梁译匀（D） | 完成 600 次采样及投票，核对当时公开的汇总指标和案例，保留原报告的核对范围。[复现报告](../reproduction/B-reproduce-D/README.md) | [D-vote-repro-B-eval-20261125](../reproduction/B-reproduce-D/runs/D-vote-repro-B-eval-20261125/) |
| 李青霞（C）→ 林欣怡（B） | 独立完成 1／3 示例各 200 题，核对题序、生成配置及逐题结果。[复现报告](../reproduction/C-reproduce-B/README.md) | [reproduce-B1-by-C-20261125-175619](../reproduction/C-reproduce-B/runs/reproduce-B1-by-C-20261125-175619/)、[reproduce-B3-by-C-20261125-175619](../reproduction/C-reproduce-B/runs/reproduce-B3-by-C-20261125-175619/) |
| 梁译匀（D）→ 郭凌峰（A） | 完成 Prompt V2 的 200 题复现，核对最终结果与模型原始回答，并说明耗时差异。[复现报告](../reproduction/D-reproduce-A/README.md) | [D-repro-A-prompt-v2](../reproduction/D-reproduce-A/runs/D-repro-A-prompt-v2/) |

## 共同工作与来源

共同参数分析使用全组基线及 B 的 0／1／3 示例对照，作为小组讨论效果与成本的依据。原始公共代码和辅助工具使用情况见[项目说明](../../README.md)、[初始联调记录](../../docs/history/联调记录.md)及各成员来源说明；本表不将复用初始实现计为个人从零开发。
