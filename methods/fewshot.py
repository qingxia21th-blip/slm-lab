"""B：只在共同基线前添加固定顺序的示例。"""
from evaluate import parse_answer
from methods.baseline import messages


def solve(question, config, call):
    examples = [r for r in config['examples'] if r['subject'] == question['subject']][:config['shots']]
    if len(examples) != config['shots']:
        raise ValueError('该学科示例不足。')
    conversation = []
    for example in examples:
        conversation.extend(messages(example))
        conversation.append({'role': 'assistant', 'content': f'答案：{example["answer"]}'})
    conversation.extend(messages(question))
    text = call(conversation, seed=config['seed'])
    return {'answer': parse_answer(text), 'details': {'example_ids': [e['id'] for e in examples]}}
