# SLM Lab：C-Eval 小语言模型实验

四人共用 Qwen2.5-1.5B-Instruct、固定题目、API 和评分程序，研究输入与作答流程能否改善回答。模型权重不变。项目内已有完整方法实现，成员应理解代码、提出自己的假设并记录实际修改，不能将 AI 辅助生成的初始实现表述为本人独立完成。

## 实验报告与附录

[作业材料导航](reports/README.md)按共同基线、四项改进、交叉复现与小组汇总组织材料。

- 正式实验：[共同基线](reports/baseline-eval-200/README.md) · [A：Prompt V2](reports/member-a-prompt/README.md) · [B：少样本](reports/member-b-fewshot/README.md) · [C：自检](reports/member-c-selfcheck/README.md) · [D：采样投票](reports/member-d-vote/README.md)。
- 交叉复现：[A 复现 C](reports/reproduction/A-reproduce-C/README.md) · [C 复现 B](reports/reproduction/C-reproduce-B/README.md) · [B 复现 D](reports/reproduction/B-reproduce-D/README.md) · [D 复现 A](reports/reproduction/D-reproduce-A/README.md)。
- 小组综合分析与汇报：[汇总入口](reports/group/README.md)。
- 开发过程与填写模板：[附录导航](docs/README.md)。

## 目录说明

| 位置 | 用途 |
| --- | --- |
| 根目录运行脚本与配置 | 数据准备、实验入口、API 调用、评分和统一参数 |
| `data/`、`methods/`、`model/` | 固定数据、方法实现、模型部署 |
| `tests/`、`tools/` | 测试与离线分析 |
| `reports/` | 正式实验、交叉复现和小组汇总 |
| `docs/history/`、`docs/templates/` | 旧方案与联调记录、填写模板 |
| `results/` | 运行时自动生成的本地结果，默认不提交 |

成员材料使用 `member-字母-方法` 命名；复现目录按“复现人-reproduce-原负责人”命名。正式记录放在各目录的 `runs/<原实验编号>/` 中，原始文件名、实验编号和内容保持原样。共同基线仍位于 `reports/baseline-eval-200/`。

## 1. 快速开始

组员安装 Python 3.10 或更新版本，克隆或解压整个项目，在项目根目录打开终端。向负责人取得当前接口地址和密钥，在同一终端配置后检查 `/health`，返回 `ready` 后运行联调题。临时隧道重建会更换地址，使用负责人最近验证通过的地址。

**Windows PowerShell**

```powershell
$env:CEVAL_API_URL = (Read-Host '当前模型接口地址').Trim().TrimEnd('/')
$secureKey = Read-Host 'API 密钥' -AsSecureString
$env:CEVAL_API_KEY = ([pscredential]::new('ceval', $secureKey)).GetNetworkCredential().Password
$health = Invoke-RestMethod "$env:CEVAL_API_URL/health" -TimeoutSec 15 -ErrorAction Stop
if ($health.status -ne 'ready') { throw '模型服务尚未就绪' }
python run.py --method baseline --dataset smoke --owner A
```

**macOS 终端**

```bash
printf '当前模型接口地址：'
read -r CEVAL_API_URL
printf 'API 密钥：'
read -r CEVAL_API_KEY
export CEVAL_API_URL CEVAL_API_KEY
curl -fsS --max-time 15 "${CEVAL_API_URL%/}/health" && python3 run.py --method baseline --dataset smoke --owner A
```

运行实验只使用 Python 标准库，不需要安装模型、PyTorch 或其他依赖。实际题目已经存放在 `data/`；仅重建数据时需要 `python -m pip install -r requirements.txt`，然后运行 `python prepare_data.py`。

若健康检查出现域名无法解析或接口不可用，请让负责人确认隧道状态。收到新地址后，在终端重新设置 `CEVAL_API_URL`。

负责人可使用本机的 `model\.venv\Scripts\python.exe` 替代命令里的 `python`，地址设为 `http://127.0.0.1:8000`。密钥从 `model/.api_key` 私下分发，禁止提交 Git。远程入口为临时地址，重建后以负责人提供的新地址为准。

