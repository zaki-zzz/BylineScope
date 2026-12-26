"""Offline tests for the public affiliation gateway with synthetic responses."""
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import public_history as h

OID = '0000-0002-1825-0097'
OTHER = '0000-0001-5109-3700'
ROOT = 'https://pub.orcid.org/v3.0/' + OID


def section(kind='employment', entries=()):
    groups = [{'summaries': [{kind+'-summary': entry} for entry in entries]}] if entries else []
    return {'path': '/'+OID+'/'+kind+'s', 'affiliation-group': groups}


def entry(kind='employment', code=15):
    return {
        'path': f'/{OID}/{kind}/{code}', 'put-code': code, 'visibility': 'public',
        'organization': {'name': '   Sample  Institute  '},
        'department-name': 'Physics', 'role-title': 'Visiting scholar',
        'start-date': {'year': {'value': '2019'}, 'month': {'value': '4'}},
        'end-date': None,
        'source': {'source-orcid': {'path': OID, 'uri': f'https://orcid.org/{OID}'},
                   'source-name': {'value': 'Example Author'}},
        'unknown': 'must not be forwarded'
    }


def http(kind, data, status=200):
    response = MagicMock()
    response.__enter__.return_value = response
    response.geturl.return_value = ROOT + '/' + kind + 's'
    response.status = status
    response.headers = {'Content-Type': 'application/json'}
    response.read.return_value = json.dumps(data).encode()
    return response


