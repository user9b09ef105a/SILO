require 'minitest/autorun'
module Jekyll
  class Generator
    def self.safe(*) = nil
    def self.priority(*) = nil
  end
end
require_relative '../_plugins/silo_seo'
class SEOTest < Minitest::Test
  def test_visibility
    assert SiloSEO.enabled?({},'space')
    refute SiloSEO.enabled?({'public_access'=>{'master'=>false}},'space')
    refute SiloSEO.enabled?({'public_access'=>{'features'=>{'space'=>{'enabled'=>false}}}},'space')
    refute SiloSEO.enabled?({'public_access'=>{'features'=>{'space'=>{'starts'=>'2026-01-01'}}}},'space')
  end
  def test_visible_posts
    data={'categories'=>[{'id'=>'a','visible'=>true},{'id'=>'b','visible'=>false}], 'channels'=>[{'id'=>'x','category'=>'a','visible'=>true},{'id'=>'y','category'=>'b','visible'=>true},{'id'=>'z','category'=>'a','visible'=>false}], 'posts'=>[{'id'=>'one','channel'=>'x'},{'id'=>'two','channel'=>'y'},{'id'=>'three','channel'=>'z'},{'id'=>'../bad','channel'=>'x'}]}
    assert_equal ['one'],SiloSEO.visible_posts(data).map{|p|p['id']}
  end
  def test_links
    assert_equal '/library/',SiloSEO.safe_link('/library/')
    assert_equal 'https://example.org/',SiloSEO.safe_link('https://example.org/')
    %w[javascript:alert(1) //evil.test /../desk /_drafts/a /desk/a https://a:b@example.org/].each{|v| assert_equal '',SiloSEO.safe_link(v)}
  end
  def test_script_escape
    assert_equal '"\u003c/script>"',Object.new.extend(SiloSEOFilter).silo_safe_json('"</script>"')
  end
end
