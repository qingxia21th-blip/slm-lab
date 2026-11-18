"""C：首轮与基线一致，追加一次不含参考答案的自检。"""
from evaluate import parse_answer
from methods.baseline import FORMAT, messages


def solve(question, config, call):
    conversation = messages(question)
    first = call(conversation, seed=config['seed'])
    conversation = conversation + [{'role': 'assistant', 'content': first},
        {'role': 'user', 'content': '请检查你刚才的回答，有错误则修正，否则保留原答案。' + FORMAT}]
    second = call(conversation, seed=config['seed'])
    return {'answer': parse_answer(second), 'details': {'initial_answer': parse_answer(first)}}
