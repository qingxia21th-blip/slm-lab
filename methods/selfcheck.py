"""C：首轮使用共同基线，第二轮根据题干复核初答。"""
from evaluate import parse_answer
from methods.baseline import FORMAT, messages


CHECK_PROMPT = (
    '重新阅读原题和四个选项，确认题目要求选正确项、错误项还是最符合条件的一项。'
    '根据题干条件重新判断，再与初答对照。'
    '有明确依据支持其他选项时才改选；初答没有给出选项时，给出你的判断。'
    '不要复述题目。'
    + FORMAT
)


def solve(question, config, call):
    conversation = messages(question)  # 共用基线提示
    first = call(conversation, seed=config['seed'])
    conversation = conversation + [
        {'role': 'assistant', 'content': first if first.strip() else '（初答为空）'},
        {'role': 'user', 'content': CHECK_PROMPT},
    ]
    second = call(conversation, seed=config['seed'])
    initial_answer = parse_answer(first)
    checked_answer = parse_answer(second)
    return {
        'answer': checked_answer if checked_answer is not None else initial_answer,
        'details': {'initial_answer': initial_answer},
    }
