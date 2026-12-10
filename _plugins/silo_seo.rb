require 'json'
require 'cgi'
require 'uri'
module SiloSEO
  def self.enabled?(data, key)
    return true if key.to_s.empty?
    a = data.fetch('public_access', {})
    f = a.fetch('features', {}).fetch(key, {})
    a['master'] != false && f['enabled'] != false && f.fetch('starts','').to_s.empty? && f.fetch('ends','').to_s.empty?
  end
  def self.visible_posts(catalog)
    cats = catalog.fetch('categories', []).select { |c| c['visible'] == true }.map { |c| c['id'] }
    channels = catalog.fetch('channels', []).select { |c| c['visible'] == true && cats.include?(c['category']) }.map { |c| c['id'] }
    catalog.fetch('posts', []).select { |p| channels.include?(p['channel']) && p['id'].to_s.match?(/\A[a-z0-9][a-z0-9-]{0,63}\z/) }
  end
  def self.safe_link(value)
    v = value.to_s
    return '' if v.match?(/[\s\\\x00-\x1f]/)
    if v.start_with?('/')
      return '' unless v.match?(%r{\A/[A-Za-z0-9/_.,~-]*(?:#[A-Za-z0-9_.~-]+)?\z}) && !v.start_with?('//') && v.split('#').first.split('/').none? { |x| x.start_with?('.', '_') }
      return '' if %w[desk scripts docs vendor silobot relay private-vault approved-vault].include?(v.split('/')[1].to_s.downcase)
      return v
    end
    u = URI.parse(v)
    u.scheme == 'https' && u.host && !u.userinfo ? v : ''
  rescue URI::InvalidURIError
    ''
  end
  class Generator < Jekyll::Generator
    safe true
    priority :low
    def generate(site)
      site.pages.each do |p|
        if p.data['static_feature']
          p.data['seo_noindex'] = !SiloSEO.enabled?(site.data,p.data['static_feature'])
          p.data['sitemap'] = !p.data['seo_noindex']
          if p.data['klaus_view']
            p.data['seo_noindex'] = true
            p.data['sitemap'] = false
          end
        end
        if ['/404.html','/search/'].include?(p.url)
          p.data['seo_noindex'] = true; p.data['sitemap'] = false
        end
      end
      site.posts.docs.each { |p| p.data['seo_noindex'] = true if p.data['sitemap'] == false || p.data['robots'].to_s.downcase.match?(/\b(noindex|none)\b/) || p.data['silo_desk_preview'] == true || p.data['desk_draft'] == true || p.data['draft'] == true || p.relative_path.to_s.sub(%r{\A/},'').start_with?('_drafts/') }
      return unless SiloSEO.enabled?(site.data,'space')
      file = File.join(site.source,'assets/media/space/catalog.json')
      return unless File.file?(file)
      posts = SiloSEO.visible_posts(JSON.parse(File.read(file)))
      site.data['silo_space_index'] = posts.map do |p|
        p = p.dup
        p['url'] = SiloSEO.safe_link(p['url'])
        p['media'] = Array(p['media']).select { |n| n.to_s.match?(/\A[a-f0-9]{32}\.(png|jpe?g|webp|gif|mp4|webm|mp3|ogg|wav|m4a|pdf)\z/) }
        title = p['title'].to_s.strip
        title = p['body'].to_s.gsub(/\s+/, ' ')[0,100] if title.empty?
        title = p['link_title'].to_s.strip if title.to_s.empty?
        title = "Space / #{p['kind']} / #{p['id']}" if title.to_s.empty?
        path = "/space/entry/#{p['id']}/"
        page = Jekyll::PageWithoutAFile.new(site, site.source, path.delete_prefix('/'), 'index.html')
        image = Array(p['media']).find { |n| n.match?(/\A[a-f0-9]{32}\.(png|jpe?g|webp|gif)\z/) }
        page.data.merge!('layout'=>'space-entry','title'=>title,'summary'=>p['body'].to_s.strip.empty? ? p['link_description'].to_s : p['body'].to_s,'lang'=>p['lang']=='fa' ? 'fa' : 'en','space_entry'=>p,'date'=>p['date'],'tags'=>p['tags'],'nav_key'=>'space','nav_parent'=>'space','sitemap'=>true,'permalink'=>path)
        page.data['seo_noindex'] = true if p['body'].to_s.strip.empty? && p['title'].to_s.strip.empty? && p['link_description'].to_s.strip.empty? && p['link_title'].to_s.strip.empty?
        page.data['image'] = '/assets/media/space/'+image if image
        site.pages << page
        {'id'=>p['id'],'title'=>title,'url'=>path,'lang'=>page.data['lang'],'date'=>p['date']}
      end
    end
  end
end

module SiloSEOFilter
  def silo_safe_json(input)
    input.to_s.gsub('<') { '\u003c' }
  end
end
Liquid::Template.register_filter(SiloSEOFilter) if defined?(Liquid)
