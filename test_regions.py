"""Offline checks of DBLP location filtering and provenance."""
import unittest
from unittest.mock import patch

import regions as r

I = "https://dblp.org/inst/5/999"
P = "https://dblp.org/pid/42/555"


def uni(**overrides):
    return {**dict(inst=I, school="Example University", country=r._CN, state="Shaanxi",
                   ror="https://ror.org/012345678"), **overrides}


def author(**overrides):
    return {**dict(inst=I, pid=P, name="A. Scholar", aff="Example University, Shaanxi, China"), **overrides}


class RegionTests(unittest.TestCase):
    def check(self, raw, schools, people):
        with patch.object(r.bibliography, "query", side_effect=[schools, people]) as query:
            result = r.lookup(raw)
            self.q = query
        self.assertTrue(result["partial"])
        return result

    def test_province_and_distinct_names(self):
        rows = [author(), author(alias="甲乙"), author(alias="甲乙"), author(pid=P+"-2")]
        out = self.check("中国|陕西省|", [uni()], rows)
        self.assertEqual(out["state"], "ok")
        self.assertEqual(len(out["items"]), 2)
        first = out["items"][0]
        self.assertEqual(first["province"], "陕西省")
        self.assertEqual(first["aliases"], ["甲乙"])
        self.assertEqual(first["source"], P+".html")
        self.assertEqual(first["location_source"], "https://ror.org/012345678")
        self.assertIn("Shaanxi", self.q.call_args_list[0].args[0])

    def test_no_province_from_school_name(self):
        schools = [uni(school="Xizang Minzu University"), uni(state=""), uni(country="Singapore")]
        self.assertEqual(self.check("中国|西藏自治区|", schools, [])["state"], "empty")
        self.assertEqual(self.q.call_count, 1)
        self.assertEqual(self.check("中国|山西省|", schools, [])["items"], [])

    def test_country_and_keyword(self):
        for country, raw in (("美国", "United States of America"), ("英国", "United Kingdom"),
                             ("新加坡", "Singapore")):
            out = self.check(country+"||Example", [uni(country=raw, state="")], [author()])
            self.assertEqual(out["items"][0]["country"], country)
            self.assertEqual(out["items"][0]["province"], "")
            self.assertIn("example", self.q.call_args_list[0].args[0])

    def test_location_conventions(self):
        self.assertEqual(len(r.options()["中国"]), 34)
        for province, country in r._REGIONS.items():
            for scope in ("", province):
                out = self.check("中国|"+scope+"|", [uni(country=country, state="")], [author()])
                self.assertEqual(out["items"][0]["province"], province)
        self.assertEqual(self.check("中国||", [uni(state="")], [author()])["items"], [])

    def test_untrusted_sources_and_pids(self):
        out = self.check("中国||", [uni(inst="https://example.org/inst/5/999")], [author()])
        self.assertFalse(out["items"])
        out = self.check("中国||", [uni(ror="https://ror.org.invalid/000")],
                         [author(inst=I+"1"), author(pid=P+"/.."), author(pid="https://example.org/pid/01/1"), author()])
        self.assertEqual(len(out["items"]), 1)
        self.assertEqual(out["items"][0]["location_source"], I)

    def test_per_school_sample(self):
        schools = [uni(inst=I+str(i)) for i in range(11)]
        people = [author(inst=s["inst"], pid=P+"-"+str(i)) for s in schools for i in range(50)]
        out = self.check("中国||", schools, people)
        self.assertLessEqual(len(out["items"]), 32)
        self.assertEqual(len({p["institution_url"] for p in out["items"]}), 8)
        self.assertEqual(self.q.call_count, 2)

    def test_invalid_requests_do_not_query(self):
        with patch.object(r.bibliography, "query") as q:
            for raw in ("中国|西藏|", "美国|陕西省|", "英国||x|", "美国||x\n", "美国||x>}", "中国||"+("X"*81),
                        "中国||＂", None, [], "", "国家||"):
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    r.lookup(raw)
            q.assert_not_called()

    def test_other_city_or_historical_profile_filtered(self):
        schools = [uni(state="Beijing", city="Beijing")]
        people = [author(aff="Other University, Beijing, China"),
                  author(aff="Example University, Shenzhen, China"),
                  author(aff="Example University, Department of Computer Science, Beijing, China")]
        out = self.check("中国|北京市|", schools, people)
        self.assertEqual(len(out["items"]), 1)
        self.assertIn("计算机", out["items"][0]["kind"])

    def test_missing_is_distinct_from_timeout(self):
        self.assertEqual(self.check("英国||", [], [])["state"], "empty")
        for effects in [[TimeoutError()], [[uni()], RuntimeError()]]:
            with patch.object(r.bibliography, "query", side_effect=effects):
                self.assertEqual(r.lookup("中国||")["state"], "error")


if __name__ == "__main__":
    unittest.main()
