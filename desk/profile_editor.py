"""Local-only profile authoring; public data stays in the existing data ownership roots."""
import hashlib
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = ('name','handle','bio_en','bio_fa','organization','location','contact','headline_en','headline_fa','description_en','description_fa','statement_en','statement_fa','about_en','about_fa','portfolio_en','portfolio_fa','resume_en','resume_fa','avatar','banner')
FIELDS += ('home_eyebrow_en', 'home_eyebrow_fa', 'home_title_en', 'home_title_fa', 'home_copy_en', 'home_copy_fa', 'home_library_en', 'home_library_fa', 'home_projects_en', 'home_projects_fa', 'home_discoverEyebrow_en', 'home_discoverEyebrow_fa', 'home_discover_en', 'home_discover_fa', 'home_newest_en', 'home_newest_fa', 'home_newestCopy_en', 'home_newestCopy_fa', 'home_domain_en', 'home_domain_fa', 'home_domainCopy_en', 'home_domainCopy_fa', 'home_type_en', 'home_type_fa', 'home_typeCopy_en', 'home_typeCopy_fa', 'home_search_en', 'home_search_fa', 'home_searchCopy_en', 'home_searchCopy_fa', 'home_featured_en', 'home_featured_fa', 'home_latest_en', 'home_latest_fa', 'home_viewAll_en', 'home_viewAll_fa', 'footer_mark_en', 'footer_mark_fa', 'home_art', 'site_logo', 'home_sigil', 'home_wave_a', 'home_wave_b', 'home_art_alt', 'site_brand', 'home_hero_mode', 'home_discover_mode', 'home_featured_mode', 'home_latest_mode', 'home_actions_mode', 'home_signature_mode', 'footer_mode', 'footer_links_mode', 'about_avatar_mode', 'about_readme_mode', 'about_projects_mode', 'about_portfolio_mode', 'about_links_mode', 'about_cv_mode', 'about_identity_mode')
FIELDS += ('home_statement_code', 'home_statement_en', 'home_statement_fa', 'home_statement_closing_en', 'home_statement_closing_fa', 'home_statement_note_en', 'home_statement_note_fa', 'home_statement_mode')
ASSETS = {'avatar': {'.png','.jpg','.jpeg','.webp','.gif'}, 'banner': {'.png','.jpg','.jpeg','.webp','.gif'}, 'resume_en': {'.pdf'}, 'resume_fa': {'.pdf'}}

FIELDS += ('seo_title_en','google_verification','bing_verification')
FIELDS += ('social_card','telegram_handle','discord_handle','discord_url','about_header','about_header_mode','contact_email_mode','contact_telegram_mode','contact_discord_mode')
ASSETS['about_header']={'.png','.jpg','.jpeg','.webp','.gif'}
ASSETS.update({k: {'.png','.jpg','.jpeg','.webp','.gif'} for k in ('home_art', 'site_logo', 'social_card')})

FIELDS += ('signature_name', 'signature_name_mode', 'signature_handle', 'signature_badge_mode', 'signature_nav_mode', 'signature_avatar', 'signature_role_en', 'signature_role_fa', 'signature_line1_en', 'signature_line1_fa', 'signature_line2_en', 'signature_line2_fa', 'signature_code', 'signature_contact_en', 'signature_contact_fa')
SIGNATURE_MODES = ('signature_brand_mode', 'signature_avatar_mode', 'signature_role_mode', 'signature_line1_mode', 'signature_line2_mode', 'signature_code_mode', 'signature_quote_mode', 'signature_quote_author_mode', 'signature_contact_mode', 'signature_discord_mode', 'signature_telegram_mode', 'signature_email_mode', 'signature_content_mode', 'signature_name_mode', 'signature_badge_mode', 'signature_nav_mode')
FIELDS += ('signature_brand_mode', 'signature_avatar_mode', 'signature_role_mode', 'signature_line1_mode', 'signature_line2_mode', 'signature_code_mode', 'signature_quote_mode', 'signature_quote_author_mode', 'signature_contact_mode', 'signature_discord_mode', 'signature_telegram_mode', 'signature_email_mode', 'signature_content_mode', 'signature_quote_en', 'signature_quote_fa', 'signature_quote_author')
ASSETS['signature_avatar'] = ASSETS['avatar'].copy()

