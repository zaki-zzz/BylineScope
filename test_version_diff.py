"""Synthetic metadata. No connections or real people."""
import json
import unittest
from unittest.mock import patch

import papers
import version_diff as vd

BASE='2301.00001'
DOI='10.1234/example'


def page(ver='v1',authors=('Alpha, A','Beta, B'),title='Example',doi='',base=BASE):
    fields=[('citation_arxiv_id',base),('og:url','https://arxiv.org/abs/'+base+ver),
            ('citation_title',title)]+[('citation_author',n)for n in authors]
    if doi:fields.append(('citation_doi',doi))
    return ''.join(f'<meta name="{k}" content="{v}">' for k,v in fields).encode()


def work(doi=DOI,title='Example'):
    return json.dumps(dict(status="ok",message=dict(DOI=doi,title=[title],
        author=[dict(given='A',family='Alpha'),dict(given='B',family='Beta')]))).encode()


class Versions(unittest.TestCase):
    def setUp(self):
        p=patch.object(papers,'_read',side_effect=AssertionError('no network'))
        self.fetch=p.start()
        self.addCleanup(p.stop)

    def test_latest_explicitly_resolved_and_source_urls_separate(self):
        self.fetch.side_effect=[page(),page('v3')]
        r=vd.compare(BASE)
        self.assertEqual(r['state'],'ok')
        self.assertEqual(r['mode'],'latest')
        self.assertTrue(r['target']['source_url'].endswith(BASE))
        self.assertTrue(r['target']['url'].endswith(BASE+'v3'))
        self.assertEqual(r['diff']['unique_shared'],2)
        self.assertEqual(r['diff']['reordered'],[])
        self.assertEqual(len(r['target']['sha256']),64)
        self.assertIsNone(r['publication'])

    def test_pinned_is_not_latest(self):
        self.fetch.side_effect=[page(),page('v2')]
        r=vd.compare('https://arxiv.org/pdf/'+BASE+'v2.pdf')
        self.assertEqual(r['mode'],'pinned')
        self.assertTrue(self.fetch.call_args.args[0].endswith('v2'))

    def test_v1_is_not_evidence_of_two_revisions(self):
        self.fetch.side_effect=[page()]
        r=vd.compare(BASE+'v1')
        self.assertEqual(self.fetch.call_count,1)
        self.assertEqual(r['state'],'partial')
        self.assertTrue(r['notes'])

    def test_no_implicit_revision_or_substitution(self):
        for bad in [page('v3'),page(''),page('v2',base='2402.00001'),b'<html/>']:
            self.fetch.side_effect=[page(),bad]
            r=vd.compare(BASE+'v2')
            self.assertEqual(r['state'],'error')
            self.assertIsNone(r['diff'])

    def test_absent_bylines_do_not_remove_every_author(self):
        for bad in [page('v2',authors=[]),page('v2',authors=['Alpha, A','']),TimeoutError(),b'\xff']:
            self.fetch.side_effect=[page(),bad]
            r=vd.compare(BASE)
            self.assertIsNone(r['diff'])
            self.assertTrue(r['target']['reason'])

    def test_insertion_does_not_change_relative_rank(self):
        self.fetch.side_effect=[page(),page('v3',['New','A Alpha','B Beta'])]
        r=vd.compare(BASE)['diff']
        self.assertEqual(r['added'],[dict(name='New',position=1)])
        self.assertEqual(r['removed'],[])
        self.assertEqual(r['reordered'],[])

    def test_removal_reorder_title_and_doi_difference(self):
        self.fetch.side_effect=[page(authors=['X','A','B'],doi=DOI),
                                page('v2',['B','A'],'Updated',doi='10.1234/new')]
        r=vd.compare(BASE)
        self.assertEqual(r['doi_metadata'],'different')
        self.assertTrue(r['diff']['title_changed'])
        self.assertEqual(r['diff']['removed'],[dict(name='X',position=1)])
        self.assertEqual(len(r['diff']['reordered']),2)

    def test_duplicates_and_diacritic_variants_stay_unresolved(self):
        self.fetch.side_effect=[page(authors=['A Beta','A Beta','Lía Exemplar']),
                                page('v2',['A Beta','L Exemplar'])]
        r=vd.compare(BASE)
        d=r['diff']
        self.assertEqual(r['state'],'partial')
        self.assertEqual(d['added']+d['removed']+d['reordered'],[])
        self.assertEqual(d['duplicates'],[{'left':[1,2],'right':[1]}])
        self.assertEqual(d['variants'][0]['left']['position'],3)

    def test_crossref_is_separate_from_arxiv(self):
        self.fetch.side_effect=[page(),page('v2'),work()]
        r=vd.compare(BASE,'https://doi.org/'+DOI)
        self.assertEqual(r['publication']['source'],'Crossref')
        self.assertEqual(r['doi_relation'],'same_title_unverified')
        self.assertEqual(r['publication_diff']['unique_shared'],2)
        self.assertFalse(r['publication']['version'])
        self.assertEqual(r['publication']['id'],DOI)
        self.assertIn(DOI,vd.summary(r))

    def test_wrong_doi_response_never_compared(self):
        self.fetch.side_effect=[page(),page('v2'),work(doi='10.1234/different')]
        r=vd.compare(BASE,DOI)
        self.assertIsNone(r['publication_diff'])
        self.assertEqual(r['publication']['state'],'error')
        self.assertTrue(r['diff'])

    def test_skip_mismatched_title_or_declared_doi(self):
        for declared in ['', '10.1234/unrelated']:
            self.fetch.side_effect=[page(),page('v2',doi=declared),work(title='Unrelated')]
            r=vd.compare(BASE,DOI)
            self.assertIsNone(r['publication_diff'])
            self.assertIn(r['doi_relation'],['unverified','doi_conflict'])

    def test_explicit_doi_takes_precedence_over_spelling(self):
        self.fetch.side_effect=[page(),page('v2',doi=DOI),work(title='Journal title')]
        r=vd.compare(BASE,DOI)
        self.assertEqual(r['doi_relation'],'listed_on_arxiv')
        self.assertTrue(r['publication_diff']['title_changed'])

    def test_do_not_read_abstract_links_as_publication_dois(self):
        bare=b'<a href="https://doi.org/10.1234/unrelated">other work</a>'
        cell=b'<td class="tablecell doi"><a href="https://doi.org/10.1234/example">journal</a></td>'
        alias='10.48550/arXiv.'+BASE
        self.fetch.side_effect=[page(doi=alias)+bare,page('v3',doi=alias)+cell+bare,work()]
        result=vd.compare(BASE,DOI)
        self.assertEqual(result['first']['listed_dois'],[])
        self.assertEqual(result['target']['listed_dois'],[DOI])
        self.assertEqual(result['doi_relation'],'listed_on_arxiv')

    def test_multiple_identifiers_require_independent_review(self):
        extra=b'<meta name="citation_doi" content="10.1234/unrelated">'
        self.fetch.side_effect=[page(),page('v2',doi=DOI)+extra,work()]
        result=vd.compare(BASE,DOI)
        self.assertIsNone(result['publication_diff'])
        self.assertEqual(result['doi_relation'],'multiple_listed_dois')

    def test_no_network_before_both_inputs_validate(self):
        for arg,doi in [(DOI,''),(BASE,BASE),(BASE,'10.48550/arXiv.'+BASE),
                        ('https://example.invalid/'+BASE,''),(BASE,'https://evil.invalid/'+DOI)]:
            with self.assertRaises(ValueError):
                vd.compare(arg,doi)
        self.fetch.assert_not_called()


if __name__=='__main__':
    unittest.main()
