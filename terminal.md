---
layout: page
minimal_header: true
static_feature: terminal
nav_key: terminal
nav_title: Terminal
title: Terminal
title_fa: ترمینال
permalink: /terminal/
summary: Navigate SILO knowledge and public workspaces with a browser-based command interface.
sitemap: false
---
{% include panel-banner.html feature="terminal" image="/assets/brand/panel-terminal.svg" kicker="SILO / COMMAND INTERFACE" kicker_fa="سایلو / رابط فرمان" heading="Navigate with intent." heading_fa="هدفمند کاوش کنید." desc="A keyboard-first interface to published knowledge, contacts and programs. Read-only by design." desc_fa="رابط فرمان برای کاوش دانش منتشرشده، راه‌های ارتباطی و برنامه‌ها؛ فقط خواندنی." %}
<div hidden data-terminal-contacts>{% include contact-cards.html %}</div>
<div id="silo-terminal" data-index="{{ '/search.json' | relative_url }}"><noscript>JavaScript is required for Terminal.</noscript></div>
<script src="{{ '/assets/js/terminal.js' | relative_url }}" defer></script>
