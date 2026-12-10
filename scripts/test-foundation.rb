require 'json'
require 'digest'
root = File.expand_path('..', __dir__)
read = ->(path) { JSON.parse(File.read(File.join(root,path), encoding: 'UTF-8')) }
master = File.join(root,'assets/brand/silo-brand-master.png')
abort 'Master artwork mismatch' unless Digest::SHA256.file(master).hexdigest == '59a681178dcf7e1e79e95eb7f9068ba0f0680d617a392603c4b3313c1ee65c0c'
version = read.call('silo.version.json').fetch('version')
abort 'Release mismatch' unless File.read(File.join(root,'release.json')).include?(%Q{"release":"#{version}"})
%w[ecosystem.html _data/ecosystem.json _data/website_release.json docs/FOUNDATION.md licensing/TRADEMARKS.md assets/brand/provenance.json docs/brand-assets-manifest.json].each do |p|
  abort "Obsolete file: #{p}" if File.exist?(File.join(root,p))
end
readme = File.read(File.join(root,'README.md'), encoding: 'UTF-8')
abort 'Brand wording mismatch' unless readme.include?('Knowledge · Insight · Execution') && readme.include?('[SILO](assets/brand/silo-brand-master.png) is an independent brand identity established, developed and used by [user9](https://github.com/user9b09ef105a).')
brand = File.read(File.join(root,'brand.html'), encoding: 'UTF-8')
abort 'Unlisted brand source missing' unless brand.include?('permalink: /brand/') && brand.include?('sitemap: false') && brand.include?('seo_noindex: true') && brand.include?('SILO by user9b09ef105a.')
abort 'Personal brand affiliation present' if File.read(File.join(root,'out-of-the-box.html')).include?('signature-brand')
puts "SILO release identity and master artwork verified: #{version}"

legal = read.call('_data/legal.json')
expected_notice = "Required Notice: SILO was founded and originally created by #{legal.fetch('founder')}. Copyright #{legal.fetch('year')} #{legal.fetch('copyright_holder')}."
abort 'Current NOTICE mismatch' unless File.read(File.join(root,'NOTICE'), encoding: 'UTF-8').strip == expected_notice
legacy = /n[o]rth/i
Dir.glob(File.join(root,'**','*'), File::FNM_DOTMATCH).each do |path|
  next unless File.file?(path)
  rel = path.delete_prefix(root + '/')
  next if rel.match?(%r{(?:^|/)(?:\.git|\.silo|_site|\.jekyll-cache|vendor|node_modules|__pycache__|_posts|_drafts)(?:/|$)}) || rel.start_with?('assets/media/')
  next if %w[_data/profile.json _data/public_access.json].include?(rel)
  abort "Retired brand in source path: #{rel}" if rel.match?(legacy)
  next unless File.extname(path).match?(/\A\.(?:md|txt|json|ya?ml|html?|js|css|py|ps1|rb|sh|cmd|svg|xml)\z/i) || %w[NOTICE LICENSE .gitignore .gitattributes .dockerignore Gemfile].include?(File.basename(path))
  text = File.read(path, encoding: 'UTF-8')
  abort "Retired brand in active source: #{rel}" if text.valid_encoding? && text.match?(legacy)
end
puts 'Current SILO notice and active source naming verified'
