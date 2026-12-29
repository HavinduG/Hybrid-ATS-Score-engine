# Reading order: what is checked and how

Step 8.7. Code: `parsing/layout.py` (unchanged), `parsing/pdf_parser.py`, `compatibility/probe.py`
(`side_by_side`), rules ORD-001 and ORD-003. Figures: [COMPATIBILITY_ACCURACY_V2.md](COMPATIBILITY_ACCURACY_V2.md).

## Principle

Two columns, tables, sidebars and cards are **not** problems. A deduction needs proof that the text
this engine read really mixes two passages. If that cannot be shown, nothing is deducted.

## The gap that step 8.7 closes

Some programs store two columns line by line: left line 1, right line 1, left line 2, and so on. With
a normal space between the columns the layout analysis still separates them. With a space as narrow
as a blank it cannot, and both halves become one line:

```
Published 7 peer-reviewed papers, including 2 as first Started a reading circle for new residents
```

Until 1.1.0 this passed, because the order in the file and the order read were the same. Two known
documents therefore scored 100 (`research-stored-line-by-line`, `fin-stored-line-by-line`).

## How it is found now

1. **Same start.** Several neighbouring lines have a word that starts at the same place inside the
   line (within 0.6 pt).
2. **No chance.** Four lines are enough if at least half have an unusually wide space (1.5 × the usual
   one of that line) before that word. Six lines are enough without wide spaces, because a justified
   column ends exactly at the gap.
3. **Running text.** The median length of both halves is at least 20 letters. Shorter halves are table
   cells, labels, periods or skill grids, which are rightly read row by row.
4. **Really mixed.** At least three (`merged_line_min_count`) of the lines that were read contain the end of the left half
   directly followed by the start of the right half. Without this step there is no finding.

A failure names the page, the area and the number of lines. All steps have fixed limits: 20,000 letters per
page, 100 lines per search, one word start per 0.6 pt.

## Cases

| Layout | Result |
|---|---|
| Two or three columns, sidebar left or right, uneven widths, side stored first | read in order, no finding |
| Columns stored line by line, clear space between them | read in order, no finding |
| Columns stored line by line, space as narrow as a blank | mixed: `fail`, root cause `column_order` |
| Period and entry side by side, ruled or not | read row by row, no finding |
| Other layout on the second page | each page is analysed on its own |
| Word columns | the file stores the order itself; no geometry is claimed |

## What stays open

- Fewer than four mixed lines, or halves shorter than 20 letters.
- A right-to-left or vertical script was not tested.
- Page positions in Word files are unknown without rendering. Overlap and page edge stay
  `not_evaluated` there.
- A sensible order is a convention. For a sidebar both "side first" and "main text first" can be right;
  the labels state one of them.
