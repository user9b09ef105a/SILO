---
nav_parent: library
layout: default
title: Domains
title_fa: حوزه‌ها
permalink: /domains/
nav_key: domains
nav_title: domains
---
<section class="library-page wide-shell">
  {% assign domain_hubs = site.posts | where: 'kind', 'domain' %}
  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="domains.hubs">Domain hubs</h2></div>
    <div class="library-results project-results" data-lang-list>
      {% for post in domain_hubs %}{% include library-card.html post=post %}{% endfor %}
    </div>
    <p class="empty" data-lang-empty hidden data-i18n="empty.domains">No domain hubs in this language yet.</p>
  </section>

  <section class="taxonomy-block">
    <div class="section-heading"><h2 data-i18n="domains.active">Active domains</h2></div>
    <p class="taxonomy-copy" data-i18n="domains.activeCopy">This list is derived from published content. A domain does not need to be pre-registered to work.</p>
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
</section>