THEME_IDS = ('ocean', 'light', 'forest')
THEME_SLOTS = ('home','logo','about_header','avatar','about_cover','signature','library','klaus','klaus_avatar','cooperate','solutions','graph','space','terminal','utilities')
THEME_ASSETS = tuple(f'theme_{theme}_{slot}_image' for theme in THEME_IDS for slot in THEME_SLOTS)
THEME_MODES = tuple(f'theme_{theme}_{slot}_mode' for theme in THEME_IDS for slot in THEME_SLOTS)
THEME_GLOBALS = tuple(f'theme_{theme}_{kind}' for theme in THEME_IDS for kind in ('artwork','content'))
FIELDS += THEME_ASSETS + THEME_MODES + THEME_GLOBALS + ('theme_default', 'theme_ocean_name', 'theme_light_name', 'theme_forest_name')
ASSETS.update({k: ASSETS['avatar'].copy() for k in THEME_ASSETS})

def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix='.silo-profile-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)

def read_profile(repo):
    return json.loads((repo / '_data/profile.json').read_text(encoding='utf-8-sig'))

def public_url(value):
    if not value: return ''
    parsed = urlsplit(value)
    if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password or any(c.isspace() for c in value):
        raise ValueError('Links must be HTTP(S) URLs without credentials.')
    return value

def asset_url(repo, value):
    if not value: return ''
    if value == '__default__': return value
    if value.startswith('/assets/'):
        if not re.fullmatch(r'/assets/[A-Za-z0-9._/-]+', value) or '..' in value.split('/'):
            raise ValueError('Invalid local asset path.')
        p = (repo / value.lstrip('/')).resolve()
        if not p.is_relative_to((repo / 'assets').resolve()) or not p.is_file(): raise ValueError('Local asset does not exist.')
        return value
    return public_url(value)

