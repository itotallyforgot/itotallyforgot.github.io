---
layout: essay
title: "Hold out the twins"
description: "Retraining a fine-tuned LLM that predicts the next ATT&CK technique, then testing it on attack lifecycles whose duplicates it never saw. It and a plain counting table both land near 24%."
date: 2026-12-28
last_updated: 2026-12-30
editor_note: "I widened the bookmark section after publishing. It leaned on `whoami` and other discovery commands, and the idea is meant to cover a whole intrusion, so I added examples from later in the chain and a note on where it doesn't help. I also smoothed a few lines of wording. No results or numbers changed."
series: "Attack prediction"
series_part: 2
---

After [part 1](/essays/hold-out-the-whole-incident/), I still wanted to know what it actually takes to see an attacker's next step coming, and whether a fine-tuned LLM gets you there any faster than a spreadsheet counting what tends to follow what. LANCE seemed like a good one to test drive, since the authors were kind enough to publish their code and data, which meant I could run both on the same lifecycles and see what each one is good for.

LANCE, from Lin and colleagues in *IEEE Transactions on Machine Learning in Communications and Networking* ([doi](https://doi.org/10.1109/TMLCN.2026.3736372)), has two halves. The first replays attack lifecycles in a lab and teaches a small LLM to map firewall, IDS, NDR and EDR alerts back to ATT&CK techniques. That part runs on real sensor logs and I think it's the more interesting half of the paper. I'm not testing it here.

The second half takes the techniques seen so far and predicts the next one. Their Gemma 3-4B model with a LoRA adapter gets it right 63.7% of the time on the first guess and 75.3% within three, which is the kind of number that gets passed around a SOC. There's no counting comparison in the paper for this part, so that's the first thing I built.

Short version, both methods are leaning on the same crutch. Counting what usually follows what gets about 42% on a random split, and their 64% is well above that. About a third of a random test split comes from lifecycles that already show up in training, though, and when I kept those twins on one side the best counter dropped to about 24%. I wanted to see how the LLM handles that same split, so I retrained it from their published recipe, and it dropped right along with the counters, finishing a little behind the simple follower table. My retrain only ever got to 43% on the random split against their 64%, though, so take that as a read on the recipe more than on their exact model. If I could ask the authors for one run, it'd be their model on a split with the twins kept apart.

The plainest thing I tried, a table of what usually follows what, ended up being the most useful. I also ran everything against a real agent intrusion from the Mizan Chain logs, and honestly nothing did great there, single digits across the board, with the follower table a little ahead. Somewhere along the way I got more interested in that table as a way to decide which quiet signals deserve a second look at any stage of an intrusion, and where a responder should go looking once one of them turns out to be real. That's where this series is headed next.

## Double, double

Double, double, toil and trouble, and half the lifecycles in this file have a twin.

The released file holds 694 lifecycles, each an ordered list of ATT&CK techniques extracted from threat intel reports. Only 483 of those sequences are distinct. 345 lifecycles share their exact technique sequence with at least one other. The paper says a small subset of lifecycles share identical sequences and most test orderings don't appear in training, and credit to them for flagging it at all. The second part checks out, since nearly 70% of the test steps in a random split come from lifecycles training hasn't seen. The first part is harder to square with the file. 41% of all steps sit in a lifecycle that has an exact twin, which is more than I'd call a small subset.

To be fair, they split by whole lifecycle, which is the normal and more careful way to do it. The twins get through anyway because so much of the file repeats.

The paper's split (450 lifecycles for training, 150 for test) isn't published, and neither is a seed, so I made my own. I ran 20 random 75/25 splits of the released file, then 20 more where identical sequences always land on the same side. For every held-out step I checked what training had already shown.

| Split | Last step and next step seen together | Whole history and next step seen | Whole lifecycle seen |
|---|---|---|---|
| Random | 85.8% | 38.2% | 30.7% |
| Twins kept together | 78.7% | 10.7% | 0% |

![Grouped bars. Last step and next step seen together: random split 85.8 percent, twins kept together 78.7 percent. Whole history and next step seen: 38.2 and 10.7 percent. Whole lifecycle seen: 30.7 and 0 percent.](/assets/img/hold-out-the-twins/coverage-twins.svg)

*How to read it: each bar is the share of test steps whose answer was already in the training data. Lower means a harder test, closer to facing a new intrusion. Orange is a random split and grey keeps identical lifecycles on the same side, so the gap within a pair is what recognizing twins is worth. The left pair should stay high, since common two-step moves recur across different lifecycles. For a fair test of new lifecycles, the right pair should be zero.*

In a random split, almost a third of the test steps come from a lifecycle the model has already read, start to finish. The model doesn't have to predict anything for those. It has to recognize them.

The first column is the opposite of Attack Flow. There, fewer than one in ten held-out steps had ever appeared in training. Here it's 86%, and still 79% with the twins kept apart. These lifecycles reuse the same moves constantly. The single most common pair, T1071 followed by T1105, shows up 82 times, and still 68 times once the twins are collapsed. That's good news for anyone trying to predict the next step, and very good news for a counter.

## Count before you fine-tune

Same baselines as last time, plus one that looks further back. It finds the longest stretch of recent history that matches something in training and votes with whatever came next there. Every predictor can also guess that the lifecycle is over, since the paper scores that as an answer too.

| Predictor | Random split, top-1 | Random split, top-3 | Twins kept together, top-1 | Twins kept together, top-3 |
|---|---|---|---|---|
| Most common next step | 14.5% | 21.8% | 14.6% | 21.8% |
| What usually follows the last technique | 29.8% | 53.7% | 26.9% | 49.5% |
| Longest matching history | 41.7% | 61.4% | 24.0% | 48.2% |
| LANCE, as reported (their split) | 63.7% | 75.3% | not reported | not reported |

The most common next step, it turns out, is nothing at all. 694 of the 4,750 steps are the end of a lifecycle, so always guessing "done" gets about one in seven right.

![A single panel with a large "NO", footnoted as 99.73% accurate. Caption: xkcd.com presents a new "Is it Christmas" service to compete with isitchristmas.com.](/assets/img/hold-out-the-twins/xkcd-2236-is-it-christmas.png)

*[xkcd 2236, "Is it Christmas?"](https://xkcd.com/2236/) by Randall Munroe ([CC BY-NC 2.5](https://xkcd.com/license.html)). Always say no and you're right 364 days a year. Always say "done" and you're right one step in seven, which is the same trick with worse odds.*

On a random split the best counter reaches 41.7%. The model's reported 63.7% is about 22 points higher, which is a real gap. Last time the embeddings scored half of what counting did. This time the LLM looks like it earns its keep.

Now look at the right-hand columns. Keep the twins together and the longest-history counter falls from 41.7% to 24.0%. Most of those 17.7 points weren't prediction. They came from the counter finding a lifecycle it had already seen and reading off the answer. The plain follower lookup only drops three points, and with the twins kept apart it beats the fancier counter. A pair like T1071 then T1105 recurs across lifecycles that are otherwise different, so knowing what usually follows the last technique still helps on a lifecycle you've never seen. Knowing the whole history mostly helps on a lifecycle you have.

63.7% beats 41.7% by a real margin. The open question is how much of the 63.7% is the same recognition trick, and a random split can't tell you.

Hang on to that follower result, by the way. Two-step knowledge carrying over to lifecycles you've never seen, at least in data pulled from threat reports, is the one thing in this whole series that has held up both times, and I'll come back to it at the end.

## Close enough for government work

LANCE's code grades on close enough, and the paper describes it both ways. Its evaluation section says exact match decides whether a predicted technique is right, and its problem setup frames the goal as cosine similarity between embeddings. The scoring script in their repository embeds the predicted string and the true label with a small sentence encoder (all-MiniLM-L6-v2) and counts a hit when the cosine similarity is at least 0.90. Labels look like `T1566:Phishing for system access`, an ATT&CK ID plus a short description.

I wanted to know whether that rule inflates scores, so I tested it on every pair of labels in the file.

The answer is mostly no, which is to their credit. None of the 11,026 pairs of different labels reach 0.90. On clean output, guessing the wrong technique never scores as right. I rescored the best counter both ways, and the cosine rule gave exactly the exact-match numbers.

What the encoder actually reads is another story. Swap in the next technique's ID and keep the description, and 147 of 148 labels still pass. Keep the ID and drop the description, and the average cosine falls to 0.40. The scorer grades the description and barely notices the ID. A fine-tuned model that learned the label strings won't exploit that. A model that writes the right description under the wrong ID gets full credit for an answer an analyst couldn't use.

The descriptions are short summaries, and some are wrong. All 184 rows for T1105 describe it as "Exfiltrate data from compromised system." In ATT&CK, T1105 is Ingress Tool Transfer, which is bringing tools in, the opposite direction. Exact-ID scoring doesn't care, but a grader that reads the description is grading against text that can disagree with ATT&CK.

![An app store listing for TornadoGuard, which plays a loud alert when there's a tornado warning for your area. It's rated four stars from four reviews. Three five-star reviews praise its alert choices, its stability and its multiple locations. The one-star review says the app didn't warn the user about the tornado. Caption: the problem with averaging star ratings.](/assets/img/hold-out-the-twins/xkcd-937-tornadoguard.png)

*[xkcd 937, "TornadoGuard"](https://xkcd.com/937/) by Randall Munroe ([CC BY-NC 2.5](https://xkcd.com/license.html)). Four stars for everything except the one job it has. It didn't happen here, but a scorer that reads the description could do the same to a technique ID.*

## The pudding: proofed

The proof of the pudding is in the eating, so I retrained their model on both kinds of split.

Where the paper and the code disagree, I started with the paper. It specifies rank-32 LoRA adapters, an effective batch of 4 and 10 epochs. The released training script uses rank 16, no gradient accumulation and 25 epochs, so I ran that too, further down. The paper's example prompt opens with a one-line formatting rule, and I kept it. Gemma 3-4B trained in 4-bit on a single RTX 4080 SUPER, about two hours per split at the paper's settings. One seed, the same splits the counters used, scored by exact technique ID and by their cosine rule.

The number I care about most is the gap between the two splits, since both came out of the same setup. The absolute numbers came in well under theirs, though, and that needed its own look.

| Seed 0 | Retrained Gemma, exact ID | Retrained Gemma, cosine rule | Longest matching history | Follower |
|---|---|---|---|---|
| Random split | 41.4% | 41.4% | 41.7% | 30.5% |
| Twins kept together | 24.0% | 24.1% | 24.2% | 26.4% |

![Grouped bars, top-1 accuracy. Retrained Gemma: random split 41.4 percent, twins kept together 24.0 percent. Longest matching history counter: 41.7 and 24.2 percent. Follower counter: 30.5 and 26.4 percent. A dashed line marks the paper's reported 63.7 percent.](/assets/img/hold-out-the-twins/retrain-twins.svg)

*How to read it: each bar is the share of test steps a method got exactly right. Orange is a random split and grey keeps identical lifecycles on the same side. The model and the longest-history counter drop by almost the same amount once the twins stay together, and the follower barely moves. The dashed line is the score the paper reports.*

The retrained model landed at 41.4% on the random split, nowhere near the paper's 63.7% and right on top of the longest-history counter at 41.7%. More on that gap in a minute.

Keep the twins together and it fell to 24.0%, a 17.4-point drop, which is the counter's drop almost to the decimal. The follower lookup, one of the simplest things on the table, scored a little higher at 26.4%. That's a small gap. A paired test on the 1,344 test steps puts it at p = 0.04. That test treats every step as independent, and steps from the same lifecycle aren't, so I reran it resampling whole families of related lifecycles instead of single steps. The follower still scored about 2 points higher (p = 0.03). It's a small edge, and it held up under resampling, though that's one training seed and I wouldn't bet much on it surviving a few more. Exact ID and the cosine rule agreed within a tenth of a point on both splits, so the scoring question doesn't change anything here.

When I sorted the random run by whether a test step's lifecycle had a twin in training, it was pretty clear where the score came from. On twin steps the model got 85.7% and the counter 81.2%. On everything else the model got 23.9%, the counter 26.1% and the follower 28.8%. All of the model's edge was in lifecycles it had already read.

## Mind the gap

A 22-point miss on a paper's headline number (and that's Gemma's 63.7%, the lowest of the three models they report) could easily be my fault, and if it is, the twin result goes in the bin with it. In kitchen terms, I followed their recipe and my pudding came out about two-thirds as tall as theirs. Before blaming the recipe I checked my own kitchen, changing one thing at a time to see whether it would rise. Same seed for every run.

| Random split, seed 0 | Retrained Gemma, exact ID |
|---|---|
| Paper's settings, 4-bit inference | 41.4% |
| Same model, unquantized inference, as their prediction script runs it | 41.9% |
| Released script's settings (rank 16, 25 epochs, batch 1), unquantized | 42.3% |
| Released script's settings and its prompt, unquantized | 43.1% |
| Split by individual step instead of by lifecycle | 43.8% |

It barely rose. Running it unquantized, which is the bigger oven here, changed 42 of 1,181 answers, and the changes nearly cancelled out (p = 0.44). Their script's settings give it ten times as many training updates, and it gained under a point (p = 0.33). Scoring isn't it either, since exact ID and the cosine rule agree to a tenth of a point on every run where I scored both. Leaving out the end-of-lifecycle steps doesn't help, since the retrain got 68% of those and 37% of the rest.

The step-level split was my best guess. If you shuffle individual steps instead of whole lifecycles, 40% of test steps show up word for word in training, and a lookup that reads answers off longer training examples would score 75%. I figured that was where their extra points came from. It wasn't, though, since the model can't learn that trick. Their training script and mine both grade it only on its answer, never on the prompt. It got 43.8%, two points over the counter (p = 0.11).

The twin split explains most of what's left. Picture the test as two piles of questions. In the first pile a near-copy of each question was in the study material, and at the script's settings the model got 85.1% of those. In the second pile it had never seen anything like them, and it got 25.4%. To reach 63.7% with the pile sizes this split has, it would need about 55% on the second pile, more than double what it got. A perfect score on the whole first pile would still leave it needing 49% on the second. On that pile my retrains land at 24% to 27%, and the two best counters at 26% and 29%.

The last ingredient I could swap was the prompt. Their released scripts send the technique list on its own, without the formatting rule the paper describes. With that exact prompt the model got 43.1%, under a point better than with the rule (p = 0.10).

Three things are left that I can't check, and they're the ingredients I don't have.

The first is their split file. The paper says 450 lifecycles went to training and 150 to test, but not which ones, and not the seed that picked them. On most datasets that wouldn't matter much. On this one it matters a lot, because the score leans so hard on how many test steps land in the first pile. In my split about 28% of them did, and with the rates above that works out to about 42%, which is what I got. For 63.7% at the same rates, almost two-thirds of their test steps would need to be in the first pile. A lucky shuffle was the obvious explanation, so I checked it. I split the file 1,000 times over all 694 lifecycles, and 1,000 more at the paper's sizes, a random 600 cut into 450 and 150. The most twin-heavy split of the 2,000 put 45% of its test steps in the first pile, which works out to about 52%. Even on that split, 63.7% would take about 46% on the second pile, or 34% if every first-pile step were right, and nothing I ran clears 29% there. A lucky shuffle closes part of the gap, though nowhere near all of it. One more wrinkle on top of that is that their scripts read the split from a folder called `split_sim`, which isn't in the repository. The name might mean a similarity-based split, which would make their test harder, or something else entirely, and my shuffles only cover random ones.

The second is the lifecycle count. The paper says 600 lifecycles, split 450 and 150, and the file in their repository has 694. Their own numbers don't quite agree, though. They report 3,512 training and 1,240 test instances, 4,752 in all, and the 694 lifecycles in the released file hold 4,750 steps. 600 lifecycles of the same average length would come to about 4,100. My best guess is that the prediction split used nearly the whole file and the 600 is just out of date, which half my shuffles already assume. If so, their test set was about 26% of the steps, close to the 25% in mine, and the count isn't where the 20 points went. The paper also says those instance counts were lined up with the alert-correlation stage, though, so the 600 could be right and the counts off. That one I'd have to ask the authors.

The third is a step the paper mentions and the code doesn't have. Early on they say they first ground the model in security text with full fine-tuning, then add LoRA on top. The released scripts start from the stock Gemma instruct model, and so did I. If their 63.7% came from a model that had already been through that first round, my retrain is missing an ingredient, and that could close some of the gap. It might also just describe the security-tuned backbone they compare against. I can't tell from the paper.

I can't call their 63.7% wrong from here. What I can say is that I matched their released settings, prompt, inference and scoring and got 43%, with error bars that top out around 49% even when I resample whole lifecycle families. For 63.7% to hold, the model has to do something on unseen lifecycles that nothing I ran comes close to.

None of this touches the twin result for my retrain, though. The drop from 41% to 24% happens inside one kitchen, with the same model, settings and scorer, and only the split changed. If my setup were broken it would flatten both puddings, not just the one where the twins were kept apart. What it can't tell you is how their 63.7% model would do. That model would have to be much better on the second pile than mine, and a model like that should lose less when the twins are kept apart. I'd like to see that run, and it's on my list of questions below.

## Whoami, and then what

Here's why I keep coming back to the follower table, besides it edging out my retrain of their model on lifecycles neither had seen.

Nobody on a SOC floor alerts on `whoami`. Admins type it, scripts type it, the help desk types it, and a detection that pages on it gets tuned out by Thursday. But `whoami` followed by a couple more enumeration commands on the same box starts to look like someone getting their bearings, and that's worth a look. Most SIEMs can already write that as a correlation rule, something like three discovery commands from one host inside ten minutes. That works great on a pentester, who's on the clock and noisy about it. It does nothing for someone who runs `whoami` today and comes back tomorrow, which is about the most patient thing an intruder can do and also about the easiest.

`whoami` is the easiest one to picture, but discovery isn't where the problem stops. Plenty of legitimate jobs look like the later stages of an intrusion. Backup software zips up data and ships it offsite every night, deployment tools create services on remote hosts, admins push scripts out over remote PowerShell, and service accounts request Kerberos tickets all day long. An intruder does the same things for collection, exfiltration, execution, lateral movement and credential access. Any one of them on its own is normal work somewhere in the building, though several on the same host, in the order intrusions tend to follow, are worth someone's attention.

Splunk has been working on this for a while, and credit to them, they got a good part of the way there. In Enterprise Security, [risk-based alerting](https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.9/risk-based-alerting) has noisy detections write a scored finding against a user or a host, tagged with its ATT&CK technique and tactic, instead of alerting on their own. A second search escalates once an entity's risk crosses a threshold, and the [entity risk score](https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.9/risk-based-alerting/entity-risk-scoring-in-splunk-enterprise-security) looks back seven days. Splunk also [deprecated its sequence templates](https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.9/risk-based-alerting/use-risk-based-alerting-instead-of-sequence-templates-to-detect-threats), the feature that matched steps in a specific order, as of ES 8.0. Their example for rebuilding order on top of risk events uses a 600-second gap between steps.

So the risk score adds up what happened to a host, and order mostly lives in a ten-minute window you write yourself. That's the gap I want to poke at. The follower table already knows T1071 is usually followed by T1105, and the twin test says that kind of two-step knowledge carries over to lifecycles it's never seen, at least within this corpus. Picture each of those quiet events, `whoami` included, dropping a small bookmark on the host instead of an alert. When something else lands on that host the next day, the bookmarks get looked up, and the table says how often the new thing follows the old one in real intrusions. A common next step escalates the pair. A bookmark from three weeks ago counts for a lot less than one from yesterday. There's no stream processor holding a window open, just a lookup when the second event shows up.

There's a wrinkle this year, though, and most people on a SOC floor have heard its name by now. ARTEX is an open-source agent framework for autonomous pentesting, and by the time the FBI put out a [FLASH on it](https://www.ic3.gov/CSA/2026/261113.pdf) in November, people had been pointing it at real targets for months. Some intrusions went from first targeting to privileged access in under three hours. An agent like that mostly doesn't wait for tomorrow. Most of what it does moves at machine speed, which is the one case a ten-minute window already handles fine.

The line that stuck with me is from [Microsoft's write-up](https://www.microsoft.com/en-us/security/blog/2026/11/25/what-defenders-need-to-know-artex-agentic-ai-framework-threat-actors-abuse/), which names six groups using it so far. ARTEX, they say, "does not introduce new attack techniques." It walks the same ATT&CK steps people always have, faster and against more targets at once. It also writes its own tooling as it goes, which is rough on anything keyed to tool names or file hashes. That's an argument for scoring by technique, which is what a follower table does. So whatever I build has to hold up both ways, no worse than a window when the steps land seconds apart and better when someone patient spreads them over days.

Maybe that's RBA with extra steps, and maybe it's a real improvement. This data can't tell me either way, because it only has attacks in it. Admins run `whoami` and then `net user` every day, and backup servers archive and copy data every night, so a table that only knows how often attackers make those moves will escalate every busy admin and every backup server in the building. The number that matters is how much more often a pair shows up in intrusions than in normal work, and for that you need normal work.

It won't help everywhere, either. Dumping LSASS or deleting shadow copies almost never happens as part of someone's normal day, so those already earn an alert on their own and a bookmark adds nothing. Bookmarks are for the steps attackers and admins both take.

That's part 3, and I've got better data for it than I expected. Renzon Cruz, who leads incident response at Unit 42, built a 15-machine lab for his Agentic Incident Response project and pointed ARTEX at it. He [published the logs](https://huggingface.co/datasets/r3nzsec/air-ds-2026-001-artex-mizan-chain), simulated users and all, which as far as I can find is still the only public log set from an AI agent's intrusion. I already tried the counters from this file on it, using my own first pass at mapping its commands to ATT&CK, and the follower table got about 7%. My retrains of their model did a little worse, about 5%. Techniques pulled from written reports and commands pulled from a live log aren't the same animal, which is exactly why part 3 needs real logs. Even that run had a [73-minute stretch](https://agenticir.si/research/artex-vs-mizan-chain-part-2) between two related steps, which is a long time for a ten-minute window. For the patient human version there's DEDALE, an 8-day campaign that follows two weeks of normal activity. For normal work at scale, Microsoft released GUIDE, 1.6 million real SOC alerts grouped into about a million incidents, each graded true positive, benign or false positive by the customer's analysts. I want to see whether bookmarks scored by what usually comes next catch both kinds of attack with fewer escalations than a ten-minute window or a seven-day sum, and whether that holds at every stage of an intrusion, well past the enumeration at the start. The same table should help after a confirmed step too. It knows which steps usually come before and after that one, so a responder knows which drawers to check first for the rest of the intrusion. The LANCE half I skipped, mapping live sensor alerts to ATT&CK techniques, is also exactly the step that would feed a table like this, so I may end up circling back to it.

## What I'd ask this time

Last time's list still applies. This paper adds a few:

- How many test lifecycles have an exact twin in training? With half the file duplicated, that number changes what the score means. Deduplicate before you split, or report both.
- What does an n-gram get on your split? A longest-history counter is a few dozen lines of code and gets 41.7% on a random split of this file, so it's a cheap number to put next to 63.7%.
- Which number is the metric? If the paper says exact match and the code measures embedding similarity, report both. Grade the technique ID, since that's what an analyst would act on.
- Where's the split file, and how was it made? Without it, nobody can check how many twins your test set had.
- How does your model do with the twins kept together? A model that really scores 63.7% should hold up better there than my retrain did, and that's the number that would settle this.
- Does the paper match the code? The paper describes 600 lifecycles, while its own instance counts add up to the 694 in the released file. The paper's LoRA settings differ from the training script. Small things, but each one is a place a reader can't follow you.

## Limits

These lifecycles are technique lists that MITREtrieval extracted from written threat reports, replayed in order. Like Attack Flow, that's a reconstruction. The order is whatever the report and the extraction produced, and nobody timestamped it.

My splits aren't theirs. I can say a random split of the released file puts 31% of test steps in a lifecycle training has already seen. I can't say their split did. The retrain is one seed. It matches their released settings, prompt, inference and scoring and still lands more than 20 points under their reported score, and "Mind the gap" is as far as I could chase that. The comparison inside the same pipeline is the part I'd stand behind.

Keeping twins together only catches exact copies, so I also chained lifecycles one technique apart into families and held each family out together. It barely moved anything. The counters shifted by under a point, and on the twins-kept-together run the model did no better on lifecycles with no close neighbor in training (24.3%) than it did overall. The 10.7% in the coverage table is mostly shared openings, the same first few techniques turning up at the start of unrelated lifecycles.

The released lifecycle file sits in the alert-correlation half of their repository, and their prediction scripts read split files that aren't published, so I'm assuming this file is what the prediction model trained on.

None of this touches the alert-correlation half, which maps live sensor alerts to techniques and is where I'd expect the real value for a SOC to be.

Last time, one coverage check told me most next steps had never been seen before, and the models never stood a chance. This time the same check said most steps had been seen before, and that's why a twin check was the first thing worth running. Once the twins stayed apart, my retrain of their 4B model and a few dozen lines of counting landed within a couple of points of each other, and the one on top was the same two-step table as last time.

The code and results are on GitHub at [apt-next-step](https://github.com/itotallyforgot/apt-next-step). Their repository has no license, so the code downloads the lifecycle file from a pinned commit instead of copying it.

