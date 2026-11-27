# C-Eval 固定子集上的 Prompt V2 正式实验报告

## 研究背景与问题

本实验研究：在 Qwen2.5-1.5B-Instruct 的模型权重、固定题目和生成参数不变时，基于知识点、关键条件与选项辨析的 Prompt V2，能否改变中文四选一题目的答题准确率、格式有效率与推理成本。Baseline 是全组已完成的共同对照；本人方法仅为 Prompt V2。以下数字均来自本组固定 200 题的逐题记录，不代表完整 C-Eval 或独立测试集成绩。

## Prompt V2 设计与实际输入

V2 正文要求先找知识点和题干条件，再比较选项；特别提醒否定、范围和具体条件，限制分析为 1—2 句话，并要求答案独占最后一行。`methods/prompt.py` 中的完整正文为：

```text
请先识别题目考查的知识点和关键条件，
再比较各选项与题意的符合程度，
重点辨析容易混淆的选项之间的差异，
根据比较结果选择最符合题意的一项。

分析时应注意题干中的限定条件，
包括否定、范围和具体条件。
只需说明关键判断依据，
不要逐项复述所有选项或展开冗长推理。

请严格按照以下格式回答：

分析：用1—2句话简要说明判断依据。

答案：X

其中，答案行必须单独占最后一行，
X只能是A、B、C、D中的一个字母。
答案行后不得添加其他文字。
```

实际请求在正文后依次追加一次公共 `FORMAT`（`最后一行严格输出“答案：X”，其中 X 只能是 A、B、C、D 中的一个字母。`）、换行、完整题干与 A—D 四个选项。每题调用一次模型，使用公共 `parse_answer`。Prompt V2 是包含多项指令的整体方案；本次对照不能把变化单独归因于其中一句“比较选项”。

## 实验环境、数据与完整性

