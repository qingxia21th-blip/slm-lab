# 实验材料导航

正式实验和交叉复现按下表查阅。各成员目录的 `README.md` 是入口，`runs/<原实验编号>/` 保存正式运行记录，图表放在 `figures/`。共同基线单独归档。

## 作业要求与材料位置

| 作业要求 | 对应材料 |
| --- | --- |
| 可运行代码、模型部署与实验命令 | [项目说明](../README.md)、[模型部署](../model/README.md) |
| 固定评测子集、示例与抽样依据 | [数据清单](../data/manifest.json)、[评测题目](../data/eval.jsonl)、[少样本示例](../data/examples.jsonl)、[抽样脚本](../prepare_data.py) |
| 一套共同基线与四项改进对照 | 下方“正式实验” |
| 每人复现另一位成员的关键实验 | 下方“交叉复现” |
| 共同参数分析、最终方案、综合结论与汇报 | [小组材料](group/README.md) |
| 个人实验与交叉复现记录格式 | [实验记录模板](../docs/templates/实验记录模板.md)、[交叉复现模板](../docs/templates/实验交叉复现模板.md) |

## 正式实验

| 负责人 | 方法 | 报告入口 | 正式记录 |
| --- | --- | --- | --- |
| 全组 | 共同基线 | [基线说明](baseline-eval-200/README.md) | [基线归档](baseline-eval-200/) |
| A | 提示改进 | [A 的实验材料](member-a-prompt/README.md) | [A 的运行记录](member-a-prompt/runs/) |
| B | 少样本示例 | [B 的实验材料](member-b-fewshot/README.md) | [B 的运行记录](member-b-fewshot/runs/) |
| C | 自检修正 | [C 的实验材料](member-c-selfcheck/README.md) | [C 的运行记录](member-c-selfcheck/runs/) |
| D | 采样投票 | [D 的实验材料](member-d-vote/README.md) | [D 的运行记录](member-d-vote/runs/) |

## 交叉复现

目录按“复现人-reproduce-原负责人”命名。

| 复现人 | 复现方法 | 记录入口 |
| --- | --- | --- |
| A | C 的自检修正 | [A 复现 C](reproduction/A-reproduce-C/README.md) |
| B | D 的采样投票 | [B 复现 D](reproduction/B-reproduce-D/README.md) |
| C | B 的少样本示例 | [C 复现 B](reproduction/C-reproduce-B/README.md) |
| D | A 的提示改进 | [D 复现 A](reproduction/D-reproduce-A/README.md) |

实验编号、原始请求与响应、评分结果和运行时的 commit 保存在各次归档中。新增运行仍由程序写入项目根目录的 `results/`。旧方案、版本调整和联调记录见[文档附录](../docs/README.md)。
