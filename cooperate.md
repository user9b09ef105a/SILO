---
layout: page
minimal_header: true
static_feature: cooperate
nav_key: cooperate
nav_title: Collaboration
title: Collaboration
title_fa: همکاری
permalink: /cooperate/
summary: Prepare a professional collaboration proposal and discover public contact channels.
sitemap: false
---
{% include panel-banner.html feature="cooperate" image="/assets/brand/panel-collaboration.webp" image_only="yes" %}
<div class="connect-layout">{% include contact-cards.html %}<section class="connect-workbench" data-connect-form="proposal" data-form-schema="{{ site.data.public_access.forms.proposal | jsonify | escape }}"><noscript>Enable JavaScript to prepare and export your proposal.</noscript></section></div>
<script src="{{ '/assets/js/connect.js' | relative_url }}" defer></script>