## 2. 正式实验命令

正式 200 题共同基线已完成，准确率为 **43.5%（87/200）**。组员可使用[共同基线结果](reports/baseline-eval-200/README.md)进行对照。

D 组采样投票的正式结果和复现步骤见两份文档。[D 组个人实验分析](reports/member-d-vote/D-个人实验分析.md) · [D 组交叉复现说明](reports/member-d-vote/README.md)

先在 smoke 数据上联调，再安排各负责人串行运行正式实验。下面默认使用同一份 200 题，独立 run-id 不能重复：

```powershell
python run.py --method baseline --owner A --run-id A-baseline
python run.py --method prompt --owner A --run-id A-prompt
python run.py --method fewshot --shots 3 --owner B --run-id B-fewshot3
python run.py --method selfcheck --owner C --run-id C-selfcheck
python run.py --method vote --owner D --run-id D-vote
python run.py --method fewshot --shots 1 --owner B --run-id group-fewshot1
python evaluate.py
```

| 方法 | 改动 | 对照 |
| --- | --- | --- |
| baseline | 直接回答 | 全组共同基线 |
| prompt | 简短分析后回答 | baseline |
| fewshot | 加入固定顺序的同学科示例 | 0 示例基线，1／3 示例 |
| selfcheck | 首轮与基线一致，追加一次自检 | 自己的首轮及共同基线 |
| vote | 三次独立采样投票 | 共同贪心基线、首个采样候选 |

共同参数分析复用 baseline、fewshot1、fewshot3，不必重复跑 0 示例。三次采样是一个投票策略的候选，不等于做了三轮独立实验，不据此报告实验准确率的均值与标准差。

选定最终方案后，以新 run-id 和 `--stage final` 在同一数据上重新运行对应方法。例如最终选择 3 示例时：

```powershell
python run.py --method fewshot --shots 3 --owner group --stage final --run-id final-fewshot3
```

不预设哪种方法最优。当前实现分别比较方法；若后来组合方法，需要增加实现及测试并重新评测，不能把已有提升直接相加。结果用于本固定子集上的探索性比较，不称为完整 C-Eval 或独立测试集泛化成绩。

## 3. 数据、控制变量和调用机制

`data/eval.jsonl`：十学科各 20 题，固定种子 42；`examples.jsonl`：同学科 dev 集各 3 题；`smoke.jsonl`：评测子集外的 5 题。数据行包含题号、学科、题干、选项和答案。抽样固定版本与校验值见 manifest，题目不能在各成员电脑上重新随机抽取。

