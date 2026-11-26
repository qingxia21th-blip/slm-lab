"""少样本分析应随本次输入变化，避免把历史结论写入新的复现报告。"""
import unittest

from tools.analyze_b_fewshot import comparison_paragraphs


def rows(correct_ids, invalid_ids=(), count=200):
    correct_ids, invalid_ids = set(correct_ids), set(invalid_ids)
    if correct_ids & invalid_ids:
        raise ValueError('正确题不能同时标记为无效')
    return [
        {'id': f'synthetic/{i}', 'gold': 'A',
         'answer': None if i in invalid_ids else ('A' if i in correct_ids else 'B')}
        for i in range(count)
    ]


def costs(increased=False):
    # 故意保留旧运行的非成本字段：结论必须按当前逐题数据计算。
    output = (1000, 1500, 1700) if increased else (1000, 700, 500)
    seconds = (100, 160, 180) if increased else (100, 60, 50)
    return [
        {'input_tokens': inputs, 'output_tokens': tokens,
         'inference_seconds': elapsed, 'correct': old_correct,
         'accuracy': old_correct / 200, 'format_valid_rate': old_valid}
        for inputs, tokens, elapsed, old_correct, old_valid in zip(
            (100, 200, 400), output, seconds,
            (87, 117, 115), (0.715, 0.995, 1.0))
    ]


class FewshotAnalysisTests(unittest.TestCase):
    def original_rows(self):
        # 两组不是简单的包含关系：1→3 恰有 10 题变对、12 题变错。
        return [rows(range(87), range(143, 200)), rows(range(117), [199]),
                rows(list(range(105)) + list(range(117, 127)))]

    def render(self, groups, summaries=None):
        paragraphs = comparison_paragraphs(groups, costs() if summaries is None else summaries)
        self.assertIsInstance(paragraphs, list)
        self.assertTrue(all(isinstance(p, str) for p in paragraphs))
        return '\n'.join(paragraphs)

    def test_original_result_reports_counts_and_paired_changes(self):
        report = self.render(self.original_rows())
        for value in ('117/200', '115/200', '58.5%', '57.5%', '99.5%', '100.0%'):
            self.assertIn(value, report)
        self.assertIn('可考虑 1-shot', report)
        self.assertRegex(report, r'10\s*题.*12\s*题')

    def test_reversed_accuracy_does_not_reuse_old_result_or_recommendation(self):
        groups = self.original_rows()
        groups[1] = rows(range(114), [199])
        groups[2] = rows(list(range(104)) + list(range(114, 125)))
        report = self.render(groups)
        for value in ('114/200', '115/200', '57.0%', '57.5%'):
            self.assertIn(value, report)
        self.assertNotIn('117/200', report)
        self.assertNotIn('58.5%', report)
        self.assertNotIn('优先推荐 1-shot', report)
        self.assertIn('可考虑 3-shot', report)
        self.assertNotIn('可考虑 1-shot', report)
        self.assertRegex(report, r'11\s*题.*10\s*题')

    def test_tied_accuracy_is_identified_without_historical_advantage(self):
        groups = self.original_rows()
        groups[1] = rows(range(115), [199])
        groups[2] = rows(list(range(105)) + list(range(115, 125)))
        report = self.render(groups)
        self.assertGreaterEqual(report.count('115/200'), 2)
        self.assertRegex(report, r'(持平|相同|同分|打平)')
        self.assertNotIn('117/200', report)
        self.assertNotIn('58.5%', report)
        self.assertRegex(report, r'10\s*题.*10\s*题')

    def test_tie_break_uses_current_input_cost_and_can_have_no_preference(self):
        groups = self.original_rows()
        groups[1] = rows(range(115), [199])
        summaries = costs()
        summaries[2]['input_tokens'] = 150  # 3-shot 此次输入成本更小。
        report = self.render(groups, summaries)
        self.assertIn('可考虑 3-shot', report)
        self.assertNotIn('可考虑 1-shot', report)
        summaries[2]['input_tokens'] = summaries[1]['input_tokens']
        report = self.render(groups, summaries)
        self.assertNotIn('可考虑 1-shot', report)
        self.assertNotIn('可考虑 3-shot', report)
        self.assertIn('输入 token 也相同', report)

    def test_format_rates_and_transitions_follow_new_rows(self):
        # 小合成输入的分母不是 200，且格式变化方向与历史数据相反。
        groups = [rows([0, 1], [2, 3], count=4),
                  rows([0, 2], [1, 3], count=4),
                  rows([0], [1, 2, 3], count=4)]
        report = self.render(groups)
        self.assertIn('2/4', report)
        self.assertIn('1/4', report)
        self.assertIn('50.0%', report)
        self.assertIn('25.0%', report)
        self.assertRegex(report, r'0\s*题.*1\s*题')
        for obsolete in ('99.5%', '100.0%', '117/200', '115/200'):
            self.assertNotIn(obsolete, report)

    def test_output_and_time_directions_reverse_with_current_measurements(self):
        groups = self.original_rows()
        cheaper = self.render(groups, costs())
        dearer = self.render(groups, costs(increased=True))
        for shot, reduction, seconds in ((1, 300, 40), (3, 500, 50)):
            self.assertRegex(
                cheaper,
                rf'{shot}-shot 的输入[^；。]*输出 token\s*减少 {reduction} token'
                rf'[^；。]*耗时\s*减少 {seconds}\.000 秒')
        for shot, increase, seconds in ((1, 500, 60), (3, 700, 80)):
            self.assertRegex(
                dearer,
                rf'{shot}-shot 的输入[^；。]*输出 token\s*增加 {increase} token'
                rf'[^；。]*耗时\s*增加 {seconds}\.000 秒')
        self.assertNotIn('本次输出 token 反而减少', dearer)
        self.assertNotIn('推理耗时也较短', dearer)

    def test_output_cost_and_time_are_evaluated_independently(self):
        summaries = costs()
        summaries[1]['output_tokens'] = 1500  # 输出增加，但推理时间减少。
        summaries[2]['inference_seconds'] = 180  # 输出减少，但推理时间增加。
        report = self.render(self.original_rows(), summaries)
        self.assertRegex(report, r'1-shot 的输入[^；。]*输出 token\s*增加 500 token'
                                 r'[^；。]*耗时\s*减少 40\.000 秒')
        self.assertRegex(report, r'3-shot 的输入[^；。]*输出 token\s*减少 500 token'
                                 r'[^；。]*耗时\s*增加 80\.000 秒')

    def test_new_reports_do_not_insert_a_fixed_historical_example(self):
        report = self.render(self.original_rows())
        self.assertNotIn('college_programming/val/10', report)
        self.assertNotIn('答案是D，连续不连续都可以。', report)


if __name__ == '__main__':
    unittest.main()
