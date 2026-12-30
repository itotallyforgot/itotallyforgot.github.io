---
title: George Perez
description: Detection engineering, incident response, and honest AI, tested on data the model never saw.
hide_header: true
body_class: home
main_class: home-shell
---

<aside class="profile-rail">
  <p class="eyebrow">security architect | detection engineering | honest AI</p>
  <h1>George Perez</h1>
  <p>Security architect and engineering leader. Lately I've been testing which ideas help a SOC spot an intrusion sooner and work it faster, and writing up what still works on data the model never saw.</p>

  <div class="rail-thesis">
    <strong>Core thesis</strong>
    <p>A detection idea earns its place by working on intrusions it has never seen, at a cost a small SOC can carry.</p>
  </div>

  <nav class="rail-links" aria-label="Home navigation">
    <a href="/essays/">Essays</a>
    <a href="#labs">Projects</a>
    <a href="https://github.com/itotallyforgot">GitHub</a>
    <a href="https://www.linkedin.com/in/georgeperezthesecond">LinkedIn</a>
  </nav>
</aside>

<section class="archive-main">
  <p class="selected-ribbon">writing first | proof of work below | dark by default</p>

  <section class="home-section home-intro">
    <p class="eyebrow">Featured series</p>
    <h2>Attack prediction</h2>
    <p class="lede">Can past intrusions tell a SOC which quiet alert to look at first? I've been rebuilding published attack-prediction models on public data and testing them on intrusions they've never seen.</p>

    <div class="archive-feature">
      <article class="panel pad">
        <h3>So far</h3>
        <p>Part 1 held out whole incidents. Fewer than one in ten next steps in a new intrusion had ever shown up in training, and plain counting did about twice as well as the graph embeddings. Part 2 retrained a fine-tuned LLM with duplicate lifecycles kept apart, and it landed near 24%, right alongside a counting table that runs on a laptop.</p>
        <p>Part 3 tests that table as a way to rank quiet alerts at every stage of an intrusion, checked against how often the same steps show up in normal admin work and against a sealed set of real breach chains.</p>
        <div class="actions">
          <a class="action primary" href="/essays/hold-out-the-whole-incident/">Start with part 1</a>
          <a class="action" href="/essays/hold-out-the-twins/">Part 2</a>
          <a class="action" href="https://github.com/itotallyforgot/apt-next-step">Code</a>
          <a class="action" href="/essays/">All essays</a>
        </div>
      </article>

      <aside class="panel pad source-note" aria-label="Featured series metadata">
        <span><strong>Topic</strong> detection engineering</span>
        <span><strong>Method</strong> held-out evaluation</span>
        <span><strong>Proof</strong> public repo, one command</span>
        <span><strong>Status</strong> part 3 in progress</span>
      </aside>
    </div>
  </section>

  {% assign comic = site.static_files | where: "path", "/assets/img/home/xkcd-882-significant.png" | first %}
  {% if comic %}
  <section class="home-section home-comic" aria-label="Why the test set stays sealed">
    <h2>Why the test set stays sealed</h2>
    <figure>
      <a href="/assets/img/home/xkcd-882-significant.png"><img src="/assets/img/home/xkcd-882-significant.png" width="420" alt="A comic in many panels. Someone claims jelly beans cause acne, and scientists find no link. Told it might be one color, they test twenty colors one at a time and find no link for each, except green, which shows a link at p under 0.05. A newspaper front page then announces that green jelly beans are linked to acne with 95 percent confidence." loading="lazy"></a>
      <figcaption><a href="https://xkcd.com/882/">xkcd 882, "Significant"</a> by Randall Munroe (<a href="https://xkcd.com/license.html">CC BY-NC 2.5</a>). Test enough jelly bean colors and one of them will look significant. It's the same reason my breach chains get run once, at the very end, after everything else is frozen.</figcaption>
    </figure>
  </section>
  {% endif %}

  <section class="home-section">
    <h2>Writing</h2>
    <ul class="writing-list">
      {% assign essays = site.pages | where: "layout", "essay" | sort: "date" | reverse %}
      {%- for essay in essays %}
      <li>
        <time datetime="{{ essay.date | date: "%Y-%m-%d" }}">{{ essay.date | date: "%Y" }}</time>
        <div>
          <a href="{{ essay.url | relative_url }}">{{ essay.title }}</a>
          <p>{{ essay.summary | default: essay.description }}</p>
        </div>
      </li>
      {%- endfor %}
      <li class="soon">
        <span class="tag">soon</span>
        <div>
          <strong>Attack prediction, part 3</strong>
          <p>Ranking quiet alerts by how much more often a sequence shows up in intrusions than in normal admin work.</p>
        </div>
      </li>
      <li class="soon">
        <span class="tag">soon</span>
        <div>
          <strong>Agentic security operations</strong>
          <p>How AI changes triage, threat modeling, and incident response when every action needs provenance.</p>
        </div>
      </li>
    </ul>
  </section>

  <section class="home-section" id="labs">
    <h2>Labs</h2>
    <div class="project-grid">
      <article class="card">
        <p class="kicker">detection</p>
        <h3><a href="https://github.com/itotallyforgot/apt-next-step">apt-next-step</a></h3>
        <p>Held-out evaluation of attack-prediction models on public incident data, with one command that reproduces every table.</p>
      </article>
      <article class="card">
        <p class="kicker">retrieval</p>
        <h3>vault-retrieval-engine</h3>
        <p>Local-first search and graph retrieval for a structured markdown knowledge base.</p>
      </article>
      <article class="card">
        <p class="kicker">evaluation</p>
        <h3>framework-bench</h3>
        <p>Comparative testing for agent frameworks, adoption choices, and verification patterns.</p>
      </article>
      <article class="card">
        <p class="kicker">plugins</p>
        <h3>vault-lifestyle-plugins</h3>
        <p>Optional integrations that turn daily-use services into inspectable raw sources and future action workflows.</p>
      </article>
    </div>
  </section>

  <section class="home-section">
    <h2>Operating principles</h2>
    <div class="principle-list">
      <article class="principle">
        <strong>Test on what you haven't seen</strong>
        <p>Grade a detection idea on intrusions it never trained on, and say how much of the test it had already seen.</p>
      </article>
      <article class="principle">
        <strong>Evidence before assertions</strong>
        <p>Passing tests, cited claims, logs, and artifacts beat confident summaries.</p>
      </article>
      <article class="principle">
        <strong>Own your substrate</strong>
        <p>Knowledge and workflows should survive tool churn.</p>
      </article>
      <article class="principle">
        <strong>Platforms over points</strong>
        <p>Solve today's problem while leaving room for the next five integrations.</p>
      </article>
    </div>
  </section>
</section>
