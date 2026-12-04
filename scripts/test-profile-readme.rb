require 'nokogiri'
require 'commonmarker'
abort 'Ruby renderer failed to initialize; run scripts/test-ruby-runtime.rb inside Preview' unless defined?(Nokogiri::HTML) && defined?(CommonMarker)
require_relative '../_plugins/profile_readme'
# Standalone regression runner: no test-framework autoload dependency.
class ProfileReadmeTest
  attr_reader :assertions

  def initialize
    @assertions = 0
  end

  def assert(value)
    @assertions += 1
    raise "Assertion failed at #{caller(1, 1).first}" unless value
  end

  def assert_equal(expected, actual)
    @assertions += 1
    raise "Expected #{expected.inspect}, got #{actual.inspect} at #{caller(1, 1).first}" unless expected == actual
  end

  def assert_nil(actual)
    assert_equal(nil, actual)
  end
  def test_mixed_html_markdown
    text = <<~MD
      <div align="center">

      <img src="banner-future-ascii.png"
        alt="ASCII banner"
        width="100%" />
      🌊🌊
      # ➒⎈♘⚒︎>_⌬

      <img src="./assets/identity-9.svg" width="620" />

      # Offensive Security & Software Engineering
      > **out of the box**

      **Fetch · Decode · Execute · Impact**
      <br>
      [`Experience`](#-experience)

      </div>

      ## 💼 Experience
    MD
    doc=Nokogiri::HTML.fragment(SiloProfileReadme.render(text,'/SILO','readme-en'))
    assert_equal 'center',doc.at_css('div')['align']
    assert_equal 'Offensive Security & Software Engineering',doc.css('h1').last.text
    assert_equal 'out of the box',doc.at_css('blockquote strong').text
    assert_equal '/SILO/assets/media/profile/readme/banner-future-ascii.png',doc.css('img').first['src']
    assert_equal '/SILO/assets/media/profile/readme/identity-9.svg',doc.css('img').last['src']
    assert_equal '#silo-readme-en--experience',doc.at_css('a')['href']
    assert_equal 'silo-readme-en--experience',doc.at_css('h2')['id']
  end
  def test_sanitization_and_gfm
    text="<img src=\"javascript:alert(1)\" onerror=\"alert(1)\">\n\n~~old~~\n\n- [x] Done\n\n| A | B |\n| --- | --- |\n| 1 | 2 |"
    doc=Nokogiri::HTML.fragment(SiloProfileReadme.render(text,''))
    assert_nil doc.at_css('img')['src']; assert_nil doc.at_css('img')['onerror']
    assert doc.at_css('del'); assert doc.at_css('input[disabled]'); assert doc.at_css('table')
  end
  def test_fenced_code_unchanged
    text="```html\n<div align=\"center\">\n<img src=\"a.png\">\n</div>\n```\n"
    assert_equal text,SiloProfileReadme.normalize(text)
  end
end

runner = ProfileReadmeTest.new
cases = ProfileReadmeTest.public_instance_methods(false).grep(/^test_/).sort
abort 'No profile regression cases discovered' if cases.empty?
cases.each do |name|
  runner.public_send(name)
  puts "[OK] #{name}"
end
puts "SILO profile regression passed: #{cases.size} tests, #{runner.assertions} assertions"
