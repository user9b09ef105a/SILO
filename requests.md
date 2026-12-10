---
layout: page
minimal_header: true
static_feature: solutions
nav_key: solutions
nav_title: Questions & Ideas
title: Questions & Ideas
title_fa: پرسش‌ها و ایده‌ها
permalink: /requests/
summary: Prepare questions, ideas, guidance requests and professional correspondence.
sitemap: false
---
{% include panel-banner.html feature="solutions" image="/assets/brand/panel-questions-v2.webp" kicker="SILO / DISCOVERY" kicker_fa="سایلو / کاوش" heading="Ask. Explore. Connect." heading_fa="بپرسید، کاوش کنید، ارتباط بگیرید." desc="Questions, ideas, personal guidance, mentorship and constructive feedback." desc_fa="پرسش‌ها، ایده‌ها، راهنمایی فردی، مشاوره مسیر و بازخورد سازنده." %}
<div class="connect-layout">{% include contact-cards.html %}<section class="connect-workbench" data-connect-form="request" data-form-schema="{{ site.data.public_access.forms.request | jsonify | escape }}"><noscript>Enable JavaScript to prepare and export your message.</noscript></section></div>
<script src="{{ '/assets/js/connect.js' | relative_url }}" defer></script>
