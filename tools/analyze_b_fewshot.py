"""B 的逐题配对分析。仅处理已保存结果，不调用模型，不修改公共评分规则。"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluate import parse_answer, read_jsonl
from methods.baseline import messages
from run import model_versions_match

SUBJECTS = {
    'college_programming': '大学编程', 'computer_architecture': '计算机组成',
    'college_chemistry': '大学化学', 'logic': '逻辑学',
    'business_administration': '工商管理', 'college_economics': '大学经济学',
    'chinese_language_and_literature': '中国语言文学', 'high_school_history': '高中历史',
    'education_science': '教育学', 'clinical_medicine': '临床医学',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def text(row):
    return row['raw_text'] if 'raw_text' in row else row['calls'][0]['response']['raw_text']


def state(row):
    return '格式无效' if row['answer'] is None else ('正确' if row['answer'] == row['gold'] else '有效但选错')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--one', type=Path, default=ROOT / 'results/B-fewshot1-eval200-20261124')
    ap.add_argument('--three', type=Path, default=ROOT / 'results/B-fewshot3-eval200-20261124')
    ap.add_argument('--output', type=Path, default=ROOT / 'reports/member-b-fewshot')
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    dirs = [ROOT / 'reports/baseline-eval-200', args.one, args.three]
    metas = [load_json(d / 'run.json') for d in dirs]
    rows = [read_jsonl(d / 'predictions.jsonl') for d in dirs]
    sums = [load_json(d / 'summary.json') for d in dirs]
    questions = read_jsonl(ROOT / 'data/eval.jsonl')
    examples = read_jsonl(ROOT / 'data/examples.jsonl')
    manifest = load_json(ROOT / 'data/manifest.json')
    config = load_json(ROOT / 'config.json')
    compat = load_json(ROOT / 'resume_compatibility.json')
    ids = [q['id'] for q in questions]
    require(len(ids) == 200 and len(set(ids)) == 200, '评测题必须为固定的 200 道唯一题目')
    require(not set(ids) & {e['id'] for e in examples}, '示例与评测 ID 重叠')
    require(not {q['question'].strip() for q in questions} & {e['question'].strip() for e in examples}, '示例与评测题干重叠')
    for name, digest in manifest['files'].items():
        require(hashlib.sha256((ROOT / 'data' / name).read_bytes()).hexdigest() == digest, '数据校验失败：' + name)
    for i, (directory, meta, group, summary) in enumerate(zip(dirs, metas, rows, sums)):
        require(meta['dataset'] == 'eval' and meta['sample_ids'] == ids, '题目不一致')
        require([r['id'] for r in group] == ids and summary['complete'], '正式实验不完整或顺序不一致')
        require(meta['data_sha256'] == manifest['files']['eval.jsonl'], '数据摘要不一致')
        require(model_versions_match(metas[0]['model'], meta['model'], compat['server_code_sha256']), '模型不兼容')
        require(meta['config']['generation'] == config['generation'] and meta['config']['seed'] == 42, '非研究参数改变')
        if i:
            require(meta['config']['examples'] == examples, '示例改变')
        normalized_sources = {k.replace('\\', '/'): v for k, v in meta['source_sha256'].items()}
        for name in ('methods/baseline.py', 'methods/fewshot.py'):
            require(normalized_sources[name] == hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), '基线或少样本核心方法改变')
        for q, r in zip(questions, group):
            require(q['answer'] == r['gold'] and parse_answer(text(r)) == r['answer'], '参考答案或统一解析不一致')
            require(r['correct'] == (r['answer'] == r['gold']), '逐题正确性不一致')
        require(summary['correct'] == sum(r['correct'] for r in group), '汇总准确率不一致')
        require(summary['format_valid_rate'] == sum(r['answer'] is not None for r in group) / 200, '格式有效率不一致')
        if i:
            shots = (1, 3)[i - 1]
            require(meta['method'] == 'fewshot' and meta['shots'] == shots, '方法/示例数量不一致')
            journal = read_jsonl(directory / 'calls.jsonl')
            require(len(journal) == 200, '调用账本不完整')
            for q, r, call in zip(questions, group, journal):
                selected = [e for e in examples if e['subject'] == q['subject']][:shots]
                expected = []
                for e in selected:
                    expected.extend(messages(e))
                    expected.append({'role': 'assistant', 'content': f'答案：{e["answer"]}'})
                expected.extend(messages(q))
                require(len(r['calls']) == 1 and call == r['calls'][0], '逐题与调用账本不一致')
                require(call['request']['messages'] == expected, '提示不符合固定示例规则')
                require(call['request']['sample_id'] == q['id'] and call['request']['seed'] == 42, '调用题号/种子不一致')
                require(call['request']['generation_config'] == config['generation'], '调用生成参数不一致')
                require(r['details']['example_ids'] == [e['id'] for e in selected], '示例编号不一致')
                require(model_versions_match(meta['model'], call['response']['model_version'], compat['server_code_sha256']), '运行中模型改变')
    pairs = []
    transitions = {}
    for i, j in [(0, 1), (0, 2), (1, 2)]:
        counts = Counter((state(a), state(b)) for a, b in zip(rows[i], rows[j]))
        transitions[f'{[0,1,3][i]}->{[0,1,3][j]}'] = {' / '.join(k): v for k, v in sorted(counts.items())}
    for q, group in zip(questions, zip(*rows)):
        pairs.append({'id': q['id'], 'subject': q['subject'], 'gold': q['answer'],
                      'answers': {str(k): r['answer'] for k, r in zip((0, 1, 3), group)},
                      'states': {str(k): state(r) for k, r in zip((0, 1, 3), group)}})
    analysis = {'created_at_utc': datetime.now(timezone.utc).isoformat(),
                'checks': '200 IDs/gold/parser/data hashes/model compatibility/prompts/calls verified',
                'runs': [d.name for d in dirs], 'summaries': sums, 'transitions': transitions}
    (out / 'analysis.json').write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'paired_results.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in pairs), encoding='utf-8')
    header = ['# B：固定同学科少样本示例的数量分析', '',
        '> 本报告由真实运行日志自动汇总。研究范围为 C-Eval 本组自选 200 题，不能代表完整 C-Eval 或独立测试集泛化表现。', '',
        '## 研究问题与实验前假设', '',
        '加入固定、同学科、评测子集外的示例，能否改善小模型作答？1 个和 3 个示例之间的效果与成本如何变化？', '',
        '运行前假设：示例可能帮助模型遵守答案格式并改善正确率，但更长输入增加成本，3 个不必然优于 1 个。计划记录见 experiment_plan.md。', '',
        '## 实现与控制变量', '',
        '- 使用现有 methods/fewshot.py：每个例题构造成 user 消息，其正确答案构造成 assistant 消息，最后追加待评测题。示例不包含推理过程。',
        '- 1-shot 使用每科固定示例列表的第一个；3-shot 使用前三个，保持顺序。所有方法每题仅调用模型一次。',
        '- Qwen2.5-1.5B-Instruct，BF16，同一台 RX 9060 XT，贪心解码、seed=42、最多 256 个新 token。',
        '- 固定 validation 子集：10 科各 20 题；示例来自 dev，每科 3 题。ID 和完全相同题干均无交集；这不等于全面语义去重或预训练污染检测。',
        '- 参考答案只用于评分；只有子集外示例答案进入提示。数据、题目、评分规则、模型和生成参数均核验一致。',
        '- 统一解析：全文单个 A/B/C/D，或最后一行“答案：X”。其余计格式无效，仍计入 200 题分母，截断也不删题。',
        '- 基线来自团队已归档运行，不是本次重新生成；基线日志由本分析重新按相同解析规则核验。服务端代码只存在仓库声明兼容的通信更新；时延跨运行日期和网络环境，不能作严格加速结论。', '',
        '## 核心结果', '',
        '| 指标 | 0-shot 共同基线 | 1-shot | 3-shot |', '| --- | ---: | ---: | ---: |']
    specs = [('正确题数', lambda s: f'{s["correct"]}/200'),
             ('准确率', lambda s: f'{s["accuracy"]:.1%}'),
             ('格式有效率', lambda s: f'{s["format_valid_rate"]:.1%}'),
             ('截断率', lambda s: f'{s["truncated_question_rate"]:.1%}'),
             ('模型调用次数', lambda s: str(s['model_calls'])),
             ('输入 token 总数', lambda s: f'{s["input_tokens"]:,}'),
             ('输出 token 总数', lambda s: f'{s["output_tokens"]:,}'),
             ('服务端推理总耗时 / 秒', lambda s: f'{s["inference_seconds"]:.3f}'),
             ('每题推理耗时 / 秒', lambda s: f'{s["inference_seconds"]/200:.3f}'),
             ('排队总耗时 / 秒', lambda s: f'{s["queue_seconds"]:.3f}' if s.get('queue_seconds') is not None else '缺失'),
             ('客户端累计耗时 / 秒', lambda s: f'{s["client_seconds"]:.3f}' if s.get('client_seconds') is not None else '缺失'),
             ('请求错误数', lambda s: str(s.get('request_error_count', 0)))]
    for label, fn in specs:
        header.append('| '+label+' | '+' | '.join(fn(s) for s in sums)+' |')
    header.extend(['', '客户端时间包含传输和排队；服务端推理时间单独记录。模型调用次数相同不代表计算成本相同：少样本增加输入长度。', '',
                   '## 逐题变化与解释', ''])
    for i, shot in [(1, 1), (2, 3)]:
        a, b = rows[0], rows[i]
        gain = sum(not x['correct'] and y['correct'] for x,y in zip(a,b))
        loss = sum(x['correct'] and not y['correct'] for x,y in zip(a,b))
        format_gain = sum(x['answer'] is None and y['correct'] for x,y in zip(a,b))
        valid_gain = sum(x['answer'] is not None and not x['correct'] and y['correct'] for x,y in zip(a,b))
        delta = (sums[i]['accuracy']-sums[0]['accuracy'])*100
        header.extend([f'- {shot}-shot 相对基线：准确率变化 {delta:+.1f} 个百分点；错→对 {gain} 题，对→错 {loss} 题，净变化 {gain-loss:+d} 题。',
                       f'  - 错→对中，基线格式无效→正确 {format_gain} 题，基线有效但选错→正确 {valid_gain} 题。前者是可观测的格式状态变化，不能断言其全部来自知识或推理能力提高。',
                       f'  - 输入 token 为基线 {sums[i]["input_tokens"]/sums[0]["input_tokens"]:.2f} 倍；服务端累计推理耗时为基线 {sums[i]["inference_seconds"]/sums[0]["inference_seconds"]:.2f} 倍（仅作本次记录比较）。'])
    delta13=(sums[2]['accuracy']-sums[1]['accuracy'])*100
    header.extend(['', f'3-shot 相对 1-shot：准确率变化 {delta13:+.1f} 个百分点；输入增加 {sums[2]["input_tokens"]-sums[1]["input_tokens"]:,} token。该比较只研究这套固定示例的数量，不能推广到任意示例选择方式。', '',
                   '一个能直接说明格式影响的例子是 `college_programming/val/10`：基线回答“答案是D，连续不连续都可以。”，1-shot 回答“答案：D”，参考答案为 D。基线文本在语义上已经选择了 D，但没有满足预先固定的格式，因此得分变化不能视为新获得知识。这里仅作文本解释，不另改解析器补分。', '',
                   '完整三状态转移计数见 analysis.json，所有 200 题的答案对齐见 paired_results.jsonl。', '',
                   '本次 B 方向可优先推荐 1-shot：其准确率 58.5%（117/200），3-shot 为 57.5%（115/200），前者输入更少。但两题差异不支持一般性优劣结论；对齐后，1→3 有 10 题变对、12 题变错。3-shot 的格式有效率为 100%，1-shot 为 99.5%，也应同时报告。', '',
                   '虽然少样本输入增加，本次输出 token 反而减少，记录中的服务端推理耗时也较短。不能只按输入长度推断实际耗时，也不能用跨日基线宣称严格加速；可能的输出长度影响仍需同条件计时对照验证。', '',
                   '## 各学科准确率', '', '| 学科（各 20 题） | 0-shot | 1-shot | 3-shot |', '| --- | ---: | ---: | ---: |'])
    for subject in config['subjects']:
        header.append('| '+SUBJECTS[subject]+' | '+' | '.join(f'{s["per_subject"][subject]["accuracy"]:.0%}' for s in sums)+' |')
    header.extend(['', '每科仅 20 题，一道题对应 5 个百分点，分科差异仅作描述，不能据此作稳定学科排名。', '',
                   '## 局限与负结果', '',
                   '- 固定 200 题上的探索性分析；不另立独立测试集，不宣称泛化或无污染能力。',
                   '- 每个配置只有一轮贪心生成，没有多 seed 均值/标准差，也没有量化硬件运行噪声。',
                   '- 没有分离“展示答案格式”和“提供同学科知识示例”的独立作用；需要额外格式示例对照才能进一步解释机制。',
                   '- 未优化示例选择、示例顺序或多轮方法组合；不依据结果替换题目、示例或解析器。',
                   '- 当前服务器为共享设备，排队及网络耗时存在变化；计算成本应同时看输入/输出 token 和服务端推理耗时。', '',
                   '## 实验追溯与复现', '',
                   '| 配置 | run-id | Git commit | 工作区 dirty |', '| --- | --- | --- | --- |'])
    for shot,d,m in zip((0,1,3),dirs,metas):
        header.append(f'| {shot}-shot | {d.name} | {m["git"]["commit"]} | {m["git"]["dirty"]} |')
    header.extend(['', '模型 revision：`'+metas[1]['model']['revision']+'`。数据 SHA-256：`'+manifest['files']['eval.jsonl']+'`。', '',
                   '示例 SHA-256：`'+manifest['files']['examples.jsonl']+'`。完整配置、设备版本、提示与响应见归档的 run.json 和 calls.jsonl。', '',
                   '```powershell',
                   '# 先在同一终端配置 CEVAL_API_URL 和 CEVAL_API_KEY，地址以负责人最新通知为准',
                   'python run.py --method fewshot --shots 1 --owner B --run-id B-fewshot1-reproduce-unique',
                   'python run.py --method fewshot --shots 3 --owner B --run-id B-fewshot3-reproduce-unique',
                   'python evaluate.py',
                   'python tools/analyze_b_fewshot.py --one results/B-fewshot1-reproduce-unique --three results/B-fewshot3-reproduce-unique',
                   '```', '',
                   '复现 run-id 必须使用未占用的新编号。中断时使用相同参数加 --resume results/原编号，不要新建编号选择性重跑错误题。', '',
                   '## 贡献与尚需真人完成的事项', '',
                   '- 既有 fewshot 方法、示例及公共评测框架来自小组仓库；本次未修改公共方法或评分规则。',
                   '- 本次在用户授权下由 AI 辅助核验协议、执行两套正式实验、编写逐题分析工具、生成报告与讲解材料；不能表述为 B 独立手写原始代码。',
                   '- B 需要亲自阅读并理解 methods/fewshot.py，核查案例和报告，能解释控制变量、示例隔离、解析规则及成本。',
                   '- 真实组员交叉复现尚未完成：请另一名成员复现 B 的关键实验，B 再复现另一成员的实验，并记录人员、日期、命令和差异。AI 执行不能冒充真人交叉复现。',
                   '- 全组最终方案尚需结合 A/C/D 的实验确定；不能只根据 B 的结果代表全组做选择。', ''])
    (out / 'B_少样本实验报告.md').write_text('\n'.join(header),encoding='utf-8')
    chosen=[]
    criteria=[('格式无效变为正确',lambda a,b,c: a['answer'] is None and c['correct']),
              ('有效错选变为正确',lambda a,b,c: a['answer'] is not None and not a['correct'] and c['correct']),
              ('基线正确但 3-shot 退步',lambda a,b,c: a['correct'] and not c['correct']),
              ('1-shot 正确但 3-shot 退步',lambda a,b,c: b['correct'] and not c['correct']),
              ('加入示例后仍选错',lambda a,b,c: not a['correct'] and not c['correct'] and c['answer'] is not None),
              ('3-shot 仍格式无效',lambda a,b,c: c['answer'] is None)]
    for label, predicate in criteria:
        for index, group in enumerate(zip(*rows)):
            if index not in [j for _,j in chosen] and predicate(*group):
                chosen.append((label,index));break
    for index,group in enumerate(zip(*rows)):
        if len(chosen)>=6:break
        if index not in [j for _,j in chosen] and any(not r['correct'] for r in group):chosen.append(('其他代表性错误',index))
    case_md=['# B 代表性案例：逐题原始输出', '', '按预先列出的变化类型依次选择各类型第一个满足条件的题；不足时补充其他错误。不是错误比例估计。原始文本完整保留，含格式错误；标准答案来自固定数据，不用于推理。', '']
    for label,index in chosen:
        q=questions[index]
        case_md += [f'## {label}：{q["id"]}', '', f'学科：{SUBJECTS[q["subject"]]}；参考答案：{q["answer"]}', '', q['question'], '']
        case_md += [f'{k}. {q["options"][k]}' for k in 'ABCD']
        for shot,group in zip((0,1,3),rows):
            r=group[index]
            case_md += ['', f'### {shot}-shot：{state(r)}，提取结果 {r["answer"] or "无效"}', '', '```text',text(r),'```']
        a,b,c=(r[index] for r in rows)
        if c['answer'] is None:
            note='3-shot 未满足固定解析规则。格式无效和知识判断错误应区分；即便文本中含有选项字母，也不能更改规则补分。'
        elif a['answer'] is None and c['correct']:
            note='可观测到基线格式无效、3-shot 输出可解析且正确。不能仅凭这一个例子断言知识增加；须与总体转移统计一起看。'
        elif a['correct'] and not c['correct']:
            note='示例并非只带来收益：基线答对，本配置答错。是否存在示例干扰只是待验证假设，不能根据一次输出确定内部原因。'
        elif b['correct'] and not c['correct']:
            note='1-shot 正确而 3-shot 错误，直接反驳“更多示例必然更好”的说法；不代表总体 1-shot 必然更优。'
        elif c['correct']:
            note='本题从有效错选变为正确，超出了单纯的“无效格式变有效”现象；但一次答案变化仍不能确定知识或推理改善机制。'
        else:
            note='3-shot 最终选项可解析但与参考答案不同。仅靠无推理过程的短答案，无法可靠区分知识不足与推理错误，需要结合题目人工核查。'
        case_md += ['', '**分析：**'+note,'']
    (out/'B_代表性案例.md').write_text('\n'.join(case_md),encoding='utf-8')
    print(json.dumps({'runs':analysis['runs'],'metrics':[{k:s[k] for k in ('accuracy','format_valid_rate','inference_seconds','input_tokens','request_error_count')} for s in sums], 'transitions':transitions,'output':str(out)},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
