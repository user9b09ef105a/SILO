import io
import json
import tempfile
import unittest
from pathlib import Path
from profile_editor import read_profile, save_profile

class Upload(io.BytesIO):
    def __init__(self, name, data):
        super().__init__(data); self.name=name; self.size=len(data)

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.repo=Path(self.temp.name); (self.repo/'_data').mkdir()
        (self.repo/'_data/profile.json').write_text(json.dumps({'name':'silo','about_en':'original','extra':'keep','links':{}}))
    def test_seo_fields(self):
        p=save_profile(self.repo,{'seo_title_en':'SILO Knowledge','google_verification':'abc_123','bing_verification':'ABC123'}, {},1024)
        self.assertEqual(p['google_verification'],'abc_123')
        with self.assertRaises(ValueError):
            save_profile(self.repo,{'google_verification':'<meta>'}, {},1024)
    def test_roundtrip(self):
        p=save_profile(self.repo, {'about_en':'# Hello','about_fa':'سلام','bio_en':'Short bio','handle':'silo9','links':{'GitHub':'https://github.com/example'}}, {'resume_en':Upload('cv.pdf',b'%PDF-1.7\nexample')}, 1024)
        self.assertEqual(p,read_profile(self.repo)); self.assertEqual(p['handle'],'silo9'); self.assertEqual(p['bio_en'],'Short bio'); self.assertEqual(p['extra'],'keep'); self.assertTrue((self.repo/p['resume_en'].lstrip('/')).is_file())
    def test_reject_unsafe(self):
        for values in ({'links':{'bad':'javascript:alert(1)'}},{'avatar':'/assets/../secret'},{'contact':'bad?subject=spam'}):
            with self.assertRaises(ValueError): save_profile(self.repo,values,{},1024)
        self.assertEqual(read_profile(self.repo)['about_en'],'original')
    def test_reject_invalid_upload(self):
        with self.assertRaises(ValueError): save_profile(self.repo,{'about_en':'changed'},{'resume_en':Upload('bad.pdf',b'not pdf')},1024)
        self.assertEqual(read_profile(self.repo)['about_en'],'original')
    def test_shared_contact_header(self):
        data=save_profile(self.repo,{'contact':'silo@example.com','telegram_handle':'@silo_test','discord_handle':'silo.test','discord_url':'https://discord.gg/Example','about_header_mode':'show','contact_email_mode':'hide'}, {'about_header':Upload('header.png',b'\x89PNG\r\n\x1a\nexample')},1024)
        self.assertEqual(data['telegram_handle'],'silo_test')
        self.assertEqual(data['contact_email_mode'],'hide')
        self.assertTrue((self.repo/data['about_header'].lstrip('/')).exists())
        for fields in ({'telegram_handle':'https://bad.example'},{'discord_url':'https://discord.gg.evil.example/a'},{'discord_handle':'bad name'},{'contact_telegram_mode':'invalid'}):
            with self.assertRaises(ValueError):save_profile(self.repo,fields,{},1024)
    def test_clear(self):
        save_profile(self.repo,{}, {'resume_en':Upload('cv.pdf',b'%PDF-1.7')},1024)
        self.assertEqual(save_profile(self.repo,{'resume_en':''},{},1024)['resume_en'],'')
    def test_appearance_roundtrip(self):
        p=save_profile(self.repo,{'home_title_en':'New title','home_title_fa':'','home_hero_mode':'hide','site_logo':'__default__'}, {'home_art':Upload('art.png',b'\x89PNG\r\n\x1a\nexample')},1024)
        self.assertEqual(p['home_title_en'],'New title'); self.assertEqual(p['home_title_fa'],''); self.assertEqual(p['home_hero_mode'],'hide'); self.assertTrue((self.repo/p['home_art'].lstrip('/')).is_file())
        p=save_profile(self.repo,{'home_art':'','home_hero_mode':'__default__'}, {},1024)
        self.assertEqual(p['home_art'],''); self.assertEqual(p['home_hero_mode'],'__default__'); self.assertEqual(p['about_en'],'original')
    def test_manifesto_roundtrip(self):
        fields={'home_statement_code':'FDEI','home_statement_en':'New statement','home_statement_fa':'رمزگشایی','home_statement_closing_en':'All in one','home_statement_note_en':'','home_statement_mode':'hide'}
        result=save_profile(self.repo,fields,{},1024)
        for k,v in fields.items(): self.assertEqual(result[k],v)
        with self.assertRaises(ValueError): save_profile(self.repo,{'home_statement_mode':'invalid'},{},1024)
        self.assertEqual(read_profile(self.repo)['home_statement_mode'],'hide')
    def test_brand_selection(self):
        for key, name in [('home_art','silo-banner.webp'),('site_logo','silo-profile.webp'),('social_card','silo-social-card.jpg')]:
            asset=self.repo/'assets/brand'/name
            asset.parent.mkdir(parents=True,exist_ok=True); asset.write_bytes(b'fixture')
            rel='/assets/brand/'+name
            self.assertEqual(save_profile(self.repo,{key:rel},{},1024)[key],rel)
            self.assertEqual(save_profile(self.repo,{key:'__default__'},{},1024)[key],'__default__')
            result=save_profile(self.repo,{}, {key:Upload('custom.png',b'\x89PNG\r\n\x1a\nexample')},1024)
            self.assertTrue((self.repo/result[key].lstrip('/')).exists())
        with self.assertRaises(ValueError): save_profile(self.repo,{'social_card':'javascript:alert(1)'},{},1024)
    def test_invalid_appearance(self):
        for values in ({'home_hero_mode':'invalid'},{'site_logo':'javascript:alert(1)'},{'home_art':'/assets/../bad'}):
            with self.assertRaises(ValueError): save_profile(self.repo,values,{},1024)
    def test_readme_images(self):
        svg=b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10" fill="blue"/></svg>'
        save_profile(self.repo,{'about_en':'# Test'},{'readme_assets':[Upload('identity-9.svg',svg),Upload('banner.png',b'\x89PNG\r\n\x1a\nexample')]},1024)
        self.assertEqual((self.repo/'assets/media/profile/readme/identity-9.svg').read_bytes(),svg)
        self.assertTrue((self.repo/'assets/media/profile/readme/banner.png').is_file())
    def test_readme_svg_rejects_active_content(self):
        for svg in (b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>'):
            with self.assertRaises(ValueError): save_profile(self.repo,{}, {'readme_assets':[Upload('bad.svg',svg)]},1024)
        self.assertFalse((self.repo/'assets/media/profile/readme/bad.svg').exists())
    def test_professional_profile_roundtrip(self):
        pair=lambda en,fa='':{'en':en,'fa':fa}
        professional={'enabled':True,'name':pair('Professional Profile','نمایه حرفه‌ای'),'sections':[{'title':pair('Experience'),'visible':True,'layout':'cards','columns':[pair('Role'),pair('Impact')],'rows':[{'visible':True,'cells':[pair('Engineer'),pair('Designed systems')]},{'visible':False,'cells':[pair('Hidden'),pair('Private-looking but public data')]}]}]}
        saved=save_profile(self.repo,{'professional':professional},{},1024)
        self.assertEqual(saved['professional'],professional)
        self.assertEqual(save_profile(self.repo,{'bio_en':'Changed'},{},1024)['professional'],professional)
        professional['sections'][0]['columns'].append(pair('New field'))
        with self.assertRaises(ValueError):save_profile(self.repo,{'professional':professional},{},1024)
        self.assertEqual(read_profile(self.repo)['professional'],saved['professional'])
    def test_professional_profile_limits(self):
        from professional_profile import validate
        base={'enabled':True,'name':{'en':'Profile','fa':''},'sections':[]}
        self.assertEqual(validate(base),base)
        for bad in [dict(base,enabled='true'),dict(base,name={'en':'','fa':''}),dict(base,sections=[{}]),dict(base,extra='x')]:
            with self.assertRaises(ValueError):validate(bad)
    def test_signature_roundtrip(self):
        saved=save_profile(self.repo, {'signature_name':'Example Name','signature_name_mode':'show','signature_handle':'user9','signature_code':'FDE(HCPU)','signature_line1_en':'Hunting knowledge'}, {'signature_avatar':Upload('portrait.png',b'\x89PNG\r\n\x1a\nexample')},1024)
        self.assertEqual(saved['signature_name'],'Example Name')
        self.assertTrue((self.repo/saved['signature_avatar'].lstrip('/')).is_file())
        self.assertNotIn('avatar',saved)
        cleared=save_profile(self.repo,{'signature_name':'','signature_name_mode':'hide','signature_avatar':''},{},1024)
        self.assertEqual(cleared['signature_avatar'],'')
        self.assertEqual(cleared['signature_name'],'')
    def test_signature_brand_visibility(self):
        self.assertEqual(save_profile(self.repo, {"signature_brand_mode":"hide"}, {}, 1024)["signature_brand_mode"], "hide")
        with self.assertRaises(ValueError):
            save_profile(self.repo, {"signature_brand_mode":"invalid"}, {}, 1024)
    def test_signature_validation(self):
        for fields in ({'signature_name_mode':'invalid'},{'signature_handle':'bad name'},{'signature_avatar':'javascript:alert(1)'},{'signature_line1_en':'x'*241}):
            with self.assertRaises(ValueError):save_profile(self.repo,fields,{},1024)
    def test_signature_quote_controls(self):
        values={'signature_quote_en':'Live with goodness.','signature_quote_fa':'نیکی','signature_quote_author':'user9','signature_quote_mode':'hide','signature_quote_author_mode':'hide','signature_avatar_mode':'hide','signature_content_mode':'hide','signature_discord_mode':'hide'}
        saved=save_profile(self.repo,values,{},1024)
        for k,v in values.items(): self.assertEqual(saved[k],v)
        saved=save_profile(self.repo,{'signature_quote_en':'','signature_quote_mode':'show'}, {},1024)
        self.assertEqual(saved['signature_quote_en'],'')
        self.assertEqual(saved['signature_discord_mode'],'hide')
        for bad in ({'signature_quote_mode':'invalid'},{'signature_quote_en':'x'*2001},{'signature_content_mode':'invalid'}):
            with self.assertRaises(ValueError): save_profile(self.repo,bad,{},1024)
class ThemeArtworkTests(unittest.TestCase):
    setUp = ProfileTests.setUp
    def test_theme_artwork_roundtrip_and_remove(self):
        image = b'\x89PNG\r\n\x1a\nexample'
        data = save_profile(self.repo, {'theme_default':'silo-heritage-forest','theme_forest_home_mode':'custom','theme_light_home_mode':'hide'}, {'theme_forest_home_image':Upload('forest.png',image)},1024)
        asset = data['theme_forest_home_image']
        self.assertTrue((self.repo/asset.lstrip('/')).is_file())
        self.assertEqual(data['theme_light_home_mode'],'hide')
        self.assertEqual(save_profile(self.repo,{'theme_forest_home_mode':'hide'},{},1024)['theme_forest_home_image'],asset)
        data = save_profile(self.repo,{'theme_forest_home_mode':'remove'},{},1024)
        self.assertEqual(data['theme_forest_home_image'],'')
        self.assertTrue((self.repo/asset.lstrip('/')).is_file())
        self.assertEqual(data['extra'],'keep')
    def test_invalid_theme_options(self):
        for values in [{'theme_default':'unknown'}, {'theme_forest_home_mode':'invalid'}, {'theme_forest_home_mode':'custom'}, {'theme_light_content':'invalid'}]:
            with self.assertRaises(ValueError): save_profile(self.repo,values,{},1024)

    def test_editable_theme_names(self):
        result=save_profile(self.repo,{'theme_forest_name':'Forest','theme_ocean_name':'Deep Ocean','theme_light_name':'Mist'},{},1024)
        self.assertEqual(result['theme_forest_name'],'Forest')
        self.assertEqual(result['theme_ocean_name'],'Deep Ocean')
        for name in ('','x'*49,'bad\nname'):
            with self.assertRaises(ValueError):save_profile(self.repo,{'theme_forest_name':name},{},1024)

if __name__=='__main__': unittest.main()
