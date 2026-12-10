---
nav_parent: library
layout: default
title: Topics
title_fa: موضوعات
permalink: /topics/
nav_key: topics
---
<section class="taxonomy-page wide-shell">
  <section class="taxonomy-block knowledge-map-block">
    <div class="section-heading"><h2 data-i18n="topics.paths">Knowledge paths</h2></div>
    <p class="taxonomy-copy" data-i18n="topics.pathsCopy">Browse nested paths from broad areas down to specific subjects.</p>
    <div class="knowledge-tree" data-knowledge-tree data-library-url="{{ '/library/' | relative_url }}"></div>
    <script type="application/json" data-knowledge-tree-data>[
      {% for post in site.posts %}{"id":{{ post.content_id | default: post.slug | jsonify }},"title":{{ post.title | jsonify }},"url":{{ post.url | relative_url | jsonify }},"path":{{ post.taxonomy_path | default: post.domain | default: 'general' | jsonify }},"lang":{{ post.lang | default: site.default_lang | jsonify }},"kind":{{ post.kind | default: 'post' | jsonify }}}{% unless forloop.last %},{% endunless %}{% endfor %}
    ]</script>
  </section>

  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="filter.domain">Domain</h2></div>
    <div class="taxonomy-grid">
      {% assign domain_groups = site.posts | group_by: 'domain' | sort: 'name' %}
      {% for group in domain_groups %}
        {% assign label_en = group.name | replace: '-', ' ' %}
        {% assign label_fa = label_en %}
        {% for item in site.data.taxonomy.domains %}
          {% if item.id == group.name %}
            {% assign label_en = item.en %}
            {% assign label_fa = item.fa %}
            {% break %}
          {% endif %}
        {% endfor %}
        {% assign en_matches = group.items | where: 'lang', 'en' %}
        {% assign fa_matches = group.items | where: 'lang', 'fa' %}
        <a class="taxonomy-card" href="{{ '/library/' | relative_url }}?domain={{ group.name | url_encode }}">
          <span data-localized-en="{{ label_en }}" data-localized-fa="{{ label_fa }}">{{ label_en }}</span>
          <b data-taxonomy-count data-count-en="{{ en_matches.size }}" data-count-fa="{{ fa_matches.size }}">{{ en_matches.size }}</b>
        </a>
      {% endfor %}
    </div>
  </section>

  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="filter.nature">Nature</h2></div>
    <div class="taxonomy-grid">
      {% assign nature_groups = site.posts | group_by: 'nature' | sort: 'name' %}
      {% for group in nature_groups %}
        {% assign label_en = group.name | replace: '-', ' ' %}
        {% assign label_fa = label_en %}
        {% for item in site.data.taxonomy.natures %}
          {% if item.id == group.name %}
            {% assign label_en = item.en %}
            {% assign label_fa = item.fa %}
            {% break %}
          {% endif %}
        {% endfor %}
        {% assign en_matches = group.items | where: 'lang', 'en' %}
        {% assign fa_matches = group.items | where: 'lang', 'fa' %}
        <a class="taxonomy-card" href="{{ '/library/' | relative_url }}?nature={{ group.name | url_encode }}">
          <span data-localized-en="{{ label_en }}" data-localized-fa="{{ label_fa }}">{{ label_en }}</span>
          <b data-taxonomy-count data-count-en="{{ en_matches.size }}" data-count-fa="{{ fa_matches.size }}">{{ en_matches.size }}</b>
        </a>
      {% endfor %}
    </div>
  </section>

  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="filter.kind">Content type</h2></div>
    <div class="taxonomy-grid">
      {% assign kind_groups = site.posts | group_by: 'kind' | sort: 'name' %}
      {% for group in kind_groups %}
        {% assign label_en = group.name | replace: '-', ' ' %}
        {% assign label_fa = label_en %}
        {% for item in site.data.taxonomy.kinds %}
          {% if item.id == group.name %}
            {% assign label_en = item.en %}
            {% assign label_fa = item.fa %}
            {% break %}
          {% endif %}
        {% endfor %}
        {% assign en_matches = group.items | where: 'lang', 'en' %}
        {% assign fa_matches = group.items | where: 'lang', 'fa' %}
        <a class="taxonomy-card" href="{{ '/library/' | relative_url }}?kind={{ group.name | url_encode }}">
          <span data-localized-en="{{ label_en }}" data-localized-fa="{{ label_fa }}">{{ label_en }}</span>
          <b data-taxonomy-count data-count-en="{{ en_matches.size }}" data-count-fa="{{ fa_matches.size }}">{{ en_matches.size }}</b>
        </a>
      {% endfor %}
    </div>
  </section>

  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="topics.tags">Tags</h2></div>
    <div class="topic-cloud">
      {% assign sorted_tags = site.tags | sort %}
      {% for tag in sorted_tags %}<a href="{{ '/library/' | relative_url }}?q={{ tag[0] | url_encode }}">#{{ tag[0] }} <span>{{ tag[1].size }}</span></a>{% endfor %}
    </div>
  </section>
</section>
