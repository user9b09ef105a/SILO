---
layout: default
title: Projects
title_fa: پروژه‌ها
permalink: /projects/
nav_key: projects
---
<section class="library-page wide-shell">
  <div class="library-results project-results" data-lang-list>{% assign project_posts = site.posts | where: 'kind', 'project' %}{% for post in project_posts %}{% include library-card.html post=post %}{% endfor %}</div>
  <p class="empty" data-lang-empty hidden data-i18n="empty.projects">No public projects yet.</p>
</section>
