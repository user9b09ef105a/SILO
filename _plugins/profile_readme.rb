require 'commonmarker'
require 'nokogiri'
require 'uri'
require 'cgi'

module SiloProfileReadme
  ALLOWED = %w[a abbr b blockquote br caption code dd del details div dl dt em h1 h2 h3 h4 h5 h6 hr i img kbd li ol p picture pre s samp small source span strong sub summary sup table tbody td th thead tr ul input]
  DROP = %w[script style iframe object embed form textarea button select svg math template link meta base]
  ATTRS = %w[alt title align width height open colspan rowspan start type checked disabled media loading]
  def self.normalize(text)
    fence = nil
    image_tag = false
    text.lines.map do |line|
      if (m = line.match(/^ {0,3}(`{3,}|~{3,})/))
        fence = fence ? (fence[0] == m[1][0] && m[1].size >= fence.size ? nil : fence) : m[1]
        line
      elsif !fence && line.match?(/^\s*<\/?(?:div|p)\b[^>]*>\s*$|^\s*<br\s*\/?\s*>\s*$/i)
        "\n#{line.strip}\n\n"
      elsif !fence && (image_tag || line.match?(/^\s*<img\b/i))
        image_tag = !line.include?('>')
        image_tag ? line : line + "\n"
      else
        line
      end
    end.join
  end
  def self.safe_url(value, base, image: false, source: nil)
    v = value.to_s.strip
    return nil if v.empty? || v.match?(/[\x00-\x20\\]/) || v.start_with?('//')
    return v if v.start_with?('#') && !image
    return v if v.match?(/\Ahttps?:\/\//i)
    return v if !image && v.match?(/\Amailto:/i)
    return nil if v.match?(/\A[a-z][a-z0-9+.-]*:/i)
    path, suffix = v.split(/(?=[?#])/, 2)
    path = path.sub(%r{\A\./}, '').sub(%r{\A/}, '')
    return nil if CGI.unescape(path).split('/').any? { |s| s == '..' } || CGI.unescape(path).match?(/[\\\x00]/)
    prefix = base.to_s.sub(%r{/+$}, '')
    return v if !prefix.empty? && v.start_with?(prefix + '/')
    # Bare filenames refer to the dedicated README upload directory; assets/... is repository-relative.
    path = 'assets/media/profile/readme/' + path if image && !path.include?('/') && !(source && File.file?(File.join(source, path)))
    # Resolve exact repository assets first, then uploaded GitHub-style assets/foo.svg aliases.
    if image && path.match?(%r{\Aassets/[^/]+\z}) && !(source && File.file?(File.join(source, path)))
      path = 'assets/media/profile/readme/' + File.basename(path)
    end
    prefix + '/' + path + suffix.to_s
  end
  def self.render(text, base, namespace = 'en', source = nil)
    html = CommonMarker.render_html(normalize(text.to_s), [:DEFAULT, :UNSAFE], [:table, :strikethrough, :autolink, :tagfilter, :tasklist])
    doc = Nokogiri::HTML.fragment(html)
    doc.css(DROP.join(',')).remove
    doc.traverse do |node|
      next unless node.element?
      unless ALLOWED.include?(node.name)
        node.children.to_a.each { |child| node.add_previous_sibling(child) }; node.remove; next
      end
      node.attribute_nodes.each do |a|
        name = a.name
        if %w[href src].include?(name) && ((name == 'href' && node.name == 'a') || (name == 'src' && node.name == 'img'))
          val = safe_url(a.value, base, image: name == 'src', source: source)
          val ? node[name] = val : node.remove_attribute(name)
        elsif !ATTRS.include?(name)
          node.remove_attribute(name)
        end
      end
      if node.name == 'input'
        if node['type'] == 'checkbox'
          node['disabled'] = 'disabled'
        else
          node.remove
        end
      end
    end
    used = {}; anchors = {}
    doc.css('h1,h2,h3,h4,h5,h6').each do |h|
      slug = h.text.downcase.gsub(/[^\p{L}\p{M}\p{N}\p{Pc}\- ]/u, '').tr(' ', '-')
      key = slug; n = 0
      while used[key]
        n += 1; key = "#{slug}-#{n}"
      end
      used[key] = true
      id = "silo-#{namespace}-#{key}"
      h['id'] = id; anchors[key] = id
    end
    doc.css('a[href^="#"]').each do |a|
      key = URI::DEFAULT_PARSER.unescape(a['href'][1..])
      a['href'] = '#' + anchors[key] if anchors.key?(key)
    end
    doc.to_html
  end
end
module SiloProfileFilter
  def profile_readme(input, namespace = 'en')
    site = @context.registers[:site]
    SiloProfileReadme.render(input, site.baseurl, namespace, site.source)
  end
end
Liquid::Template.register_filter(SiloProfileFilter) if defined?(Liquid)
