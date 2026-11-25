# C 方法交叉复现记录

- 原实验负责人：C
- 复现人：A
- 复现日期：2026 年 11 月 25 日
- 被复现的 Git 提交号：`d933b7e7638136ecca6e7a0facbbc5426e59901b`（`origin/member-c`）；C 原始实验的 `run.json` 记录运行时基于 `599e289f7f4e711703a621f8553893b85f4d81ee`，且有未提交修改。
- 本地代码改动情况：A 在独立的 C worktree 中运行，`run.json` 记录 `git.dirty=false`；未修改 `methods/selfcheck.py` 或公共实验代码。C 原始运行的 `run.py` 源码哈希与 A 复现不同，原始未提交版本未附档，无法独立确认具体改动。
- 原实验目录：`reports/C-selfcheck/`；本分支参考副本见 [`reference-original/C-selfcheck/`](reference-original/C-selfcheck/)。
- 复现运行编号：`A-repro-C-eval-200-20261125`；原始日志见 [`eval-200/A-repro-C-eval-200-20261125/`](eval-200/A-repro-C-eval-200-20261125/)。

- 执行命令（实际运行编号；中断后使用同一目录续跑）：

  ```powershell
  python run.py --method selfcheck --dataset eval --owner A --run-id A-repro-C-eval-200-20261125
  python run.py --method selfcheck --dataset eval --owner A --resume results/A-repro-C-eval-200-20261125
  ```

| 核对项目 | 原实验 | 复现实验 |
| --- | ---: | ---: |
| 题目数量 | 200/200 | 200/200 |
| 正确题数 | 107 | 107 |
| 正确率 | 53.5% | 53.5% |
| 格式有效率 | 90.5%（181/200） | 90.5%（181/200） |
| 模型调用次数 | 400 | 400 |
| 推理耗时 | 494.240 秒 | 437.036 秒 |

- 题目 ID、模型版本和参数是否一致：**一致。**两组均为同序的 200 个唯一题目 ID，参考答案相同；数据 SHA-256 为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`。模型均为 `Qwen/Qwen2.5-1.5B-Instruct`，权重修订 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`、BF16，服务端代码哈希相同。两组均使用种子 42、`max_new_tokens=256`、`do_sample=false`；每题两轮调用。
- 最终答案一致题数：**200/200**。两组 400 段模型原始输出也逐段一致。
- 有差异的题号及原因：**没有最终答案不一致的题号。**推理总耗时相差 57.204 秒；A 运行另保留 1 次请求超时及 5 条重放响应，客户端计时缺少这 5 条常规字段。Python 版本分别为 3.12.16 和 3.14.6，`run.py` 源码哈希不同；这些运行过程差异不能由相同准确率消除。
- 复现结论：A 已完成 Self-check 的 Smoke 联调与正式 200 题运行。正式实验的正确率、格式有效率、最终逐题答案及两轮原始输出与 C 原始归档一致；请求超时经 `--resume` 恢复，最终没有遗漏或重复计分。该结论限于本组固定数据和已记录的模型配置，不将耗时差异解释为方法性能变化。详细过程见 [复现报告](reproduction_report.md)，逐题及学科对照见 [对照分析](comparison.md)。
