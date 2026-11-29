# C-Eval 基准上的小语言模型评测、改进与消融分析

本项目研究：在不更新模型权重的条件下，调整提示、示例和作答流程，能否提高小语言模型的选择题作答质量，提升又来自哪里、需要多少额外计算？

实验使用 **Qwen2.5-1.5B-Instruct**，从 C-Eval 中选定并固定 **10 个学科、200 道题**，对照提示改进、少样本、自检和采样投票。共同基线准确率为 **43.5%（87/200）**；1-shot 少样本达到 **58.5%（117/200）**，选为小组最终方案。逐题分析表明，增益中包含明显的格式改善，不能全部解释为知识或推理能力提升。

[综合报告](reports/group/report.md) · [最终方案评估](reports/group/final-evaluation.md) · [成员贡献](reports/group/contributions.md) · [全部实验材料](reports/README.md)

## 实验设计

共同基线方法 [baseline.py](methods/baseline.py) 由李青霞编写。四项改进分别与共同基线比较，没有叠加。全组共用模型、固定题目、推理接口和评分程序，研究变量是输入内容与作答流程。

| 项目 | 统一设置 |
| --- | --- |
| 模型 | Qwen2.5-1.5B-Instruct，权重不变；固定版本及文件校验值见[模型清单](model/model_manifest.json) |
| 正式数据 | C-Eval validation 自选子集，10 学科各 20 题，抽样种子 42；见[数据清单](data/manifest.json) |
| 示例与联调 | 少样本示例取自同学科 dev 划分，每科固定 3 题；联调另取 5 题，均与正式子集分开 |
| 推理环境 | 自有 Windows 主机，AMD Radeon RX 9060 XT，BF16，PyTorch 2.9.1+rocm7.2.1，Transformers 4.57.6；通过 API 统一调用 |
| 生成设置 | 每次最多 256 token；基线、提示、少样本、自检使用贪心解码；投票使用固定参数采样 |
| 评价指标 | 整体及分科准确率、格式有效率、截断率、调用次数、输入输出 token 数、推理与客户端耗时 |

十个学科为大学编程、计算机组成、大学化学、逻辑学、工商管理、大学经济学、中国语言文学、高中历史、教育学和临床医学。所有正式配置使用同序 200 题，待测题参考答案只用于评分。

评分接受全文单个 A/B/C/D，或最后一行 `答案：X`。格式无效计错，截断题保留，准确率分母始终为 200。因此，准确率同时反映选项正确性和输出格式遵循情况。

## 改进假设与实现

| 方向与负责人 | 假设及改动 | 基线对照 |
| --- | --- | --- |
| [提示改进 · 郭凌峰](reports/member-a-prompt/README.md) | 明确知识点、关键条件和选项辨析，要求简短分析后作答，预期减少误读与格式错误。 | 每题一次调用，只改提示，与共同基线比较。 |
| [少样本 · 林欣怡](reports/member-b-fewshot/README.md) | 加入固定顺序的同学科问答示例，预期通过示范改善作答。 | 对照 0／1／3 个示例，其他生成设置一致。 |
| [自检 · 李青霞](reports/member-c-selfcheck/README.md) | 基线初答后追加一次复核，预期纠正错误；复核格式无效时保留有效初答。 | 每题两次调用，与自己的首轮及共同基线比较，统计纠错和退步。 |
| [采样投票 · 梁译匀](reports/member-d-vote/README.md) | 每题采样三次，对有效选项投票，预期减少单次回答的偶然错误。 | 主要与首个采样候选比较，另列共同贪心基线。 |

采样投票使用 temperature=0.7、top_p=0.9、top_k=50，三次种子为 42／43／44；平票取最先出现的并列候选，全部无效则判无效。三次候选是同一投票策略的组成部分，不作为三轮独立重复实验。

## 主要结果

以下均为同一固定 200 题的正式记录。

| 配置 | 答对题数 | 准确率 | 格式有效率 | 模型调用次数 | 推理总耗时（秒） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 共同基线 | 87 | 43.5% | 71.5% | 200 | 116.916 |
| 提示 V2 | 108 | 54.0% | 99.0% | 200 | 679.737 |
| **1-shot（最终方案）** | **117** | **58.5%** | **99.5%** | **200** | **63.380** |
| 3-shot | 115 | 57.5% | 100.0% | 200 | 52.151 |
| 自检 | 107 | 53.5% | 90.5% | 400 | 494.240 |
| 三次投票 | 94 | 47.0% | 76.5% | 600 | 314.973 |