Prompt V2 运行编号为 `A-prompt-eval-200-v2`，Baseline 归档为 `baseline-eval-200`。两者的 `run.json` 均记录模型 `Qwen/Qwen2.5-1.5B-Instruct`、权重修订 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`、`bfloat16`、设备 `AMD Radeon RX 9060 XT`、相同对话模板哈希、种子 42、每题一次、`max_new_tokens=256` 和 `do_sample=false`。`temperature=0.7`、`top_p=0.9`、`top_k=50`、`repetition_penalty=1.0` 的请求配置也相同；贪心解码时采样参数不生效。两者的 200 个题号、每题参考答案及数据 SHA-256 均一致，数据哈希为 `7f37e46268f0940c8ba31384e2bdd3f392709c23a6cf0124417c0e93dc199d6b`。

Prompt V2 的 `predictions.jsonl` 与 `calls.jsonl` 各 200 条；题号均唯一，顺序与 `run.json.sample_ids` 一致，调用与逐题记录一一对应。200 次调用的状态均为 `ok`，无请求错误；公共解析器对 200 条原始输出的提取结果与保存的 `answer` 完全一致，`correct` 与参考答案逐题相符。92 条 `error_cases.jsonl` 与全部未答对题一致。Baseline 的 200 条逐题记录也与其汇总和解析规则一致。Prompt V2 有 3 条服务端重放响应，记录为已恢复调用，没有在评分中重复计数。

两次运行的 Git 状态和服务端代码哈希不同：Baseline 为干净的 `aadeca6`，Prompt V2 为带未提交修改的 `599e289`；服务端代码哈希由 `48cf6b30…` 变为 `60fe7bbf…`。Pull 后的代码差异显示更新集中于可靠请求、去重重放及续跑兼容，未见模型生成步骤或生成参数变化。Prompt V2 的 `run.json` 记录了 `methods/prompt.py` 的源码哈希，且与本次报告生成时的文件相符。模型权重修订、精度、模板、题目和生成配置一致；服务端版本差异和未提交代码仍是复现时必须说明的限制。

## 总体结果对比

百分比指标的绝对变化用百分点表示；相对变化以 Baseline 为分母。INVALID 计入准确率分母。

| 指标 | Baseline | Prompt V2 | 绝对变化 | 相对变化 |
| --- | ---: | ---: | ---: | ---: |
| 评测题数 | 200 | 200 | 0 | 0% |
| 正确题数 | 87 | 108 | +21 | +24.14% |
| 准确率 | 43.5% | 54.0% | +10.5 个百分点 | +24.14% |
| 有效答案数 | 143 | 198 | +55 | +38.46% |
| 格式有效率 | 71.5% | 99.0% | +27.5 个百分点 | +38.46% |
| INVALID 数量 | 57 | 2 | −55 | −96.49% |
| 截断题数 | 2 | 3 | +1 | +50.00% |
| 输入 Token | 27,564 | 52,364 | +24,800 | +89.97% |
| 输出 Token | 1,851 | 12,606 | +10,755 | +581.04% |
| 模型推理总耗时 | 116.916 秒 | 679.737 秒 | +562.821 秒 | +481.39% |
| 平均每题模型推理耗时 | 0.585 秒 | 3.399 秒 | +2.814 秒 | +481.39% |

![总体准确率对比](figures/Prompt_V2_总体准确率对比.png)

![格式有效率对比](figures/Prompt_V2_格式有效率对比.png)

准确率和格式有效率同时提高，但它们不是同一指标。50 道新增答对题中，33 道的 Baseline 原输出因格式无效而未计对，另 17 道的 Baseline 有效答案选错。29 道由对变错的题均是 Baseline 格式有效且正确、Prompt V2 格式有效但选错。因此，净增 21 题不能全部解释为知识或推理能力改善；格式遵循的变化贡献显著。

## 十个学科的结果

各科均为 20 题。格式有效率单列，INVALID 变化按 Prompt V2 减 Baseline 计算。

| 学科 | Baseline 正确 | V2 正确 | Baseline 准确率 | V2 准确率 | 差值 | Baseline 格式有效率 | V2 格式有效率 | INVALID 变化 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 大学编程 | 9 | 11 | 45% | 55% | +10 点 | 60% | 100% | 8→0 |
| 计算机组成 | 8 | 11 | 40% | 55% | +15 点 | 65% | 100% | 7→0 |
| 大学化学 | 5 | 9 | 25% | 45% | +20 点 | 75% | 95% | 5→1 |
| 逻辑学 | 6 | 10 | 30% | 50% | +20 点 | 50% | 100% | 10→0 |
| 工商管理 | 10 | 13 | 50% | 65% | +15 点 | 70% | 100% | 6→0 |
| 大学经济学 | 8 | 10 | 40% | 50% | +10 点 | 75% | 100% | 5→0 |
| 中国语言文学 | 10 | 6 | 50% | 30% | −20 点 | 85% | 100% | 3→0 |
| 高中历史 | 9 | 14 | 45% | 70% | +25 点 | 75% | 100% | 5→0 |
| 教育学 | 14 | 10 | 70% | 50% | −20 点 | 95% | 100% | 1→0 |
| 临床医学 | 8 | 14 | 40% | 70% | +30 点 | 65% | 95% | 7→1 |

![十个学科准确率对比](figures/Prompt_V2_十学科准确率对比.png)

八科准确率上升，两科下降。临床医学增加 6 题、高中历史增加 5 题；中国语言文学和教育学各减少 4 题。这些均是每科 20 题的描述性结果，不足以证明学科层面的稳定泛化。特别是格式有效率所有学科都提高，却仍有两科准确率下降，说明格式改善不能代替内容正确性。

## 逐题配对分析

用 200 个相同题号与参考答案逐题配对：两者都对 58 题，Baseline 对而 V2 错 29 题，Baseline 错而 V2 对 50 题，两者都错 63 题。净变化为 `50−29=+21` 题，即 `21/200=+10.5` 个百分点。作为探索性补充，对 79 道不一致题计算双侧精确 McNemar 检验，`p≈0.0238`；该值不替代固定子集、单模型、单次运行的限制，也不说明是哪一条 Prompt 指令产生了变化。

以下列出全部发生正确性变化的题目 ID，按数据集顺序排列。

**Baseline 错、Prompt V2 对（50 题）：**

- `college_programming/val/20`, `college_programming/val/8`, `college_programming/val/0`, `college_programming/val/31`, `college_programming/val/14`, `college_programming/val/23`
- `computer_architecture/val/0`, `computer_architecture/val/14`, `computer_architecture/val/4`, `computer_architecture/val/17`, `computer_architecture/val/11`
- `college_chemistry/val/19`, `college_chemistry/val/8`, `college_chemistry/val/4`, `college_chemistry/val/12`, `college_chemistry/val/18`, `college_chemistry/val/13`, `college_chemistry/val/15`
- `logic/val/10`, `logic/val/2`, `logic/val/13`, `logic/val/3`, `logic/val/14`, `logic/val/0`
- `business_administration/val/29`, `business_administration/val/15`, `business_administration/val/8`, `business_administration/val/5`, `business_administration/val/10`
- `college_economics/val/37`, `college_economics/val/31`, `college_economics/val/4`, `college_economics/val/42`, `college_economics/val/3`
- `chinese_language_and_literature/val/2`, `chinese_language_and_literature/val/6`, `chinese_language_and_literature/val/20`
- `high_school_history/val/7`, `high_school_history/val/0`, `high_school_history/val/11`, `high_school_history/val/15`, `high_school_history/val/9`, `high_school_history/val/2`
- `education_science/val/2`
- `clinical_medicine/val/13`, `clinical_medicine/val/17`, `clinical_medicine/val/18`, `clinical_medicine/val/4`, `clinical_medicine/val/10`, `clinical_medicine/val/15`

**Baseline 对、Prompt V2 错（29 题）：**

- `college_programming/val/24`, `college_programming/val/11`, `college_programming/val/25`, `college_programming/val/9`
- `computer_architecture/val/8`, `computer_architecture/val/1`
- `college_chemistry/val/6`, `college_chemistry/val/23`, `college_chemistry/val/3`
- `logic/val/18`, `logic/val/5`
- `business_administration/val/3`, `business_administration/val/32`
- `college_economics/val/20`, `college_economics/val/46`, `college_economics/val/22`
- `chinese_language_and_literature/val/15`, `chinese_language_and_literature/val/10`, `chinese_language_and_literature/val/1`, `chinese_language_and_literature/val/8`, `chinese_language_and_literature/val/5`, `chinese_language_and_literature/val/14`, `chinese_language_and_literature/val/7`
- `high_school_history/val/13`
- `education_science/val/23`, `education_science/val/26`, `education_science/val/18`, `education_science/val/6`, `education_science/val/15`

## 代表性错误与改进案例

以下原始输出逐字取自两组逐题日志，分类针对可观察的输出；不能由个别案例反推整体机制。

### `high_school_history/val/11`：内容答案由错变对

题目问 15 世纪中叶欧洲金银外流的直接影响。参考答案 C；Baseline 提取 D，Prompt V2 提取 C。

Baseline 原始输出：

```text
答案：D
```

Prompt V2 原始输出：

```text
分析：15世纪中叶，欧洲的金银大量外流，导致“黄金问题”成为经济危机，这直接导致了欧洲开辟新航路的刺激。

