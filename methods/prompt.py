"""使用固定的 V2 选项辨析提示作答。"""
from evaluate import parse_answer
from methods.baseline import FORMAT, question_text


INSTRUCTION = '''请先识别题目考查的知识点和关键条件，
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
答案行后不得添加其他文字。'''


def solve(question, config, call):
    prompt = INSTRUCTION + '\n' + FORMAT + '\n' + question_text(question)
    text = call([{'role': 'user', 'content': prompt}], seed=config['seed'])
    return {'answer': parse_answer(text), 'details': {}}
