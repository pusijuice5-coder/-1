# Extract text content, links and progress from the original course slides -> content.json
import re, sys, os, json
from lxml import etree
BASE = sys.argv[1]; OUT = sys.argv[2]
P='http://schemas.openxmlformats.org/presentationml/2006/main'; A='http://schemas.openxmlformats.org/drawingml/2006/main'; R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
ns={'p':P,'a':A,'r':R}
CLOUD={'Риски','Комплаенс','Санкции','КомплаенС','анкции','С','Xavflar','Komplayens','Sanktsiyalar','Sanktsiyaar','anktsiya','KomplayenS','S','Sanktsiya','Xavf'}
def rels(n):
    r=open(BASE+'/ppt/slides/_rels/slide%d.xml.rels'%n,encoding='utf8').read()
    d={}
    for m in re.finditer(r'<Relationship [^>]*>',r):
        s=m.group(0)
        d[re.search(r'Id="([^"]+)"',s).group(1)]=(re.search(r'Type="[^"]*/([^"/]+)"',s).group(1),re.search(r'Target="([^"]+)"',s).group(1),'TargetMode="External"' in s)
    return d
def order():
    pres=open(BASE+'/ppt/presentation.xml',encoding='utf8').read()
    rl=open(BASE+'/ppt/_rels/presentation.xml.rels',encoding='utf8').read()
    m={}
    for s in re.findall(r'<Relationship [^>]*>',rl):
        m[re.search(r'Id="([^"]+)"',s).group(1)]=re.search(r'Target="([^"]+)"',s).group(1)
    return [(sid,m[rid].split('/')[-1]) for sid,rid in re.findall(r'<p:sldId id="(\d+)" r:id="(rId\d+)"',pres)]
ORDER=order()
FILE2IDX={f:i+1 for i,(sid,f) in enumerate(ORDER)}
def linkinfo(h,rr):
    rid=h.get('{%s}id'%R); act=h.get('action','')
    kind='hover' if etree.QName(h).localname=='hlinkHover' else 'click'
    tgt=None; url=None
    if rid and rid in rr:
        ty,t,ext=rr[rid]
        if ty=='slide': tgt=FILE2IDX[t.split('/')[-1]]
        else: url=t
    a=act.replace('ppaction://','')
    return {'kind':kind,'action':a,'slide':tgt,'url':url}
def clean(s):
    return re.sub(r'[ \t\u00a0]+',' ',s)
def paras(sp,rr):
    out=[]
    for p_ in sp.findall('./p:txBody/a:p',ns):
        ppr=p_.find('a:pPr',ns)
        bullet = ppr is not None and (ppr.find('a:buChar',ns) is not None or ppr.find('a:buAutoNum',ns) is not None or ppr.find('a:buFont',ns) is not None and ppr.find('a:buNone',ns) is None)
        if ppr is not None and ppr.find('a:buNone',ns) is not None: bullet=False
        runs=[]
        for ch in p_:
            q=etree.QName(ch).localname
            if q=='br':
                runs.append({'t':' '})
            elif q in('r','fld'):
                t=ch.find('a:t',ns); rpr=ch.find('a:rPr',ns)
                d={'t':(t.text or '') if t is not None else ''}
                if rpr is not None:
                    if rpr.get('b')=='1': d['b']=1
                    if rpr.get('i')=='1': d['i']=1
                    if rpr.get('sz'): d['sz']=int(rpr.get('sz'))
                    if rpr.get('u') and rpr.get('u')!='none': d['u']=1
                    f=rpr.find('a:solidFill/*',ns)
                    if f is not None: d['c']=f.get('val')
                    h=rpr.find('a:hlinkClick',ns)
                    if h is not None: d['link']=linkinfo(h,rr)
                runs.append(d)
        # merge adjacent runs with same attrs
        merged=[]
        for r_ in runs:
            key={k:v for k,v in r_.items() if k!='t'}
            if merged and {k:v for k,v in merged[-1].items() if k!='t'}==key: merged[-1]['t']+=r_['t']
            else: merged.append(dict(r_))
        for r_ in merged: r_['t']=clean(r_['t'].replace('\t',' ').replace('\x0b',' '))
        text=clean(''.join(r_['t'] for r_ in merged)).strip()
        out.append({'text':text,'runs':merged,'bullet':bool(bullet),'lvl':int(ppr.get('lvl','0')) if ppr is not None else 0,'nobu':bool(ppr is not None and ppr.find('a:buNone',ns) is not None)})
    return out
