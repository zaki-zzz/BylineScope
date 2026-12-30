"""Optional fresh count from individual choices. Run with g++ on PATH."""
import hashlib, json, math, os, subprocess, sys, tempfile
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA = '6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130'

def require(good, note):
    if not good:
        raise ValueError(note)

def main(path):
    raw = path.read_bytes().replace(b'\r\n',b'\n')
    require(hashlib.sha256(raw).hexdigest() == SHA, 'wrong input SHA256')
    doc = json.loads(raw)['projection']
    preds = [s['predicted'] for s in doc['systems']]
    ends = [[g]+[s['hits'][b] for s in doc['systems']] for b,g in enumerate(doc['gold'])]
    effects = [e[:-1] for e in doc['effects'] for _ in range(e[-1])]
    require(len(preds) == 12 and len(ends) == 2 and len(effects) == 186, 'shape')
    require(all(len(e)==13 and max(map(abs,e))<=3 for e in effects), 'shift bound')
    require(all(100 < v < 10000 for e in [preds,*ends] for v in e), 'score bound')
    require([sum(col) for col in zip(ends[0],*effects)] == ends[1], 'wrong endpoint')
    for g,*hits in ends:
        require(len({Fraction(h,g+p) for h,p in zip(hits,preds)}) == 12, 'baseline tie')
    ways = Counter({(0,0):1})
    for g,*_ in effects:
        ways.update({(k+1,h+g):v for (k,h),v in ways.items() if k<3})
    data = '\n'.join(' '.join(map(str,e)) for e in [preds,*ends,*effects])+'\n'
    opt = dict(creationflags=subprocess.IDLE_PRIORITY_CLASS) if os.name=='nt' else {}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        exe = Path(tmp)/'enum.exe'
        subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra',str(HERE/'literal.cpp'),'-o',str(exe)],check=True,**opt)
        # Two distinct sentences with the same change to the first system.
        # Either alone ties 01/02, while both together invert them.
        origin=[250,50,51,*range(65,75)]
        revised=[250,52,51,*range(65,75)]
        delta=[0,1]+[0]*11
        fixture=[[300]*12,origin,revised,delta,delta]+[[0]*13]*184
        mock='\n'.join(' '.join(map(str,e)) for e in fixture)+'\n'
        smoke=subprocess.run([str(exe)],input=mock,text=True,stdout=subprocess.PIPE,check=True,**opt)
        require(len(smoke.stdout.splitlines())==32,'control rows')
        for line in smoke.stdout.splitlines():
            b,k,n,f,ties,*counts=map(int,line.split())
            flipped=math.comb(184,k-2) if k>=2 else 0
            require(ties==(2*math.comb(184,k-1) if k>=1 else 0),'exact tie')
            require(counts[0]==math.comb(186,k)-flipped and counts[1]==counts[67]==flipped,'exact reversal')
            require(sum(counts[2:67])+sum(counts[68:])==0,'spurious pair')
        output = subprocess.run([str(exe)],input=data,text=True,stdout=subprocess.PIPE,check=True,**opt)
    rows = []
    for line in output.stdout.splitlines():
        b,k,n,f,ties,*counts = map(int,line.split())
        require(len(counts)==67+math.comb(n,2), 'width')
        hist = {str(i):v for i,v in enumerate(counts[:67]) if v}
        pairs = {f'{i:02}-{j:02}':v for (i,j),v in zip(combinations(range(1,n+1),2),counts[67:]) if v}
        size = ways[k,0] if f else math.comb(186,k)
        require(sum(hist.values())==size and 0<=ties<=size,'denominator')
        require(sum(int(i)*v for i,v in hist.items())==sum(pairs.values()),'counts')
        if b==0 and k==2:
            require(pairs.get('02-09')==(63 if f else 105),'known pair')
        rows.append(dict(n=n,baseline=('old','revised')[b],k=k,fixed=bool(f),hist=hist,ties=ties,pairs=pairs))
    require(len(rows)==len({(r['baseline'],r['k'],r['n'],r['fixed']) for r in rows})==32,'conditions')
    # Compare every histogram and every pair, including the zero entries.
    program = path.parent.parent / "rank_changes.py"
    replay = subprocess.run([sys.executable, "-B", str(program), "--json"],
                            capture_output=True, check=True, **opt)
    result = json.loads(replay.stdout)
    key = lambda row: (row["baseline"], row["n"], row["k"], row["fixed"])
    require(len(result) == len(rows), "replay length")
    for expected, actual in zip(sorted(rows, key=key), sorted(result, key=key)):
        require(all(actual[k] == v for k, v in expected.items()), str(key(expected)))
    print("Matched 32 rows from literal enumeration and pooled Python counts.")


if __name__ == "__main__":
    main(HERE.parents[1] / "evidence" / "outputs03.json")
