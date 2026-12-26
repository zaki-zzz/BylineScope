"""Offline role tests using synthetic JATS. No publisher, model, or person calls."""
import json
import unittest
from unittest.mock import patch, MagicMock

import jats_roles as j

DOI = '10.1234/alpha.1'
OID = '0000-0002-1825-0097'
URL = j._BASE+'PMC1234/fullTextXML'


def doc(contrib='', notes='', doi=DOI, end=''):
    return f"""<article><front><article-meta>
    <article-id pub-id-type="doi">{doi}</article-id>
    <article-id pub-id-type="pmcid">PMC1234</article-id>
    <contrib-group>{contrib}</contrib-group>
    <author-notes>{notes}</author-notes>
    </article-meta></front>{end}</article>""".encode()


def author(extra='', attr=''):
    return f"""<contrib contrib-type="author" {attr}>
    <name><surname>Example</surname><given-names>A.</given-names></name>{extra}</contrib>"""


def kinds(item):
    return {r['kind'] for r in item['roles']}


class Roles(unittest.TestCase):
    def test_flags_multiple_roles_names_orcid(self):
        first = author(f'<contrib-id contrib-id-type="orcid">https://orcid.org/{OID}</contrib-id>',
                       'corresp="yes" equal-contrib="yes"')
        editor = '<contrib contrib-type="editor"><string-name>Editor</string-name></contrib>'
        second = '<contrib contrib-type="author"><name name-style="eastern"><surname>示</surname><given-names>例</given-names></name></contrib>'
        last = '<contrib contrib-type="author"><collab>Working Group</collab></contrib>'
        result = j.parse(doc(first+editor+second+last),DOI.upper(),URL)
        self.assertEqual(result['state'],'ok')
        self.assertEqual(result['url'],URL)
        a,b,c=result['items']
        self.assertEqual([r['position'] for r in (a,b,c)],[1,2,3])
        self.assertEqual([r['name']for r in (a,b,c)],['A. Example','示 例','Working Group'])
        self.assertEqual(kinds(a),{'corresponding','equal'})
        self.assertEqual((a['orcid'],b['orcid']),(OID,''))
        self.assertEqual(kinds(c),set())

    def test_exact_links_no_symbols_or_contact_material(self):
        a=author('<xref ref-type="corresp" rid="c">*</xref>')
        b=author('<sup>*</sup><email>secret@example.invalid</email>')
        note='<corresp id="c">Contact Dr. Person <email>secret@example.invalid</email></corresp>'
        data=j.parse(doc(a+b,note),DOI)
        self.assertEqual(kinds(data['items'][0]),{'corresponding'})
        self.assertEqual(kinds(data['items'][1]),set())
        self.assertNotIn('secret',str(data))
        self.assertNotIn('Dr. Person',str(data))

    def test_explicit_joint_and_equal_are_separate(self):
        note='<fn id="f" fn-type="equal"><p>These authors are co-first authors.</p></fn>'
        note+='<fn id="g"><p>共同通讯作者</p></fn><fn id="h"><p>共同末位作者</p></fn>'
        a=author('<xref ref-type="fn" rid="f g"/>')
        b=author('<xref ref-type="fn" rid="h"/>')
        data=j.parse(doc(a+b,note),DOI)['items']
        self.assertEqual(kinds(data[0]),{'equal','cofirst','cocorresponding','corresponding'})
        self.assertEqual(kinds(data[1]),{'colast'})
        self.assertTrue(all(r['basis'] for item in data for r in item['roles']))

    def test_fn_type_and_unlinked_or_ambiguous_symbols(self):
        note='<fn id="a" fn-type="corresp"/><fn id="b" fn-type="equal"/>'
        note+='<fn id="c"><p>These authors contributed equally.</p></fn>'
        note+='<fn id="d"><p>These authors did not contribute equally.</p></fn>'
        byline=''.join(author(f'<xref ref-type="fn" rid="{v}"/>') for v in 'abcd')
        items=j.parse(doc(byline,note),DOI)['items']
        self.assertEqual([kinds(x) for x in items],[{'corresponding'},{'equal'},{'equal'},set()])
        self.assertEqual(kinds(j.parse(doc(author(),note),DOI)['items'][0]),set())

    def test_multiple_corresponding_flags_do_not_imply_joint_status(self):
        a=author(attr='corresp="yes"')
        self.assertEqual([kinds(x) for x in j.parse(doc(a+a),DOI)['items']],
                         [{'corresponding'},{'corresponding'}])

    def test_ignore_affiliation_reference_and_body(self):
        a=author('<xref ref-type="aff" rid="eq"/>')
        root=doc(a,'<fn id="eq" fn-type="equal"/>',end='<body>'+author(attr='corresp="yes"')+'</body>')
        result=j.parse(root,DOI)
        self.assertEqual(len(result['items']),1)
        self.assertFalse(result['items'][0]['roles'])

    def test_duplicate_note_or_negative_flag(self):
        a=author('<xref ref-type="fn" rid="eq"/>',attr='equal-contrib="no"')
        for n in [0,1,2]:
            data=j.parse(doc(a,'<fn id="eq" fn-type="equal"/>'*n),DOI)
            self.assertEqual(data['state'],'partial')
            self.assertFalse(data['items'][0]['roles'])

    def test_invalid_identifier_no_guessing(self):
        invalid=author('<contrib-id contrib-id-type="orcid">0000-0002-1825-0098</contrib-id>')
        result=j.parse(doc(invalid),DOI)
        self.assertEqual(result['state'],'partial')
        self.assertEqual(result['items'][0]['orcid'],'')

    def test_require_matching_identifier_and_source(self):
        for val in [doc(author(),doi='10.1234/other'),doc(author(),doi=''),b'<broken/>',
                    b'<!DOCTYPE article [<!ENTITY x "bad">]>'+doc(author()),
                    doc(author()).replace(b'PMC1234',b'PMC4321')]:
            data=j.parse(val,DOI,URL)
            self.assertEqual(data['state'],'error')
            self.assertFalse(data['items'])
        result=j.parse(doc(author()),DOI,'https://example.invalid')
        self.assertNotIn('example.invalid',result['url'])
        self.assertFalse(result['items'])

    def test_default_namespace_and_no_authors(self):
        xml=doc(author()).replace(b'<article>',b'<article xmlns="urn:example">')
        self.assertEqual(j.parse(xml,DOI)['items'][0]['name'],'A. Example')
        self.assertEqual(j.parse(doc(),DOI)['state'],'empty')

    def test_no_contact_data_retained_and_no_contact_as_role(self):
        note='<fn id="n"><email>corresponding authors@example.invalid</email></fn>'
        result=j.parse(doc(author('<xref ref-type="fn" rid="n"/>'),note),DOI)
        self.assertEqual(result['items'][0]['roles'],[])
        self.assertNotIn('example.invalid',str(result))
        self.assertEqual(j.parse(doc(author('<bold>'*100+'text'+'</bold>'*100)),DOI)['state'],'error')

    def test_ordinary_jats_doctype_does_not_require_network(self):
        doctype=b'<!DOCTYPE article PUBLIC "-//Fake//DTD Document//EN" "https://example.invalid/article.dtd">'
        self.assertEqual(j.parse(doctype+doc(author()),DOI)['state'],'ok')

    def test_bad_or_oversized_xml(self):
        with patch.object(j,'_MAX',8):
            self.assertEqual(j.parse(doc(),DOI)['state'],'error')
        for raw in [None,b'\0x',b'<article>',b'\xff',b'']:
            self.assertEqual(j.parse(raw,DOI)['state'],'error')


