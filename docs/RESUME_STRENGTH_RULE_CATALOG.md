# Resume Strength: rule catalogue

Policy 1.1.0 ([file](../config/resume_strength/v1.1.0.yaml)), phase 9.1B. 43 rules. **Two scored rules passed their synthetic test and may count as an experiment: RS-ACH-001, RS-ACH-003.** All other scored rules stay open. All are
uncalibrated. A test compares this document with the policy file, which holds all fields of every rule.

## How to read it

| Term | Meaning |
|---|---|
| objective / heuristic / advisory / unsupported | the text decides it / depends on context and can be wrong / matter of opinion or purpose / cannot be evaluated reliably here |
| scoring | may count after its analyser has passed the test of the [evaluation plan](RESUME_STRENGTH_EVALUATION_PLAN.md) |
| experimental | shown as an experiment, never counted |
| advisory | advice, never counted |
| none | not evaluated at all; no state is reported |
| deterministic / linguistic | fixed rules / clause reading or the installed spaCy model |
| presence / absence | met if something was found, whose place must be named / met if a fault was not found; the fault must be located |

## Overview

| | Number | Rules |
|---|---|---|
| scoring | 16 | ACH-001, ACH-002, ACH-003, LNG-001, LNG-002, LNG-004, CNT-001, CNT-002, CNT-003, CNT-004, CNT-005, CNT-006, CNT-007, CNT-008, EVD-001, EVD-003 |
| imported | 1 | CMP-001 |
| experimental | 10 | ACH-006, ACH-007, ACH-008, ACH-009, LNG-003, LNG-005, LNG-007, EVD-002, EVD-004, EVD-005 |
| advisory | 12 | ACH-004, ACH-005, LNG-006, LNG-008, LNG-009, LNG-012, CNT-009, CNT-010, CNT-011, CNT-012, EVD-006, EVD-007 |
| none | 4 | ACH-010, LNG-010, LNG-011, EVD-008 |
| suitable for deterministic code | 22 | ACH-004, ACH-005, LNG-001, LNG-002, LNG-003, LNG-004, LNG-005, LNG-008, LNG-009, CNT-001, CNT-002, CNT-003, CNT-004, CNT-005, CNT-006, CNT-007, CNT-008, EVD-001, EVD-003, EVD-004, EVD-005, EVD-006 |
| need linguistic analysis | 10 | ACH-001, ACH-002, ACH-003, ACH-006, ACH-007, ACH-008, ACH-009, LNG-006, LNG-007, EVD-002 |
| need a person | 2 | LNG-012, CNT-010 |
| only advice | 4 | CNT-009, CNT-011, CNT-012, EVD-007 |
| cannot be evaluated reliably now | 4 | ACH-010, LNG-010, LNG-011, EVD-008 |

## Phases

| Phase | Scored first | Then, without effect on the number |
|---|---|---|
| 9.1B | ACH-001, ACH-002, ACH-003 | ACH-004, ACH-005, ACH-006, ACH-007, ACH-008, ACH-009 |
| 9.1C | LNG-001, LNG-002, LNG-004 | LNG-003, LNG-005, LNG-006, LNG-007, LNG-008, LNG-009 |
| 9.1D | CNT-001, CNT-002, CNT-003, CNT-004, CNT-005, CNT-006, CNT-007, CNT-008, EVD-001, EVD-003 | CNT-009, CNT-011, CNT-012, EVD-002, EVD-004, EVD-005, EVD-006, EVD-007 |
| 9.1E | CMP-001 | – |
| later | – | ACH-010, LNG-010, LNG-011, LNG-012, CNT-010, EVD-008 |

## Achievements and impact (0.30)

