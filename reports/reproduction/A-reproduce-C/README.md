# A 复现 C：SelfCheck

本目录保存成员 A 对成员 C 的 Self-check（自检修正）方法所做的独立运行记录，以及与 C 原始实验的逐题比较。Smoke 仅用于确认调用、解析和日志流程；正式结果来自固定的 C-Eval 200 题。A 的原始 JSON、JSONL 均按字节保存；C 原始正式实验统一引用仓库中的 [C-selfcheck 归档](../../member-c-selfcheck/)，不再保存重复副本。`SHA256SUMS.txt` 记录 11 份 A 运行文件（含历史联调）及共享的 5 份 C 原始记录和当前说明文档，共 17 项哈希。对应归档目录的 `.gitattributes` 保留 A 原始记录的换行形式。

## 来源与配置

- C 代码工作区：`slm-lab-member-c-repro`，detached HEAD `d933b7e7638136ecca6e7a0facbbc5426e59901b`（远程 `member-c`）。A 的运行记录为干净工作区；C 原始运行记录注明基于 `599e289f7f4e711703a621f8553893b85f4d81ee`，且当时有未提交修改。
- 方法实现：`methods/selfcheck.py`。第一轮使用共同 Baseline 提示，第二轮读取题目与初答后复核；第二轮无法解析时回退到可解析的初答。每题两次调用，使用统一的 `parse_answer` 和评分程序。
- 模型：`Qwen/Qwen2.5-1.5B-Instruct`，修订 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，`bfloat16`。A 与 C 的模型信息及服务端代码哈希在各自 `run.json` 中一致。
- 数据：`data/eval.jsonl`，200 题、10 科各 20 题，SHA-256 为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`。Smoke 数据哈希为 `98da129ec0e8bbb2d54e4089036432efb3c8d3de88c7a1d9da613f802e5717e7`。
- 生成：种子 42，`max_new_tokens=256`，`do_sample=false`，其余请求参数见 `run.json`。两次正式实验的生成配置一致。

运行时在 C 工作区执行的命令形式如下；这里仅记录，不会触发新实验：

```powershell
python run.py --method selfcheck --dataset smoke --owner A --run-id A-repro-C-smoke-20261125
python run.py --method selfcheck --dataset eval --owner A --run-id A-repro-C-eval-200-20261125
python run.py --method selfcheck --dataset eval --owner A --resume results/A-repro-C-eval-200-20261125
```

正式实验在完成 161 题后因一次请求超时中断，随后通过 `--resume` 完成。保留的 `errors.jsonl` 是这次历史故障记录；最终 200 条预测和 400 条成功调用没有重复题号或调用标识。课程模板填写结果见 [C 方法交叉复现记录](C方法交叉复现记录.md)；运行过程及限制见 [复现报告](reproduction_report.md)，与 C 原始结果的差异见 [对照分析](comparison.md)。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| [历史联调记录](../../../docs/history/reproduction/A-reproduce-C/runs/A-repro-C-smoke-20261125/) | A 的 5 题 Smoke 原始记录，共 5 个文件。 |
| [runs/A-repro-C-eval-200-20261125/](runs/A-repro-C-eval-200-20261125/) | A 的 200 题复现原始记录，含请求错误历史，共 6 个文件。 |
| [C 原始实验及说明](../../member-c-selfcheck/README.md) | 正式记录位于成员目录的 `runs/`，共用 5 份记录及 1 份说明。 |
| `figures/` | 从上述逐题记录生成的三张对照图。 |
| `SHA256SUMS.txt` | 11 份 A 运行文件、5 份 C 原始记录和当前说明文档的 SHA-256，共 17 项。 |
| `C方法交叉复现记录.md` | 按课程交叉复现模板填写的摘要。 |

`calls.jsonl` 保存每轮模型请求与原始响应；`predictions.jsonl` 保存最终答案、参考答案、评分及调用记录；`error_cases.jsonl` 保存未得分题。A 的正式运行额外保留 `errors.jsonl`，不能把其中一次历史请求错误误算为最终遗漏题目。归档不含密钥、认证请求头或个人 API 地址。
