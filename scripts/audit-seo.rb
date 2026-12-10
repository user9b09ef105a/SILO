# Verify actual rendered sitemap targets, canonical URLs and indexability.
require 'nokogiri'
require 'uri'
require 'json'
root = File.expand_path(ARGV.fetch(0,'_site'))
base = ARGV.fetch(1,'/SILO').sub(%r{/+$},'')
xml = Nokogiri::XML(File.read(File.join(root,'sitemap.xml'))) { |c| c.strict.nonet }
urls = xml.xpath('//*[local-name()="url"]/*[local-name()="loc"]').map(&:text)
abort 'SEO: empty sitemap' if urls.empty?
abort 'SEO: duplicate sitemap URLs' unless urls.uniq.length == urls.length
origin = nil
urls.each do |url|
  u = URI.parse(url)
  abort "SEO: invalid URL #{url}" unless %w[http https].include?(u.scheme) && u.host && !u.query && !u.fragment
  origin ||= [u.scheme,u.host,u.port]
  abort "SEO: mixed sitemap origins #{url}" unless origin == [u.scheme,u.host,u.port]
  abort "SEO: wrong site base #{url}" unless u.path.start_with?(base+'/')
  rel = URI::DEFAULT_PARSER.unescape(u.path.delete_prefix(base+'/'))
  target = if rel.empty?
    'index.html'
  elsif rel.end_with?('/')
    File.join(rel, 'index.html')
  else
    rel
  end
  file = File.expand_path(target, root)
  abort "SEO: invalid or missing target #{url}" unless file.start_with?(root+'/') && File.file?(file)
  doc = Nokogiri::HTML(File.read(file))
  canon = doc.css('link[rel=canonical]')
  abort "SEO: canonical mismatch #{url}" unless canon.size == 1 && canon.first['href'] == url
  abort "SEO: noindex page in sitemap #{url}" if doc.css('meta[name=robots]').any? { |m| m['content'].to_s.match?(/\b(noindex|none)\b/i) }
  abort "SEO: missing title #{url}" if doc.at_css('title')&.text.to_s.strip.empty?
  abort "SEO: missing description #{url}" if doc.at_css('meta[name=description]')&.[]('content').to_s.strip.empty?
  doc.css('script[type="application/ld+json"]').each { |s| JSON.parse(s.text) }
end
puts "SEO audit passed: #{urls.size} sitemap targets, canonical URLs, descriptions and JSON-LD."