| Rule | Objective | Class | Eligibility | Method | Proof | Phase | Profiles |
|---|---|---|---|---|---|---|---|
| RS-ACH-001 | Each described job or project names at least one concrete completed activity. | heuristic | scoring | linguistic | presence | 9.1B | all |
| RS-ACH-002 | At least one result of the person's own work is stated, with or without a number. | heuristic | scoring | linguistic | presence | 9.1B | all |
| RS-ACH-003 | At least one described activity is clearly the person's own contribution. | heuristic | scoring | linguistic | presence | 9.1B | all |
| RS-ACH-004 | A stated result has a number with a meaning. | advisory | advisory | deterministic | presence | 9.1B | all |
| RS-ACH-005 | Numbers taken as results are no dates, phone numbers, versions, addresses or room numbers. | objective | advisory | deterministic | absence | 9.1B | all |
| RS-ACH-006 | A problem or an improvement is described with what was done about it. | heuristic | experimental | linguistic | presence | 9.1B | all |
| RS-ACH-007 | The scope or setting of the work is given, such as users, size, kind of client or duration. | heuristic | experimental | linguistic | presence | 9.1B | all |
| RS-ACH-008 | A project states what became of it. | heuristic | experimental | linguistic | presence | 9.1B | all |
| RS-ACH-009 | Large claims of success have a described activity behind them. | heuristic | experimental | linguistic | absence | 9.1B | all |
| RS-ACH-010 | A stated result is true, and as important as it sounds. | unsupported | none | not_evaluable | presence | later | all |

| Rule | Applies | States | If uncertain | Why it matters | Advice | Limits |
|---|---|---|---|---|---|---|
| ACH-001 | At least one job, project, study or voluntary activity is described. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | A reader can only picture work that is named: what was done, and to what. | Describe the specific feature, application, process, product or group of people you worked on, and what you did. | Closed word classes, English only. In a synthetic test 3 of 87 accepted statements were not concrete. Counted per entry, so ten weak lines beside one concrete line are not seen. Entries without any description belong to RS-CNT-008. |
| ACH-002 | At least one job, project, study or voluntary activity is described. | met, unmet, unknown, n/a | Open if no result is recognised. The analyser never answers unmet, because steady or confidential work often has none to name. | A result shows what the work was good for. Words are enough; a number is not needed. | Include a documented outcome if one is available. Words are enough. If you do not know of a result, leave it out. | Not counted, because its analyser missed the recall target. Whether the result is true, or was caused by the person, cannot be checked. One result is enough; more earn nothing. |
| ACH-003 | At least one job, project, study or voluntary activity is described. | met, unmet, unknown, n/a | Open if the text speaks only of a team or company; that is not proof of no contribution. | Descriptions of a team or employer do not show what this person did. | Name your own part next to the result of the team. | Uses the word classes of step 8.7A. One clear statement is enough, so other statements may still be about a team. English only. |
| ACH-004 | A result is stated. | met, unmet, unknown, n/a | Open if the meaning of the number is unclear. | Numbers can help a reader, but many good results have none. | Only if you know a figure, add it. Never estimate or invent one. | Never scored: jobs differ in how far results can be counted. |
| ACH-005 | A number stands in a described activity. | met, unmet, unknown, n/a | A number of unknown kind is not used at all. | A guard for the other rules: a number alone earns nothing. | Say what the number counts, if it is not clear. | The kind of a number is recognised by form and neighbouring words. |
| ACH-006 | At least one job, project, study or voluntary activity is described. | met, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | Cause, action and effect together are easy to follow. | If you solved a problem, name the problem, your step and the effect. | Many jobs consist of steady work and not of improvements, so its absence is no fault. |
| ACH-007 | At least one job, project, study or voluntary activity is described. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | The same task means something else for five users than for a whole city. | Add the setting where it helps and is not confidential. | A large scope is no better than a small one; only that it is named counts. |
| ACH-008 | A project is described. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | Finished, in use, handed in or stopped: readers ask for it. | Add the state of the project in a few words. | A project that ended early can still be good work. |
| ACH-009 | A claim of success is made. | met, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | A claim without the work behind it gives a reader nothing to go by. | Describe the work that led to it, or leave the claim out. | Recognised only where a verb of success has an object without content. Shows only that no description was found, not that the claim is wrong. |
| ACH-010 | A result is stated. | – | Never decided. | A CV is self-reported. | None. | Would need sources outside the CV. |

## ATS compatibility (0.25)

| Rule | Objective | Class | Eligibility | Method | Proof | Phase | Profiles |
|---|---|---|---|---|---|---|---|
| RS-CMP-001 | Software can read the file, as measured by the ATS compatibility score. | objective | imported | imported | presence | 9.1E | all |

| Rule | Applies | States | If uncertain | Why it matters | Advice | Limits |
|---|---|---|---|---|---|---|
| CMP-001 | Always. | – | Its minimum, bounds, coverage and missing prerequisites carry over. | What cannot be read cannot convince. | See the findings of the compatibility score. | No second analysis. The limits are those of the compatibility score, such as unchecked page edges in Word files. |

## Language and clarity (0.20)

