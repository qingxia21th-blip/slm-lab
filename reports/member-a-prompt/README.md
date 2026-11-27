# A：提示改进实验

A 研究在同一模型、固定题目和生成参数下，加入知识点识别、关键条件与选项辨析提示后，作答准确率、格式有效率及计算成本如何变化。正式方法为 Prompt V2，与全组共同基线对照。

## 正式材料

| 材料 | 内容 |
| --- | --- |
| [正式实验报告](Prompt_V2正式实验报告.md) | 方法、控制变量、结果、成本、错误分析及局限 |
| [实验设计](Prompt优化实验设计.md) | 改进假设与实验安排 |
| [运行配置](runs/A-prompt-eval-200-v2/run.json) | 题目、模型、生成参数及代码版本 |
| [结果汇总](runs/A-prompt-eval-200-v2/summary.json) | 总体与分科指标、格式和耗时 |
| [逐题结果](runs/A-prompt-eval-200-v2/predictions.jsonl)与[调用记录](runs/A-prompt-eval-200-v2/calls.jsonl) | 原始输入输出、答案与评分 |
| [错误记录](runs/A-prompt-eval-200-v2/error_cases.jsonl) | 未得分题目的完整记录 |
| [图表](figures/) | 总体、分科准确率与格式有效率对比 |
| [共同基线](../baseline-eval-200/README.md) | 统一对照结果 |

方法代码见 [methods/prompt.py](../../methods/prompt.py)。实验启动与评分命令见[项目说明](../../README.md)，独立复现过程见 [D 复现 A](../reproduction/D-reproduce-A/README.md)。A 对另一成员方法的复现见 [A 复现 C](../reproduction/A-reproduce-C/README.md)。

## 版本与联调历史

- [V1 实验设计](../../docs/history/member-a-prompt/Prompt优化实验设计_V1归档.md)
- [V1 联调诊断](../../docs/history/member-a-prompt/Prompt_V1联调诊断.md)
- [V2 版本记录](../../docs/history/member-a-prompt/Prompt_V2版本记录.md)
- [V1／V2 联调原始记录](../../docs/history/member-a-prompt/runs/)

历史材料保留当时的设计、命令与结论；正式结果以 `A-prompt-eval-200-v2` 归档为准。