各次运行的日期和部分服务端版本不同，耗时用于描述已有记录，不视为严格控制条件下的速度排名。客户端等待包含网络与排队，另行统计。完整分科结果、token 成本及代表案例见[综合报告](reports/group/report.md)，原始数据入口见[实验材料导航](reports/README.md)。

## 参数分析与结论

**共同参数分析采用 0／1／3 示例对照。** 准确率依次为 43.5%、58.5%、57.5%。从 1 个增加到 3 个示例，10 题改善、12 题退步，输入增加 48,240 token；更多示例没有继续提高总体准确率。本项目以这一参数分析完成小组共同分析要求。[少样本分析报告](reports/member-b-fewshot/B_少样本实验报告.md)

**得分提升需要区分格式修复与选项纠错。** 1-shot 相对基线有 39 题改对、9 题改错，净增 30 题；39 道改对题中，33 道原先格式无效。例如，基线已输出正确选项，但没有满足统一末行格式，也会失分。

**增加推理次数有收益，也有代价。** 自检有 25 题改对、5 题改错，调用数翻倍。投票相对首个采样候选从 45.0% 提升至 47.0%，多答对 4 题，增加 400 次调用。模型可能在自检时推翻正确答案，也可能在多次采样中重复同一错误。

**最终选择 1-shot，以本子集准确率优先。** 其输入少于 3-shot，但 3-shot 的格式有效率和记录的推理耗时更好；两题差距不足以说明普遍或显著优势。最终评估采用林欣怡的正式记录与李青霞的独立复现，原运行仍标记为 `experiment`，本次汇总未新增最终评测运行。[最终方案与评估依据](reports/group/final-evaluation.md)

部分提示和规则经过同一子集上的探索调整，最终方案也据此选择。结论限于本组固定子集：未设置独立测试集或多 seed 重复实验，不能当作完整 C-Eval 成绩或泛化能力结论。后续可在新题目上验证 1-shot，并对照“只示范格式”与“提供同学科示例”，进一步区分增益来源。

## 代码与实验材料

```text
data/ 固定题目
  → run.py 组织实验
  → methods/ 构造提示、示例、自检或投票流程
  → client.py 请求模型服务
  → model/server.py 使用 PyTorch 与 Transformers 推理
  → methods/ 提取最终选项 → evaluate.py 评分
  → results/ 保存本次运行，reports/ 归档正式成果
```

服务端加载模型并统一应用对话模板；客户端组织各方法的调用、保存原始输出并评分。自检和投票的全部调用均计入成本。

| 材料 | 内容与入口 |
| --- | --- |
| 小组结论 | [综合报告](reports/group/report.md)、[最终方案评估](reports/group/final-evaluation.md)、[贡献表](reports/group/contributions.md) |
| 基线与个人实验 | [共同基线](reports/baseline-eval-200/README.md)；[郭凌峰](reports/member-a-prompt/README.md)、[林欣怡](reports/member-b-fewshot/README.md)、[李青霞](reports/member-c-selfcheck/README.md)、[梁译匀](reports/member-d-vote/README.md) 的假设、实现、结果与失败案例 |
| 交叉复现 | [郭凌峰复现李青霞](reports/reproduction/A-reproduce-C/README.md)、[林欣怡复现梁译匀](reports/reproduction/B-reproduce-D/README.md)、[李青霞复现林欣怡](reports/reproduction/C-reproduce-B/README.md)、[梁译匀复现郭凌峰](reports/reproduction/D-reproduce-A/README.md) |
| 数据与实现 | [data/](data/)、[methods/](methods/)、[统一配置](config.json)、[模型部署](model/README.md)、[tests/](tests/)、[离线分析工具](tools/) |
| 过程附录 | [docs/](docs/README.md) 保存历史方案、联调记录及实验模板 |