def save_profile(repo, values, uploads, limit):
    if not isinstance(values, dict): raise ValueError('Invalid profile.')
    current = read_profile(repo)
    result = dict(current)
    if "professional" in values:
        from professional_profile import validate
        result["professional"] = validate(values["professional"])
    for key in FIELDS:
        if key in values:
            value = values[key]
            if not isinstance(value, str) or len(value) > 250000: raise ValueError('Invalid field: ' + key)
            if key.endswith('_mode') and key in ['home_statement_mode', 'home_hero_mode', 'home_discover_mode', 'home_featured_mode', 'home_latest_mode', 'home_actions_mode', 'home_signature_mode', 'footer_mode', 'footer_links_mode', 'about_avatar_mode', 'about_readme_mode', 'about_projects_mode', 'about_portfolio_mode', 'about_links_mode', 'about_cv_mode', 'about_identity_mode'] and value not in ('__default__','show','hide'): raise ValueError('Invalid visibility: ' + key)
            result[key] = value.strip()
    if result.get('theme_default','ocean') not in ('ocean','light','silo-heritage-forest'):
        raise ValueError('Invalid default theme.')
    for key in ('theme_ocean_name','theme_light_name','theme_forest_name'):
        if key in result and (not 1 <= len(result[key]) <= 48 or any(ord(c)<32 for c in result[key])): raise ValueError('Invalid theme name: '+key)
    for key in THEME_GLOBALS:
        if result.get(key,'show') not in ('show','hide'): raise ValueError('Invalid theme visibility: '+key)
    for key in THEME_MODES:
        mode = result.get(key,'inherit')
        if mode not in ('inherit','original','custom','hide','remove'): raise ValueError('Invalid artwork mode: '+key)
        asset = key[:-5]+'_image'
        if mode == 'remove':
            if asset in uploads: raise ValueError('Cannot upload and remove artwork at the same time.')
            result[asset] = ''
        if mode == 'custom' and not result.get(asset) and asset not in uploads:
            raise ValueError('Custom artwork requires an image: '+key)
    for key in SIGNATURE_MODES:
        if result.get(key,'show') not in ('show','hide','__default__'): raise ValueError('Invalid visibility: '+key)
    for key in FIELDS:
        if key.startswith('signature_') and key != 'signature_avatar' and len(result.get(key,'')) > (2000 if key in ('signature_quote_en','signature_quote_fa') else 240): raise ValueError('Signature field too long: '+key)
    if 'signature_handle' in result and not re.fullmatch(r'[A-Za-z0-9_.-]{1,48}',result['signature_handle']): raise ValueError('Invalid signature username.')
    for key in ('google_verification','bing_verification'):
        if result.get(key) and not re.fullmatch(r'[A-Za-z0-9_-]{1,256}',result[key]): raise ValueError('Enter the verification token only: '+key)
    if len(result.get('seo_title_en','')) > 180: raise ValueError('SEO title is too long.')
    if not result.get('name'): raise ValueError('Name is required.')
    if result.get('contact') and not re.fullmatch(r'[A-Za-z0-9._+~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}', result['contact']): raise ValueError('Enter a plain public email address.')
    telegram=result.get('telegram_handle','').lstrip('@')
    if telegram and not re.fullmatch(r'[A-Za-z0-9_]{5,32}',telegram): raise ValueError('Enter a Telegram username, not a token or URL.')
    result['telegram_handle']=telegram
    discord=result.get('discord_handle','')
    if discord and not re.fullmatch(r'[A-Za-z0-9_.]{2,32}(?:#[0-9]{4})?',discord): raise ValueError('Enter a Discord username.')
    link=result.get('discord_url','')
    if link and not re.fullmatch(r'https://(?:discord\.com/(?:users|invite)/|discord\.gg/)[A-Za-z0-9_-]+/?',link): raise ValueError('Enter a Discord profile or invite URL.')
    for key in ('about_header_mode','contact_email_mode','contact_telegram_mode','contact_discord_mode'):
        if result.get(key,'show') not in ('show','hide','__default__'): raise ValueError('Invalid visibility: '+key)
    links = values.get('links', current.get('links', {}))
    if not isinstance(links, dict) or len(links) > 40: raise ValueError('Invalid links.')
    result['links'] = {}
    for label, url in links.items():
        if not isinstance(label,str) or not label.strip() or len(label)>80 or not isinstance(url,str): raise ValueError('Invalid link.')
        result['links'][label.strip()] = public_url(url.strip())
    pending = {}
    for key in ASSETS:
        if key in uploads:
            upload = uploads[key]
            suffix = Path(upload.name).suffix.lower()
            if suffix not in ASSETS[key] or upload.size > min(limit, 50*1024*1024): raise ValueError('Unsupported file or size: ' + key)
            data = upload.read(min(limit, 50*1024*1024)+1)
            if not data or len(data)>min(limit,50*1024*1024): raise ValueError('Empty or oversized file.')
            signatures = {'.pdf': data.startswith(b'%PDF-'), '.png': data.startswith(b'\x89PNG\r\n\x1a\n'), '.jpg': data.startswith(b'\xff\xd8\xff'), '.jpeg': data.startswith(b'\xff\xd8\xff'), '.gif': data.startswith((b'GIF87a',b'GIF89a')), '.webp': data.startswith(b'RIFF') and data[8:12]==b'WEBP'}
            if not signatures[suffix]: raise ValueError('File signature does not match extension: ' + key)
            rel = '/assets/media/profile/' + key + '-' + hashlib.sha256(data).hexdigest()[:20] + suffix
            pending[rel] = data
            result[key] = rel
        else:
            if key in result:
                if result[key] == '__default__' and key not in ('home_art','site_logo','social_card'): raise ValueError('Invalid default asset: ' + key)
                result[key] = asset_url(repo, result[key])
    # README uploads retain their filenames so pasted GitHub image references work.
    readme_uploads = uploads.getlist('readme_assets') if hasattr(uploads, 'getlist') else uploads.get('readme_assets', [])
    if len(readme_uploads) > 20: raise ValueError('Upload at most 20 README assets per save.')
    for upload in readme_uploads:
        name = upload.name
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', name) or '..' in name:
            raise ValueError('Use a simple README filename without spaces: ' + name)
        suffix = Path(name).suffix.lower()
        if suffix not in {'.png','.jpg','.jpeg','.gif','.webp','.svg'} or upload.size > min(limit, 50*1024*1024):
            raise ValueError('Unsupported README image: ' + name)
        data = upload.read(min(limit, 50*1024*1024)+1)
        if not data or len(data)>min(limit,50*1024*1024): raise ValueError('Invalid README image size.')
        if suffix == '.svg':
            # SVG is published as a directly accessible file: reject executable or external content.
            if len(data)>2*1024*1024 or b'<!' in data or b'<?' in data.replace(b'<?xml',b'',1): raise ValueError('Unsafe SVG declaration.')
            try: root=ET.fromstring(data)
            except ET.ParseError as exc: raise ValueError('Invalid SVG.') from exc
            allowed_tags=set('svg g path rect circle ellipse line polyline polygon text tspan title desc defs linearGradient radialGradient stop clipPath mask pattern use symbol'.split())
            allowed_attrs=set('id class viewBox width height x y x1 y1 x2 y2 cx cy r rx ry d points fill stroke stroke-width stroke-linecap stroke-linejoin stroke-dasharray stroke-dashoffset stroke-opacity fill-opacity opacity transform font-family font-size font-weight text-anchor dominant-baseline offset stop-color stop-opacity gradientUnits gradientTransform clip-path mask preserveAspectRatio role aria-label version href'.split())
            ns='{http://www.w3.org/2000/svg}'
            if root.tag != ns+'svg': raise ValueError('SVG namespace required.')
            for node in root.iter():
                if not node.tag.startswith(ns) or node.tag[len(ns):] not in allowed_tags: raise ValueError('Unsupported SVG element.')
                for key,val in node.attrib.items():
                    if key not in allowed_attrs or (key=='href' and not re.fullmatch(r'#[A-Za-z0-9_.:-]+',val)) or ('url(' in val.lower() and not re.fullmatch(r'url\(#[A-Za-z0-9_.:-]+\)',val)) or any(x in val.lower() for x in ('javascript:', 'data:', 'http:', 'https:','\\')): raise ValueError('Unsafe SVG attribute: '+key)
        elif not {'.png':data.startswith(b'\x89PNG\r\n\x1a\n'),'.jpg':data.startswith(b'\xff\xd8\xff'),'.jpeg':data.startswith(b'\xff\xd8\xff'),'.gif':data.startswith((b'GIF87a',b'GIF89a')),'.webp':data.startswith(b'RIFF') and data[8:12]==b'WEBP'}[suffix]:
            raise ValueError('README file signature does not match: '+name)
        rel='/assets/media/profile/readme/'+name
        if rel in pending: raise ValueError('Duplicate README filename: '+name)
        pending[rel]=data
    # Validate everything before modifying public paths. Asset writes precede profile reference.
    for rel, data in pending.items():
        path = (repo / rel.lstrip('/')).resolve()
        if not path.is_relative_to((repo / 'assets/media').resolve()): raise ValueError('Unsafe asset destination.')
        atomic_write(path, data)
    atomic_write(repo / '_data/profile.json', (json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    return result