def slide(n):
    f=ORDER[n-1][1]; num=int(re.findall(r'\d+',f)[0])
    t=etree.parse(BASE+'/ppt/slides/'+f); rr=rels(num)
    root=t.getroot()
    res={'n':n,'file':f,'id':ORDER[n-1][0],'blocks':[],'linkshapes':[],'module':None,'progress':None,'pics':[]}
    tr=root.find('.//p:transition',ns)
    res['advClick']= (tr.get('advClick') if tr is not None else None)
    res['tags']=[rr[x.get('{%s}id'%R)][1] for x in root.findall('./p:cSld/p:custDataLst/p:tags',ns)]
    res['kind']='quiz' if any('ISPRING_QUIZ' in (c.get('name') or '') for c in root.iter('{%s}cNvPr'%P)) else ('interaction' if any('ISPRING_INTERACTION' in (c.get('name') or '') for c in root.iter('{%s}cNvPr'%P)) else 'normal')
    def walk(el,grp=None):
        for ch in el:
            q=etree.QName(ch).localname
            if q=='grpSp':
                g=ch.find('./p:nvGrpSpPr/p:cNvPr',ns)
                gl=[linkinfo(h,rr) for h in ch.find('./p:nvGrpSpPr',ns).iter('{%s}hlinkClick'%A,'{%s}hlinkHover'%A)]
                if gl: res['linkshapes'].append({'id':g.get('id'),'name':g.get('name'),'links':gl,'text':'','group':True})
                walk(ch,g.get('id'))
            elif q in('sp','pic','cxnSp'):
                c=ch.find('.//p:cNvPr',ns)
                xf=ch.find('./p:spPr/a:xfrm',ns); pos=None
                if xf is not None and xf.find('a:off',ns) is not None:
                    o=xf.find('a:off',ns); e=xf.find('a:ext',ns)
                    pos=[round(int(o.get('x'))/914400,2),round(int(o.get('y'))/914400,2),round(int(e.get('cx'))/914400,2),round(int(e.get('cy'))/914400,2)]
                nv=ch.find('./p:nvSpPr',ns) if q=='sp' else (ch.find('./p:nvPicPr',ns) if q=='pic' else ch.find('./p:nvCxnSpPr',ns))
                shl=[linkinfo(h,rr) for h in nv.iter('{%s}hlinkClick'%A,'{%s}hlinkHover'%A)] if nv is not None else []
                fill=ch.find('./p:spPr/a:solidFill/*',ns)
                fillv=fill.get('val') if fill is not None else None
                if q=='pic':
                    b=ch.find('.//a:blip',ns); rid=b.get('{%s}embed'%R) if b is not None else None
                    res['pics'].append({'id':c.get('id'),'name':c.get('name'),'pos':pos,'img':rr[rid][1].split('/')[-1] if rid in rr else None,'descr':c.get('descr')})
                    if shl: res['linkshapes'].append({'id':c.get('id'),'name':c.get('name'),'links':shl,'text':'','pos':pos})
                    continue
                if q!='sp': continue
                ps=paras(ch,rr)
                text=' ¶ '.join(p_['text'] for p_ in ps if p_['text'])
                if fillv=='00723E' and pos and abs(pos[0]-10.05)<0.1 and pos[1]<0.3:
                    res['progress']=round(min(1.0,pos[2]/3.16),4); continue
                if pos and pos[1]<0.3 and pos[0]<0.3 and text and pos[3]<0.5:
                    res['module']=text; continue
                if shl: res['linkshapes'].append({'id':c.get('id'),'name':c.get('name'),'links':shl,'text':text,'pos':pos,'fill':fillv,'grp':grp})
                if not text or text in CLOUD: continue
                ph=ch.find('./p:nvSpPr/p:nvPr/p:ph',ns)
                res['blocks'].append({'id':c.get('id'),'name':c.get('name'),'pos':pos,'fill':fillv,'ph':(ph.get('type') or 'body') if ph is not None else None,'paras':[p_ for p_ in ps],'text':text,'grp':grp})
    walk(root.find('.//p:spTree',ns))
    return res
data=[slide(n) for n in range(1,len(ORDER)+1)]
json.dump(data,open(OUT,'w',encoding='utf8'),ensure_ascii=False,indent=1)
print('slides',len(data))
