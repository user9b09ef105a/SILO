require 'nokogiri'
root = File.expand_path(ARGV.fetch(0, '_site'))
files = Dir.glob(File.join(root, '**', '*.html'))
abort 'Staging: missing home page' unless files.include?(File.join(root, 'index.html'))
files.each do |file|
  doc = Nokogiri::HTML(File.read(file))
  abort "Staging: missing noindex in #{file}" unless doc.css('meta[name=robots]').any? { |m| m['content'].to_s.split(/[,\s]+/).include?('noindex') }
end
xml = Nokogiri::XML(File.read(File.join(root, 'sitemap.xml'))) { |c| c.strict.nonet }
abort 'Staging: sitemap exposes URLs' unless xml.xpath('//*[local-name()="url"]').empty?
abort 'Staging: missing visible test label' unless Nokogiri::HTML(File.read(File.join(root,'index.html'))).at_css('.silo-staging-notice')
puts "Staging audit passed: #{files.size} HTML pages marked noindex, empty sitemap."
