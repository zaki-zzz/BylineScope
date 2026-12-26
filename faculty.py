"""Optional private, on-demand CSRankings reader. No third-party roster is bundled."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
import csv,hashlib,io,json,re,threading
import records
from attribution import _orcid

REF="4fae02d68b6920c62626173bb98c5dbf226749b5"
SOURCE="https://github.com/emeryberger/CSrankings/tree/"+REF
URL="https://raw.githubusercontent.com/emeryberger/CSrankings/"+REF+"/"
DIGESTS={"institutions.csv":"a96181e516e4142178107117c5f8a5c76de3659f7a6c0ed71fadba437aa196b0",
         "csrankings.csv":"35e4924a2f07f317453e416fd581acdecb130b8cb017f3ec1dcf28a9a32882fa"}
CACHE=Path(__file__).resolve().parent/".faculty-source"/REF
LOCK=threading.Lock()
COUNTRIES=dict(s.split("=") for s in """ae=阿联酋 ar=阿根廷 at=奥地利 au=澳大利亚 az=阿塞拜疆 bd=孟加拉国 be=比利时 bg=保加利亚 br=巴西 ca=加拿大 ch=瑞士 cl=智利 cn=中国 co=哥伦比亚 cy=塞浦路斯 cz=捷克 de=德国 dk=丹麦 ee=爱沙尼亚 eg=埃及 es=西班牙 fi=芬兰 fr=法国 gb=英国 gr=希腊 hk=中国 hr=克罗地亚 hu=匈牙利 id=印度尼西亚 ie=爱尔兰 il=以色列 in=印度 ir=伊朗 it=意大利 jo=约旦 jp=日本 kr=韩国 lb=黎巴嫩 lk=斯里兰卡 lt=立陶宛 lu=卢森堡 lv=拉脱维亚 ma=摩洛哥 mo=中国 mt=马耳他 my=马来西亚 nl=荷兰 no=挪威 nz=新西兰 ph=菲律宾 pk=巴基斯坦 pl=波兰 pt=葡萄牙 qa=卡塔尔 ro=罗马尼亚 ru=俄罗斯 sa=沙特阿拉伯 se=瑞典 sg=新加坡 sk=斯洛伐克 th=泰国 tr=土耳其 tw=中国 us=美国 uz=乌兹别克斯坦 vn=越南 za=南非""".split())
# Region is a navigation aid based on the institution's main location, never on a name.
def places():
    result={}
    for line in """北京市|BUPT=北京邮电大学|Beihang University=北京航空航天大学|Beijing Institute of Technology=北京理工大学|Beijing Jiaotong University=北京交通大学|Beijing Normal University=北京师范大学|Peking University=北京大学|Renmin University of China=中国人民大学|Tsinghua University=清华大学
