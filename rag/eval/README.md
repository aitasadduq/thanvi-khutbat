# Test questions for the search (RAG_PLAN.md §8)

Tab-separated files, read by `rag/evaluate.py`. Right answers are `volume:printed page`; any one of them counts.

| File | Rows | What it is |
|---|--:|---|
| `stories.tsv` | 45 | stories and parables from the index, reworded in Urdu (`ur`), English (`en`) and Roman Urdu (`roman`) |
| `names.tsv` | 40 | 20 people and 20 topics in other words; right pages are read from the current index |
| `questions.tsv` | 60 | readers' questions: 17 each in English, Urdu and Roman Urdu with their pages, and 9 the books do not answer (`none`). `urdu` = the Roman question written in Urdu by hand |

Ayah references are not stored: the script takes 60 of them from the index and writes each in three ways.

**Drafted by Claude (2026-12-31), not yet checked by a person.** RAG_PLAN.md §8.2 asks for questions written by a
person. The pages come from reading the passages, so a page that also answers a question may be missing from the row
(add it), and the nine `none` rows were chosen because the subject is later than the sermons, not by a full search.
The Urdu and English story rows avoid the words of the index entry; the Roman rows mostly keep them, so the Roman score
for stories is too kind and should not be compared with the Urdu one.

After the text changes, rebuild the data and run `python3 -I rag/evaluate.py --check`: it names every row whose index
entry was reworded or whose pages moved.
