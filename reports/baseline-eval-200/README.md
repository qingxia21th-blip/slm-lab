# 正式 200 题共同基线

2026 年 11 月 22 日，在固定的 [C-Eval 验证子集](../../data/eval.jsonl)上运行 Qwen2.5-1.5B-Instruct。10 个学科各 20 题，使用 BF16、贪心解码、种子 42，每题直接作答一次，最多生成 256 token。

| 指标 | 结果 |
| --- | ---: |
| 准确率 | 43.5%（87/200） |
| 格式有效率 | 71.5%（143/200） |
| 格式有效但选错 | 56 题 |
| 格式无效 | 57 题 |
| 输出截断 | 2 题 |
| 平均每题模型推理耗时 | 0.585 秒 |

评分接受全文单个选项字母或末行的 `答案：X`。格式无效的题计入准确率分母。截断单独统计，一道题可以同时是格式无效和截断。

- [汇总与各学科指标](summary.json)
- [完整提示输入、逐题答案、原始输出及推理耗时](predictions.jsonl)
- [模型、数据校验值、运行参数及代码版本](run.json)

逐题对照时按 `id` 对齐。`answer` 为 `null` 表示格式无效。SelfCheck 可用该字段区分选项纠错和格式修复。基线运行使用代码提交 `aadeca6`，编号为 `baseline-eval-200`。

逐题记录新增的 `request` 是离线重建的请求体。重建核对了原运行记录中的题库、源文件校验值和生成配置，使用 `aadeca6` 的基线提示函数与客户端请求构造代码。200 条 `request.messages` 也与 D 的正式投票记录中同题第一次采样的提示逐条一致。原始回答、提取选项、参考答案、评分、token 数和推理耗时来自原归档。[历史提示模板](https://github.com/qingxia21th-blip/slm-lab/blob/aadeca6acbeedc7e01618bb21e2896527ac107e8/methods/baseline.py) · [D 的逐题记录](../member-d-vote/runs/D-vote/predictions.jsonl)
