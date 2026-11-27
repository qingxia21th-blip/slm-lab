# D 组采样投票交叉复现

这份说明给独立复现 D 组实验的组员使用。输入是仓库固定的 C-Eval 200 题，输出是 200 条题目结果和 600 条采样记录。原实验编号为 `D-vote`。[D 组个人实验分析](D-个人实验分析.md) · [共同基线](../baseline-eval-200/README.md)

## 1. 准备代码和模型服务

使用 Python 3.10 或更新版本，在自己的电脑克隆一份仓库。客户端运行使用 Python 标准库。模型权重和推理环境由模型主机负责人管理。

```bash
git clone https://github.com/qingxia21th-blip/slm-lab.git slm-lab-repro
cd slm-lab-repro
git switch --detach a0257c2af97303dc01cb88b56a95bb4c4d44630d
```

上面的提交是原始 `D-vote` 使用的客户端版本，对应 `POST /generate`。如果负责人确认模型服务已升级并提供 `POST /generate/reliable`，也可以使用下面的通信更新版本。两版的题库、`config.json` 和 `methods/` 内容一致。使用更新版时，在复现记录写明代码提交和服务端版本。

```bash
git switch --detach c94e9431a6667d070514159aa4d01802eba7fb07
```

向负责人取得**当前接口地址和私下分发的 API 密钥**，并约定 600 次正式调用的运行时段。Quick Tunnel 地址在重建后会变化。把地址设为主机根 URL。若由负责人在模型主机本机复现，地址可设为 `http://127.0.0.1:8000`。

## 2. 设置接口并跑 5 题联调

在同一个终端中配置环境变量和运行命令。下面用 `repro-A` 举例，替换为**实际复现者**的标识。密钥通过终端提示输入。

### macOS（zsh 或 Bash）

```bash
printf '模型接口地址：'
IFS= read -r CEVAL_API_URL
printf 'API 密钥：'
IFS= read -rs CEVAL_API_KEY
printf '\n'
export CEVAL_API_URL CEVAL_API_KEY
export SSL_CERT_FILE=/etc/ssl/cert.pem
curl -fsS --max-time 10 "${CEVAL_API_URL%/}/health" && python3 run.py --method vote --dataset smoke --owner repro-A
```

### Windows PowerShell

```powershell
$env:CEVAL_API_URL = Read-Host '模型接口地址'
$secureKey = Read-Host 'API 密钥' -AsSecureString
$env:CEVAL_API_KEY = ([pscredential]::new('ceval', $secureKey)).GetNetworkCredential().Password
$healthUrl = $env:CEVAL_API_URL.TrimEnd('/') + '/health'
$health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 10 -ErrorAction Stop
if ($health.status -ne 'ready') { throw '模型接口尚未就绪' }
$health
python run.py --method vote --dataset smoke --owner repro-A
```

联调成功的标志是健康检查返回 `ready`，终端显示 `Complete=True`，该次 `summary.json` 记录 `dataset: smoke`、5 题和 15 次采样。联调结果用于检查接口、评分和写盘流程。

## 3. 运行正式 200 题

联调通过后，在刚才那个终端运行以下命令。正式实验使用 `eval` 数据，每位复现者使用独立的运行编号，便于区分自己的运行记录和原实验的 `D-vote`。

### macOS

```bash
run_id="D-vote-repro-A-$(date +%Y%m%d-%H%M%S)"
python3 run.py --method vote --dataset eval --owner repro-A --run-id "$run_id"
```

### Windows PowerShell

```powershell
$runId = "D-vote-repro-A-$(Get-Date -Format yyyyMMdd-HHmmss)"
python run.py --method vote --dataset eval --owner repro-A --run-id $runId
```

程序在 `results/<run-id>/` 写入运行信息、调用记录、逐题答案和汇总。遇到中断，先确定原进程已经结束。若使用原客户端，且错误发生在等待生成响应时，先请负责人按 `run_id`、`sample_id` 和 `call_id` 核实服务端记录，确认这次调用有没有完成。使用支持 `/generate/reliable` 的更新版时，服务会按请求编号和请求内容复用已完成的响应。两版均可用原目录续跑。

```bash
# macOS，同一终端内
python3 run.py --method vote --dataset eval --owner repro-A --resume "results/$run_id"
```

```powershell
# Windows PowerShell，同一终端内
python run.py --method vote --dataset eval --owner repro-A --resume "results/$runId"
```

如果重新打开过终端，先配置地址和密钥，再把 `--resume` 的路径改为原结果目录的实际名称。保留同一方法、数据集和采样设置。[项目续跑说明](../../README.md#4-结果失败与续跑)

## 4. 验收和逐题核对

1. **确认完整性。** `summary.json` 中的 `dataset` 为 `eval`、`complete` 为 `true`、`count` 为 200、`model_calls` 为 600。检查 `call-1`、`call-2`、`call-3` 每题各一条，种子依次为 `42、43、44`。
2. **确认评测条件。** `run.json` 中的 `data_sha256` 应为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`，`sample_ids` 与共同基线运行信息一致。模型为 `Qwen2.5-1.5B-Instruct`，修订版本为 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`。核对 BF16、设备和提示模板。采样请求使用 `do_sample=True`、`temperature=0.7`、`top_p=0.9`、`top_k=50`，最大输出 256 token。
3. **对比结果。** 原 D 实验投票为 **94/200（47.0%）**，格式有效率 **76.5%**。原始首次采样对照 `single_sample_control` 为 **90/200（45.0%）**，共同贪心基线为 **87/200（43.5%）**。使用本目录归档的逐题文件，按题号对齐，比较 `details.candidates` 和 `answer`。如果发现差异，如实列出题号、候选、最终选项和运行环境差异。
4. **注明耗时与异常。** 以 `inference_seconds` 比较服务端推理开销，客户端总耗时另列。发生超时、记录恢复或生成接口切换时，说明发生在哪次调用、怎么处理。[原 D 组汇总](runs/D-vote/summary.json) · [共同基线运行信息](../baseline-eval-200/run.json)

## 5. 交回复现记录

| 项目 | 复现者填写 |
| --- | --- |
| 复现者与日期 | |
| 实际运行命令、Git commit、run-id | |
| 运行目录及完整性检查 | |
| 投票／单次采样的答对数、准确率、格式有效率 | |
| 与原结果的逐题差异及解释 | |
| 设备、服务端版本、耗时、异常情况 | |

归档自己的 `run.json`、`predictions.jsonl`、`summary.json`，如有异常同时保留 `errors.jsonl`。原 D 实验的归档位于 `runs/D-vote/`，按题号即可逐题对照。[运行配置](runs/D-vote/run.json) · [结果汇总](runs/D-vote/summary.json) · [逐题结果](runs/D-vote/predictions.jsonl) · [异常记录](runs/D-vote/errors.jsonl)

`predictions.jsonl` 的 200 行中，`calls` 字段完整保存了每题三次采样的请求、原始响应和耗时，与本地 `calls.jsonl` 的 600 条记录逐条一致。两次客户端超时对应的服务端响应已恢复，对应调用中有 `recovery` 字段。[超时恢复说明](D-个人实验分析.md#超时记录与结论范围)
