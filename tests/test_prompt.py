"""Prompt V2 的原文、输入、调用次数和答案解析约定。"""
import unittest
from unittest.mock import ANY, Mock

from methods import baseline, prompt


V2_TEXT = '''请先识别题目考查的知识点和关键条件，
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


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.question = {
            'id': 'sample', 'subject': 'logic', 'question': '以下哪项最符合题意？',
            'options': {'A': '甲', 'B': '乙', 'C': '丙', 'D': '丁'},
        }
        self.config = {'seed': 42}

    def test_v2_input_and_single_call(self):
        call = Mock(return_value='分析：丙符合关键条件，其他选项不符合。\n答案：C')

        result = prompt.solve(self.question, self.config, call)

        call.assert_called_once_with(
            [{'role': 'user', 'content': V2_TEXT + '\n' + baseline.FORMAT + '\n'
              + baseline.question_text(self.question)}],
            seed=42,
        )
        content = call.call_args.args[0][0]['content']
        self.assertEqual(prompt.INSTRUCTION, V2_TEXT)
        self.assertNotIn('\\', content)
        self.assertNotIn('\n\n\n', V2_TEXT)
        self.assertEqual(V2_TEXT.count('\n\n'), 5)
        self.assertEqual(content.count(baseline.FORMAT), 1)
        self.assertIn(self.question['question'], content)
        for option, value in self.question['options'].items():
            self.assertIn(f'{option}. {value}', content)
        self.assertIn('识别题目考查的知识点和关键条件', content)
        self.assertIn('比较各选项与题意的符合程度', content)
        self.assertIn('否定、范围和具体条件', content)
        self.assertIn('分析：用1—2句话简要说明判断依据。', content)
        self.assertIn('答案行必须单独占最后一行', content)
        self.assertIn('答案行后不得添加其他文字。', content)
        self.assertEqual(result, {'answer': 'C', 'details': {}})

    def test_unparseable_output_remains_invalid(self):
        for raw_text in ('比较 A 与 B 后，我选 B。', '答案：A/B', '答案：B\n多余文字', ''):
            with self.subTest(raw_text=raw_text):
                call = Mock(return_value=raw_text)
                self.assertEqual(prompt.solve(self.question, self.config, call),
                                 {'answer': None, 'details': {}})
                call.assert_called_once_with(ANY, seed=42)


if __name__ == '__main__':
    unittest.main()
