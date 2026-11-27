# B：少样本示例实验与交叉复现

研究固定同学科示例数量（0 / 1 / 3）对作答表现和成本的影响。本文提供组员独立复现所需的环境、命令、验收标准和记录表。

## 1. 提交内容与原始记录

| 文件 | 用途 |
| --- | --- |
| [实验报告](B_少样本实验报告.md) | 假设、实现、控制变量、结果、分科指标、成本及局限 |
| [代表性案例](B_代表性案例.md) | 六道不同题目的原始输出与变化分析 |
| [实验前计划](experiment_plan.md) | 运行前固定的假设与评估设置 |
| [结果图](figures/B_results.png) | 准确率与格式有效率对比 |
| [analysis.json](analysis.json) | 汇总指标和逐题状态转移计数 |
| [paired_results.jsonl](paired_results.jsonl) | 200 题的 0/1/3-shot 答案对齐 |
| [runs](runs/) | 两套正式实验的完整追溯记录 |
| [分析脚本](../../tools/analyze_b_fewshot.py) | 离线校验记录、重新生成统计和报告 |

`runs/B-fewshot1-eval200-20261124/` 和 `runs/B-fewshot3-eval200-20261124/` 各包含：

- `run.json`：实验编号、配置、完整示例、题号、数据/代码校验值、模型/设备、代码提交。
- `calls.jsonl`：200 条完整请求/响应，包括实际输入、原始输出、生成参数、耗时、截断等状态，不含密钥。
- `predictions.jsonl`：200 题的参考答案、提取答案、评分及对应调用。
- `summary.json`：整体、分科、格式、截断、调用次数、token、推理/排队/客户端耗时及异常计数。
- `error_cases.jsonl`：错误或格式无效的题目记录。两套实验均无请求错误，因此没有 `errors.jsonl`。

这些是从本地 `results/` 复制的正式归档；新的实验仍写入 `results/`，不要覆盖归档。共同基线见 [baseline-eval-200](../baseline-eval-200/README.md)。

个人入门笔记及口头汇报练习稿不属于本目录提交材料。

## 2. 获取代码、模型与数据

在已获授权的 GitHub 账号下克隆仓库。Windows PowerShell 示例：

```powershell
git clone --branch member-b-fewshot https://github.com/qingxia21th-blip/slm-lab.git slm-lab-b-repro
cd slm-lab-b-repro
git rev-parse HEAD
```

已克隆项目的成员可拉取该分支，或使用合并后包含本目录的版本。记录实际 commit，不要覆盖尚未提交的个人工作。

- 客户端：Python 3.10 或更新版本，仅需标准库，不需下载模型或安装 PyTorch。需能连接组员自有电脑上的服务。
- 模型端：负责人自有电脑运行 Qwen2.5-1.5B-Instruct，BF16，RX 9060 XT，PyTorch 2.9.1+rocm7.2.1、Transformers 4.57.6。获取权重、环境依赖和硬件说明见 [model/README.md](../../model/README.md)、[模型来源](../../model/model_source.json) 与 [锁定依赖](../../model/requirements.lock.txt)。本组核心推理实际使用 PyTorch/Transformers；客户端 HTTP 请求并非付费云模型 API。
- 数据：直接使用仓库 [eval.jsonl](../../data/eval.jsonl)（validation 十科各 20 题）与 [examples.jsonl](../../data/examples.jsonl)（dev 每科 3 题）。不要重新抽样或换题。版本、来源和 SHA-256 见 [manifest](../../data/manifest.json)。仅需重建时按根 README 安装 requirements 并使用 [prepare_data.py](../../prepare_data.py)。
- 数据源为 C-Eval `ceval/ceval-exam`，版本 `617524a00b307ff6f9933702f724131fe12ca7ce`，遵循 CC BY-NC-SA 4.0；保留根 README 来源链接。
- 原正式实验代码提交：`599e289f7f4e711703a621f8553893b85f4d81ee`，两套均从干净工作区启动。后续增加的分析工具和文档没有改变少样本方法、题目或公共评分规则。

## 3. 无需模型即可核验原实验

在项目根目录运行：

```powershell
python tools/analyze_b_fewshot.py
```

默认读取本目录 `runs/` 及已归档共同基线，校验数据摘要、题序、参考答案、解析结果、固定示例提示、逐题调用与模型兼容性，并重建本目录报告及统计。这只是离线核验，**不能登记为独立模型实验复现**。

## 4. 配置模型服务并联调

向负责人私下获取最新根地址和原 API 密钥，并预约 400 次调用的时间；隧道地址可能变化，勿使用旧地址。PowerShell 在同一窗口运行：