class PublicHistoryTest(unittest.TestCase):
    def setUp(self):
        cooldown = patch.object(h, '_retry_at', 0.0)
        cooldown.start()
        self.addCleanup(cooldown.stop)
        opened = patch.object(h.records._opener, 'open', side_effect=AssertionError('offline tests'))
        self.open = opened.start()
        self.addCleanup(opened.stop)

    def read(self, jobs=(), degrees=()):
        self.open.side_effect = [http('employment', section(entries=jobs)),
                                 http('education', section('education', degrees))]
        return h.read(OID)

    def test_fixed_anonymous_endpoints_and_contract(self):
        record = self.read([entry()], [entry('education')])
        self.assertEqual(set(record), {'state','oid','source','items'})
        self.assertEqual(record['source'], 'https://orcid.org/' + OID)
        self.assertEqual(record['oid'], OID)
        self.assertEqual(record['state'], 'ok')
        self.assertEqual(len(record['items']), 2)
        for n, kind in enumerate(('employment', 'education')):
            request = self.open.call_args_list[n].args[0]
            self.assertEqual(request.full_url, ROOT + '/' + kind + 's')
            self.assertEqual(request.get_method(), 'GET')
            self.assertEqual(request.get_header('Accept'), 'application/json')
            self.assertIsNone(request.get_header('Authorization'))
            fields = record['items'][n]
            self.assertEqual(fields, dict(kind=kind,name='Sample Institute',department='Physics',
                                          role='Visiting scholar',start='2019-04',end='',
                                          provider='Example Author',origin='self',
                                          source=ROOT+'/'+kind+'/15'))
            self.assertTrue(all(type(value) is str for value in fields.values()))

    def test_only_canonical_checksummed_oid_before_network(self):
        for value in [None, 1000, {}, [], '', ' ', OID+' ', 'https://orcid.org/'+OID,
                      OID+'/record', OID+'?a=b', OID[:-1]+'8', OID.replace('-','')]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                h.read(value)
        self.open.assert_not_called()

    def test_only_explicit_public_records_are_included(self):
        bad = []
        for flag in ('private','limited','restricted',None,True):
            record = entry()
            record['visibility'] = flag
            bad.append(record)
        hidden = entry()
        hidden.pop('visibility')
        self.assertEqual(self.read(bad+[hidden])['items'], [])
        self.assertEqual(self.read()['state'], 'empty')

    def test_wrong_section_identity_or_structure(self):
        for invalid in [{'path': '/'+OTHER+'/employments','affiliation-group': []},
                        section('education'), None, [], {'path': '/'+OID+'/employments'}]:
            self.open.side_effect = [http('employment', invalid), OSError('offline')]
            with self.subTest(invalid=invalid):
                self.assertEqual(h.read(OID)['state'], 'error')

    def test_malformed_group_or_summary_omitted(self):
        data = section(entries=[entry()])
        data['affiliation-group'].extend([{}, {'summaries': 'bad'}, {'summaries': [None, {}]}])
        self.open.side_effect = [http('employment', data), http('education', section('education'))]
        record = h.read(OID)
        self.assertEqual(record['state'], 'partial')
        self.assertEqual(len(record['items']), 1)

    def test_item_must_match_subject_kind_positive_code_and_name(self):
        bad = []
        for path in ['/'+OTHER+'/employment/15','/'+OID+'/education/15','/'+OID+'/employment/15?x=1',
                     f'/{OID}/employment/16', 'https://example.invalid/15', None]:
            bad.append(dict(entry(), path=path))
        for code in [None, 0, True, '15', -1]:
            bad.append(entry(code=code))
        for org in [None, {}, {'name':' '}]:
            bad.append(dict(entry(), organization=org))
        result = self.read(bad)
        self.assertEqual(result['state'], 'partial')
        self.assertEqual(result['items'], [])

    def test_deduplicate_by_kind_and_code(self):
        item = entry()
        result = self.read([item,deepcopy(item),entry(code=21)], [entry('education')])
        self.assertEqual(len(result['items']), 3)
        self.assertEqual(len({r['source'] for r in result['items']}), 3)

    def test_unknown_and_other_provider_types(self):
        source = {'source-orcid': {'path':OTHER}, 'source-name':{'value':'Other author'}}
        self.assertEqual(self.read([dict(entry(),source=source)])['items'][0]['origin'], 'other')
        self.assertEqual(self.read([dict(entry(),source=None)])['items'][0]['origin'], 'unknown')
        source['source-orcid']['uri'] = 'https://orcid.org/'+OID
        self.assertEqual(self.read([dict(entry(),source=source)])['items'][0]['origin'], 'unknown')

    def test_assertion_origin_overrides_depositing_client(self):
        source = {'source-client-id': {'path':'APP-123456ABCDEF1234'},
                  'source-name': {'value':'Example Registry'}}
        item = self.read([dict(entry(), source=source)])['items'][0]
        self.assertEqual((item['origin'],item['provider']), ('organization','Example Registry'))
        source['assertion-origin-orcid'] = {'path':OID}
        source['assertion-origin-name'] = {'value':'Researcher'}
        item = self.read([dict(entry(), source=source)])['items'][0]
        self.assertEqual((item['origin'],item['provider']), ('self','Researcher'))

    def test_do_not_invent_dates(self):
        self.assertEqual(h._date({}), '')
        self.assertEqual(h._date({'month':{'value':'5'}}), '')
        value = {'year':{'value':'2000'}, 'month':{'value':'02'}, 'day':{'value':'29'}}
        self.assertEqual(h._date(value), '2000-02-29')
        value['year']['value']='2001'
        self.assertEqual(h._date(value), '2001-02')
        value['month']['value']='42'
        self.assertEqual(h._date(value), '2001')
        value['year']['value']='0000'
        self.assertEqual(h._date(value), '')

    def test_limit_and_keep_remaining_section(self):
        with patch.object(h, '_MAX_ITEMS', 1):
            obj = self.read([entry(), entry(code=23)], [entry('education')])
        self.assertEqual((obj['state'], len(obj['items'])), ('partial', 2))

    def test_partial_data_survives_unavailable_section(self):
        self.open.side_effect = [TimeoutError(), http('education',section('education',[entry('education')]))]
        result = h.read(OID)
        self.assertEqual(result['state'], 'partial')
        self.assertEqual(result['items'][0]['kind'], 'education')
        self.open.side_effect = [OSError(), OSError()]
        self.assertEqual(h.read(OID)['state'], 'error')

    def test_bad_status_or_redirect_rejected(self):
        redirected = http('employment',section(entries=[entry()]))
        redirected.geturl.return_value='https://example.invalid/'
        not_ok = http('education',section('education'),302)
        self.open.side_effect = [redirected,not_ok]
        self.assertEqual(h.read(OID)['state'], 'error')
        redirected.read.assert_not_called()
        not_ok.read.assert_not_called()
        self.assertFalse(h.records._NoRedirect().redirect_request(None,None,None,None,None,None))

    def test_unexpected_mime_and_contradictory_subject(self):
        first = http('employment', section(entries=[entry()]))
        first.headers['Content-Type'] = 'text/html'
        data = section('education', [entry('education')])
        data['orcid-identifier'] = {'path': OTHER}
        self.open.side_effect = [first, http('education', data)]
        self.assertEqual(h.read(OID)['state'], 'error')
        first.read.assert_not_called()

    def test_client_name_is_not_sufficient_to_claim_origin(self):
        src = {'source-name': {'value': 'Sample Institute'}}
        self.assertEqual(h._origin(src, OID)[1], 'unknown')
        src['source-client-id'] = {'path':'APP-123456ABCDEF1234',
                                   'uri':'https://example.invalid/APP-123456ABCDEF1234'}
        self.assertEqual(h._origin(src, OID)[1], 'unknown')
        src['assertion-origin-client-id'] = {'path':'APP-123456ABCDEF1234',
                    'uri':'https://orcid.org/APP-123456ABCDEF1234'}
        src['assertion-origin-name'] = {'value':'Depositing institution'}
        self.assertEqual(h._origin(src, OID), ('Depositing institution', 'organization'))

    def test_size_cap_and_invalid_json(self):
        oversized = http('employment',{})
        oversized.read.return_value = b' ' * (h._MAX_BYTES + 1)
        malformed = http('education',{})
        malformed.read.return_value = b'{bad'
        self.open.side_effect = [oversized,malformed]
        self.assertEqual(h.read(OID)['state'], 'error')
        oversized.read.assert_called_once_with(h._MAX_BYTES+1)

    def test_rate_limited_do_not_retry_either_section(self):
        self.open.side_effect = HTTPError(ROOT+'/employments',429,'slow down',{'Retry-After':'30'},io.BytesIO())
        with patch.object(h.time, 'monotonic', return_value=500):
            self.assertEqual(h.read(OID)['state'], 'error')
            self.assertEqual(h.read(OTHER)['state'], 'error')
            self.assertEqual(self.open.call_count, 1)
            self.assertEqual(h._retry_at, 530)
        with patch.object(h.time, 'monotonic', return_value=531):
            self.assertEqual(self.read()['state'], 'empty')

    def test_rate_limit_keeps_completed_first_section(self):
        self.open.side_effect = [http('employment',section(entries=[entry()])),
                                 http('education',{},429)]
        result = h.read(OID)
        self.assertEqual(result['state'],'partial')
        self.assertEqual(len(result['items']),1)
        self.assertGreater(h._retry_at,h.time.monotonic())


if __name__ == '__main__':
    unittest.main()
