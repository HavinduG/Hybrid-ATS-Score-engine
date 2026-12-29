# Resume Strength: human rubric (version 1.0, draft)

How people judge the presentation of a CV, independently of the engine. **No one has used it yet, there are no answers, and none may be generated.** It has to be tried on
invented CVs by two people before it is frozen. Style and abstain rules follow [HUMAN_SCORING_RUBRIC.md](HUMAN_SCORING_RUBRIC.md).

## Ground rules

* You see the CV, the career profile the person chose, and this rubric. Nothing else: **no** rule catalogue, weights, engine result, prediction or score of another product.
* Work alone. Do not use the engine or an AI tool.
* Judge the document, not the person. Name, age, gender, nationality, photo, address, gaps, length of employment, employer and university are **not** part of it.
* No job description is involved. Do not imagine a job.
* You cannot know whether a statement is true. Judge how it is presented.
* British and American spelling, passive voice, sentence fragments, technical terms and understandable non-native English are fine.
* If you cannot decide, choose `cannot_tell` and say why. Never guess to fill a gap.

## Part 1: single statements

For each marked statement (job, project or study line):

| Question | Answers |
|---|---|
| `activity` | `concrete`, `vague`, `none`, `cannot_tell` |
| `own_part` | `clear`, `unclear`, `someone_else`, `cannot_tell` |
| `result` | `stated`, `not_stated`, `cannot_tell` |
| `number_meaning` | `result`, `scope`, `other` (date, version, phone …), `no_number`, `cannot_tell` |
| `understood_at_once` | `yes`, `second_reading`, `no` |

Examples, invented:

| Statement | activity | own_part | result |
|---|---|---|---|
| Worked on a website. | vague | clear | not_stated |
| Developed a responsive appointment booking interface using Next.js. | concrete | clear | not_stated |
| Introduced online booking, so patients no longer had to phone. | concrete | clear | stated |
| The team won an award for the new warehouse. | none | someone_else | stated |
| Cared for 12 residents on the night shift. | concrete | clear | not_stated (12 is `scope`) |

## Part 2: seven areas

One level per area. **The anchors decide, not the feeling.**

| Area | 1 weak | 2 mixed | 3 good | 4 very good |
|---|---|---|---|---|
| Clarity | most statements need a second reading | several do | one or two do | everything is clear at once |
| Professional presentation | unfinished: placeholders, repeated parts, mixed structure | several careless places | one or two | none |
| Specificity | almost no concrete activity | concrete in the minority of entries | concrete in most entries | concrete in every important entry |
| Achievements and impact | no result can be found | one, unclear | one or more clear results, with or without numbers | clear results in the most important entries, and the person's part is clear |
| Completeness for the career level | basics are missing (contact, what the person did) | one basic or several useful details missing | basics present, one useful detail missing | nothing a reader would ask for |
| Evidence quality | skills and claims without any described use | few have one | the main ones have one | the main ones are shown in described work with a clear part of the person |
| Readability | very hard to find anything | takes effort | quick to scan | main points visible at once |

Completeness by career level: a student may have projects and studies in place of employment. A senior person needs no course list. A career changer may describe earlier work briefly.
A summary, certificates and links are never required.

## Part 3: overall judgement, optional

Only after part 2, on a separate sheet, without calculating it from part 2:

| Level | Meaning |
|---|---|
| A | I would change nothing important |
| B | Good; small improvements |
| C | Usable; clear improvements needed |
| D | A reader learns too little |
| E | Has to be written again |

No percentages. A person cannot give reliable points out of 100 without a formula, and a formula would be ours.

**Abstain** if the text cannot be read, the language is not yours, or three or more areas are `cannot_tell`.

## Three kinds of agreement, never mixed

| Kind | Compares | Measure | Shows | Does not show |
|---|---|---|---|---|
| 1 Checks | part 1 with the decision of a rule | precision, recall, share left open | whether an analyser reads correctly | whether the rule matters |
| 2 Categories | part 2 levels with category results | order of pairs, weighted kappa between people | whether a category follows what people see | whether the weights are right |
| 3 Overall | part 3 with the score | rank correlation, with interval | whether the whole points the same way | accuracy in points |

Agreement between the two people comes first. If they disagree on an area (weighted kappa below 0.6, provisional), the anchors are unclear and that area cannot test the engine.
Disagreements are discussed only after both sheets were handed in; both first answers are kept.

## State

Draft. Sheets, statement selection and the check tool do not exist. The 512 rows, workbooks and packages of the earlier reviews are unchanged and have nothing to do with this rubric.
