"""Bounded, plain-text professional profile stored with existing public identity data."""

def validate(value):
    def obj(v, keys):
        if not isinstance(v, dict) or set(v) != set(keys):
            raise ValueError('Invalid professional profile structure.')
    def text(v, limit):
        if not isinstance(v, str) or len(v) > limit or any(ord(c)<32 and c not in '\n\t\r' for c in v):
            raise ValueError('Invalid or oversized professional profile text.')
        return v.strip()
    def pair(v, limit, required=False):
        obj(v, ('en','fa'))
        result={k:text(v[k],limit) for k in ('en','fa')}
        if required and not any(result.values()): raise ValueError('A section or field name is required.')
        return result
    def flag(v):
        if type(v) is not bool: raise ValueError('Invalid professional profile visibility.')
        return v
    obj(value, ('enabled','name','sections'))
    sections=value['sections']
    if not isinstance(sections,list) or len(sections)>20: raise ValueError('Use at most 20 professional sections.')
    result={'enabled':flag(value['enabled']),'name':pair(value['name'],80,True),'sections':[]}
    total=0
    for s in sections:
        obj(s, ('title','visible','layout','columns','rows'))
        if s['layout'] not in ('cards','table'): raise ValueError('Invalid professional section layout.')
        cols=s['columns']; rows=s['rows']
        if not isinstance(cols,list) or not 1<=len(cols)<=10 or not isinstance(rows,list) or len(rows)>100:
            raise ValueError('Use 1–10 fields and at most 100 entries per section.')
        out={'title':pair(s['title'],100,True),'visible':flag(s['visible']),'layout':s['layout'],'columns':[pair(c,80,True) for c in cols],'rows':[]}
        for r in rows:
            obj(r, ('visible','cells'))
            if not isinstance(r['cells'],list) or len(r['cells'])!=len(cols): raise ValueError('Entry fields do not match section fields.')
            cells=[pair(c,3000) for c in r['cells']]
            total+=sum(len(c['en'])+len(c['fa']) for c in cells)
            if total>150000: raise ValueError('Professional profile exceeds total text limit.')
            out['rows'].append({'visible':flag(r['visible']),'cells':cells})
        result['sections'].append(out)
    return result