def response(*rows):
    return json.dumps({'hitCount':len(rows),'resultList':{'result':rows}}).encode()


class Fetch(unittest.TestCase):
    good={'doi':DOI,'isOpenAccess':'Y','pmcid':'PMC1234'}

    @patch.object(j,'_get')
    def test_invalid_input_before_io(self,get):
        for bad in ['ftp://a',DOI+' OR x',DOI+'?x',DOI+'/../',None,42,DOI+'"','10.1234/']:
            self.assertEqual(j.read(bad)['state'],'error')
        get.assert_not_called()

    @patch.object(j,'_get')
    def test_only_matching_oa(self,get):
        for data,status in [(response(),'empty'),(response(dict(self.good,isOpenAccess='N')),'empty'),
                            (response(dict(self.good,doi='10.1234/else')),'error'),
                            (response(dict(self.good,pmcid='PMC1234/../../bad')),'error'),
                            (response(self.good,dict(self.good,pmcid='PMC22')),'partial')]:
            get.reset_mock()
            get.return_value=data
            self.assertEqual(j.read(DOI)['state'],status)
            self.assertEqual(get.call_count,1)

    @patch.object(j,'_get')
    def test_valid_oa_and_second_doi_check(self,get):
        get.side_effect=[response(self.good),doc(author())]
        result=j.read(DOI)
        self.assertEqual(result['state'],'ok')
        self.assertEqual(get.call_args_list[1].args[0],URL)
        self.assertIn('OPEN_ACCESS%3AY',get.call_args_list[0].args[0])
        get.side_effect=[response(self.good),doc(author(),doi='10.1234/beta')]
        self.assertEqual(j.read(DOI)['state'],'error')

    @patch.object(j.records._opener,'open')
    def test_redirect_timeout_limit(self,opener):
        mock=MagicMock()
        opener.return_value.__enter__.return_value=mock
        mock.status=200
        mock.geturl.return_value='https://example.invalid'
        self.assertEqual(j.read(DOI)['state'],'error')
        mock.read.assert_not_called()
        mock.geturl.return_value=URL
        mock.read.return_value=b'1234'
        with self.assertRaises(ValueError):
            j._get(URL,3,'application/xml')
        mock.read.assert_called_once_with(4)
        opener.side_effect=TimeoutError()
        self.assertEqual(j.read(DOI)['state'],'error')


if __name__=='__main__':
    unittest.main()