| Rule | Objective | Class | Eligibility | Method | Proof | Phase | Profiles |
|---|---|---|---|---|---|---|---|
| RS-LNG-001 | No statement appears twice word for word. | objective | scoring | deterministic | absence | 9.1C | all |
| RS-LNG-002 | No placeholder of a template was left in the text. | objective | scoring | deterministic | absence | 9.1C | all |
| RS-LNG-003 | Descriptions avoid vague words where a concrete one is possible. | heuristic | experimental | deterministic | absence | 9.1C | all |
| RS-LNG-004 | No single statement is so long that it has to be read twice. | heuristic | scoring | deterministic | absence | 9.1C | all |
| RS-LNG-005 | Descriptions do not repeat the same content in other words. | heuristic | experimental | deterministic | absence | 9.1C | all |
| RS-LNG-006 | Descriptions lead with the activity. | advisory | advisory | linguistic | presence | 9.1C | all |
| RS-LNG-007 | Verb forms within one entry are consistent. | heuristic | experimental | linguistic | absence | 9.1C | all |
| RS-LNG-008 | Set phrases about character are rare or have an example. | advisory | advisory | deterministic | absence | 9.1C | all |
| RS-LNG-009 | Filler words that change nothing are rare. | advisory | advisory | deterministic | absence | 9.1C | all |
| RS-LNG-010 | Words are spelled correctly. | unsupported | none | not_evaluable | absence | later | all |
| RS-LNG-011 | Sentences are grammatical. | unsupported | none | not_evaluable | absence | later | all |
| RS-LNG-012 | A person outside the field understands the descriptions. | advisory | advisory | human | absence | later | all |

| Rule | Applies | States | If uncertain | Why it matters | Advice | Limits |
|---|---|---|---|---|---|---|
| LNG-001 | The CV has at least two statements. | met, unmet, unknown, n/a | Open if parts of the text were read doubled by the parser. | The same sentence under two jobs says nothing about either. | Keep it once and describe what was different in the other job. | Headings, employers and skills may repeat. Same meaning in other words is not found. Not counted again if compatibility failed for: duplicate_text. |
| LNG-002 | Always. | met, unmet, unknown, n/a | Unusual brackets stay open. | Text such as 'Your name here' shows that the CV was not finished. | Replace or delete it. | A fixed list of placeholders and patterns; others are not found. |
| LNG-003 | At least one job, project, study or voluntary activity is described. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | 'Various tasks' leaves the reader guessing. | Name one or two of the tasks. | The same sentence usually fails RS-ACH-001. It must not cost twice, so it is not scored. |
| LNG-004 | The CV has at least one statement. | met, measured, unmet, unknown, n/a | Open if line breaks were lost, so that several statements look like one. | Very long statements hide their main point. | Split it, one point each. | Only extreme lengths. The limit is set in 9.1C before the frozen test and is a convention, not a law. |
| LNG-005 | The CV has at least two statements. | met, unmet, unknown, n/a | Open below a high similarity. | Repetition uses space that new information could use. | Merge the two. | Similar jobs have similar descriptions for good reason. |
| LNG-006 | At least one job, project, study or voluntary activity is described. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | Activity first is quick to read. | Start with what you did, if it fits. | Style. Passive voice, noun phrases and fragments are normal in CVs and are no fault. |
| LNG-007 | An entry has at least two sentences with a verb. | met, unmet, unknown, n/a | Open if the tagger is unsure or the entry is current. | A change of tense makes it unclear what is finished. | Use past forms for finished work. A current job may mix both. | Needs the installed spaCy model; short fragments are often tagged wrongly. |
| LNG-008 | Always. | met, unmet, unknown, n/a | Counted as advice only. | 'Team player' is in many CVs and tells little. | Show it with an example or drop it. | A short own word list. Some job descriptions ask for exactly these words. |
| LNG-009 | Always. | met, unmet, unknown, n/a | Counted as advice only. | Shorter is easier to scan. | Drop words that can go without loss. | Style, and different in every language variety. |
| LNG-010 | Always. | – | Not evaluated. | Typing errors distract. | Use the spelling check of your word processor. | No offline dictionary is installed. Names, products and British or American forms would be reported wrongly without one. |
| LNG-011 | Always. | – | Not evaluated. | Unclear grammar can change the meaning. | Ask someone to read it. | No offline grammar checker is installed. The spaCy model finds word classes, not errors, and understandable non-native English is no fault. |
| LNG-012 | Always. | unknown | Always open for software. | Only a reader can say so. | Let someone outside your field read it. | Readability formulas count syllables and are misleading for lists and technical words. None is used. |

