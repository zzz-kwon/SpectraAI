"""End-to-end, image-only measurements. No molecular formula or name passed."""
import sys, json, subprocess, csv, math, re, hashlib
from pathlib import Path
import pypdfium2
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from server import solve
cache=Path(sys.argv[1]).resolve()
split=sys.argv[2] if len(sys.argv)>2 else 'all'
stress='--jpeg' in sys.argv[3:]
suffix=split+('-jpeg' if stress else '')
rows=list(csv.DictReader((here/'sources.csv').open()))
manifest={m['file']:m['sha256'] for m in csv.DictReader((here/'manifest.csv').open())}
def verify(src):
    if manifest[src.name]=='unavailable':return False
    if not src.is_file(): raise FileNotFoundError('Restore benchmark cache: '+src.name)
    if hashlib.sha256(src.read_bytes()).hexdigest()!=manifest[src.name]:
        raise ValueError('File hash mismatch '+src.name)
    return True

def inputs():
    for r in rows:
        if split!='all' and r['split']!=split:continue
        c=r['cas']
        if r['split']!='external':
            for ty in ['IR','Mass']:
                raw=cache/(c+ty+'.jdx')
                if not verify(raw):continue
                f=cache/(c+ty+'.png')
                if verify(f):yield r, 'MS' if ty=='Mass' else 'IR',f,raw
        if r['nmr']:
            src=cache/(c+'.pdf')
            if not verify(src):continue
            f=cache/(c+'-0.png')
            pdf=pypdfium2.PdfDocument(src)
            pdf[0].render(scale=2.2).to_pil().convert('RGB').save(f)
            yield r,('H+C' if c in ('78933','109604') or r['split']=='external' else 'H'),f,None
    if split in ('all','dev') and verify(cache/'eth.png'):
        yield next(r for r in rows if r['cas']=='64175'),'H',cache/'eth.png',None

def truth(src,kind):
    txt=src.read_text(errors='replace')
    fields=dict(re.findall(r'^##([^=]+)=(.*)$',txt,re.M))
    if kind=='MS':
        points=[(float(x),float(y)) for x,y in re.findall(r'(\d+\.?\d*),(\d+\.?\d*)',txt.split('##PEAK TABLE=')[1])]
        assert len(points)==int(fields['NPOINTS'])
        return [x for x,y in points if y>=.06*max(v for _,v in points)]
    dx=float(fields['DELTAX'])
    # Convert source absorbance to the plotted transmittance, then find dips.
    xy=[]
    for line in txt.split('##XYDATA=')[1].splitlines()[1:]:
        if line.startswith('##'):break
        if not line.strip():continue
        x,*ys=map(float,line.split())
        for j,y in enumerate(ys):
            v=y*float(fields['YFACTOR'])
            value=x+dx*j
            if fields['XUNITS']=='MICROMETERS': value=10000/value
            xy.append((value,1-10**(-v) if 'ABSORBANCE' in fields['YUNITS'] else 1-v))
    assert len(xy)==int(fields['NPOINTS'])
    peaks=[]
    for i,(x,y) in enumerate(xy[1:-1],1):
        if y<=xy[i-1][1] or y<xy[i+1][1]:continue
        for dr in [-1,1]:
            j=i
            while 0<=j+dr<len(xy) and xy[j+dr][1]<=y and y-xy[j][1]<.10:j+=dr
            if y-xy[j][1]<.10:break
        else:peaks.append((x,y))
    keep=[]
    for x,y in sorted(peaks,key=lambda p:-p[1]):
        if all(abs(x-q)>15 for q in keep):keep.append(x)
    return keep

def compare(ref,vals,eps):
    left=set();right=set();errs=[]
    for e,i,j in sorted((abs(x-y),i,j) for i,x in enumerate(ref) for j,y in enumerate(vals)):
        if e<=eps and i not in left and j not in right:
            left.add(i);right.add(j);errs.append(e)
    return len(ref),len(vals),len(errs),round(sum(errs),4)

def rank(peaks):
    if not peaks:return [],False
    c=solve({'inputs':peaks})['candidates']
    return [row['name'] for row in c],len(c)>1 and c[0]['score']==c[1]['score']

def main():
    cases=list(inputs())
    if not cases: raise ValueError('Empty split: '+split)
    cmd=['node',str(here/'read.cjs')] + (['--jpeg'] if stress else [])
    results=json.loads(subprocess.check_output(cmd,input=json.dumps([str(t[2]) for t in cases]).encode()))
    if len(results)!=len(cases): raise ValueError('Incomplete browser evaluation')
    joined={};records=[]
    (cache/('predictions-'+suffix+'.json')).write_text(json.dumps(results))
    for (r,kind,f,ref),peaks in zip(cases,results):
        ok=set(kind.split('+'))==set(peaks)
        c=r['cas']
        names,tie=rank(peaks)
        record=dict(split=r['split'],cas=c,name=r['name'],kind=kind,file=f.name,detected='+'.join(peaks),complete=int(ok),rank=names.index(r['name'])+1 if r['name'] in names else 0,tie=int(tie),first=names[0] if names else '')
        if ref:
            vals=list(map(float,peaks[kind].split(', '))) if kind in peaks else []
            record.update(zip(['ref','found','matched','sum_error'],compare(truth(ref,kind),vals,.5 if kind=='MS' else 18)))
        records.append(record)
        joined.setdefault(c,{}).update(peaks)
        if split=='dev': print(r['name'],kind,peaks if not ref else '',names[:2],record.get('matched',''),record.get('ref',''))
    for r in rows:
        c=r['cas']
        if c not in joined:continue
        match=[z for z in records if z['cas']==c]
        if len(match)<2:continue
        names,tie=rank(joined[c])
        records.append(dict(split=r['split'],cas=c,name=r['name'],kind='combined',file='',detected='+'.join(joined[c]),complete=int(all(z['complete'] for z in match)),rank=names.index(r['name'])+1 if r['name'] in names else 0,tie=int(tie),first=names[0] if names else ''))
    (cache/('peaks-'+suffix+'.json')).write_text(json.dumps(results+[joined[r['cas']] for r in records if r['kind']=='combined']))
    with (cache/('results-'+suffix+'.csv')).open('w',encoding='utf-8-sig') as fp:
        w=csv.DictWriter(fp,fieldnames='split cas name kind file detected complete rank tie first ref found matched sum_error'.split());w.writeheader();w.writerows(records)
    for group in dict.fromkeys(r['split'] for r in records):
        for k in ['MS','IR','NMR','single','combined']:
            z=[r for r in records if r['split']==group and (r['kind']==k or k=='NMR' and r['kind'].startswith('H') or k=='single' and r['kind']!='combined')]
            if not z: continue
            print(group,k,len(z),'read',sum(i['complete'] for i in z),'top1',sum(i['rank']==1 for i in z),'unique',sum(i['rank']==1 and not i['tie'] for i in z),'top5',sum(i['rank']>0 for i in z),*[sum(i.get(q,0) for i in z) for q in ['ref','found','matched','sum_error']])
if __name__=='__main__':main()
