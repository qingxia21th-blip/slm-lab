# D 复现 A 的 Prompt V2

**复现成功。** D 跑完了正式 200 题，和 A 的原实验一样答对 **108/200（54.0%）**，格式有效率为 **99.0%**。按题号核对，**200/200 题的最终结果一致，200 条模型原始回答也逐字一致**。其中 198 题提取到了相同的选项，另外 2 题在两次运行中均因格式无效计错。

## 结果对照

| 核对项目 | A 的原实验 | D 的复现 |
| --- | ---: | ---: |
| 题目数量 | 200 | 200 |
| 正确题数 | 108 | 108 |
| 准确率 | 54.0% | 54.0% |
| 格式有效率 | 99.0% | 99.0% |
| 模型调用次数 | 200 | 200 |
| 输入 token | 52,364 | 52,364 |
| 输出 token | 12,606 | 12,606 |
| 截断题数 | 3 | 3 |
| 服务端推理总耗时 | 679.737 秒 | 705.403 秒 |

D 的服务端推理耗时比 A 多 25.667 秒。A 的运行记录有 3 条服务端重放，D 的运行记录有 0 条重放、0 条请求错误。D 的客户端端到端耗时另计为 1,333.333 秒。现有记录无法定位服务端耗时差异的具体成因。

## 交叉复现信息

- **原实验负责人**　A，运行编号 `A-prompt-eval-200-v2`
- **复现人及日期**　D，2026 年 11 月 25 日
- **复现运行编号**　`D-repro-A-prompt-v2`
- **复现提交**　`eeb068d036035231b50c5d5589ed7b051d6b8ffe`，独立工作目录，正式运行时工作区干净
- **复现设置**　同一份 C-Eval 200 题子集，同一模型 Qwen2.5-1.5B-Instruct，修订 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，BF16，种子 42，贪心解码，每题一次生成，最多 256 token

两次运行的题号、顺序、参考答案、题库校验值和完整模型运行信息都一致。A 的原运行记录来自带未提交修改的 `599e289`。统一路径分隔符后，原始记录里的评测源码校验值与 A 发布的 `eeb068d` 完全一致。逐题请求也已核对，只有运行编号不同。

### 执行命令

在 `slm-lab-repro-a/` 中，先在同一个 macOS 终端设置接口地址和 API 密钥，再运行 5 题联调和正式评测。实际启动时使用 `caffeinate -i` 保持系统唤醒。

```bash
python3 run.py --method prompt --dataset smoke --owner D --run-id D-repro-A-prompt-v2-smoke
python3 run.py --method prompt --dataset eval --owner D --run-id D-repro-A-prompt-v2
```

## 原始记录

A 的原实验可以在固定的 GitHub 提交中核对。[原实验报告](https://github.com/qingxia21th-blip/slm-lab/blob/eeb068d036035231b50c5d5589ed7b051d6b8ffe/reports/Prompt_V2正式实验报告.md) · [原实验汇总](https://github.com/qingxia21th-blip/slm-lab/blob/eeb068d036035231b50c5d5589ed7b051d6b8ffe/results/A-prompt-eval-200-v2/summary.json)

D 的正式结果已归档。逐题记录共 200 行，其中 `calls` 字段包含每题的完整请求、模型原始响应和耗时，可与 A 的原始逐题记录按题号比对。[复现运行信息](runs/D-repro-A-prompt-v2/run.json) · [复现汇总](runs/D-repro-A-prompt-v2/summary.json) · [复现逐题记录](runs/D-repro-A-prompt-v2/predictions.jsonl) · [A 的原始逐题记录](../../member-a-prompt/runs/A-prompt-eval-200-v2/predictions.jsonl)
