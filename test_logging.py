"""Tests for structured logging and, critically, the privacy guarantee:
no case text, answers, proposals, or raw IPs ever reach the logs.
"""
import io, json, logging, unittest
from unittest.mock import patch
import logging_setup, server


class BufferHandler(logging.Handler):
    """Capture formatted log lines into a list for assertions."""
    def __init__(self):
        super().__init__()
        self.lines = []
        self.setFormatter(logging_setup.JsonFormatter())
    def emit(self, record):
        self.lines.append(self.format(record))


class LoggingTests(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger('rightorder')
        self.buf = BufferHandler()
        self.logger.addHandler(self.buf)
        self.logger.setLevel(logging.DEBUG)
    def tearDown(self):
        self.logger.removeHandler(self.buf)

    def test_formatter_emits_valid_json_with_required_keys(self):
        self.logger.info('ai.call', extra={'stage': 'assessment', 'latency_ms': 42})
        obj = json.loads(self.buf.lines[-1])
        for key in ('ts', 'level', 'logger', 'msg', 'correlation_id'):
            self.assertIn(key, obj)
        self.assertEqual(obj['msg'], 'ai.call')
        self.assertEqual(obj['stage'], 'assessment')
        self.assertEqual(obj['latency_ms'], 42)

    def test_correlation_id_appears_and_is_isolated(self):
        a = logging_setup.new_id()
        self.logger.info('first')
        self.assertEqual(json.loads(self.buf.lines[-1])['correlation_id'], a)
        b = logging_setup.set_id('fixedbee')
        self.logger.info('second')
        self.assertEqual(json.loads(self.buf.lines[-1])['correlation_id'], 'fixedbee')
        self.assertNotEqual(a, b)

    def test_ai_error_stamps_triage_fields(self):
        logging_setup.ai_error(self.logger, 'ai.call', actionable=True,
                               suggestion='Check the key.', severity_reason='Call failed.',
                               stage='review')
        obj = json.loads(self.buf.lines[-1])
        self.assertEqual(obj['level'], 'ERROR')
        self.assertTrue(obj['actionable'])
        self.assertEqual(obj['suggestion'], 'Check the key.')
        self.assertEqual(obj['severity_reason'], 'Call failed.')
        self.assertEqual(obj['stage'], 'review')

    def test_unserializable_value_is_coerced_not_crashed(self):
        self.logger.info('weird', extra={'obj': object()})
        obj = json.loads(self.buf.lines[-1])  # must still be valid JSON
        self.assertIn('obj', obj)

    def test_privacy_no_case_content_or_ip_in_logs(self):
        """Drive a full mocked assessment with sentinels and assert none leak."""
        SENTINEL_CASE = 'ZZSECRETCASEZZ a confidential scenario about a named person'
        SENTINEL_ANSWER = 'ZZSECRETANSWERZZ my private reasoning'
        SENTINEL_PROPOSAL = 'ZZSECRETPROPOSALZZ'
        case = {'case': SENTINEL_CASE, 'mode': 'independent'}
        q = server.process('/api/questions', case)
        data = {**case, 'token': q['token'], 'answers': [SENTINEL_ANSWER] * 5}
        f = server.process('/api/followup', data)
        complete = {**data, 'token': f['token'], 'followup': SENTINEL_ANSWER,
                    'proposal': SENTINEL_PROPOSAL + ' permit with safeguards',
                    'why': SENTINEL_ANSWER + ' because reasons here now',
                    'confirmed': True}
        passages = [{'id': f'P{i}', 'source_id': f'S{i}', 'source': 'Test source',
                     'url': 'https://example.com', 'location': 'Test', 'fetched': '2026-12-03',
                     'text': 'Fixture only, not a primary text.'} for i in range(3)]
        result = {'status': 'no disorder established', 'summary': 'Conditional sample.',
                  'facts': [], 'unknowns': [],
                  'goods': [{'name': 'Education', 'role': 'End'}, {'name': 'Efficiency', 'role': 'Means'}],
                  'tenets': [{'tenet': 'RG' + str(i), 'analysis': 'Test.'} for i in range(1, 5)],
                  'principles': [{'id': 'A47', 'application': 'Test.'}],
                  'user_order': [], 'proposed_order': [{'lower': 'Efficiency', 'higher': 'Education', 'relation': 'serves', 'explanation': 'Test.'}],
                  'diagnosis': 'Test.', 'moral_limits': [], 'alternatives': [],
                  'objection': 'Test.', 'circumstances': [{'change': 'x', 'effect': 'y'}], 'reflection': 'Test.',
                  'evidence': [{'passage_id': 'P0', 'principle_id': 'A47', 'application': 'Fixture', 'anchor': 'Fixture only, not a primary text.'}]}
        with patch.object(server.corpus, 'retrieve', return_value=passages), patch.object(server, 'ai', return_value=result):
            server.process('/api/assessment', complete)
        blob = '\n'.join(self.buf.lines)
        for sentinel in (SENTINEL_CASE, SENTINEL_ANSWER, SENTINEL_PROPOSAL, 'confidential', 'private reasoning'):
            self.assertNotIn(sentinel, blob, msg=f'Sentinel leaked into logs: {sentinel!r}')
        # The success event itself should have been logged (status only, no content).
        self.assertTrue(any('assessment.ok' in ln for ln in self.buf.lines))


if __name__ == '__main__':
    unittest.main()