天津市|Nankai University=南开大学|Tianjin University=天津大学
上海市|East China Normal University=华东师范大学|Fudan University=复旦大学|NYU Shanghai=上海纽约大学|SUFE=上海财经大学|Shanghai Jiao Tong University=上海交通大学|Shanghai University=上海大学|ShanghaiTech University=上海科技大学|Tongji University=同济大学
重庆市|Chongqing University=重庆大学|Southwest University=西南大学
广东省|BNBU=北师香港浸会大学|CUHK (SZ)=香港中文大学深圳|Guangzhou University=广州大学|HKUST (Guangzhou)=香港科技大学广州|Jinan University=暨南大学|SUAT=深圳理工大学|SUSTech=南方科技大学|Shenzhen University=深圳大学|South China Univ. of Technology=华南理工大学|Sun Yat-sen University=中山大学
江苏省|Nanjing University=南京大学|Soochow University=苏州大学|Southeast University=东南大学|Xi'an Jiaotong-Liverpool University=西交利物浦大学|Yangzhou University=扬州大学
浙江省|Hangzhou Dianzi University=杭州电子科技大学|Westlake University=西湖大学|Zhejiang University=浙江大学
山东省|Shandong University=山东大学|University of Jinan=济南大学
安徽省|USTC=中国科学技术大学
福建省|Xiamen University=厦门大学
河南省|Henan University=河南大学|Zhengzhou University=郑州大学
湖北省|HUST=华中科技大学|Wuhan University=武汉大学
湖南省|Hunan University=湖南大学|Central South University=中南大学
黑龙江省|Harbin Engineering University=哈尔滨工程大学|Harbin Institute of Technology=哈尔滨工业大学
吉林省|Jilin University=吉林大学
辽宁省|Northeastern University (China)=东北大学
四川省|UESTC=电子科技大学|Southwest Jiaotong University=西南交通大学|Sichuan University=四川大学
陕西省|NWPU=西北工业大学|Northwest University=西北大学|Xi'an Jiaotong University=西安交通大学|Xidian University=西安电子科技大学
山西省|Taiyuan University of Technology=太原理工大学
内蒙古自治区|Inner Mongolia University=内蒙古大学
中国香港|Chinese University of Hong Kong=香港中文大学|City University of Hong Kong=香港城市大学|HKUST=香港科技大学|Hong Kong Baptist University=香港浸会大学|The Hong Kong Polytechnic Univ.=香港理工大学|University of Hong Kong=香港大学
中国澳门|City University of Macau=澳门城市大学|MUST=澳门科技大学|Macao Polytechnic University=澳门理工大学|University of Macau=澳门大学
中国台湾|National Cheng Kung University=成功大学|National Chiao Tung University=交通大学|National Chung Cheng University=中正大学|National Taiwan University=台湾大学|National Tsing Hua University=清华大学（新竹）
跨地区或待核|Chinese Academy of Sciences=中国科学院""".splitlines():
        province,*parts=line.split('|')
        for mapping in parts:
            original,zh=mapping.split('=')
            result[original]=(province,zh)
    return result
REGION=places()

def raw(file):
    path=CACHE/file
    def valid(data):
        return hashlib.sha256(data).hexdigest()==DIGESTS[file]
    if path.is_file():
        data=path.read_bytes()
        if valid(data):return data
    data=records._read(URL+file,6<<20)
    if not valid(data):raise ValueError("unexpected directory edition")
    try:
        CACHE.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    except OSError:
        pass
    return data


def safe(url):
    if not url or re.search(r"[\x00-\x20\\]",url):return ""
    try:
        u=urlsplit(url)
        if u.scheme in ("https","http") and u.hostname and not u.username and not u.password:return url
    except ValueError:pass
    return ""


def build(orgs,faculty):
    indexed={}
    for r in orgs:
        school=r['institution']
        country=COUNTRIES.get(r['countryabbrv'],'待核')
        prov,zh=REGION.get(school,('跨地区或待核','')) if country=="中国" else ('','')
        if country=="中国":
            prov={"tw":"中国台湾","hk":"中国香港","mo":"中国澳门"}.get(r["countryabbrv"],prov)
        indexed[school]=dict(institution=school,zh=zh,country=country,province=prov,location_source=safe(r["homepage"]))
    data=[]
    for n,r in enumerate(faculty,2):
        a=r["affiliation"]
        if a not in indexed or not r["name"]:continue
        entry= dict(indexed[a],name=r["name"],source=safe(r["homepage"]),line=n,orcid=_orcid(r.get("orcid")))
        data.append(entry)
    return data


@lru_cache(maxsize=1)
def load():
    return build(*(csv.DictReader(io.StringIO(raw(n).decode('utf-8-sig'))) for n in DIGESTS))


def lookup(raw_query):
    req=json.loads(raw_query)
    if (not isinstance(req,list) or len(req)!=5 or any(type(x) is not str or len(x)>105 for x in req[:-1])
        or type(req[-1])!=int or not 0<=req[-1]<=10000):raise ValueError("bad query")
    country,province,school,term,page=req
    with LOCK:data=load()
    countries=Counter(d['country'] for d in data)
    provinces=Counter(d['province'] for d in data if d['country']=='中国')
    eligible=[d for d in data if (not country or country==d['country']) and (not province or province==d['province'])]
    schools={d['institution']:d['zh'] for d in eligible}
    hits=[d for d in eligible if (not school or d['institution']==school)
          and term.casefold().strip() in ' '.join([d['zh'],d['institution'],d['name']]).casefold()]
    return dict(items=hits[page*16:page*16+16],total=len(hits),page=page,rows=len(data),countries=countries,
                provinces=provinces,schools=schools,source=SOURCE,edition=REF)
