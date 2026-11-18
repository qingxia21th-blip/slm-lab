"""A：仅将直接回答改为简短分析后回答。"""
from evaluate import parse_answer
from methods.baseline import FORMAT, question_text


def solve(question, config, call):
    prompt = '请先简短分析下面的单项选择题，再给出答案。' + FORMAT + '\n' + question_text(question)
    text = call([{'role': 'user', 'content': prompt}], seed=config['seed'])
    return {'answer': parse_answer(text), 'details': {}}
