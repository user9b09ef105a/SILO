"""Regenerate scoped interface color overrides from the JSON master. Maintainer only: pip install tinycss2."""
from pathlib import Path
import json, colorsys
import tinycss2 as css
from tinycss2.color3 import parse_color
ROOT=Path(__file__).resolve().parents[1]
PALETTE=json.loads((ROOT/'assets/css/heritage-forest.v1.json').read_text())['palette']
S=':where(html[data-theme="silo-heritage-forest"])'

def convert(tok,foreground):
    if tok.type in ('hash','function'):
        color=parse_color(tok)
        if color is not None and color!='currentColor' and color.alpha>0:
            h,l,s=colorsys.rgb_to_hls(color.red,color.green,color.blue)
            if 155<=h*360<=265 and s>.13:
                if l<.055: key='abyss'
                elif l<.11: key='forest-black'
                elif l<.18: key='dark-forest'
                elif l<.28: key='petrol-teal'
                elif l<.40: key='forest-green'
                elif l<.52: key='aged-brass' if foreground else 'heritage-olive'
                elif l<.7: key='antique-gold' if foreground or s>.75 else 'muted-sage'
                elif l<.85: key='antique-gold' if s>.65 else 'light-sage'
                elif l<.94: key='heritage-cream'
                else: key='ivory-light'
                val=PALETTE[key]
                return val if color.alpha==1 else f'rgba({int(val[1:3],16)},{int(val[3:5],16)},{int(val[5:7],16)},{color.alpha:.5g})'
        if tok.type=='function' and tok.lower_name not in ('url','var','attr'):
            return tok.name+'('+''.join(convert(t,foreground) for t in tok.arguments)+')'
    return tok.serialize()

def selectors(tokens):
    parts=[[]]
    for t in tokens:
        if t.type=='literal' and t.value==',':parts.append([])
        else:parts[-1].append(t)
    result=[]
    for p in parts:
        s=css.serialize(p).strip()
        if not s or '[data-theme=' in s or s==':root':continue
        # Natural ocean and botanical art retain their scene-specific colors.
        if any(c in s for c in ('.nx-ocean','.nx-tree','.nx-island','.nx-farm-tile','.nx-tile-top','.nx-leaf-', '.nx-cube-face')):continue
        if s.startswith('html'):result.append('html'+S+s[4:])
        elif s.startswith('[dir'):result.extend([S+s,S+' '+s])
        else:result.append(S+' '+s)
    return ','.join(result)

def render(rules):
    output=[]
    for r in rules:
        if r.type=='at-rule' and r.content is not None and r.lower_at_keyword in ('media','supports','container','layer'):
            inner=render(css.parse_rule_list(r.content,skip_comments=True,skip_whitespace=True))
            if inner:output.append('@'+r.at_keyword+css.serialize(r.prelude)+'{'+inner+'}')
        if r.type!='qualified-rule':continue
        sel=selectors(r.prelude)
        if not sel:continue
        decl=[]
        for d in css.parse_declaration_list(r.content,skip_comments=True,skip_whitespace=True):
            if d.type!='declaration':continue
            name=d.lower_name
            if not (name.startswith(('background','border','outline','text-decoration','--')) or name in ('color','fill','stroke','box-shadow','text-shadow','filter','accent-color','caret-color')):continue
            old=css.serialize(d.value);new=''.join(convert(t,name in ('color','fill','stroke','caret-color')) for t in d.value)
            # Keep all color-related declarations (including unchanged ones) in source cascade order.
            if name.startswith('--') and old==new:continue
            decl.append(d.name+':'+new+(' !important' if d.important else '')+';')
        if decl:output.append(sel+'{'+''.join(decl)+'}')
    return '\n'.join(output)

def generate(base, sources, output):
    body='/* Generated SILO Heritage Forest v1.0.0; original UI structure and other themes unchanged. */\n'
    for f in sources:
        body+='/* '+f+' */\n'+render(css.parse_stylesheet((base/f).read_text(),skip_comments=True,skip_whitespace=True))+'\n'
    (base/output).write_text(body)

if __name__=='__main__':
    public=ROOT/'assets/css';desk=ROOT/'desk/static'
    generate(public,['main.css','audio.css','connect.css','static-panels.css','experience.css'],'heritage-forest-components.css')
    generate(public,['space.css'],'heritage-forest-space.css')
    generate(public,['toolkit-experiences.css','retro.css'],'heritage-forest-kit.css')
    generate(desk,['desk.css'],'heritage-forest-components.css')