答案：C
```

这是一道两种输出均格式有效、选项由错变对的例子；V2 文字提及题干的金银外流与新航路，但没有逐项比较四个选项。

### `logic/val/10`：正确选项由格式无效变为有效

参考答案 C；Baseline 提取为无效，Prompt V2 提取 C。

Baseline 原始输出：

```text
答案是C。核电站如果持续运作，那么发生核泄漏严重事故几乎是不可避免的。
```

Prompt V2 原始输出：

```text
分析：题干指出核电站发生的核泄漏事故都是人为失误所致，且这种失误和交通堵塞、仓库失火等人为失误没有实质区别。从长远来看，这些事故几乎是不可避免的。因此，题干的核心论点是核电站的事故不可避免。

答案：C
```

Baseline 正文已经表达 C，但不符合预先固定的末行解析规则；本题得分增加主要体现格式修复。V2 分析超过要求的 1—2 句话，说明模型并未完全遵守篇幅约束。

### `college_programming/val/24`：分析与最终答案矛盾

题目问栈的操作原则，参考答案 B；Baseline 提取 B，Prompt V2 提取 A。

Baseline 原始输出：

```text
答案：B
```

Prompt V2 原始输出：

```text
分析：题目要求选择栈操作数据的原则，栈是一种后进先出（LIFO）的数据结构。

