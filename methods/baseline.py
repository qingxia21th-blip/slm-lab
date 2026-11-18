"""共同题目模板与直接回答基线。"""
from evaluate import parse_answer

FORMAT = '最后一行严格输出“答案：X”，其中 X 只能是 A、B、C、D 中的一个字母。'


def question_text(question):
    return question['question'] + '\n' + '\n'.join(f'{k}. {question["options"][k]}' for k in 'ABCD')


def messages(question):
    return [{'role': 'user', 'content': '请直接回答下面的单项选择题。' + FORMAT + '\n' + question_text(question)}]


def solve(question, config, call):
    answer = call(messages(question), seed=config['seed'])
    return {'answer': parse_answer(answer), 'details': {}}
