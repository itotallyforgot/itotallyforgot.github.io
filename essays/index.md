---
title: Essays
description: Long-form writing on security, AI systems, verification, and engineering practice.
---

# Essays

Long-form writing on security, AI systems, verification, and engineering practice.

{% assign essays = site.pages | where: "layout", "essay" | sort: "date" | reverse %}
<section class="essay-index-list" aria-label="Essays">
{%- for essay in essays %}
  <article class="essay-index-card">
    <p class="eyebrow">{% if forloop.first %}Latest{% if essay.series %} | {% endif %}{% endif %}{% if essay.series %}{{ essay.series }} series, part {{ essay.series_part }}{% elsif forloop.first == false %}Essay{% endif %}</p>
    <h2><a href="{{ essay.url | relative_url }}">{{ essay.title }}</a></h2>
    <p class="essay-meta">Published {{ essay.date | date: "%B %-d, %Y" }}{% if essay.last_updated %} | Updated {{ essay.last_updated | date: "%B %-d, %Y" }}{% endif %}</p>
    <p>{{ essay.summary | default: essay.description }}</p>
  </article>
{%- endfor %}
</section>