数据来自 [官方 C-Eval](https://huggingface.co/datasets/ceval/ceval-exam)，版本 `617524a00b307ff6f9933702f724131fe12ca7ce`，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 使用与再分发，保留来源与许可。原始 Parquet 下载到 `data/raw/`，不提交 Git。

```text
run.py 读取题目 → methods 构造消息 → client.py 请求 /generate/reliable
→ 本机模型输出 → 方法提取答案／自检／投票 → evaluate.py 评分
→ results 下保存逐次调用、逐题结果及汇总
```

参考答案只交给评分端，方法收到的题目不包含答案。少样本示例答案可以进入提示。服务器只加载一次模型，对话模板只在服务端应用一次，客户端不分词、不重复套模型模板。

共同配置见 config.json：每次最多 256 token；非采样方法贪心解码；投票温度 0.7、top_p 0.9、top_k 50，种子 42／43／44。贪心时温度等参数不生效，以服务端返回的有效配置为准。正式实验前冻结配置与代码，先记录假设，不根据评测结果反复挑题。

统一要求最后一行是 `答案：A`（或 B/C/D）；也接受全文仅为一个选项字母。其他格式不猜测，计为无效且保留在准确率分母。截断不删题，能解析则按答案评分，同时单独统计截断率。投票忽略无效票，平票选最先出现的有效候选，全部无效则判无效。

## 4. 结果、失败与续跑

每个运行目录包含：

- `run.json`：负责人、阶段、配置、数据／代码校验值、Git commit、模型版本及设备。
- `calls.jsonl`：逐次完整请求和响应，不含 API 密钥；每次成功调用立即保存。
- `predictions.jsonl`：逐题最终选项、参考答案、各轮输出和评分所需记录。
- `summary.json`：整体／分科准确率、格式有效率、截断率、输入输出量、调用次数和耗时；自检包含错改对／对改错，投票包含单次采样对照。
- `error_cases.jsonl`：全部答错或格式无效题，供各成员选择并解释真实案例。
- `errors.jsonl`：请求异常记录，仅发生错误时存在。

`python evaluate.py` 生成 `results/comparison.csv`，投票的单次采样对照会作为独立行展示。保留 smoke／eval 标识与完整性字段，不将联调成绩、部分题目的成绩混入正式结论。对比前核对相同题号、模型版本与非研究参数；总成本包含自检／投票全部调用。客户端时间包含网络与排队，不能当纯推理时间；服务端推理和排队分别记录。

模型信息请求超时为 15 秒，生成请求每次超时为 60 秒。生成超时或短暂断线时，客户端用同一个请求编号再试最多两次。仍无法连接时会停止并保留进度。确认原进程结束后，可用相同参数续跑：

```powershell
python run.py --method selfcheck --owner C --resume results/C-selfcheck
```

续跑会复用本地已保存的调用，并检查数据、代码、配置、题目和模型版本。本次通信更新兼容旧版正式实验记录。续跑时保留原来的 `--shots`、`--dataset`、`--limit` 等参数。

对于本地缺失的调用，服务器会按 `run_id`、`sample_id`、`call_id` 和完整请求参数寻找已完成的记录。找到时直接返回原回答，组员电脑自动保存；没有记录时才推理。复用的回答标记为 `replayed`，原始客户端耗时记为缺失，取回耗时单独统计。更换题目或生成参数时使用新运行编号。同一目录一次只运行一个进程。

## 5. 分工与 Git

| 成员 | 方法文件 | 公共模块协作 |
| --- | --- | --- |
| A | methods/prompt.py、baseline.py | 模型服务与基线提示 |
| B | methods/fewshot.py | 数据抽样与示例 |
| C | methods/selfcheck.py | 答案解析与评分 |
| D | methods/vote.py | 客户端、运行入口和汇总 |

分支建议 `member-a`、`member-b`、`member-c`、`member-d`。修改前拉取 main，各自提交清楚的改动说明；公共模块变更先同步全组，合并后运行测试与 smoke 联调。正式实验尽量从干净的已提交版本启动。

```powershell
git switch -c member-a
python -m unittest discover -s tests -v
git add methods/prompt.py
git commit -m "Adjust reasoning prompt"
```

四人按[实验记录模板](docs/templates/实验记录模板.md)写假设、控制变量、命令、结果、失败分析及本人贡献；共同完成 0／1／3 示例分析，汇总至少 5 道不同题目的错误案例。记录 AI 辅助及引用来源，确保他人按 README 可复现。本地 `results/` 默认不进 Git；正式结果按原实验编号归档到成员或复现目录的 `runs/`，图表放入 `figures/`。开发过程与旧版本设计集中在[附录](docs/README.md)，正式报告和复现记录保留在 `reports/`。

项目使用 GitHub 私有仓库管理，成员在个人分支提交，通过 PR 审阅后合入 `main`。模型权重、运行环境和密钥由 `.gitignore` 排除，正式实验记录按报告目录归档。[项目仓库](https://github.com/qingxia21th-blip/slm-lab)

## 6. 模型服务

现有部署位于 `model/`，模型权重和运行环境只在负责人电脑上。双击 `model/启动远程接口.cmd` 启动本机模型及远程入口；电脑必须开机、联网、不休眠。停止前确认没有实验请求，相关脚本位于同目录。

项目客户端使用 `/generate/reliable`，服务同时提供 `/generate`。首次部署需要创建 Python 环境、下载固定版本模型并生成接口密钥，具体步骤见[模型部署说明](model/README.md#从零部署模型主机)。
