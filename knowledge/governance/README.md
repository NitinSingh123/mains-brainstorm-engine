# Governance knowledge pack

- `syllabus.yaml` — the GS-II governance syllabus lines (official wording) split into practice topics, with keywords.
- `pyqs.csv` — the PYQ bank. One row per question, **copied verbatim from the UPSC paper**.
- `answer-keys/` — one reviewed question map per PYQ you want to practise (see
  `../federalism/answer-keys/gs2-fed-001-governor.yaml` for the format).

## pyqs.csv columns

| column | required | notes |
|---|---|---|
| `question` | yes | exact text, quoted if it contains commas |
| `year` | yes | e.g. 2019 |
| `marks` | no | 10 or 15 |
| `word_limit` | no | 150 or 250 |
| `paper` | no | defaults to GS2 |
| `topic` | no | a topic id from `syllabus.yaml`; if empty, the question is auto-tagged by keywords |
| `id` | no | defaults to `pyq-<year>-<row>`; a map can point at it with `pyq_id:` |

A PYQ only becomes practisable once a map exists for it. The app matches a PYQ to its map by the map's
`pyq_id` or by identical question text. The Syllabus coverage view shows which PYQs still need a map.