答案：A
```

模型在分析中写出与 B 对应的“后进先出”，最后却选了 A（“先进先出”）；这是可直接核实的分析与答案矛盾。

### `education_science/val/26`：否定条件未落实到选项

题目要求选择“颜元对传统教育的批判**不包括**”的一项，参考答案 B；Baseline 提取 B，Prompt V2 提取 C。

Baseline 原始输出：

```text
答案：B
```

Prompt V2 原始输出：

```text
分析：题目要求选择颜元对传统教育的批判不包括的内容。颜元批判传统教育的义、利对立观，揭露传统教育严重脱离实际，反对封建专制政权，以及抨击八股取士制度。因此，选项C（批判传统教育的义、利对立观）是颜元对传统教育的批判之一。

答案：C
```

输出明确读到了“不包括”，却又把其自身称为“批判之一”的 C 选为答案；属于否定条件与最终选择不一致。其历史知识判断是否还有其他问题，仅凭这一输出不能定论。

### `college_chemistry/val/2`：重复分析并截断

题目比较四种分子／离子的键角，参考答案 C；Baseline 提取 B，Prompt V2 提取无效。V2 输出在 256 Token 上限处截断，且出现重复叙述，没有生成末行答案。

Baseline 原始输出：

```text
答案：B
```

Prompt V2 原始输出：

```text
分析：要比较键角大小，首先需要知道每个分子或离子的结构和形成键的原子类型。$NH_3$、$NO_3^{-}$、$NF_3$和$NCl_3$的键角大小可以通过它们的分子结构和形成键的原子类型来判断。$NH_3$是氨分子，$NO_3^{-}$是硝酸根离子，$NF_3$是氟化铵，$NCl_3$是氮化三氯。氨分子中的氮原子和氢原子形成$NH_3$，硝酸根离子中的氮原子和氧原子形成$NO_3^{-}$，氟化铵中的氮原子和氟原子形成$NF_3$，氮化三氯中的氮原子和氯原子形成$NCl_3$。氨分子中的氮原子和氢原子形成$NH_3$，硝酸根离子中的氮原子和氧原子形成$NO_3^{-}$，氟化铵中的氮原子和氟原子形成$NF_3$，氮化三氯中的氮原子和氯原子形成$NCl_3$。氨分子中的氮原子和氢原子形成$NH_
```

### `clinical_medicine/val/12`：限定条件处理不完整并截断

题目问“不适宜”的治疗措施，参考答案 A；两种方法均被解析为无效。V2 的 256 Token 输出截止于 D 选项分析中，没有末行答案。这里仅分析模型对题干和输出格式的处理，不据此给出医疗建议。

Baseline 原始输出：

```text
答案是B，纠正低血压。
```

Prompt V2 原始输出：

```text
分析：本题考查的是慢性阻塞性肺病（COPD）患者在呼吸衰竭时的治疗措施。根据题干信息，患者有慢性阻塞性肺病史20余年，神志不清5小时，血压75/45mmHg，血pH7．18，$PaCO_2$ 5mmHg，$PaO_2$ 49mmHg。此时，患者处于呼吸衰竭状态，需要进行呼吸支持和纠正低氧血症。

A. 呼吸机辅助通气：在呼吸衰竭情况下，呼吸机辅助通气是必要的治疗措施，可以改善通气和氧合。

