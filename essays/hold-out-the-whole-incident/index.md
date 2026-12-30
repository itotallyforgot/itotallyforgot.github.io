---
layout: essay
title: "Hold out the whole incident"
description: "Rebuilding an attack-prediction model on public incident reports and testing it on whole intrusions it never saw. Plain counting does about twice as well as the embeddings, and tactic-level counts are useful on their own."
date: 2026-12-22
last_updated: 2026-12-30
editor_note: "I reworked the opening and some of the wording after publishing, mostly to put the SOC problem ahead of the paper. No results or numbers changed."
series: "Attack prediction"
series_part: 1
---

Everyone on a SOC floor wants the model that looks at what an attacker just did and tells you what's coming next, so the team can get ahead of the intrusion instead of cleaning up after it. A paper came across my feed recently that claims to get part of the way there, and I couldn't leave it alone. Xie et al. published it in *Array* in 2025 ([doi](https://doi.org/10.1016/j.array.2025.100404)). Their model, APT-ST-AN, learns from a small knowledge graph of past intrusions built from MITRE Attack Flow reports, and it scores an MRR of 0.589 at filling in the graph's missing links, which is 38% better than the best baseline they tested. If you've spent any time in threat intel, you know why a number like that gets attention.

The question I care about is narrower, though. Given the technique an attacker just used, can a model rank the technique they'll use next in an intrusion it has never seen before? That's the version that matters to an analyst working a live case, so I rebuilt the core of the idea on public data and tested it that way, holding out whole incidents.

On intrusions they had never seen, the embedding models scored about half of what you get by always guessing the most common next step. Once you look at how little of a new intrusion ever shows up in training, the reason isn't much of a mystery, and the same counts turn out to be pretty useful one level up, at the tactic level.

## Forty incidents walk into a graph

MITRE's Center for Threat-Informed Defense publishes [Attack Flow](https://github.com/center-for-threat-informed-defense/attack-flow), a format for describing an intrusion as a graph of ATT&CK techniques, along with a corpus of example flows built from public incident reports. I pinned one commit of that corpus, which has 41 files. Forty of them are incidents and the last one is an attack tree, so I dropped it.

Each flow connects actions through AND/OR operators and condition nodes, and I collapsed all of that down into simple steps where technique B came right after technique A. Cleaning the data took longer than training any of the models did. Most of that time went into a handful of problems:

- Older files store the technique ID in its own field, while newer ones only have it buried in a free-text `ttp` field.
- Some flows cover attacks on ML systems and use MITRE ATLAS IDs (`AML.*`) in place of ATT&CK.
- Eleven of the ATT&CK IDs in the corpus are retired. I mapped them by following MITRE's own page redirects (T1076 now lives at T1021.001, for example).
- Several files describe the same campaign or actor from different reports (Conti, FIN13, Turla, CISA AA22-138B), and two of them are byte-identical. If those got split across training and test, the model would be graded on a report it had already read, so related files stay together.

After all that, I was left with 33 incident groups and 829 transitions.

![Four panels. We realized all our data is flawed. Good: so we're not sure about our conclusions. Bad: so we did lots of math and then decided our data was actually fine. Very bad: so we trained an AI to generate better data.](/assets/img/hold-out-the-whole-incident/xkcd-2494-flawed-data.png)

*[xkcd 2494, "Flawed Data"](https://xkcd.com/2494/) by Randall Munroe ([CC BY-NC 2.5](https://xkcd.com/license.html)). I went with the boring option and fixed the data before doing any math on it.*

## You never step in the same river twice

Heraclitus said you can't step in the same river twice, and as far as I can tell the same goes for intrusions. So the test can't let the model peek at the one it's being graded on.

![Oil painting of the philosopher Heraclitus, an old man with a white beard, head bowed and hands clasped over a globe.](/assets/img/hold-out-the-whole-incident/heraclitus-moreelse.jpg)

*Johannes Moreelse, Heraclitus, about 1630 (public domain, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Heraclitus,_Johannes_Moreelse.jpg)). The weeping philosopher, bent over a globe, is roughly how I looked once the coverage numbers came in.*

The setup is simple enough. I hold out one incident group, train on the other 32, and for every transition in the held-out group the model ranks all the techniques it knows as candidates for the next step. Repeat that for all 33 groups, weight each group equally when computing MRR and Hits@10, and resample the groups to get 95% intervals.

Before scoring a single model, though, I wanted to know how much of what I was asking for was even in the training data.

![Two stacked bars. Exact techniques: 9.8 percent of held-out transitions were pairs seen in training, 55.7 percent were new pairs of known techniques, 34.5 percent involved a technique never seen. Parent techniques: 22.1, 63.4 and 14.5 percent.](/assets/img/hold-out-the-whole-incident/coverage-held-out.svg)

This is the chart that reframed the whole project for me. Fewer than one in ten transitions in a new intrusion appear anywhere in the other 32 groups, and even after rolling sub-techniques up to their parents it's only about one in five. A third of the exact transitions involve a technique that never shows up in training at all, and no model can rank something it has never seen.

The big grey middle is the part I cared about most. The model knows both techniques but has never seen them together. That's exactly the situation embeddings are supposed to handle well, since they can place two techniques close to each other without ever observing the pair. It's also the situation where I'd expect a simple popularity list to be tough to improve on.

[![A grid of panels, one per US election year, each stating a rule such as no one without false teeth has become president, each broken by the next election.](/assets/img/hold-out-the-whole-incident/xkcd-1122-electoral-precedent.png){: width="420"}](/assets/img/hold-out-the-whole-incident/xkcd-1122-electoral-precedent.png)

*[xkcd 1122, "Electoral Precedent"](https://xkcd.com/1122/) by Randall Munroe ([CC BY-NC 2.5](https://xkcd.com/license.html)). Every "no one has ever" rule holds right up until the next election, and attack sequences behave about the same way.*

## Count before you embed

Here are the baselines at the exact technique level:

| Predictor | MRR | Hits@10 |
|---|---|---|
| Random order | 0.018 | 0.030 |
| Most common next step | 0.114 | 0.190 |
| Most common follower of this technique | 0.063 | 0.111 |
| Follower, falling back to most common | 0.113 | 0.183 |

The best predictor in that table doesn't even look at the technique the attacker just used. It counts how often each technique shows up as a next step anywhere in training and sorts by that count, and that's all it does.

You'd think conditioning on the current technique would help, and on this data it didn't. Looking up what usually follows it (and falling back to popularity when there's nothing to look up) moves MRR by -0.001, with an interval of -0.014 to +0.013. When the specific pair almost never repeats across incidents, knowing what followed a technique last time doesn't buy you much. At the parent level, the best counter gets to an MRR of 0.165.

That's a low bar, I'll admit. I'd still want to see a model clear it before I believe a claim about predicting attacker behavior.

## TransE, twice

I had an AI coding agent write TransE from scratch in PyTorch. I don't take an agent's code on faith (that's more or less what my [last few essays](/essays/) have been about), so I ran PyKEEN's library version on the same splits as a check. I added PyKEEN's RotatE while I was at it.

Each training graph only includes the groups in that fold's training split, with the `next` edges plus sub-technique and tactic links. I locked every setting before looking at a held-out score and ran five seeds for each model.

| Model (exact technique) | MRR | MRR on new pairs |
|---|---|---|
| Most common next step | 0.114 | 0.123 |
| TransE, agent-written | 0.057 | 0.044 |
| TransE, PyKEEN | 0.057 | 0.046 |
| RotatE, PyKEEN | 0.063 | 0.034 |

The good news is that the agent's TransE and PyKEEN's agree to three decimals (a difference of +0.000, interval -0.002 to +0.002), so the result isn't an implementation bug.

Everything else was less encouraging. Every embedding model scored about half as well as counting, and every interval on that gap excludes zero. On the new pairs, where embeddings should have their biggest edge, the gap got wider.

They weren't failing to learn, either. On the transitions they were trained on, TransE scored an MRR of 0.50 and RotatE scored 0.995. RotatE more or less memorized the training graph, then scored the lowest of the three on new pairs.

![Grouped bars. TransE, agent-written: training MRR 0.50, held-out MRR 0.057. RotatE: training MRR 0.995, held-out MRR 0.063. A dashed line marks the most-common-next-step baseline at 0.114.](/assets/img/hold-out-the-whole-incident/fit-vs-holdout.svg)

I also tried varying the embedding size and how long the models trained, and even let them keep the best of six settings picked by held-out score, which tilts things in their favor. The best they managed was still 0.057.

The most generous reading I can come up with is new pairs at the parent level, where the gap narrows to between 0.02 and 0.05 and the intervals reach zero. Call that a rough tie with popularity.

![One person asks if this is the machine learning system. The other, standing on a pile of linear algebra with a paddle, says yes: pour the data in, collect the answers on the other side. Asked what happens if the answers are wrong, they say to stir the pile until the answers start looking right.](/assets/img/hold-out-the-whole-incident/xkcd-1838-machine-learning.png)

*[xkcd 1838, "Machine Learning"](https://xkcd.com/1838/) by Randall Munroe ([CC BY-NC 2.5](https://xkcd.com/license.html)). Stirring the pile with bigger embeddings and longer training didn't help either.*

## Apples and attack trees

Comparing my 0.114 to their 0.589 is apples to oranges, and nothing here says their number is wrong.

The paper scores any missing link across every relation in the graph, and it splits triples at random, so edges from the same intrusion can end up on both sides of the split. There's another wrinkle too. The authors added 2,649 triples inferred by AnyBURL rules, which is 39% of the final graph. Add up their reported training, validation and test counts and you get the entire graph, inferred triples included. That means a rule could have derived a test triple from edges the model trained on. The paper doesn't report a split by incident or by date, and it doesn't give a score for the `next` relation on its own.

So I cheated on purpose, in two different ways, to see which shortcut moves the number. The first shuffles steps into folds at random and ignores incident boundaries, which is roughly what a random triple split does. The second puts the held-out incident's own steps into the training data.

![Grouped bars of held-out MRR under three regimes. Most common next step: 0.114 held out properly, 0.119 random split of steps, 0.127 answers in training. Follower then most common: 0.113, 0.101, 0.589. TransE agent-written: 0.057, 0.057, 0.308.](/assets/img/hold-out-the-whole-incident/leakage-regimes.svg)

Shuffling incidents together barely moved anything, mostly because pairs repeat so rarely in this corpus that mixing incidents doesn't give the model much to work with. Putting the answers into training was a completely different story. The simple counter jumped from 0.113 to 0.589 and TransE went from 0.057 to 0.308, because every step being scored was now a pair the model had already seen.

And yes, that's the same 0.589 as the paper, which is a coincidence. Their score averages every relation and ranks among roughly 1,285 entities, while mine ranks next steps among a few hundred techniques, so please don't read it as a reproduction. What it does show is the mechanism. Scores get big when the test answers are already sitting in the training data, and rule-inferred test triples are a milder version of that same problem. The paper doesn't separate out how much of its score they account for.

## Squint at the tactics

None of this makes the data useless. I was just asking it for more detail than it holds. Go back to the table in "Count before you embed." Always guessing the ten most common next steps puts the right technique on that list 19% of the time, where random order manages 3%. At the parent level it's 29% against 6%. Nobody should brief that as a prediction, but it's cheap to build and easy to explain, and as an order for working through hunts it did better than every embedding I trained.

Then I zoomed out one more level. Every step in an Attack Flow file carries the tactic the analyst filed it under. I mapped each step to a tactic and its next tactic, ran the same held-out test, and the picture flipped. At the technique level only 9.8% of held-out steps had ever shown up in training, and at the tactic level 87.6% had. There are only 25 tactics in this corpus, so the same moves keep repeating. Initial access leads straight into execution in 11 of the 32 groups, and command and control or execution leads into defense evasion in a dozen or more.

| Predictor, tactics | MRR | Next tactic in top 3 |
|---|---|---|
| Random order | 0.155 | 12.4% |
| Most common next tactic | 0.395 | 44.7% |
| Follower, falling back to most common | 0.444 | 51.7% |

Half the time the next tactic is in the top three, and all it took was counting. Looking at the current step also finally earns its keep here. The follower lookup scores +0.049 MRR above plain popularity (interval +0.011 to +0.087), where at the technique level it moved nothing. Once pairs actually repeat across incidents, knowing what came before starts to matter, which is the coverage story again told from the other side.

If I were wiring this into a SOC tomorrow, that's where I'd start. When an analyst confirms a step, show them the two or three tactics that usually come next and the detections you already have for each. Keep the top ten techniques around as a hunt checklist. The same counts work backwards during a response, too. What usually comes before a confirmed step tells you where to look for the part of the intrusion you haven't found yet, though I only tested the forward direction here. That's a reading of which drawers attackers usually open next, a much humbler claim than predicting their next move, and you can explain every line of it to whoever asks. One caveat is that tactic labels are the report author's call, and ATT&CK files plenty of techniques under more than one tactic. Some of that agreement is analysts agreeing with each other.

There's a second use for that same lookup I keep chewing on, deciding which quiet alerts deserve a second look, and I'll get to it later in this series.

## Your classifier has the same problem

The trap isn't special to attack graphs, either. Security datasets are full of related things, like malware from the same family or phishing from the same campaign. A random split scatters those siblings across training and test, and the model gets graded on things it has already seen.

People have measured how common that is, and the numbers aren't comforting. Arp and colleagues reviewed 30 machine learning papers from top security venues in ["Dos and Don'ts of Machine Learning in Computer Security"](https://www.usenix.org/conference/usenixsecurity22/presentation/arp) (USENIX Security 2022). They found data snooping, meaning training on information you wouldn't have in practice, at least partly present in 73% of them. Every paper had at least three of the ten pitfalls they catalog.

Pendlebury and colleagues showed what that costs in [TESSERACT](https://www.usenix.org/conference/usenixsecurity19/presentation/pendlebury) (USENIX Security 2019). They reran two published Android malware classifiers on three years of apps. One of them reported F1 scores up to 0.99 in its own paper and scored 0.97 under ten-fold cross validation with a malware-heavy mix. Once training data strictly came before test data and the test set held a realistic 10% malware, it dropped to 0.30.

Which shortcut hurts depends on the data, though. In malware it's time, because families keep evolving and last year's samples tell you less about next year's than a shuffled split suggests. In this corpus a random split barely moved the score, while putting the answers in training was worth +0.476. That's why I'd measure each shortcut on your own data instead of guessing which one bites. If you're buying ML-based detection, the questions below apply word for word.

## What I'd ask of the next paper

These are the same questions I'd ask a vendor trying to sell me an attack-prediction model.

- How did you split the data? Hold out whole incidents or split by date, because a random split of triples lets the model see other edges from the same intrusion you're testing it on.
- What did you add to the graph before splitting? Anything derived from the test set, rule output included, puts answers in training, and on this corpus that was worth +0.476 MRR to a simple counter.
- How much of the test set has the model already seen? If only 10% of test transitions appear in training, your headline score is mostly telling me about the other 90%.
- How did counting do? "Most common next technique" takes about ten lines of code, and if it isn't in the results table, the table hasn't shown me much yet.
- What's the score for `next` on its own? An average across every relation in the graph says very little about the one I care about.
- What do the intervals look like across incidents? With 33 groups, one easy incident can move the mean.
- Where's the code? I couldn't reproduce APT-ST-AN as written, since the paper doesn't name the base scoring function or the perturbation size, and the authors didn't publish seeds or code.

## Limits

Forty public incident write-ups is a small corpus, and public reports tend to skew toward the notable intrusions. On top of that, the analyst writing the report puts the techniques in narrative order. When I say B came right after A, I'm taking their reconstruction at face value, since nobody timestamped it. Back in my intel days we kept a hard line between what was observed and what was reconstructed, and this corpus is almost entirely the latter.

MRR also only tells you how high on the list the right technique landed. Whether that list would help an analyst working a case at 2 a.m. is a separate and harder question, and I'm not claiming to answer it here.

A bigger corpus, or a private one, could change the answer, and the paper's enrichment ideas might buy a lot more there. Either way, I'd still hold out whole incidents and check coverage before training anything. On this data, that one check told me 90% of the next steps in a new intrusion were combinations the past had never shown. I had that answer from the split before any model got a vote.

The code and full results are on GitHub at [apt-next-step](https://github.com/itotallyforgot/apt-next-step), and one command reproduces every table.
