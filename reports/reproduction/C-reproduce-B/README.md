# B 方法交叉复现记录

本记录按 [交叉复现模板](../../../docs/templates/实验交叉复现模板.md) 的字段填写，分别登记 1-shot 和 3-shot。两套实验各完成 200 题，共 400 次模型调用。

## 1-shot 交叉复现

- 原实验负责人为 B，复现人为 C。
- 复现日期为 2026 年 11 月 25 日，启动时间为北京时间 17 时 56 分 19 秒。
- 被复现的 Git 提交号为 `3cd4126c27fde7f51e3e7347c6a9999df2674beb`，本地分支为 `reproduce-b-by-c`，代码来自 `member-b-fewshot`。
- 本地代码改动情况为运行时工作区干净，`run.json` 中 `git.dirty=false`。记录中的全部受校验源代码摘要与 B 原实验相同。
- 原实验目录为 `reports/member-b-fewshot/runs/B-fewshot1-eval200-20261124/`。
- 复现运行编号为 `reproduce-B1-by-C-20261125-175619`。
- 复现结果目录为 `results/reproduce-B1-by-C-20261125-175619/`。

执行命令在 `slm-lab-b-repro` 根目录运行，使用部署电脑已有的 Python 环境。

```powershell
& ..\slm-lab\model\.venv\Scripts\python.exe run.py --method fewshot --shots 1 --dataset eval --owner C --run-id reproduce-B1-by-C-20261125-175619
```

| 核对项目 | 原实验 | 复现实验 |
| --- | ---: | ---: |
| 题目数量 | 200 | 200 |
| 正确题数 | 117 | 117 |
| 正确率 | 58.5% | 58.5% |
| 格式有效率 | 99.5% | 99.5% |
| 模型调用次数 | 200 | 200 |
| 输入 token | 56124 | 56124 |
| 输出 token | 1045 | 1045 |
| 推理耗时（秒） | 63.380271 | 66.546206 |
| 排队耗时（秒） | 0.020341 | 0.009177 |
| 客户端耗时（秒） | 244.316708 | 70.082167 |
| 输出截断题数 | 0 | 0 |
| 请求错误次数 | 0 | 0 |
| 恢复调用次数 | 0 | 0 |

- 题目 ID、模型版本和参数一致。200 个题号及顺序、数据摘要、完整实验配置、模型信息均与原实验一致。逐题请求消息与实际生成参数也一致。
- 最终答案一致题数为 **200/200**，原始回答文本一致题数为 **200/200**。
- 答案有差异的题号为无。时间指标存在差异，具体原因未由日志独立确认。客户端时间还包含通信等开销，应与推理时间分别比较。
- 复现结论为本次运行成功复现 B 的 1-shot 结果，整体正确率、格式有效率以及逐题作答均一致。运行记录完整，200 次调用均成功。

原实验与复现的汇总和逐题记录均可直接核对，原实验链接固定到被复现的提交。[原实验汇总](https://github.com/qingxia21th-blip/slm-lab/blob/3cd4126c27fde7f51e3e7347c6a9999df2674beb/reports/member-b-fewshot/runs/B-fewshot1-eval200-20261124/summary.json) · [复现汇总](runs/reproduce-B1-by-C-20261125-175619/summary.json) · [复现逐题记录](runs/reproduce-B1-by-C-20261125-175619/predictions.jsonl)

## 3-shot 交叉复现

- 原实验负责人为 B，复现人为 C。
- 复现日期为 2026 年 11 月 25 日，启动时间为北京时间 17 时 57 分 57 秒。
- 被复现的 Git 提交号为 `3cd4126c27fde7f51e3e7347c6a9999df2674beb`，本地分支为 `reproduce-b-by-c`，代码来自 `member-b-fewshot`。
- 本地代码改动情况为运行时工作区干净，`run.json` 中 `git.dirty=false`。记录中的全部受校验源代码摘要与 B 原实验相同。
- 原实验目录为 `reports/member-b-fewshot/runs/B-fewshot3-eval200-20261124/`。
- 复现运行编号为 `reproduce-B3-by-C-20261125-175619`。
- 复现结果目录为 `results/reproduce-B3-by-C-20261125-175619/`。

执行命令如下。

```powershell
& ..\slm-lab\model\.venv\Scripts\python.exe run.py --method fewshot --shots 3 --dataset eval --owner C --run-id reproduce-B3-by-C-20261125-175619
```

| 核对项目 | 原实验 | 复现实验 |
| --- | ---: | ---: |
| 题目数量 | 200 | 200 |
| 正确题数 | 115 | 115 |
| 正确率 | 57.5% | 57.5% |
| 格式有效率 | 100% | 100% |
| 模型调用次数 | 200 | 200 |
| 输入 token | 104364 | 104364 |
| 输出 token | 800 | 800 |
| 推理耗时（秒） | 52.150863 | 52.992737 |
| 排队耗时（秒） | 0.019211 | 0.009347 |
| 客户端耗时（秒） | 279.990876 | 57.369560 |
| 输出截断题数 | 0 | 0 |
| 请求错误次数 | 0 | 0 |
| 恢复调用次数 | 0 | 0 |

- 题目 ID、模型版本和参数一致。200 个题号及顺序、数据摘要、完整实验配置、模型信息均与原实验一致。逐题请求消息与实际生成参数也一致。
- 最终答案一致题数为 **200/200**，原始回答文本一致题数为 **200/200**。
- 答案有差异的题号为无。时间指标存在差异，具体原因未由日志独立确认。客户端时间还包含通信等开销，应与推理时间分别比较。
- 复现结论为本次运行成功复现 B 的 3-shot 结果，整体正确率、格式有效率以及逐题作答均一致。运行记录完整，200 次调用均成功。

原实验与复现的汇总和逐题记录均可直接核对，原实验链接固定到被复现的提交。[原实验汇总](https://github.com/qingxia21th-blip/slm-lab/blob/3cd4126c27fde7f51e3e7347c6a9999df2674beb/reports/member-b-fewshot/runs/B-fewshot3-eval200-20261124/summary.json) · [复现汇总](runs/reproduce-B3-by-C-20261125-175619/summary.json) · [复现逐题记录](runs/reproduce-B3-by-C-20261125-175619/predictions.jsonl)

## 证据位置与对照范围

两套复现目录各包含 `run.json`、`calls.jsonl`、`predictions.jsonl`、`summary.json`、`error_cases.jsonl`，分别保存环境与参数、调用记录、逐题结果、指标汇总及失败案例。上述原始运行路径相对于 `slm-lab-b-repro`，本报告及两套完整记录归档于 `reports/reproduction/C-reproduce-B/`，归档记录位于本目录的 `runs/` 下。

核验按题目 `id` 对齐，并重新解析原始回答、核对判分和汇总指标。共同基线复用已归档的 87/200，1-shot 和 3-shot 分别高 15 和 14 个百分点。本次独立运行覆盖 B 的两套少样本设置。

本组固定子集上，1-shot 比 3-shot 多答对 2 题，3-shot 的格式有效率高 0.5 个百分点。该结果与 B 原实验一致，结论范围限于本模型、固定示例和固定评测子集。