B. 纠正低血压：患者血压低，需要纠正低血压，但题干中没有明确指出低血压的具体原因，因此不一定是首要治疗措施。

C. 持续低浓度吸氧：在呼吸衰竭情况下，持续低浓度吸氧可以改善氧合，但题干中没有明确指出需要高浓度吸氧。

D. 呼吸兴奋剂：在呼吸衰竭情况下，呼吸兴奋剂可以改善呼吸，但题干中没有明确指出
```

本例中模型延长为逐项叙述，偏离 1—2 句话要求，并将“不适宜”部分转成“首要”“高浓度”等其他判断，最后因截断无法解析。另有 `computer_architecture/val/5` 达到 256 Token，但仍输出了可解析的 `答案：D`；该题按 D 与参考答案 B 比较判错，同时计入截断率，不因截断剔除。

## Token、耗时与重放

两方法均为每题一条成功调用、200 条完成记录。Baseline 平均每题输入 137.82、输出 9.26 Token；Prompt V2 分别为 261.82、63.03 Token。输入增加 89.97%，输出增加 581.04%。Prompt V2 的模型推理总耗时和平均每题推理耗时均约为 Baseline 的 5.81 倍，说明本组固定环境下的准确率收益伴随明显计算成本。

Baseline `client_seconds=120.537` 秒；Prompt V2 汇总为 `1553.732` 秒，但后者仅累计 197 条有 `client_elapsed_seconds` 的记录，另有 3 条重放响应将该字段记为 `null`，单列 `recovery_seconds=212.616` 秒。重放题号为 `college_chemistry/val/5`、`business_administration/val/30`、`college_economics/val/35`。两次运行的客户端版本和网络条件不同，不能把这两个客户端耗时总值直接解释为纯推理速度差。服务端 `inference_seconds`、Token 与重放标记应分别报告。

## 结论、局限与后续研究

在相同固定 200 题、模型权重修订、精度和生成配置下，Prompt V2 记录的准确率为 54.0%，比共同 Baseline 的 43.5% 高 10.5 个百分点；格式有效率由 71.5% 提高到 99.0%。与此同时，仍有 29 题由对变错，两个学科准确率下降，输出 Token 与模型推理耗时显著增加，且有 3 题截断。不能仅以总体准确率认定提示在所有题型或学科都更好。

本研究只使用一个模型、一个固定公开子集和一次正式运行。V1 曾在与正式 200 题无交集的五道 Smoke 题上诊断并促成 V2 修订；该 Smoke 不提供独立泛化验证。模型预训练可能接触公开题目。Prompt V2 同时改变知识点识别、条件提醒、篇幅与格式要求，因此无法从这一次对照拆分各成分的因果贡献；服务端代码及客户端机制也存在已记录的版本差异。

后续若开展新研究，可先预注册一个不与正式题或既有 Smoke 重叠的开发集，再分别研究格式约束、选项辨析与长度约束的作用；对中文文学、教育学的退步和分析与最终答案矛盾建立逐题分类。任何新提示都应另存版本和独立 run-id，不能覆盖本次结果或回改评分规则。

## 记录与复现位置

- [Prompt V2 正式归档](runs/A-prompt-eval-200-v2/)：含 `run.json`、`summary.json`、`predictions.jsonl`、`calls.jsonl`、`error_cases.jsonl`；原运行目录为 `results/A-prompt-eval-200-v2/`。
- [共同 Baseline 归档](../baseline-eval-200/README.md)：含说明、运行配置、汇总和逐题结果。
- [V1 Smoke 归档](../../docs/history/member-a-prompt/runs/A-prompt-smoke-optioncompare/)与 [V2 Smoke 归档](../../docs/history/member-a-prompt/runs/A-prompt-smoke-optioncompare-v2/)：保留各自原始记录。
- 本报告位于成员目录，三张图位于 [figures/](figures/)。原始运行日志保持原样；本报告所有数字可由这些记录重新计算。