正式记录保留原实验编号，个人与复现实验存于相应目录的 `runs/`。其中 `run.json` 记录配置、版本与校验值，`predictions.jsonl` 保存逐题输出和最终答案，`summary.json` 保存指标；逐次调用记录的具体归档形式见对应说明。基线中的请求字段按原代码和数据离线重建，原回答与评分未改写。

四人的交叉复现均已归档；现有原实验与复现记录的最终答案及模型输出逐项一致。核对范围、环境差异和实际运行提交见[综合报告的版本追溯部分](reports/group/report.md#7-版本追溯与交叉复现)。

## 复现方法

准备 Git 与 Python 3.12，取得仓库后可先运行不依赖模型服务的代码测试。私有仓库需相应访问权限。

```bash
git clone https://github.com/qingxia21th-blip/slm-lab.git
cd slm-lab
python -m unittest discover -s tests -v
```

[GitHub Actions](https://github.com/qingxia21th-blip/slm-lab/actions/workflows/tests.yml) 执行同一组代码测试。测试通过验证的是程序逻辑，实际模型结果需通过下面的评测确认。macOS 如使用 `python3`，将命令中的 `python` 替换为 `python3`。

题库已随仓库提供；实验客户端仅使用 Python 标准库。模型主机的安装、固定版本下载和启动步骤见[部署说明](model/README.md#从零部署模型主机)。首次运行前配置可用的接口地址与密钥。

<details>
<summary>接口配置（PowerShell / macOS）</summary>

Windows PowerShell：

```powershell
$env:CEVAL_API_URL = (Read-Host '模型接口地址').Trim().TrimEnd('/')
$secureKey = Read-Host 'API 密钥' -AsSecureString
$env:CEVAL_API_KEY = ([pscredential]::new('ceval', $secureKey)).GetNetworkCredential().Password
Invoke-RestMethod "$env:CEVAL_API_URL/health" -TimeoutSec 15
```

macOS 终端：

```bash
printf '模型接口地址：'
read -r CEVAL_API_URL
printf 'API 密钥：'
read -rs CEVAL_API_KEY
printf '\n'
export CEVAL_API_URL CEVAL_API_KEY
curl -fsS --max-time 15 "${CEVAL_API_URL%/}/health"
```

健康检查应返回 `ready`。本机接口可使用 `http://127.0.0.1:8000`；远程地址和密钥单独提供。临时隧道重建后需更新地址，仓库不保存公网入口、密钥或模型权重。

</details>

先联调 5 题，再运行共同基线与最终方案的正式 200 题：

```bash
python run.py --method baseline --dataset smoke --owner reproduce
python run.py --method baseline --dataset eval --owner reproduce
python run.py --method fewshot --shots 1 --dataset eval --owner reproduce
python evaluate.py
```

未指定 `--run-id` 时，程序自动生成带时间戳的运行目录。新实验使用新编号，避免取回旧请求结果；其他方法与参数分析的命令见各成员报告。

### 结果保存与续跑

新结果保存在 `results/<运行编号>/`，包括运行信息、逐次调用、逐题结果、指标汇总和失败案例。`evaluate.py` 汇总本地 `results/` 为 `comparison.csv`，比较时选择完整的 `eval` 运行，不混入联调成绩。已发布结果保留在 `reports/`，不作为新运行的输出目录。

请求短暂断线时，客户端按同一请求编号重试，服务器可返回已完成的原始结果。若运行停止，确认原进程结束后，以同一方法和参数恢复，例如将下方路径替换为原 1-shot 目录：

```bash
python run.py --method fewshot --shots 1 --dataset eval --owner reproduce --resume "results/<原运行目录>"
```

续跑会核对配置并复用已保存的调用，补齐缺失结果。跨设备或软件版本运行时，应核对实际环境与原实验记录，不预设输出逐字一致。

## 来源与说明

模型来自 [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)，固定 revision 为 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，按 Apache-2.0 许可使用。数据来自 [C-Eval](https://huggingface.co/datasets/ceval/ceval-exam)，固定 revision 为 `617524a00b307ff6f9933702f724131fe12ca7ce`，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 保留来源与许可。

公共框架的初始实现使用了 AI 编程辅助；成员在此基础上完成实验设计、方法调整、运行与分析。个人实际贡献、复用范围和交叉复现依据见[贡献表](reports/group/contributions.md)及各成员记录。
