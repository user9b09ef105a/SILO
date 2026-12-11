# Exercise the real Jekyll parser and renderer on a disposable copy.
require 'jekyll'
require 'tmpdir'
require 'fileutils'
require 'json'
require 'nokogiri'
root = File.expand_path('..', __dir__)
Dir.mktmpdir('silo-site-test-') do |tmp|
  source = File.join(tmp, 'source')
  FileUtils.mkdir_p(source)
  %w[_config.yml _layouts _includes _plugins _data index.md brand.html out-of-the-box.html about.md cooperate.md requests.md intelligence-chat.md terminal.md space.md sitemap.xml library.md projects.md archive.md topics.md domains.md notes.md search.md search.json klaus-index.json second-brain.md utilities.md graph.json public-access.json release.json silo.version.json LICENSE NOTICE THIRD_PARTY_NOTICES.md licensing].each do |name|
    FileUtils.cp_r(File.join(root, name), source) if File.exist?(File.join(root, name))
  end
  # Keep the fixture small: do not copy the owner's media, posts or drafts.
  FileUtils.mkdir_p(File.join(source,'assets'))
  %w[brand css js favicon.svg].each { |name| FileUtils.cp_r(File.join(root,'assets',name),File.join(source,'assets')) }
  FileUtils.cp(File.join(root,'scripts/defaults/profile.json'), File.join(source,'_data/profile.json'))
  FileUtils.cp(File.join(root,'scripts/defaults/public_access.json'), File.join(source,'_data/public_access.json'))
  FileUtils.mkdir_p(File.join(source,'assets/media/space'))
  FileUtils.cp(File.join(root,'assets/js/space-defaults.json'), File.join(source,'assets/media/space/catalog.json'))
  space_file = File.join(source,'assets/media/space/catalog.json')
  space = JSON.parse(File.read(space_file))
  space['posts'] = [{'id'=>'seo-fixture','channel'=>'statements','kind'=>'statement','title'=>'Search fixture','body'=>'Discoverable statement.','lang'=>'en','tags'=>[],'date'=>'2020-01-01T00:00:00Z','pinned'=>false,'media'=>[],'url'=>'','link_title'=>'','link_description'=>''}]
  space['channels'].find{|c| c['id']=='notes'}['visible']=false
  space['posts'] << space['posts'].first.merge('id'=>'hidden-fixture','channel'=>'notes','kind'=>'text')
  File.write(space_file,JSON.generate(space))
  FileUtils.mkdir_p(File.join(source, '_posts'))
  File.write(File.join(source,'_posts','2020-01-01-graph-fixture.md'), "---\nlayout: post\ntitle: Graph fixture\nlang: en\ndomain: software\nnature: analysis\nkind: post\nmedia_type: text\ncontent_id: graph-fixture\ntags: [architecture]\n---\nFixture text.\n")
  FileUtils.mkdir_p(File.join(source,'_drafts'))
  File.write(File.join(source,'_drafts','graph-draft.md'), "---\nlayout: post\ntitle: Graph private draft\nlang: en\n---\nDraft only.\n")
  file = File.join(source, '_data/profile.json')
  profile = JSON.parse(File.read(file))
  File.write(File.join(source, '_data/legal.json'), JSON.generate({'founder'=>'Fixture Founder','copyright_holder'=>'Fixture Holder','year'=>2026}))
  profile['links'] = {'Discord'=>'https://discord.gg/example', 'GitHub'=>'https://github.com/example', 'LinkedIn'=>'https://linkedin.com/in/example'}
  profile['contact'] = 'fixture@example.com'
  # Old data packs must not resurrect the removed statement fields.
  profile['signature_line1_en'] = 'Hunting knowledge'
  profile['signature_line2_en'] = 'Simplifying complexity'
  profile['signature_code'] = 'FDE(HCPU)'
  profile['signature_quote_en'] = 'Legacy quote must not render'
  profile['signature_quote_mode'] = 'show'
  profile['signature_name'] = 'Fixture real name'
  profile['signature_name_mode'] = 'show'
  profile['signature_avatar'] = '/assets/brand/silo-profile.webp'
  profile['telegram_handle'] = 'fixture_silo'
  profile['discord_handle'] = 'fixture.silo'
  profile['discord_url'] = 'https://discord.gg/example'
  profile['about_header'] = '/assets/brand/silo-banner.webp'
  profile['statement_en'] = 'Legacy homepage statement must not render'
  profile['statement_fa'] = 'Legacy homepage statement FA must not render'
  profile['home_title_en'] = 'Legacy homepage title must not render'
  profile['home_signature_mode'] = 'show'
  profile['theme_default'] = 'silo-heritage-forest'
  profile['theme_forest_name'] = 'Forest custom'
  profile['theme_ocean_name'] = 'Ocean custom'
  profile['theme_forest_home_mode'] = 'custom'
  profile['theme_forest_home_image'] = '/assets/brand/themes/forest/silo-banner.webp'
  profile['theme_light_logo_mode'] = 'hide'
  profile['home_art'] = '/assets/brand/silo-banner.webp'
  profile['site_logo'] = '/assets/brand/silo-profile.webp'
  profile['social_card'] = '/assets/brand/silo-social-card.jpg'
  profile['about_links_mode'] = 'show'
  profile['about_identity_mode'] = 'show'
  profile['about_readme_mode'] = 'show'
  profile['about_en'] = "<div align=\"center\">\n\n# SILO regression\n\n**Working**\n\n</div>"
  pair = ->(en, fa='') { {'en'=>en,'fa'=>fa} }
  profile['professional'] = {'enabled'=>true,'name'=>pair.call('Professional Profile','نمایه حرفه‌ای'),'sections'=>[
    {'title'=>pair.call('Experience'),'visible'=>true,'layout'=>'cards','columns'=>[pair.call('Role'),pair.call('Impact')],'rows'=>[
      {'visible'=>true,'cells'=>[pair.call('Fixture engineer'),pair.call('<script>unsafe fixture</script>')]},
      {'visible'=>false,'cells'=>[pair.call('Hidden professional fixture'),pair.call('Not rendered')]}]},
    {'title'=>pair.call('Technology stack'),'visible'=>true,'layout'=>'table','columns'=>[pair.call('Domain'),pair.call('Tools')],'rows'=>[{'visible'=>true,'cells'=>[pair.call('Systems'),pair.call('Linux')]}]}
  ]}
  File.write(file, JSON.generate(profile))
  music = File.join(source,'assets/media/soundtrack')
  FileUtils.rm_rf(music)
  FileUtils.mkdir_p(music)
  6.times { |i| File.binwrite(File.join(music,"track-#{i}.mp3"), 'ID3 fixture only') }
  dest = File.join(tmp, 'site')
  site = Jekyll::Site.new(Jekyll.configuration({'source'=>source,'destination'=>dest,'config'=>File.join(source,'_config.yml'),'url'=>'https://example.org','baseurl'=>'/SILO','silo_commit'=>'a'*40,'silo_tree'=>'b'*40,'disable_disk_cache'=>true,'strict_front_matter'=>true}))
  site.process
  entry = Nokogiri::HTML(File.read(File.join(dest,'space/entry/seo-fixture/index.html')))
  abort 'SEO entry content missing' unless entry.text.include?('Discoverable statement.')
  abort 'SEO canonical mismatch' unless entry.at_css('link[rel=canonical]')['href']=='https://example.org/SILO/space/entry/seo-fixture/'
  abort 'SEO hidden entry leaked' if File.exist?(File.join(dest,'space/entry/hidden-fixture/index.html'))
  sitemap = File.read(File.join(dest,'sitemap.xml'))
  abort 'SEO sitemap missing entry' unless sitemap.include?('https://example.org/SILO/space/entry/seo-fixture/')
  abort 'SEO hidden entry in sitemap' if sitemap.include?('hidden-fixture')
  abort 'SEO crawlable index missing' unless Nokogiri::HTML(File.read(File.join(dest,'space/index.html'))).at_css('a[data-entry-id="seo-fixture"]')
  JSON.parse(entry.at_css('script[type="application/ld+json"]').text)
  abort 'SEO audit failed' unless system(RbConfig.ruby, File.join(root,'scripts/audit-seo.rb'), dest, '/SILO')

  klaus = JSON.parse(File.read(File.join(dest,'klaus-index.json')))
  klaus_page = Nokogiri::HTML(File.read(File.join(dest,'intelligence-chat/index.html')))
  requests_page = Nokogiri::HTML(File.read(File.join(dest,'requests/index.html')))
  abort 'Klaus switch missing' unless requests_page.at_css('a[data-klaus-link][href="/SILO/intelligence-chat/"]') && klaus_page.at_css('a[href="/SILO/requests/"]')
  abort 'Klaus visual assets missing' unless klaus_page.at_css('.panel-art img[src="/SILO/assets/brand/panel-ask-cube.png"]') && klaus_page.at_css('#silo-klaus[data-avatar="/SILO/assets/brand/klaus.svg"]')
  abort 'Klaus view indexed' if sitemap.include?('/intelligence-chat/')
  abort 'Klaus view must start gated' unless klaus_page.at_css('[data-klaus-view][hidden]')
  abort 'Klaus duplicated on requests' if requests_page.at_css('#silo-klaus')
  abort 'Klaus index disabled' unless klaus['enabled']
  abort 'Klaus knowledge missing' unless klaus['entries'].any?{|e| e['title']=='Graph fixture'}
  abort 'Klaus Space missing' unless klaus['entries'].any?{|e| e['url'].include?('seo-fixture')}
  abort 'Klaus private content leaked' if klaus['entries'].any?{|e| e['url'].include?('hidden-fixture') || e['title'].include?('private draft')}
  marker = JSON.parse(File.read(File.join(dest,'release.json')))
  abort 'Release identity mismatch' unless marker['revision']=='a'*40 && marker['tree']=='b'*40 && marker['release']==JSON.parse(File.read(File.join(source,'silo.version.json')))['version']
  doc = Nokogiri::HTML(File.read(File.join(dest,'about/index.html')))
  abort 'Professional tab missing' unless doc.at_css('a[href="#professional-profile"]') && doc.at_css('#profile-overview-content')
  professional_doc = doc.at_css('#professional-profile')
  abort 'Professional entry missing' unless professional_doc.at_css('.professional-public-entry h3').text.include?('Fixture engineer')
  abort 'Professional field heading missing' unless professional_doc.at_css('.professional-public-entry dt').text.include?('Impact')
  abort 'Professional table missing' unless professional_doc.at_css('table tbody td').text.include?('Systems')
  abort 'Professional escaping failed' if professional_doc.at_css('script') || !professional_doc.text.include?('<script>unsafe fixture</script>')
  abort 'Hidden professional entry rendered' if professional_doc.text.include?('Hidden professional fixture')
  abort 'Social link rendering failed' unless doc.css('.connect-card').any? { |a| a['href']=='https://discord.gg/example' && a.text.include?('Discord') }
  abort 'Social icon rendering failed' unless doc.css('.profile-details svg.profile-social-icon').size == 2 && doc.css('.connect-card svg.profile-social-icon').size == 2
  abort 'README rendering failed' unless doc.css('.profile-markdown h1').any? { |h| h.text=='SILO regression' }
  %w[index.html library/index.html archive/index.html second-brain/index.html utilities/index.html graph.json public-access.json].each { |name| abort "Missing output: #{name}" unless File.file?(File.join(dest,name)) }
  %w[account community].each { |slug| abort "Removed route emitted: #{slug}" if File.exist?(File.join(dest,slug,'index.html')) }
  abort 'About header missing' unless doc.at_css('.connect-profile-header img')['src'] == '/SILO/assets/brand/silo-banner.webp'
  [doc, *%w[cooperate requests].map { |slug| Nokogiri::HTML(File.read(File.join(dest,slug,'index.html'))) }].each do |page|
    abort 'Shared contacts missing' unless page.css('[data-contact-kind]').map { |a| a['data-contact-kind'] } == %w[email telegram discord]
  end
  collaboration = Nokogiri::HTML(File.read(File.join(dest,'cooperate/index.html')))
  abort 'Collaboration copy still visible' if collaboration.at_css('.panel-intro-copy')
  abort 'Collaboration banner missing' unless collaboration.at_css('.panel-art img')
  abort 'Proposal schema missing' unless JSON.parse(collaboration.at_css('[data-form-schema]')['data-form-schema']).any?{|f| f['type']=='select'}
  terminal = Nokogiri::HTML(File.read(File.join(dest,'terminal/index.html')))
  abort 'Terminal intro missing' unless terminal.at_css('.panel-intro-copy')
  abort 'Terminal banner missing' unless terminal.at_css('[data-panel-intro=terminal][data-default-banner="/SILO/assets/brand/panel-terminal.svg"]')
  graph_page = Nokogiri::HTML(File.read(File.join(dest,'second-brain/index.html')))
  abort 'Graph duplicate heading present' if graph_page.at_css('.page-header')
  abort 'Graph banner missing' unless graph_page.at_css('[data-panel-intro=graph]')
  %w[space terminal intelligence-chat].each do |slug|
    abort "Duplicate page heading: #{slug}" if Nokogiri::HTML(File.read(File.join(dest,slug,'index.html'))).at_css('.page-header')
  end
  %w[library topics domains archive projects notes].each do |slug|
    abort "Duplicate library heading: #{slug}" if Nokogiri::HTML(File.read(File.join(dest,slug,'index.html'))).at_css('.library-header')
  end
  abort 'Space missing' unless Nokogiri::HTML(File.read(File.join(dest,'space/index.html'))).at_css('#silo-space')
  abort 'Space catalog missing' unless File.file?(File.join(dest,'assets/media/space/catalog.json'))
  abort 'Terminal missing' unless Nokogiri::HTML(File.read(File.join(dest,'terminal/index.html'))).at_css('#silo-terminal')
  home = Nokogiri::HTML(File.read(File.join(dest,'index.html')))
  abort 'Homepage promotional copy present' if home.at_css('.silo-hero .statement, .silo-hero-copy, .silo-sigil-stage') || home.text.include?('Legacy homepage statement') || home.text.include?('Legacy homepage title')
  abort 'Homepage statement missing or duplicated' unless home.css('.silo-home-hero .silo-manifesto').size == 1 && home.at_css('.silo-manifesto [lang="en"] .manifesto-words')&.text == 'Fetch · Decode · Execute · Impact' && home.at_css('.silo-manifesto [lang="fa"] .manifesto-words')&.text == 'دریافت · رمزگشایی · اجرا · اثرگذاری'
  abort 'Incorrect homepage acronym' unless home.css('.silo-manifesto .manifesto-code').map(&:text) == ['FDEI','FDEI']
  abort 'Default homepage note unexpectedly rendered' if home.at_css('.silo-manifesto .manifesto-note')
  abort 'Homepage closing changed' unless home.at_css('.silo-manifesto [lang="en"] .manifesto-closing')&.text == 'All in one — GYHN.' && home.at_css('.silo-manifesto [lang="fa"] .manifesto-closing')&.text == 'همه در یک — GYHN.'
  abort 'Homepage navigation missing' unless home.css('.silo-home-hero .hero-actions a').size == 2 && home.css('.silo-home-browse .discover-card').size == 4
  abort 'Homepage brand heading missing' unless home.at_css('.silo-home-hero h1')&.text == 'SILO'
  theme_cfg = JSON.parse(home.at_css('#silo-theme-artwork-config').text)
  abort 'Theme config missing or malformed' unless theme_cfg.dig('forest','slots','home','mode') == 'custom' && theme_cfg.dig('light','slots','logo','mode') == 'hide'
  abort 'Editable theme labels missing' unless home.css('[data-theme-switch="silo-heritage-forest"]').all? { |b| b['title'] == 'Forest custom' } && home.css('[data-theme-switch=ocean]').all? { |b| b['title'] == 'Ocean custom' }
  abort 'Theme artwork tag missing' unless home.at_css('[data-theme-artwork=home]') && home.at_css('[data-theme-artwork=logo]')
  abort 'Theme runtime missing' unless home.at_css('script[src="/SILO/assets/js/theme-artwork.js"]')
  abort 'Home banner missing' unless home.at_css('.silo-hero-art img')['src'] == '/SILO/assets/brand/silo-banner.webp'
  abort 'Brand banner preview missing' unless home.at_css('.silo-hero-art a[data-brand-preview] img')['src'] == '/SILO/assets/brand/silo-banner.webp' && home.at_css('.silo-hero-art a[data-brand-preview]')['href'] == '/SILO/assets/brand/silo-brand-master.png'
  abort 'Duplicate brand overlay' unless home.css('.silo-hero-art img').size == 1
  abort 'Brand original missing' unless home.at_css('dialog#silo-brand-dialog a.silo-brand-original')['href'] == '/SILO/assets/brand/silo-brand-master.png'
  abort 'Master preview dimensions wrong' unless home.at_css('dialog#silo-brand-dialog img')['width'] == '1254'
  abort 'Apple icon missing' unless home.at_css('link[rel="apple-touch-icon"]')['href'] == '/SILO/assets/brand/silo-icon-180.png'
  abort 'Brand dialog missing' unless home.at_css('dialog#silo-brand-dialog img')['src'] == '/SILO/assets/brand/silo-brand-master.webp'
  abort 'Brand home controls missing' unless home.css('a[data-brand-home]').size == 3
  abort 'Brand preview script missing' unless home.at_css('script[src="/SILO/assets/js/brand-preview.js"]')
  abort 'Master brand file missing' unless File.file?(File.join(dest,'assets/brand/silo-brand-master.webp'))
  abort 'Favicon missing' unless home.at_css('link[rel="icon"]')['href'] == '/SILO/assets/brand/favicon.ico'
  abort 'Social card missing' unless home.at_css('meta[property="og:image"]')['content'].end_with?('/SILO/assets/brand/silo-social-card.jpg')
  [home,doc].each do |page|
    abort 'Global audio player missing' unless page.at_css('[data-silo-audio]')
    opts = page.css('[data-silo-audio] option[data-track]')
    abort 'Soundtrack order or cap failed' unless opts.map { |o| o['value'] } == (0...5).map { |i| "/SILO/assets/media/soundtrack/track-#{i}.mp3" }
  end
  # These two workspaces intentionally omit the redundant page header.
  kit_page = Nokogiri::HTML(File.read(File.join(dest,'utilities/index.html')))
  abort 'Kit duplicate heading present' if kit_page.at_css('.page-header')
  abort 'Kit banner missing' unless kit_page.at_css('[data-panel-intro=utilities][data-default-banner="/SILO/assets/brand/panel-utilities-concept.webp"]')
  abort 'Kit workspace missing' unless kit_page.at_css('#silo-utilities')
  abort 'Questions duplicate heading present' if requests_page.at_css('.page-header')
  abort 'Questions banner missing' unless requests_page.at_css('[data-panel-intro=solutions][data-default-banner="/SILO/assets/brand/panel-questions-v2.webp"]')
  abort 'Questions form missing' unless requests_page.at_css('[data-connect-form=request]')
  space_page = Nokogiri::HTML(File.read(File.join(dest,'space/index.html')))
  abort 'Space PNG banner missing' unless space_page.at_css('[data-panel-intro=space][data-default-banner="/SILO/assets/brand/panel-space.png"]')
  png = File.join(dest,'assets/brand/panel-space.png')
  abort 'Space banner is not PNG' unless File.file?(png) && File.binread(png,8) == "\x89PNG\r\n\x1a\n".b
  expected_nav = %w[/SILO/library/ /SILO/space/ /SILO/about/ /SILO/cooperate/ /SILO/requests/ /SILO/utilities/ /SILO/terminal/]
  {'.dock-nav > a'=>expected_nav,'.adaptive-nav-links > a'=>expected_nav,'.mobile-menu-nav > a'=>['/SILO/out-of-the-box/','/SILO/']+expected_nav}.each do |selector,expected|
    abort "Incorrect navigation: #{selector}" unless home.css(selector).map { |a| a['href'] } == expected
  end
  abort 'Signature navigation missing' unless home.css('a.signature-link[href="/SILO/out-of-the-box/"]').size == 3
  signature = Nokogiri::HTML(File.read(File.join(dest,'out-of-the-box/index.html')))
  abort 'Signature identity missing' unless signature.at_css('.signature-identity h1')&.text == 'user9'
  abort 'Removed signature statements rendered' if signature.at_css('.signature-statement, .signature-code') || signature.text.include?('Hunting knowledge') || signature.text.include?('Simplifying complexity') || signature.text.include?('FDE(HCPU)')
  abort 'Unexpected personal brand affiliation' if signature.at_css('.signature-brand')
  brand = Nokogiri::HTML(File.read(File.join(dest,'brand/index.html')))
  abort 'Brand page text mismatch' unless brand.at_css('body').text.strip == 'SILO by user9b09ef105a.'
  abort 'Brand artwork mismatch' unless brand.css('body img').size == 1 && brand.at_css('body img')['src'] == '/SILO/assets/brand/silo-brand-master.png'
  abort 'Brand page has extra elements' unless brand.css('body *').map(&:name) == %w[main img p]
  abort 'Brand page indexable' unless brand.at_css('meta[name=robots]')['content'].include?('noindex')
  abort 'Brand page in sitemap' if File.read(File.join(dest,'sitemap.xml')).include?('/brand/</loc>')
  Dir.glob(File.join(dest,'**','*.html')).each do |html|
    page = Nokogiri::HTML(File.read(html))
    abort "Brand page linked: #{html}" if page.css('a[href]').any? { |a| a['href'].to_s.match?(%r{/brand/?(?:[?#].*)?$}) }
  end
  abort 'Obsolete page rendered' if File.exist?(File.join(dest,'ecosystem/index.html'))
  %w[licensing/TRADEMARKS.html assets/brand/provenance.json].each { |name| abort "Unexpected public route: #{name}" if File.exist?(File.join(dest,name)) }
  abort 'Signature real name missing' unless signature.at_css('.signature-real-name')&.text == 'Fixture real name'
  abort 'Signature portrait missing' unless signature.at_css('.signature-portrait')['href'] == '/SILO/assets/brand/silo-profile.webp'
  abort 'Signature contact heading missing' unless signature.at_css('.signature-contact h2').text.include?('Straight to the point')
  abort 'Signature contact links missing' unless %w[https://discord.gg/example https://t.me/fixture_silo mailto:fixture@example.com].all? { |href| signature.css('.signature-channel').any? { |a| a['href']==href } }
  abort 'Legacy signature quote rendered' if signature.at_css('.signature-quote') || signature.text.include?('Legacy quote must not render')
  abort 'Mobile signature placement incorrect' unless home.css('.mobile-menu-nav .signature-menu').size == 1 && home.css('.adaptive-topbar-inner .signature-mobile').empty?
  abort 'Signature label incorrect' unless home.css('a.signature-link').all? { |a| a['title'] == 'Out of the Box' && a['aria-label'] == 'Out of the Box' }
  abort 'Home wordmark missing' unless home.at_css('.dock-wordmark')&.text == 'SILO'
  abort 'Home browser title incorrect' unless home.at_css('title')&.text == 'SILO9'
  abort 'Signature extra content present' if signature.at_css('.site-footer, .silo-audio, .page-header')
  abort 'Signature missing sitemap' unless sitemap.include?('https://example.org/SILO/out-of-the-box/')
  library = Nokogiri::HTML(File.read(File.join(dest,'library/index.html')))
  %w[topics domains projects archive].each do |slug|
    abort "Missing Library section: #{slug}" unless library.css('.nx-section-links a').any? { |a| a['href']=="/SILO/#{slug}/" }
  end
  {'library'=>'second-brain','second-brain'=>'library'}.each do |slug,target|
    panel = Nokogiri::HTML(File.read(File.join(dest,slug,'index.html')))
    abort "Missing workspace switch: #{slug}" unless panel.at_css(".nx-workspace-switch a[href='/SILO/#{target}/']")
  end
  {'graph'=>'second-brain','utilities'=>'utilities','cooperate'=>'cooperate','solutions'=>'requests','terminal'=>'terminal','space'=>'space'}.each do |feature,slug|
    panel = Nokogiri::HTML(File.read(File.join(dest,slug,'index.html')))
    abort "Missing static workspace: #{feature}" unless panel.at_css(".static-wide[data-static-feature='#{feature}']")
  end
  catalog = JSON.parse(File.read(File.join(dest,'graph.json')))
  abort 'Graph catalog fixture missing' unless catalog.any? { |x| x['content_id']=='graph-fixture' && x['tags'].include?('architecture') && x['url'].start_with?('/SILO/') }
  abort 'Graph catalog includes private draft' if catalog.any? { |x| x['title']=='Graph private draft' }
  settings = JSON.parse(File.read(File.join(dest,'public-access.json')))
  abort 'Static settings missing' unless settings['features'].keys.sort == %w[cooperate graph solutions space terminal utilities]
  %w[cube farm retro].each { |k| abort "Missing toolkit setting: #{k}" unless settings['tools'].key?(k) }
  %w[assets/js/experiences.js assets/css/toolkit-experiences.css].each { |name| abort "Missing toolkit asset: #{name}" unless File.file?(File.join(dest,name)) }
  abort 'Retired Kit setting emitted' if %w[converter occasions].any? { |k| settings['tools'].key?(k) || settings.fetch('names',{}).key?(k) }
  abort 'Retired occasion asset emitted' if File.exist?(File.join(dest,'assets/js/occasions.js'))
  abort 'Retired proposal category emitted' if settings['forms']['proposal'].any? { |f| f['id']=='category' && f['options'].any? { |o| o['en'].downcase=='strategy' || o['fa']=='راهبرد' } }
  abort 'Removed Legal page emitted' if File.exist?(File.join(dest,'legal/index.html'))
  abort 'Legal navigation still present' if [home,doc,library].any? { |page| page.css('a').any? { |a| a['href'].to_s.include?('/legal/') } }
  %w[LICENSE NOTICE THIRD_PARTY_NOTICES.md].each do |name|
    abort "Distribution notice missing: #{name}" unless File.binread(File.join(dest,name)) == File.binread(File.join(source,name))
  end
  profile['signature_brand_mode'] = 'show'
  profile['signature_quote_mode'] = 'hide'
  profile['signature_avatar_mode'] = 'hide'
  profile['signature_discord_mode'] = 'hide'
  File.write(file, JSON.generate(profile))
  site.process
  hidden_signature = Nokogiri::HTML(File.read(File.join(dest,'out-of-the-box/index.html')))
  abort 'Hidden SILO affiliation rendered' if hidden_signature.at_css('.signature-brand')
  abort 'Hidden signature elements rendered' if hidden_signature.at_css('.signature-quote, .signature-portrait, a[href="https://discord.gg/example"], .signature-statement, .signature-code')
  abort 'Independent signature visibility failed' unless hidden_signature.at_css('.signature-role') && hidden_signature.at_css('a[href="https://t.me/fixture_silo"]')
  abort 'Production has staging marker' if home.at_css('.silo-staging-notice')
  staging_dest = File.join(tmp, 'staging')
  staging_site = Jekyll::Site.new(Jekyll.configuration({'source'=>source,'destination'=>staging_dest,'config'=>File.join(source,'_config.yml'),'url'=>'https://example.org','baseurl'=>'/SILO-stage','silo_staging'=>true,'disable_disk_cache'=>true,'strict_front_matter'=>true}))
  staging_site.process
  abort 'Staging audit failed' unless system(RbConfig.ruby, File.join(root,'scripts/audit-staging.rb'), staging_dest)
  puts 'SILO site integration regression passed'
end