## Content completeness (0.15)

| Rule | Objective | Class | Eligibility | Method | Proof | Phase | Profiles |
|---|---|---|---|---|---|---|---|
| RS-CNT-001 | The CV gives at least one way to reach the person. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-002 | At least one job, project, internship or voluntary activity is present. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-003 | Education or training is present. | objective | scoring | deterministic | presence | 9.1D | student_graduate, early_career |
| RS-CNT-004 | Skills are named, in a list or in the descriptions. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-005 | Each job names a role and an employer or client. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-006 | Each job has a period. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-007 | No period contradicts itself. | objective | scoring | deterministic | absence | 9.1D | all |
| RS-CNT-008 | The two latest jobs or projects have a description. | heuristic | scoring | deterministic | presence | 9.1D | all |
| RS-CNT-009 | A short summary, where it helps. | advisory | advisory | advice | presence | 9.1D | senior, career_changer |
| RS-CNT-010 | Certificates that matter in the field are named. | advisory | advisory | human | presence | later | all |
| RS-CNT-011 | Details of early studies do not take the place of later work. | advisory | advisory | advice | absence | 9.1D | mid_career, senior |
| RS-CNT-012 | Experience that carries over to the new field is pointed out. | advisory | advisory | advice | presence | 9.1D | career_changer |

| Rule | Applies | States | If uncertain | Why it matters | Advice | Limits |
|---|---|---|---|---|---|---|
| CNT-001 | Always. | met, unmet, unknown, n/a | Open if contact details may be in a part that software cannot read. | Without it nobody can answer. | Add an e-mail address or a phone number. A postal address or photo is not needed. | One channel is enough. Whether it works is not tested. Not counted again if compatibility failed for: contact_details. |
| CNT-002 | Always. | met, unmet, unknown, n/a | Open if a section could not be assigned. | Readers look for something the person has done. | Add a job or a study, private or voluntary project. | All kinds count the same. No minimum number or length. Not counted again if compatibility failed for: section_headings. |
| CNT-003 | For students, graduates and people early in their career. | met, unmet, unknown, n/a | Open without a career profile, because later it matters less. | Early in a career it is often the main qualification. | Add your school, study or training with its dates. | Neither the level nor the institution is judged. Not counted again if compatibility failed for: section_headings. |
| CNT-004 | Always. | met, unmet, unknown, n/a | Open if the CV has a skills section with only unknown names. | Readers and software look for them. | Name the skills you use, where they fit. | Depends on the skills list of this engine; rare skills may be unknown to it. |
| CNT-005 | The CV has jobs. | met, measured, unmet, unknown, n/a | Open for entries marked as uncertain by extraction. | Both are needed to understand an entry. | Add the missing one. 'Confidential client' or 'self-employed' is fine. | Unusual layouts can hide a title from extraction. Not counted again if compatibility failed for: section_headings. |
| CNT-006 | The CV has jobs. | met, measured, unmet, unknown, n/a | Open if a date was found but not assigned. | Without a period the order of the jobs is unclear. | Add at least the years. | Length and gaps are not judged. Not counted again if compatibility failed for: date_format, detached_dates. |
| CNT-007 | The CV has at least one period. | met, unmet, unknown, n/a | Open for dates that can be read in two ways. | An end before its start is nearly always a typing error. | Correct the date. | Overlapping jobs are normal and are not reported. Not counted again if compatibility failed for: date_format, detached_dates. |
| CNT-008 | The CV has jobs or projects. | met, measured, unmet, unknown, n/a | Open if a description may belong to another entry. | A title alone does not say what the work was. | Add one or two lines on what you did there. | 'Two' is a convention. Older entries may stay short. Not counted again if compatibility failed for: section_headings. |
| CNT-009 | Useful for career changers and long careers. | met, unmet, unknown, n/a | Counted as advice only. | It can explain a change of direction in two lines. | Consider two or three lines on what you do and look for. | Many good CVs have none. |
| CNT-010 | Only in fields with usual certificates. | unknown | Always open for software. | In some fields they are required, in others unusual. | Name current certificates that matter for your field. | This engine does not know the customs of a field. |
| CNT-011 | For long careers. | met, unmet, unknown, n/a | Counted as advice only. | Later work is usually more informative. | Shorten course lists if later work needs the space. | A matter of taste. |
| CNT-012 | For career changers. | met, unmet, unknown, n/a | Counted as advice only. | A reader may not see the connection. | Say which part of the earlier work helps in the new field. | Which field is meant is known only to the person. |

