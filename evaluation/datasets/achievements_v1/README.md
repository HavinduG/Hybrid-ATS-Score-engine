# achievements_v1: statements and CVs for the achievements rules (phase 9.1B)

Synthetic. Written and labelled on 2026-12-29 by the author of the rules (an AI assistant), **before** the analyser existed. No other person has reviewed the labels and no real CV is in it.
Results say how the analyser reads wording of this kind. They are no accuracy on real CVs. The author of the test split is also the author of the code, so the test split is unseen by the
rules but not independent.

| File | Use |
|---|---|
| `dev.txt`, `dev_cvs.txt` | read and tuned against |
| `val.txt`, `val_cvs.txt` | read, errors looked at, then tuned against once |
| `test.txt`, `test_cvs.txt` | frozen by hash in `frozen.json` before the code; run once |
| `dev2.txt`, `dev3.txt` | 50 statements each, written **after** a first version of the code, as unseen wording to learn from; labels not frozen; no evidence of quality |
| `pairs.txt` | controlled changes; expected direction |

## One statement per line

`id | occupation | career | activity | own | result | numbers | flags | statement`

| Field | Values |
|---|---|
| activity | `c` concrete: says what was done and to what; `v` vague; `n` no activity of the person |
| own | `y` the person's own part is clear, including help and shares of teamwork; `u` only "we" or a passive without a person; `n` somebody else, a wish, a denial, learning or mere presence |
| result | `q` in words, `m` with a number, `n` none |
| numbers | figures that say something about the work or its result, as plain numbers; before and after both; `-` none |
| flags | `third` other people's success, `noise` numbers that must earn nothing, `plan`, `neg`, `claim`, `conf` confidential, `tmpl` template or embedded instruction, `passive`, `-` |

`?` in a field: people could reasonably disagree; left out of that field's numbers.

## Rules of labelling

* **Concrete** needs an object that a reader can picture. A verb alone is not enough ("Developed various solutions" is vague); an unusual verb is no fault. "Worked on X" and "Involved in X" do not say
  what was done: vague.
* **Result**: (1) something changed (faster, fewer, solved, possible, in use, won); (2) something was finished or put into use (introduced, launched, completed, delivered, migrated, restored,
  published, passed an audit); (3) a count of finished pieces of work (120 requests a month, 300 invoices). Making something ("developed", "built", "wrote", "configured") is an activity and no
  result by itself.
* **No result**: people looked after, taught or led, size of a site, budget or team (that is scope); purposes ("to improve"); responsibilities ("responsible for improving"); expected or
  planned effects.
* Numbers that say how much, how many, how often or how long about the work are listed. Dates, years of experience, ages, versions, standards, phone and room numbers, grades, working hours and
  salaries are not.
* The size of a number, a well-known employer or a high rank never matters.

## CVs

`#id | occupation | career | format`, then `!001=met/open/all 002=met|open 003=met|open|unmet`: entries with a concrete activity, entries that may stay open, described entries.
`##` section heading, `**` bold line, `{white}` and `{tiny}` hidden text, everything else is a normal line.
Result in no statement is labelled `open`, never as a fault: many jobs consist of steady work.
