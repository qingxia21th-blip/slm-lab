"""D：三次独立采样；第一个候选同时构成单次采样对照。"""
from collections import Counter
from evaluate import parse_answer
from methods.baseline import messages


def choose(answers):
    valid = [a for a in answers if a in ('A', 'B', 'C', 'D')]
    if not valid:
        return None
    counts = Counter(valid)
    return max(valid, key=counts.get)  # 平票时 max 保留最先出现的候选。


def solve(question, config, call):
    answers = [parse_answer(call(messages(question), seed=seed, do_sample=True)) for seed in config['vote_seeds']]
    return {'answer': choose(answers), 'details': {'candidates': answers, 'single_answer': answers[0]}}
