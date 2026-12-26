"""Synthetic document/table fixtures only. No HTTP, model or Poppler is required."""
import base64
import hashlib
import io
import json
import unittest
import zipfile
from copy import deepcopy
from unittest.mock import patch

import evidence_pdf as pdf
import recheck
import target_check as tc


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.raw = b'%PDF-synthetic-tables'
        self.pages = [
            ['Model  A B Avg.', 'SECRET_LABEL    One  1.00 3.00 2.00', '',
             'Group Two    0.50 3.50 2.00', 'Repeated  4.0 4.0 4.0',
             'Percent 10.0% 20.0% 15.0%', 'Signed −2.0 0.0 −1.0',
             'Border 8.0 8.1 8.0', 'Mixed  1% 3 2',
             'Sums 1.2 3.4 4.6', 'Uncertain 4.20±0.10 4.60±0.20 4.40±0.25'],
            ['Other    0.00 8.00 2.00'],
        ]
        self.local = {'sha': hashlib.sha256(self.raw).hexdigest(),
                      'url': '', 'pages': self.pages}
        self.pub = dict(self.local, url='https://example.invalid/source.pdf')
        self.doc = self.replace(pdf, 'document', return_value=self.local)
        self.fetch = self.replace(pdf, 'public_pdf', side_effect=AssertionError('network'))
        self.binary = self.replace(tc.review, 'executable', return_value='synthetic-cli')
        self.model = self.replace(tc.review, 'generate', side_effect=AssertionError('model'))

    def replace(self, module, name, **options):
        patcher = patch.object(module, name, **options)
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def check(self, **changes):
        req = dict(key='test-session', page=1, value='2.00', anchor='secret_label one')
        req.update(changes)
        return tc.check(req)

    def mock_model(self, *options):
        self.doc.return_value = self.pub
        self.model.side_effect = None
        self.model.return_value = {'checks': list(options)}

    @staticmethod
    def proposal(line=2, op='mean', cells=(1, 2, 3)):
        return {'op': op, 'points': [dict(line=line, cell=n) for n in cells]}

    def test_page_and_normalized_anchor_bind_to_one_number(self):
        x = self.check(anchor='  Secret_LABEL   ONE ')
        self.assertEqual(x['state'], 'computed')
        self.assertEqual(x['result']['positions'], [[1, 2, 1], [1, 2, 2], [1, 2, 3]])
        self.assertEqual(x['result']['status'], 'exact')
        self.assertFalse(x['model_called'])
        y = self.check(page=2, anchor='')
        self.assertEqual(y['result']['positions'][-1], [2, 1, 3])
        self.assertEqual(y['result']['status'], 'outside')
        self.assertEqual(self.check(page=2)['state'], 'absent')

    def test_ambiguity_then_explicit_selection(self):
        x = self.check(anchor='', engine='local')
        self.assertEqual((x['state'], x['total']), ('ambiguous', 2))
        self.assertEqual([(i['line'], i['cell']) for i in x['hits']], [(2, 3), (4, 3)])
        self.assertNotIn('archive', x)
        chosen = self.check(anchor='', point=[4, 3])
        self.assertEqual(chosen['result']['inputs'], ['0.50', '3.50'])
        self.assertEqual(self.check(point=[4, 3])['state'], 'absent')
        self.assertEqual(self.check(point=[2, 1])['state'], 'absent')
        self.assertEqual(self.check(anchor='', point=[999, 1])['state'], 'absent')

    def test_same_row_duplicate_values_and_local_nonfinal(self):
        self.assertEqual(self.check(anchor='Repeated', value='4.0')['total'], 3)
        out = self.check(anchor='Repeated', value='4.0', point=[5, 1])
        self.assertEqual(out['state'], 'unresolved')
        self.assertNotIn('archive', out)
        self.assertEqual(self.check(anchor='Repeated', value='4.0', point=[5, 3])['state'],
                         'computed')

    def test_candidates_capped_with_true_total(self):
        self.pages[0] = ['a 1 3 2'] * 29
        out = self.check(anchor='', value='2')
        self.assertEqual((out['total'], len(out['hits'])), (29, 24))
        self.assertEqual(self.check(anchor='', value='2', point=[29, 3])['state'], 'computed')

    def test_precision_units_unicode_minus_and_uncertainty(self):
        for v in ('2', '2.0', '2.000', '2.00%'):
            self.assertEqual(self.check(value=v)['state'], 'absent')
        self.assertEqual(self.check(anchor='Percent', value='15.0')['state'], 'absent')
        self.assertEqual(self.check(anchor='Percent', value='15.0%')['result']['units'], ['%'] * 3)
        self.assertEqual(self.check(anchor='Signed', value='-1.0')['result']['value'], '-1')
        self.assertEqual(self.check(anchor='Uncertain', value='4.40')['result']['inputs'],
                         ['4.20', '4.60'])
        self.assertEqual(self.check(anchor='Uncertain', value='0.25')['state'], 'absent')
        self.assertEqual(self.check(anchor='Mixed', value='2')['state'], 'unresolved')
        self.assertEqual(self.check(anchor='Border', value='8.0', point=[8, 3])['result']['status'], 'tie')
        self.assertEqual(self.check(anchor='Sums', value='4.6', op='sum')['result']['fraction'], '23/5')

    def test_reject_invalid_request_before_lookup(self):
        for change in [dict(value=2), dict(value='NaN'), dict(value='2%%'), dict(page=True),
                       dict(page=0), dict(page=pdf.PAGE_LIMIT+1), dict(anchor='x'*97),
                       dict(point=[1, True]), dict(point=[0, 1]), dict(point=[1, 2, 3]),
                       dict(op='auto'), dict(op='difference'), dict(engine='other'), dict(id='duplicate')]:
            with self.subTest(change=change), self.assertRaisesRegex(pdf.Problem, 'invalid'):
                self.check(**change)
        with self.assertRaisesRegex(pdf.Problem, 'invalid'):
            tc.check(dict(value='1', page=1))
        self.doc.assert_not_called()
        self.fetch.assert_not_called()

    def test_local_pdf_cannot_forge_public_provenance(self):
        with self.assertRaisesRegex(pdf.Problem, 'local_only'):
            self.check(engine='codex', url=self.pub['url'], public=True)
        self.binary.assert_not_called()
        self.model.assert_not_called()
        self.fetch.assert_not_called()

    def test_no_model_if_target_missing_or_ambiguous(self):
        self.mock_model(self.proposal())
        self.assertEqual(self.check(engine='codex', anchor='')['state'], 'ambiguous')
        self.assertEqual(self.check(engine='codex', anchor='missing')['state'], 'absent')
        self.binary.assert_not_called()
        self.model.assert_not_called()

    def test_model_scope_is_bounded_and_numeric(self):
        self.pages[0].extend(['excluded private words 1 2 3'] * 25)
        self.mock_model(self.proposal())
        out = self.check(engine='codex')
        self.assertEqual(out['state'], 'computed')
        self.assertTrue(out['model_called'])
        prompt = self.model.call_args.args[-1]
        self.assertNotIn('SECRET_LABEL', prompt)
        self.assertNotIn('excluded private words', prompt)
        self.assertNotIn(self.pub['url'], prompt)
        self.assertNotIn('test-session', prompt)
        payload = json.loads(prompt.strip().splitlines()[-1])
        self.assertEqual(payload['target'], dict(line=2, cell=3))
        self.assertLessEqual(len(payload['rows']), 20)
        self.assertEqual(out['result']['value'], '2')

    def test_model_must_hit_requested_target_and_formula(self):
        self.pages[0].extend(['Additional 1 3 2'] * 25)
        for option in [self.proposal(4), self.proposal(2, 'sum'), self.proposal(2, cells=(1, 2, 4)),
                       self.proposal(2, cells=(1, 3, 2)), self.proposal(2, cells=(1, 1, 3)),
                       self.proposal(2, cells=(True, 2, 3)), self.proposal(2, cells=(1, 2, 0)),
                       self.proposal(2, 'invented'), self.proposal(500), self.proposal(2, cells=(1, 3))]:
            self.mock_model(option)
            with self.subTest(option=option):
                out = self.check(engine='codex')
                self.assertEqual(out['state'], 'unresolved')
                self.assertNotIn('archive', out)
        outside = self.proposal()
        outside['points'][0]['line'] = 31
        self.mock_model(outside)
        self.assertEqual(self.check(engine='codex')['state'], 'unresolved')

    def test_two_distinct_valid_proposals_do_not_autoselect(self):
        self.mock_model(self.proposal(), self.proposal(op='sum'))
        self.assertEqual(self.check(engine='codex', op='auto')['state'], 'unresolved')
        self.mock_model(self.proposal(op='sum'))
        self.assertEqual(self.check(engine='codex', op='auto')['result']['status'], 'outside')

    def test_too_many_cells_cannot_silently_truncate_target_row(self):
        self.pages[0] = ['many ' + ' '.join(map(str, range(1, 27)))]
        self.mock_model()
        out = self.check(engine='codex', value='26', anchor='many')
        self.assertEqual(out['state'], 'unresolved')
        self.model.assert_not_called()

    def receipt(self):
        out = self.check()
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(out['archive'], validate=True))) as z:
            self.assertCountEqual(z.namelist(), ['tabcheck.py', 'recheck.py', 'receipt.json', 'README.txt'])
            self.assertIsNone(z.testzip())
            for name in ('tabcheck.py', 'recheck.py'):
                self.assertEqual(z.read(name), (tc.ROOT / name).read_bytes())
            data = z.read('receipt.json')
            self.assertNotIn(b'SECRET_LABEL', data)
            self.assertNotIn(b'test-session', data)
            receipt = json.loads(data)
        self.assertEqual(out['checksum'], receipt['checksum'])
        self.assertEqual(receipt['calculation']['target'], [1, 2, 3])
        self.assertEqual(receipt['calculation']['result'], out['result'])
        return receipt

    def test_bundle_replay_against_same_page(self):
        receipt = self.receipt()
        with patch.object(recheck, 'text_pages', return_value=(self.pages, False)):
            self.assertEqual(recheck.verify(receipt, self.raw), receipt['calculation']['result'])

    def test_digest_and_document_rejected_before_extraction(self):
        r = self.receipt()
        with patch.object(recheck, 'text_pages', side_effect=AssertionError('extraction')):
            with self.assertRaisesRegex(recheck.Problem, 'different PDF'):
                recheck.verify(r, self.raw + b'changed')
            r['calculation']['source'] = 'changed'
            with self.assertRaisesRegex(recheck.Problem, 'record or schema'):
                recheck.verify(r, self.raw)
            r['calculation']['schema'] = 'table/unknown'
            r['checksum'] = recheck.digest(r['calculation'])
            with self.assertRaisesRegex(recheck.Problem, 'record or schema'):
                recheck.verify(r, self.raw)

    def test_rehash_does_not_hide_arithmetic_or_target_mismatch(self):
        record = self.receipt()
        for change in ['value', 'target', 'position', 'precision', 'text']:
            r = deepcopy(record)
            body = r['calculation']
            result = body['result']
            pages = deepcopy(self.pages)
            if change == 'value':
                result['value'] = '2.5'
            if change == 'target':
                body['target'] = [1, 4, 3]
            if change == 'position':
                result['positions'][0] = [1, 4, 1]
            if change == 'precision':
                result['expected'] = '2.0'
            if change == 'text':
                pages[0][1] = 'Replacement 1.00 3.10 2.00'
            r['checksum'] = recheck.digest(body)
            with self.subTest(change=change), patch.object(recheck, 'text_pages', return_value=(pages, False)):
                with self.assertRaisesRegex(recheck.Problem, 'coordinates'):
                    recheck.verify(r, self.raw)

    def test_target_page_rejects_boolean(self):
        r=self.receipt()
        r["calculation"]["target"][0]=True
        r["checksum"]=recheck.digest(r["calculation"])
        with patch.object(recheck, "text_pages", return_value=(self.pages,False)):
            with self.assertRaises(ValueError):recheck.verify(r,self.raw)

    def test_digest_key_order_and_unicode(self):
        self.assertEqual(recheck.digest({'甲': 1, 'b': 2}), recheck.digest({'b': 2, '甲': 1}))
        self.assertNotEqual(recheck.digest({'a': '1'}), recheck.digest({'a': '1.0'}))


    def test_public_identifier_uses_resolved_session_and_fingerprint(self):
        self.fetch.side_effect = None
        self.fetch.return_value = {'key': 'resolved'}
        self.doc.return_value = self.pub
        result = tc.check(dict(id='example', page=1, point=[2, 3], value='2.00'))
        self.fetch.assert_called_once_with('example')
        self.doc.assert_called_once_with('resolved')
        self.assertEqual((result['key'], result['sha'], result['url']),
                         ('resolved', self.pub['sha'], self.pub['url']))
        self.assertEqual(result['state'], 'computed')
        self.model.assert_not_called()

    def test_model_values_cannot_replace_printed_numbers(self):
        option = dict(self.proposal(), value='9.99', inputs=['9.99', '9.99'], expected='9.99')
        self.mock_model(option)
        result = self.check(engine='codex')
        if result['state'] == 'computed':
            self.assertEqual(result['result']['inputs'], ['1.00', '3.00'])
            self.assertEqual(result['result']['expected'], '2.00')
            self.assertEqual(result['result']['value'], '2')
        else:
            self.assertEqual(result['state'], 'unresolved')
            self.assertNotIn('archive', result)

    def test_model_may_use_distinct_lines_for_difference(self):
        self.pages[0] = ['Series One 8.15', 'Series Two 10.25', 'Change 2.10']
        self.mock_model(dict(op='difference', points=[dict(line=i, cell=1) for i in [1, 2, 3]]))
        result = self.check(value='2.10', anchor='Change', engine='codex', op='difference')
        self.assertEqual(result['result']['positions'], [[1, 1, 1], [1, 2, 1], [1, 3, 1]])
        self.assertEqual([x['line'] for x in result['excerpts']], [1, 2, 3])
        self.assertEqual(result['result']['fraction'], '21/10')

    def test_missing_model_does_not_generate_or_silently_change_engines(self):
        self.mock_model()
        self.binary.return_value = None
        with self.assertRaisesRegex(pdf.Problem, 'need_codex'):
            self.check(engine='codex')
        self.model.assert_not_called()

    def test_replay_extraction_uses_original_bytes_and_page_limit(self):
        output = recheck.subprocess.CompletedProcess([], 0, stdout=b'First\nRow\fSecond\f')
        with patch.object(recheck.shutil, 'which', return_value='pdftotext'), \
                patch.object(recheck.subprocess, 'run', return_value=output) as run:
            self.assertEqual(recheck.text_pages(self.raw, limit=1), ([['First', 'Row']], True))
            self.assertEqual(run.call_args.kwargs['input'], self.raw)
            self.assertEqual(run.call_args.args[0][-2:], ['-', '-'])
            output.stdout = b'\f'
            with self.assertRaisesRegex(recheck.Problem, 'no_text'):
                recheck.text_pages(self.raw)
            output.returncode = 1
            with self.assertRaisesRegex(recheck.Problem, 'unreadable'):
                recheck.text_pages(self.raw)

    def test_replay_invalid_documents_fail_before_parser(self):
        with patch.object(recheck.subprocess, 'run', side_effect=AssertionError('parser')):
            with self.assertRaisesRegex(recheck.Problem, 'not_pdf'):
                recheck.text_pages(b'not binary')
            with patch.object(recheck, 'MAX_FILE', 10), self.assertRaisesRegex(recheck.Problem, 'size'):
                recheck.text_pages(self.raw)

if __name__ == '__main__':
    unittest.main()
