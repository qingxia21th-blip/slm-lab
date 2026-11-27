# B 按 D README 复现三次采样投票

本文保留原复现时的核对范围与结论。D 后续补充的完整原实验归档见 [D 的正式记录](../../member-d-vote/runs/D-vote/)。

## 运行信息

- 日期：2026-11-25（北京时间）；复现方向：B → D。
- 操作依据：[D 的复现 README](https://github.com/qingxia21th-blip/slm-lab/blob/member-d/reports/D-vote/README.md)。
- 使用 README 指定的更新版本 `c94e9431a6667d070514159aa4d01802eba7fb07`，独立工作区，正式启动时 dirty=false。
- 与 D 原提交 `a0257c2` 比较：data/、config.json、methods/ 无变化。客户端使用支持响应恢复的 `/generate/reliable`，不同于 D 原始 `/generate`；通信差异据实记录。
- 模型 Qwen2.5-1.5B-Instruct，revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，BF16，RX 9060 XT；版本详情见 run.json。
- 相同固定 C-Eval 本组自选子集：10 科各 20 题；顺序与共同基线一致，数据 SHA-256 为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`。
- 固定采样参数：do_sample=true、temperature=0.7、top_p=0.9、top_k=50、max_new_tokens=256；每题种子依次为 42/43/44。
- 流程：服务 ready → 5 道 smoke、15 次调用 → 200 道 eval、600 次调用。联调结果与正式分开。

```powershell
python run.py --method vote --dataset smoke --owner repro-B --run-id D-vote-repro-B-smoke-20261125
python run.py --method vote --dataset eval --owner repro-B --run-id D-vote-repro-B-eval-20261125
python evaluate.py
```

## 复现与原报告对照

原值来自 D 的个人实验分析；未取得其完整原始日志。

| 指标 | D 原单次采样 | 本次单次采样 | D 原三次投票 | 本次三次投票 |
| --- | ---: | ---: | ---: | ---: |
| 正确数 | 90/200 | 90/200 | 94/200 | 94/200 |
| 准确率 | 45.0% | 45.0% | 47.0% | 47.0% |
| 格式有效率 | 75.0% | 75.0% | 76.5% | 76.5% |
| 截断率 | 0.0% | 0.0% | 0.0% | 0.0% |
| 输入 token | 27,564 | 27,564 | 82,692 | 82,692 |
| 输出 token | 1,460 | 1,460 | 4,767 | 4,767 |
| 服务端推理耗时 / 秒 | 97.023 | 87.307 | 314.973 | 283.311 |

汇总结果判断：上述任务与 token 指标均与 D 报告一致。单次采样→投票有 4 题从错变对、0 题从对变错；其中 2 题由格式无效变为正确，2 题由有效错选变为正确。十个学科的单次采样和投票答对数也全部与 D 报告一致。

正式模型调用 600 次；请求异常记录 0 条；恢复返回 0 次；缺失客户端耗时的调用 0 次。
客户端累计耗时 901.949 秒，排队累计 0.079 秒；客户端传输/排队时间与服务端推理时间分开。跨日计时不同不等于结果不可复现，也不能直接当作方法加速证据。

## 验收与逐题比较范围

- 核验通过：正式 200 题顺序、唯一 ID、600 个唯一请求、每题 call-1/2/3 与种子、完整输入、不含参考答案的基线提示、生成参数、模型版本、解析和投票规则。
- 逐题输出和汇总重新计算一致，格式无效及截断均保留在分母。完整检查结果见 verification.json。
- 仓库中未提供 D 原 `results/D-vote/`，因此不能声称已核对全部 600 条原候选或全部 200 道原答案。仅比较她公开的汇总指标和下列四道已公开案例。

| 题号 | 与 D 报告候选/最终答案一致 | 与 D 报告原始文本一致 | 本次候选 | 本次最终答案 |
| --- | --- | --- | --- | --- |
| logic/val/18 | 是 | 是 | A / C / C | C |
| college_programming/val/11 | 是 | 是 | 无效 / 无效 / D | D |
| college_programming/val/7 | 是 | 是 | D / D / D | D |
| college_chemistry/val/4 | 是 | 是 | 无效 / 无效 / 无效 | 无效 |

文本对照仅按报告字面记录判断，不作等价改写；完整本次文本在 verification.json 和调用日志中。

## 后续核对

取得 D 原始 predictions.jsonl 和 calls.jsonl 后，按 id 与 call_id 完成全量差异比较，补充不一致题号、候选、最终答案及环境解释。当前记录支持流程和公开指标/案例层面的复现，不代表全部原始输出逐字一致。

## 文件位置

- 正式原始记录：[runs/D-vote-repro-B-eval-20261125/](runs/D-vote-repro-B-eval-20261125/)，包含 run/calls/predictions/summary/error_cases。
- 子集外联调：[历史联调记录](../../../docs/history/reproduction/B-reproduce-D/runs/D-vote-repro-B-smoke-20261125/)。
- [验收明细](verification.json)。记录中不含 API 密钥。