## Professional evidence (0.10)

| Rule | Objective | Class | Eligibility | Method | Proof | Phase | Profiles |
|---|---|---|---|---|---|---|---|
| RS-EVD-001 | At least one named skill also appears in described work, a project or studies. | objective | scoring | deterministic | presence | 9.1D | all |
| RS-EVD-002 | Technologies stand with the activity they were used for. | heuristic | experimental | linguistic | presence | 9.1D | all |
| RS-EVD-003 | A stated total of years does not exceed what the dates of the CV can cover. | heuristic | scoring | deterministic | absence | 9.1D | all |
| RS-EVD-004 | Two places do not contradict each other. | heuristic | experimental | deterministic | absence | 9.1D | all |
| RS-EVD-005 | Statements about high expertise have some described use. | heuristic | experimental | deterministic | absence | 9.1D | all |
| RS-EVD-006 | Skills are not repeated in piles of keywords. | objective | advisory | deterministic | absence | 9.1D | all |
| RS-EVD-007 | Work that can be shown is linked. | advisory | advisory | advice | presence | 9.1D | all |
| RS-EVD-008 | Statements of the CV are true. | unsupported | none | not_evaluable | presence | later | all |

| Rule | Applies | States | If uncertain | Why it matters | Advice | Limits |
|---|---|---|---|---|---|---|
| EVD-001 | The CV names skills. | met, unmet, unknown, n/a | Open if the only place may be hidden or a list of keywords. | A skill in use says more than its name in a list. | Mention one of your main skills where you used it. | One is enough. A plain skills list is legitimate, and nobody has to show every skill. |
| EVD-002 | Descriptions name technologies. | met, measured, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | 'Python' under a job may mean anything from a course to a product. | Say what you used it for. | A line 'Technologies: ...' under a job is common and fine. |
| EVD-003 | The CV states years of experience. | met, unmet, unknown, n/a | Open if dates are missing or some jobs may have been left out. | A reader will compare the two. | Correct the figure, or add the missing jobs in a line. | Says nothing about honesty: older jobs are often left out on purpose. Then the rule stays open. |
| EVD-004 | A fact is stated twice. | met, unmet, unknown, n/a | Open unless both places speak of the same thing. | Contradictions make a reader doubt both places. | Check which one is right. | Whether two entries mean the same job is often unclear. |
| EVD-005 | The CV claims a high level. | met, unmet, unknown, n/a | Open if the sentence cannot be read safely; never counted as a fault. | 'Expert' alone cannot be judged. | Describe where you used it, or name the skill without a level. | The level itself cannot be verified. |
| EVD-006 | Always. | met, unmet, unknown, n/a | Uncertain regions earn nothing and cost nothing. | Repetition earns nothing here and reads badly. | Name each skill once in the list. | Uses step 8.3. A normal skills list is not a pile. |
| EVD-007 | Useful in fields with public work. | met, unmet, unknown, n/a | Counted as advice only. | A link lets a reader look for themselves. | Add a link if the work is public and yours to show. | Links are never opened. Much good work cannot be shown. |
| EVD-008 | Always. | – | Never decided. | A CV is self-reported. | None. | Would need sources outside the CV. Nothing here may be called verified. |

## The same words, several rules

| Text | Counts in | Does not count in |
|---|---|---|
| "Worked on various tasks" | ACH-001 | LNG-003 (vague wording) |
| A job without any description | CNT-008 | ACH-001, which looks only at described entries |
| A large claim without described work | – | ACH-009, EVD-005 |
| Contradicting dates | CNT-007 | EVD-004 |
| Contact details in an unreadable part of the file | ATS compatibility | CNT-001 |

## Left out on purpose

Employment gaps, length of employment, employer or university, number of pages, photo, age and other personal characteristics, a target number of figures, and
words of a job description. Example of the difference between rules: "Worked on a website" fails ACH-001. "Developed a responsive booking interface using
Next.js" meets it. "Improved scheduling by introducing online booking" may also meet ACH-002, but only if the person really did that: the engine cannot check it, and no
advice may suggest it as wording to copy.
