---
nav_parent: library
layout: page
minimal_header: true
static_feature: graph
nav_key: second-brain
nav_title: Knowledge Graph
title: Knowledge Graph
title_fa: گراف دانش
permalink: /second-brain/
summary: Explore connections between published knowledge, topics and domains.
sitemap: false
---
{% include panel-banner.html feature="graph" image="/assets/brand/panel-graph.webp" kicker="SILO / KNOWLEDGE GRAPH" kicker_fa="سایلو / گراف دانش" heading="Discover the architecture of knowledge." heading_fa="معماری دانش را کشف کنید." desc="Explore connections, patterns and relationships across knowledge, research and projects." desc_fa="پیوندها، الگوها و روابط میان دانش، پژوهش و پروژه‌ها را کشف کنید." %}
<div id="silo-graph" data-index="{{ '/graph.json' | relative_url }}" data-base="{{ site.baseurl }}"></div>
<script src="{{ '/assets/js/second-brain.js' | relative_url }}" defer></script>
