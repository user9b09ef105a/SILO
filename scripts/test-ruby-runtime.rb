# Verify actual executable gem code, not just Bundler metadata or require return values.
# This file runs during image creation, CI, and before starting SILO.
require 'tmpdir'
require 'fileutils'

begin
  require 'nokogiri'
  require 'commonmarker'
  require 'jekyll'
  raise 'Nokogiri did not initialize' unless defined?(Nokogiri::HTML) && defined?(Nokogiri::VERSION)
  raise 'CommonMarker did not initialize' unless defined?(CommonMarker) && CommonMarker.respond_to?(:render_html)
  raise 'Jekyll did not initialize' unless defined?(Jekyll::Site) && defined?(Jekyll::VERSION)

  html = CommonMarker.render_html('**SILO runtime**', [:DEFAULT], [])
  fragment = Nokogiri::HTML.fragment(html)
  raise 'Markdown/HTML parser smoke test failed' unless fragment.at_css('strong')&.text == 'SILO runtime'
  Dir.mktmpdir('silo-runtime-') do |dir|
    source = File.join(dir, 'source')
    dest = File.join(dir, 'site')
    FileUtils.mkdir_p(source)
    File.write(File.join(source, 'index.md'), "---\ntitle: SILO runtime\n---\n**SILO runtime**\n")
    Jekyll::Site.new(Jekyll.configuration({'source'=>source,'destination'=>dest,'config'=>[], 'disable_disk_cache'=>true,'quiet'=>true})).process
    page = Nokogiri::HTML(File.read(File.join(dest, 'index.html')))
    raise 'Jekyll rendering smoke test failed' unless page.at_css('strong')&.text == 'SILO runtime'
  end
  puts "[OK] Ruby #{RUBY_VERSION}; Nokogiri #{Nokogiri::VERSION}; CommonMarker; Jekyll #{Jekyll::VERSION}"
rescue LoadError, StandardError => e
  warn "SILO Ruby runtime failed: #{e.class}: #{e.message}"
  %w[nokogiri commonmarker jekyll].each do |name|
    spec = Gem.loaded_specs[name]
    warn "#{name}: #{spec ? spec.full_gem_path : 'not activated'}"
    $LOADED_FEATURES.grep(/#{name}/i).first(10).each { |path| warn "  #{path}" }
  end
  warn 'Rebuild only Preview from a freshly pulled base: docker compose -p silo-clean-launch-preview -f compose.preview.yml build --pull --no-cache preview'
  exit 1
end