```powershell
$env:CEVAL_API_URL = Read-Host '负责人提供的最新模型根地址'
$secureKey = Read-Host 'API 密钥' -AsSecureString
$env:CEVAL_API_KEY = ([pscredential]::new('ceval', $secureKey)).GetNetworkCredential().Password
$health = Invoke-RestMethod ($env:CEVAL_API_URL.TrimEnd('/') + '/health') -TimeoutSec 15 -ErrorAction Stop
if ($health.status -ne 'ready') { throw '服务尚未就绪' }
$reproOwner = Read-Host '实际复现者标识，例如 A'
$stamp = Get-Date -Format yyyyMMdd-HHmmss
python run.py --method fewshot --shots 3 --dataset smoke --owner $reproOwner --run-id "B-smoke-repro-$stamp"
```

确认 `Complete=True`、`dataset=smoke`、5 题/5 次调用。联调结果不可混入正式实验。macOS/Linux 按根 README 用 `export` 设置相同环境变量、用 `python3` 运行相同 Python 命令。

## 5. 正式运行与评分

继续在同一 PowerShell 窗口运行；每套 200 题、每题一次调用，顺序执行：

```powershell
$oneRun = "B-fewshot1-repro-$stamp"
$threeRun = "B-fewshot3-repro-$stamp"
python run.py --method fewshot --shots 1 --dataset eval --owner $reproOwner --run-id $oneRun
python run.py --method fewshot --shots 3 --dataset eval --owner $reproOwner --run-id $threeRun
python evaluate.py
python tools/analyze_b_fewshot.py --one "results/$oneRun" --three "results/$threeRun" --output "results/B-analysis-repro-$stamp"
```

0-shot 复用 [共同基线](../baseline-eval-200/README.md)，无需重复花费调用；若需独立生成基线，可执行：

```powershell
python run.py --method baseline --dataset eval --owner $reproOwner --run-id "B-baseline-repro-$stamp"
```

分析工具的 0-shot 对照仍是已归档共同基线，不会自动替换为新生成基线。`python evaluate.py` 汇总新实验至 `results/comparison.csv`。

中断后确认原进程结束，保持代码、示例数量、生成参数及数据不变，使用原编号续跑，例如：

```powershell
python run.py --method fewshot --shots 1 --dataset eval --owner $reproOwner --resume "results/$oneRun"
```

3-shot 同理使用 `--shots 3` 和 `$threeRun`。重开终端需重新设置环境变量及原编号。客户端使用 `/generate/reliable` 恢复相同请求的既有结果；保留异常和恢复标记，不因答案错误单独重跑。

## 6. 验收、比较与登记

每套应有 `complete=true`、`dataset=eval`、`count=200`、`model_calls=200`，200 个唯一题号，200 条调用。核对每次生成 `seed=42`、`do_sample=false`、`max_new_tokens=256`；1-shot 使用 3-shot 示例的第一个，不改变顺序。

原结果如下，不能以“必须一样”为理由筛选重跑：

| 指标 | 共同基线 | 1-shot | 3-shot |
| --- | ---: | ---: | ---: |
| 正确数 | 87/200 | 117/200 | 115/200 |
| 准确率 | 43.5% | 58.5% | 57.5% |
| 格式有效率 | 71.5% | 99.5% | 100% |

按 `id` 与本目录 `runs/` 中的 `predictions.jsonl` 比较，列出答案或格式差异；成本比较看 `summary.json`。同一次模型运行设置、硬件或服务端版本发生差异时据实说明，网络与排队耗时单独记录。模型 revision 为 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，数据摘要为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`。

| 交叉复现记录 | 复现者填写 |
| --- | --- |
| 复现者 / 日期 | 未填写 |
| commit / 命令 / 两个 run-id | 未填写 |
| 数据、模型、配置与完整性核验 | 未填写 |
| 准确率 / 格式有效率 / 成本 | 未填写 |
| 差异题号 / 原输出与复现输出 / 环境差异 | 未填写 |
| 请求异常 / 恢复情况 / 原始结果归档位置 | 未填写 |

复现完成后归档两套完整结果目录，并填写上表。B 复现其他成员实验的记录另行登记。

## B 复现其他成员实验

B → D 的独立运行记录见 [三次采样投票复现报告](../reproduction/B-reproduce-D/README.md)，含 200 题、600 次正式采样及联调归档。对照范围见该报告；C 对 B 的正式复现见 [C 复现 B](../reproduction/C-reproduce-B/README.md)。上表供后续复现者填写。
