# PLAN — read this first (resume point for every new chat or after compression)

This file is the single source of truth for **what to do next and which rules apply**. It overrides older
statements in `HANDOFF.md` where they differ (HANDOFF §2–3 describe the state on 2026-10-28; §9–10 are current).
Update the **Status** and **Next steps** sections at the end of every working session and after every owner decision.

---

## 1. Status (2026-12-31)

- **RAG go-ahead (2026-12-21): Anas Tasadduq (owner) gave the go-ahead for the question-answering work in
  `RAG_PLAN.md`; it waits for no one else.** Phase 0 done 2026-12-10; Phase 1 data build (`rag/build.py`) done
  2026-12-21 and the site's search page 2026-12-25, on the fork `aitasadduq/thanvi-khutbat` (details under §4, RAG
  entry), so Phase 1 is done. Transcription work is unchanged.
- **RAG Phase 2 code and test questions written 2026-12-31, on the fork's branch `claude/project-thread-eslij2`; the
  embedding has not been started and waits for Anas Tasadduq's go-ahead** (details under §4, RAG entry).
- **2026-12-31 (asked by Anas Tasadduq): the 24 transcription commits of 2026-12-22…23 (branch
  `claude/intelligent-rubin-6nl3vu`, up to 6fd80305, the ayat scan check below) merged into the RAG branch
  `claude/project-thread-coxv41`, not rebuilt yet (as asked).** Conflicts: this file (both kept) and `site/v29.html`
  (generated; the transcription branch's copy kept, so it lacks the «تلاش» link until the site is rebuilt). The other
  `site/vNN.html` files merged line by line. Out of date until rebuilt: every `site/vNN.html` as a build (the
  search link and the corrected text sit together only by merge), `rag/data/` and `site/search/` (built from the
  2026-12-06 text; gitignored, so not in the branch). Rebuild order: `tools/build_site.py site`, `rag/build.py`,
  `rag/build_search.py` (indexes were already rebuilt on the transcription branch).
- **Ayat checked against the scans (2026-12-22, all of Vols 1–31):** the transcription had typed the Qur'an's words in
  places where the book prints something else, unreported (`mark_arabic.py` compares the *transcription*, not the scan, so
  "DIFFERS 0" does not prove the book has no misprinted ayat). Every quotation was compared with the scan by OCR
  (`tools/scan_ayat.py`, `tools/scan_cut.py`) and each doubtful line read by eye. Results (all 31 volumes) in
  `reports/ayat-scan-summary.md`, made from `reports/ayat-scan-findings.tsv`: 159 misprints or different wordings, 36
  spacing/missing-alif slips, 470 quotations (+29 in Vol 6's report) that leave out an opening و/ف or a word, 78 slips of
  our own copy (**corrected**), 8 references changed. Limits: letters only (vowel marks and hamza seats not checked);
  quotations the OCR confirmed in full were not read by eye.
  Also fixed: page numbers in Vols 11 (450–494), 14 (65–80) and 29 (a missing page header), ayat split over a page break
  (Vols 3, 21, 26), text of Vol 20 pp. 203/204. Ayah wording on the site was not changed for the book's misprints.
  **Owner (2026-12-23): keep the Qur'an's full words** where the book leaves out an opening و/ف (or a word); the site
  stays as it is there and the omission is only reported. Applies to all volumes.
  **Owner (2026-12-23): fixed both open points.** Vol 6 pp. 137 and 344 cut to what is printed; p. 479 was *not* cut: the
  book prints the ayah in two pieces with the translation between, now set that way. References changed to the ayah whose
  exact words are printed: 53:28 → 10:36 (Vol 14 pp. 99 second place, 100, 104 twice; Vol 15 p. 343), 14:10 → 36:15
  (Vol 15 p. 45), 25:43 → 45:23 (Vol 19 p. 142), 2:62 → 10:62 (Vol 19 p. 297), with their index terms.
  **Waiting for the owner:** the review of these in the review tool (Volume "All volumes", Report "Ayat scan check": 281
  entries, the 11 fixes first). Decisions are saved in `reports/volNN-review.tsv` (report `scan`); then apply the
  rejected or edited ones by hand.
  When transcribing, type an ayah as the book prints it and stop where the book stops, but keep an opening و/ف that the
  book leaves out, and report it.
- **Ayat (2026-12-06): every ayah on the site is now Quran.com's Indo-Pak text** with the owner's three words (rule 10). Volume 32 still not started.
- **Owner (2026-11-15): finish Volume 31 but do not start Volume 32.**
- **Report review tool (2026-11-20, from Anas Tasadduq's PR, fixed):** `python3 -I tools/review_reports.py` opens a local browser page (127.0.0.1 only) to accept or reject the entries of the corrections, Qur'an-check and hadith-check reports beside the scan. Decisions: corrections → inline `<!-- review: … -->` mark in the report (manual edits stored as changed lines only); Qur'an DIFFERS/DECIDED/KEPT → the volume's `quran-decisions.tsv` (then run `mark_arabic.py --write`); everything else → `reports/volNN-review.tsv`, so re-running the checks loses nothing. It never edits `page-notes/`: applying accepted edits and reverting rejected corrections stays a separate step (see the standing line under Next steps).
- **Volume 31 (رحمت دو عالم) — done 2026-11-20, awaiting the owner's review. Stopped here as instructed; Volume 32 not started.** Details under §4 Next steps (Vol 31 entry).
- **Volume 30 (خیر الاعمال) — done 2026-11-14, awaiting the owner's review.** Details under §4 Next steps (Vol 30 entry).
- **Volume 29 (تصوف, provisional title) — done 2026-11-14, awaiting the owner's review.** Details under §4 Next steps (Vol 29 entry).
- **Volume 28 (اصلاح ظاہر) — done 2026-11-14, awaiting the owner's review.** Details under §4 Next steps (Vol 28 entry).
- **Volume 27 (فضائل علم) — done 2026-11-14, awaiting the owner's review.** Details under §4 Next steps (Vol 27 entry).
- **Volume 26 (اصلاح اعمال) — done 2026-11-13, awaiting the owner's review.** Details under §4 Next steps (Vol 26 entry).
- **Volume 25 (حدود و قیود) — done 2026-11-13, awaiting the owner's review.** Details under §4 Next steps (Vol 25 entry).
- **Volume 24 (موت و حیات) — done 2026-11-13, awaiting the owner's review.** Details under §4 Next steps (Vol 24 entry).
- **Volume 23 (راہ نجات) — done, awaiting the owner's review.** Folder `Vol 23 rah e najat/`. PDF page = printed
  page + 1; text printed pp. 17–400 (10 sermons: الاستغفار 17, آثار الحوبۃ فی اسرار التوبۃ 42, استمرار التوبۃ علیٰ تکرار
  الحوبۃ 92, تفصیل التوبۃ 139, ضرورۃ التوبۃ 170, اول الاعمال 201, الافتضاح 242, العبرۃ بذبح البقرۃ 266, اطاعۃ الاحکام مع
  فضل دار حدیث خیر الانام 356, الظلم 373), all transcribed (files 0018, 0043, 0093, 0140, 0171, 0202, 0243, 0267, 0357,
  0374). `toc.tsv` regenerated from the page headings (573 rows; consecutive repeats of a heading across a page break
  collapsed). mark_arabic: DIFFERS 0, CITE 0 (two citations corrected with editor's notes: ہود ۴۴ → ۵۲ on p. 17,
  القیمۃ ۵۶ → المدثر ۵۶ on p. 140; one Arabic couplet on p. 82 written as one «… … …» mark). Hadith check:
  `reports/vol23-hadith-check.md` (12 differs, all the book's wording). Corrections: `reports/vol23-corrections.md`
  (rows for the owner, e.g. «بر سیر» p. 348 unidentified book, a probably missing line between pp. 378/379, 24:28
  and 2:286 printed without a word their glosses translate). Index built (1874 entries); site rebuilt
  (`site/v23.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/8tzXXV6eqdSHcpqLsjBqun
- **Volume 22 (ذکر و فکر) — done, awaiting the owner's review.** Folder `Vol 22 zikr o fikr/`. PDF page = printed
  page + 1; text printed pp. 21–440 (11 sermons: تفصیل الذکر 21, المراقبہ 43, القاف 67, شرط التذکر 127, رطوبۃ اللسان 151,
  شرف المکالمہ 175, راحت القلوب 197, جلاء القلوب 242, ذم النسیان 335, التثبیت بمراقبۃ المبیت 389, زکوٰۃ النفس 411), all
  transcribed (files 0022, 0044, 0068, 0128, 0152, 0176, 0198, 0243, 0336, 0390, 0412). `toc.tsv` regenerated from the
  page headings (493 rows; changes logged). mark_arabic: DIFFERS 0, CITE 0 (36:69 split word joined; النور ۳۶ citation
  corrected to ۳۶ تا ۳۸ with editor's note); 26 Arabic lines marked; «درکارند» added to the Persian words and the ضابط's
  signature to SIGNATURE in `mark_arabic.py` (Vols 19–21 output unchanged). Hadith check: `reports/vol22-hadith-check.md`
  (16 differs, all the book's wording). Corrections: `reports/vol22-corrections.md` (rows for the owner, e.g. «حال» →
  «مآل» p. 420, «تخلیہ» p. 441, 6:75 «المؤمنین» for «الموقنین»). Index built (2109 entries); site rebuilt
  (`site/v22.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/9X55LMbFzx83GJChJApYoN (not watched: remote session).
- **Volume 21 (تدبیر و توکل) — done, awaiting the owner's review.** Folder `Vol 21 tadbeer o tawakkul/`. PDF page =
  printed page + 1; text printed pp. 17–456 (12 sermons: اجابۃ الداعی 17, التوکل 58, الاصابۃ فی معنی الاجابۃ 97,
  الفصل والانفصال 115, شفاء العی 163, العمل للعلماء 195, التیسیر للتیسیر 228, القرض 275, الشکر 318, تحقیق الشکر 342,
  التنبہ 378, فوائد الصحبۃ 402), all transcribed (files 0018, 0059, 0098, 0116, 0164, 0196, 0229, 0276, 0319, 0343,
  0379, 0403). `toc.tsv` regenerated from the page headings (524 rows; changes logged). mark_arabic: DIFFERS 0, CITE 0;
  8 Arabic lines marked; Persian couplet words added to `mark_arabic.py` (Vols 19–20 output unchanged). Hadith check:
  `reports/vol21-hadith-check.md` (19 differs, all the book's wording). Corrections: `reports/vol21-corrections.md`
  (several "confirm" rows for the owner, e.g. 31:31 for the الشکر khutba ayah, ذوالنون «بصری», «گوں» p. 455). Index
  built (2120 entries); site rebuilt (`site/v21.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/RooyXSnd9Fx4TDHu8m431A (not watched: remote session).
- **Volume 20 (حقوق الزوجین) — done, awaiting the owner's review.** Folder `Vol 20 huqooq uz zaujain/`. PDF page =
  printed page + 1; text printed pp. 11–440 (10 sermons: حقوق البیت 11, الکمال فی الدین للنساء 52, رفع الالتباس 111,
  اصلاح النساء 141, کساء النساء 162, العاقلات الغافلات 243, عضل الجاہلیہ 288, الاستماع والاتباع 312, منازعۃ الہویٰ 350,
  غایۃ النجاح فی آیۃ النکاح 387), all transcribed (files 0012, 0053, 0112, 0142, 0163, 0244, 0289, 0313, 0351, 0388).
  `toc.tsv` (309 rows): 10 headings/pages set to the page (logged). mark_arabic: DIFFERS 0, CITE 0 (p. 324 «الیٰ قولہ»
  between 39:15 and 39:16 restored from the scan; two typing slips fixed). Hadith check: `reports/vol20-hadith-check.md`
  (16 differs, all the book's wording). Corrections: `reports/vol20-corrections.md`. Index built (1867 entries); site
  rebuilt (`site/v20.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/4AceXaakkPdmSpmjMUzPQV (not watched: remote session). `mark_arabic.py` now also skips date lines, «ظفر احمد عفا اللہ عنہ», «الملقب بہ…» and
  Persian couplet lines with Urdu letters (Vols 1–19 output unchanged). Sessions 2026-11-12 ran as a scheduled
  resume; the commit trailer now carries that session's link.

- **Volume 19 (آداب انسانیت) — done, awaiting the owner's review.** Folder `Vol 19 adab e insaniyat/`. PDF page =
  printed page + 1; text printed pp. 11–464 (11 sermons from ذم ہویٰ p. 11 to عمل الذرہ p. 427), all transcribed (files
  0012, 0049, 0093, 0127, 0157, 0180, 0214, 0264, 0322, 0359, 0403, 0415, 0428). `toc.tsv` (333 rows): headings and
  pages follow the text (6 spellings, 5 pages, one split heading joined, 17 missing rows such as «تمہید» added; all
  logged). mark_arabic: DIFFERS 0, CITE 0 (a p. 160 ayah placeholder filled from the scan). Hadith check:
  `reports/vol19-hadith-check.md` (26 differs, all the book's wording). Corrections: `reports/vol19-corrections.md`
  (pp. 11–428 were corrected while transcribing in earlier sessions but not logged row by row). Index built (2095
  entries); site rebuilt (`site/v19.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/2aGLUwHUzPnSpUDSGHPbnz (not watched: this remote session cannot watch artifacts).
- **2026-11-11 tool fixes:** (1) `build_index.py`: from Vol 17 on, terms end in their sub-heading (`| تمہید`) instead of
  a heading/main label; that text had become part of the index head and split one term into many heads. It is now
  dropped (Vol 17: 2636 → 2352 entries, Vol 18: 2751 → 2493; indexes rebuilt). (2) `mark_arabic.py` skips bare
  citation lines «(البقرہ آیت نمبر ۴۴)», a Hijri date line and two Urdu lines it used to wrap as Arabic; 6 such
  citations in Vol 18 unwrapped, two broken «…) تمت بالخیر» lines fixed, and «» inside three Vol 4 editor's notes
  changed to plain quotes (rule 9). Republish the Vol 17 and 18 previews when convenient.
- **Volume 18 (مفاسد گناہ) — done, awaiting the owner's review.** Folder `Vol 18 mafasid e gunah/`. PDF page =
  printed page + 1; text printed pp. 17–448 (14 sermons: استخفاف المعاصی 17, ترک المعاصی 29, ترجیح المفسدہ علی المصلحہ 48,
  مضار المعصیۃ 64, الجناح 85, الکاف 106, تیسیر الاصلاح 181, الجلاء للابتلاء 205, تفاضل الاعمال 268, حب العاجلہ 294,
  تادیب المصیبۃ 340, ازالۃ الغفلۃ 352, مراقبۃ الارض 378, التہذیب 419), all transcribed (files 0018, 0030, 0049, 0065, 0086,
  0107, 0182, 0206, 0269, 0295, 0341, 0353, 0379, 0420). `toc.tsv`: 8 rows set to the printed headings/pages, «تفسیر آیت»
  (p. 434) made a heading (logged). mark_arabic: DIFFERS 0, CITE 0 (two split ayah words joined; three closing du'a
  formulas kept in `quran-decisions.tsv`). Hadith check: `reports/vol18-hadith-check.md` (13 differs, all the book's
  wording). All corrections are in `reports/vol18-corrections.md` (incl. two misplaced/swapped couplet glosses on
  pp. 386 and 427, a dropped word in 9:24 on p. 396). More couplet, story and person terms in all volumes were unified.
  Index built (2751 entries); site rebuilt (`site/v18.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/Buh4KW3L16J8NdAGsqP1u9
- **Volume 17 (سنت ابراہیم، خطبات حج و قربانی) — done, awaiting the owner's review.** Folder `Vol 17 sunnat e ibrahim/`.
  PDF page = printed page + 1; text printed pp. 15–375 (13 sermons: سنت ابراہیم 15, تکمیل الانعام 54, عود العید 84,
  ترغیب الاضحیہ 92, الضحایا 103, السوال فی شوال 130, تعظیم الشعائر 164, الحج المبرور 183, تحصیل المرام 212, التہذیب 244,
  روح العج والثج 274, روح الارواح 315, احکام حج 359 (a رسالہ by عبد الکریم گمتھلوی, with ذوالحجہ, عید and قربانی
  rulings)), all transcribed (files 0016, 0055, 0085, 0093, 0104, 0131, 0165, 0184, 0213, 0245, 0275, 0316, 0360).
  The page after 375 is a publisher's advertisement, not transcribed. `toc.tsv` (339 rows): 17 headings and 30 start
  pages changed to follow the printed pages, a missing «تمہید» row added (logged). mark_arabic: DIFFERS 0, CITE 0 (the
  closing «وآخر دعوانا…» on p. 83 written as a quoted dua, logged). Hadith check: `reports/vol17-hadith-check.md`
  (15 differs reviewed, all the book's wording or already indexed as variants). All corrections applied under the
  owner's rule are in `reports/vol17-corrections.md` (incl. pp. 208–209 carrying misplaced الضحایا text, kept as
  printed). More couplet, story and person terms in all volumes were unified. Index built (2636 entries); site
  rebuilt (`site/v17.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/Fg647oVDjbFxeezgtzwc8w
- **Volume 16 (برکات رمضان) — done, awaiting the owner's review.** Folder `Vol 16 barakat e ramazan/`. PDF page =
  printed page + 1; text printed pp. 14–464 (11 sermons: تطہیر رمضان 14, تقلیل المنام بصورۃ القیام 37, روح القیام 71,
  روح الصیام 115, روح الافطار 164 (with the عرضداشت «نور الصدور» pp. 209–214), روح الجوار 215, فی خیر مقدم 266,
  التہذیب 336, مثلث رمضان 372, اکمال العدۃ 400, اکمال الصوم والعید 428), all transcribed (files 0014, 0037, 0071, 0115, 0164, 0215, 0266, 0336,
  0372, 0400, 0428). `toc.tsv`: the sermon after التہذیب renamed «مثلث رمضان» (the فہرست called it «احوال واقعی»,
  which is the compiler's preface heading); 18 headings/pages changed to follow the printed pages; three heading
  misreadings fixed (all logged). mark_arabic: DIFFERS 0, CITE 0 (7:56 quoted without «رحمت» on p. 191 and the
  abridged 56:83–87 on p. 192 kept as printed in `quran-decisions.tsv`). Hadith check: `reports/vol16-hadith-check.md`
  (22 differs reviewed, all the book's wording, kept). All corrections applied under the owner's rule are in
  `reports/vol16-corrections.md` (misprints, misplaced glosses, date mismatches ۱۳۳۳/۱۳۳۴ and ۱۳۳۶/۱۳۵۲, «طلحہ» for
  ابو طلحہ, editor's «لم اجد» notes for hadith that are in the collections). More couplet, story and person terms in
  all volumes were unified. Index built (2937 entries); site rebuilt (`site/v16.html`). Preview (private artifact,
  republish to the same URL): https://claude.ai/artifact/B37zqH2ZJod8wctC22izF2
- **Volume 12 (محاسن اسلام) — done, awaiting the owner's review.** Folder `Vol 12 mahasin e islam/`. PDF page = printed
  page + 1; text printed pp. 11–440 (7 sermons), all transcribed (files 0011, 0075, 0124, 0184, 0266, 0300, 0347).
  `toc.tsv` headings follow the page where the فہرست differs (4 headings; a missing «تمہید» row added; each change
  logged). mark_arabic: DIFFERS 0, CITE 0 (three unfilled ayah placeholders filled; 2:261 words split by a space in the
  reference were joined). Hadith check: `reports/vol12-hadith-check.md` (17 differs reviewed, all the book's wording,
  kept). All corrections applied under the owner's rule are in `reports/vol12-corrections.md`. Many couplet, story,
  hadith and person terms in all volumes were unified (e.g. half-couplets completed where the other half is printed,
  «وحدت الوجود» → «وحدۃ الوجود», duplicate names for the same story merged). Index built (2048 entries); all volume
  indexes and the site rebuilt (`site/v12.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/BVo1Hr4sb48E3wPhTN3Wfx
- **Volume 15 (تسلیم و رضا) — done, awaiting the owner's review.** Folder `Vol 15 tasleem o raza/`. PDF page = printed
  page + 1; text printed pp. 11–448 (13 sermons: ارضاء الحق حصہ اول 11, حصہ دوم 48, طریق القرب 113, وحدۃ الحب 137,
  الوصل والفصل 173, فناء النفوس 214, نشر الرحمۃ 262, التعرف بالتصرف 274, شکر السوانح 314, اعانۃ النافع 319,
  افنا المحبوب 351, قطع التمنی 385, النفحات فی الاوقات 411), all transcribed (files 0011, 0048, 0113, 0137, 0173,
  0214, 0262, 0274, 0314, 0319, 0351, 0385, 0411). `toc.tsv`: missing «تمہید» rows added (6), five headings changed to
  the page spelling and three page numbers corrected (all logged). mark_arabic: DIFFERS 0, CITE 0 (the 9:55/9:85 blend
  on p. 150 kept as printed in `quran-decisions.tsv`; three ayah pairs split into per-verse marks). Hadith check:
  `reports/vol15-hadith-check.md` (34 differs reviewed, all the book's wording, kept). All corrections applied under the
  owner's rule are in `reports/vol15-corrections.md` (displaced translations, head/signature date mismatches, variant
  couplets, probable misprints). More couplet, story and hadith terms in all volumes were unified. Index built (2248
  entries); site rebuilt (`site/v15.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/FHT1wWjKUabF45g4NAFTiB

- **Volume 14 (جزا و سزا) — done, awaiting the owner's review.** Folder `Vol 14 jaza o saza/`. PDF page = printed
  page + 1; text printed pp. 11–388 (9 sermons: جمال الجلیل 11, حیوۃ طیبہ 62, an untitled short sermon «سلسلہ اشرف
  المواعظ کا پہلا وعظ» 88, اجر الصیام من غیر انصرام 93 (with its ضمیمہ), المعرق والرحیق 146, انوار السراج 215,
  طلب الجنۃ 240, آثار الربیع 281, المودۃ الرحمانیہ 354), all transcribed (files 0011, 0062, 0088, 0093, 0146, 0215,
  0240, 0281, 0354). The pages after 388 are publishers' letters (back matter), not transcribed. `toc.tsv` (290 rows):
  three headings changed to the spelling on the page (logged). mark_arabic: DIFFERS 0, CITE 0 (48:2 and 28:76 words
  split by a space were joined). Hadith check: `reports/vol14-hadith-check.md` (1 differs: the closing colophon, kept).
  All corrections applied under the owner's rule are in `reports/vol14-corrections.md`. More couplet, hadith and story
  terms in all volumes were unified. Index built (1910 entries); all volume indexes and the site rebuilt
  (`site/v14.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/AZXgzaDvYSboxagLKqJv2J

- **Volume 13 (دعوت و تبلیغ) — done, awaiting the owner's review.** Folder `Vol 13 dawat o tabligh/`. PDF page = printed
  page + 1; text printed pp. 11–376 (8 sermons: الدعوت الی اللہ 11, آداب التبلیغ 63, التواصی بالحق 120, التواصی بالصبر 174,
  ضرورت تبلیغ 215, اتباع علماء 272, التبشیر 296, الاستقامت 340), all transcribed (files 0011, 0063, 0120, 0174, 0215,
  0272, 0296, 0340). `toc.tsv` from the فہرست; four missing «تمہید» rows added (logged). mark_arabic: DIFFERS 0, CITE 0
  (multi-verse blocks rejoined with ۝; 2:261 split words joined; the colophon «بحمد اللہ تم» added to the tool's
  signature list). Hadith check: `reports/vol13-hadith-check.md` (5 differs, all the book's spelling, kept). All
  corrections applied under the owner's rule are in `reports/vol13-corrections.md`. The sermon ضرورت تبلیغ also appears
  in Vol 4 (file 0406); its terms were matched to the Vol 4 ones and the place name «گجنیر» unified. Index built
  (1410 entries); all volume indexes and the site rebuilt (`site/v13.html`). Preview (private artifact, republish to
  the same URL): https://claude.ai/artifact/1ZMBsQuupvf5fFb3AzbX5w

- **Volume 11 (حقیقت تصوف و تقویٰ) — done, awaiting the owner's review.** Folder `Vol 11 haqiqat e tasawwuf o taqwa/`.
  PDF page = printed page + 1; text printed pp. 11–528 (11 sermons; the فہرست says 526, the last sermon runs to 528),
  all transcribed (files 0011, 0042, 0099, 0133, 0181, 0221, 0291, 0349, 0396, 0448, 0496). `toc.tsv` headings follow
  the page where the contents differ, and missing «تمہید» rows were added (each change logged). The note that pp. 104–314
  might have been typed without the scan in view was checked: pp. 169, 240 and 300 match the scans word for word.
  mark_arabic: DIFFERS 0, CITE 0 (p. 222 citation corrected to المائدہ ۵۴ تا ۵۶; p. 467 «قل لهم قولا بلیغا» completed
  to 4:63; two leftover placeholders filled). Hadith check: `reports/vol11-hadith-check.md` (25 differs reviewed;
  p. 20 «وغیر مستغنی» → «ولا مستغنی», the rest the book's wording, kept). All corrections applied under the owner's
  rule are in `reports/vol11-corrections.md`. More couplet, hikayat and hadith terms in all volumes were unified.
  Index built (2778 entries); site built (`site/v11.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/48SobrXHcLF1UnWJQzPZVV

- **Volume 10 (فضائل صوم و صلوٰۃ) — done, awaiting the owner's review.** Folder `Vol 10 fazail e saum o salat/`. PDF page =
  printed page + 1; text printed pp. 15–448 (12 sermons), all transcribed (files 0015, 0074, 0088, 0109, 0146, 0163,
  0196, 0269, 0313, 0334, 0391, 0419). `toc.tsv` headings follow the page where the contents differ (each change logged).
  mark_arabic: DIFFERS 0, CITE 0 (2:261 words split by a space in the reference were joined). Hadith check:
  `reports/vol10-hadith-check.md` (23 differs reviewed, all the book's wording, kept). All corrections applied under the
  owner's rule are in `reports/vol10-corrections.md`. More couplet, hadith, book and place terms in all volumes were
  unified (both halves; e.g. رامپور → رام پور). Index built (2584 entries); all volume indexes and the site rebuilt
  (`site/v10.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/T5c9XYPbqtkxx3jY52CXeP

- **Volume 9 (فضائل صبر و شکر) — done, awaiting the owner's review.** Folder `Vol 09 fazail e sabr o shukr/`. PDF page =
  printed page + 1; text printed pp. 13–488 (12 sermons), all transcribed (files 0013, 0042, 0105, 0136, 0177, 0204,
  0254, 0296, 0341, 0383, 0436, 0485). mark_arabic: DIFFERS 0, CITE 0 (2026-10-31: the colophon «بحمد اللہ تمام» is now
  skipped like «بحمد اللہ تمت»). Hadith check: `reports/vol09-hadith-check.md` (30 differs reviewed; p75 «اتفعل» →
  «ابفعل» corrected, the rest the book's wording, kept). All corrections applied under the owner's rule are in
  `reports/vol09-corrections.md`. Ayat terms use the canonical surah names (الاسراء → بنی اسرائیل، فصلت → حم السجدة).
  Many Persian/Arabic couplet terms in all volumes were completed to both halves. Index built (3053 entries); site
  built (`site/v09.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/MrrAbN4mJS6Vrq8JPSNFsz

- **Volume 8 (حقیقت مال و جاہ) — done, awaiting the owner's review.** Folder `Vol 08 haqiqat e mal o jah/`. PDF page =
  printed page + 1; text printed pp. 13–464 (10 sermons), all transcribed (files 0013, 0052, 0121, 0167, 0222, 0252,
  0288, 0330, 0378, 0424). mark_arabic: DIFFERS 0, CITE 0 (2026-10-31: `mark_arabic.py` now skips the author's
  signature/colophon lines «اشرف علی», «بحمد اللہ تمت»; Vols 4 and 7 output unchanged). Hadith check:
  `reports/vol08-hadith-check.md` (13 differs reviewed, all the book's wording, kept). All corrections applied under
  the owner's rule are in `reports/vol08-corrections.md`, including two places where the printed text is out of
  order (pp. 374–375 / 381 and p463), noted on the pages, not moved. Index built (2740 entries); site built
  (`site/v08.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/LfqwJPk7zXvchNGH8BAKGj

- **2026-11-11 fix (Vols 9, 14–19):** from Vol 14 on, `آیت:` terms had been written as `C:V` numbers (e.g. `2:197`),
  which the index sorted to the end and did not merge with surah-name heads. All 1113 were rewritten to the canonical
  surah name with Urdu digits (`البقرة ۱۹۷`), indexes of Vols 9 and 14–18 and the site rebuilt. New terms are written
  the same way (convert with `cv2name.py`-style rewrite before commit). Republish the previews when convenient.

- **2026-10-31 tool fix (all volumes):** `build_index.py` did not know surahs 88–114 or some name spellings
  (طٰہٰ، الاسراء، صٓ، المؤمن …), so their ayat sorted to the end of the ayat index. The surah list is now complete,
  names are matched without harakat, and every `آیت:` term in all volumes was rewritten to one canonical surah name
  (e.g. البقرۃ/البقرہ → البقرة، الاسراء → بنی اسرائیل، فصلت → حم السجدة). Indexes of Vols 1–7 and the site rebuilt;
  only the order and merging of ayat index heads changed. Republish the previews when convenient.

- **Volume 7 (حقیقت عبادت) — done, awaiting the owner's review.** Folder `Vol 07 haqiqat e ibadat/`. PDF page =
  printed page + 1; text printed pp. 17–520 (15 sermons), all transcribed (files 0017, 0042, 0105, 0129, 0207, 0248,
  0278, 0307, 0318, 0343, 0374, 0401, 0436, 0469, 0491). mark_arabic: DIFFERS 0, CITE 0 (one "keep" decision in
  `quran-decisions.tsv`, p316 → 21:83 kept as the book's prayer form). Hadith check: `reports/vol07-hadith-check.md`
  (27 differs reviewed; p236 corrected). All corrections applied under the owner's rule are in
  `reports/vol07-corrections.md`, including one faded-scan restoration (p417) for the owner to check. Index built
  (3144 entries); site built (`site/v07.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/DAtJBuTqXcdcAjgTNNRmRQ

- **Volume 6 (نظام شریعت) — done, awaiting the owner's review.** Folder `Vol 06 nizam e shariat/`. PDF page =
  printed page + 1; text printed pp. 10–496 (13 sermons), all transcribed (files 0010, 0051, 0087, 0122, 0174, 0194,
  0221, 0254, 0295, 0341, 0364, 0399, 0436). `toc.tsv` start pages corrected to the scans (e.g. تکمیل الاسلام 341).
  mark_arabic: DIFFERS 0, CITE 0. Hadith check: `reports/vol06-hadith-check.md` (20 differs reviewed). All
  corrections applied under the owner's rule are in `reports/vol06-corrections.md`. Index built (3142 entries); site
  built (`site/v06.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/GRaqubimEqhWwoXJptsMbB
  Name forms of people were unified across all volumes during Vol 6 (e.g. حضرت شاہ ولی اللہ محدث دہلویؒ،
  مولانا سعید احمد تھانویؒ، حضرت ابو بکر صدیقؓ، حضرت عائشہ صدیقہؓ، امام ابو حنیفہؒ، ابلیس).

- **Volume 5 (خطبات میلاد النبی) — done, awaiting the owner's review.** Folder `Vol 05 milad un nabi/`. PDF page =
  printed page + 1; text printed pp. 13–424 (9 sermons), all transcribed (files 0013, 0048, 0098, 0130, 0177, 0261,
  0294, 0324, 0371). mark_arabic: DIFFERS 0, CITE 0. Hadith check: `reports/vol05-hadith-check.md`. All corrections
  applied under the owner's rule are in `reports/vol05-corrections.md`. Index built (2851 entries); site built
  (`site/v05.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/EdbtzMHmPrHbWS1QdFoLcp

- **Volume 4 (حقوق و فرائض) — done, awaiting the owner's review.** Folder `Vol 04 huqooq o faraiz/`. PDF page =
  printed page + 1; text printed pp. 13–478 (13 sermons), all transcribed (files 0013–0455). mark_arabic: DIFFERS 0,
  CITE 0, DECIDED 1 (`quran-decisions.tsv`, p466 → 34:37). Hadith check: `reports/vol04-hadith-check.md`. All
  corrections applied under the owner's rule are in `reports/vol04-corrections.md`. Index built (3094 entries); site
  built (`site/v04.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/SfvJPWAzGEEn5YzpRY3Pay
  Note: stray letters ڏ ڵ ڮ ڛ (pause marks from a copied Qur'an text) inside ﴿…﴾ break the word-count match in
  mark_arabic; remove them before running it.

- **Volume 3 (دین و دنیا) — done, awaiting the owner's review.** Folder `Vol 03 deen o dunya/`. PDF page = printed
  page + 1; text printed pp. 14–440 (10 sermons), all transcribed (files 0015–0401). mark_arabic: DIFFERS 0, CITE 0,
  KEPT 1 (`quran-decisions.tsv`). Hadith check: `reports/vol03-hadith-check.md`. All corrections applied under the
  owner's rule are in `reports/vol03-corrections.md`. Index built (2642 entries); site built (`site/v03.html`).
  Preview (private artifact, republish to the same URL): https://claude.ai/artifact/Fch8oGW9Fm6G3mUsvEddjG
  2026-10-30: `mark_arabic.py` fragment search now tries every occurrence inside the ayah (Vols 1–2 unchanged).

- **Volume 2 (علم و عمل) — done, awaiting the owner's review.** Folder `Vol 02 ilm o amal/`. PDF page = printed
  page + 1; text printed pp. 14–440 (8 sermons), all transcribed. `toc.tsv` 253 rows. mark_arabic: DIFFERS 0,
  CITE 0 (citations corrected by hand during transcription). Hadith check: `reports/vol02-hadith-check.md`.
  Every correction applied under the owner's 2026-10-30 rule is in `reports/vol02-corrections.md` (sent to the owner
  for review; revert what the owner rejects). Index built (2308 entries); site built (`site/v02.html`).
  Preview (private artifact, republish to the same URL): https://claude.ai/artifact/UtFxdNVPTdhCQ4YXpunQMu
  (rebuild as for Vol 1, publish `<scratch>/art/v02.html`).
  2026-10-30: `mark_arabic.py` now accepts one-to-three-word ayah fragments that lie inside the ayah marked while
  transcribing (tafsir of single words), and treats نبود/باش as Persian; Vol 1 output verified unchanged.

- **Volume 1 (دنیا و آخرت)**: full text of printed pp. 13–456 done; index built (2241 entries); site built.
  All owner corrections to ayat and citations are applied (see `reports/vol01-quran-check.md`, last section).
  2026-10-29: index → page highlighting and return-to-index-position added to the site (owner's request).
  **Approved by the owner on 2026-10-29.**
- Vol 1 preview (private artifact, always republish to the same URL): https://claude.ai/artifact/BJf9yjkgpMPxrtyiVvyq5r
  Rebuild: `python3 -I tools/build_site.py <scratch>/art --artifact`, then publish `<scratch>/art/v01.html` to that URL.
- Branch: `claude/intelligent-rubin-6nl3vu` (push with `git push -u origin claude/intelligent-rubin-6nl3vu`).

## 2. Standing instructions from the owner (apply always)

**Working rules**
1. One volume at a time, in order — **but do not stop between volumes** (owner, 2026-10-30, second instruction):
   finish a volume, log its corrections, then go straight on to the next until all 32 are done. The owner reviews
   the logs afterwards and names any correction to revert.
1a. **No decisions are waited for.** Ayat, citations, ahadith and anything else that needs a decision: apply the
   correction yourself and record it in `reports/volNN-corrections.md` (one file per volume: page, kind, book had,
   applied, why). Items left as printed but doubtful are recorded there too ("kept"). Ask the owner only if work
   is truly impossible without him.
1b. After every context compaction, re-read `CLAUDE.md` and this file before continuing.
2. Do not stop to ask (rule 1a); decide, apply, and log.
3. Commit after every 10 pages (owner, 2026-11-07) and push to the branch above (`git pull --rebase` first). No pull request unless asked.
   Commit messages end with:
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: <the current session link>` (2026-11-12: use the link of the session doing the work). No model name elsewhere.
4. Scans may be under copyright: keep PDFs in this private repo; the public site gets **text only, no scans**.
5. GitHub account: the owner's personal account **iatasadduq**.

**Text**
6. Transcribe every page verbatim from the page images (no outside OCR), one block per printed page,
   format in `HANDOFF.md` §3 (`=== <pdf> | <printed>`, `#` khutbah title, `##` sub-heading, `## terms`).
7. Khutba-e-masura is **abbreviated**: `[خطبہ ماثورہ: اَلْحَمْدُ لِلّٰهِ نَحْمَدُهٗ وَنَسْتَعِیْنُهٗ ... اَمَّا بَعْدُ فَاَعُوْذُ بِاللّٰهِ مِنَ الشَّیْطٰنِ الرَّجِیْمِ۔ بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِیْمِ]`.
8. **Arabic and Persian lines are read from sharp, enlarged crops**: `python3 -I tools/zoom.py <pdf> <pdf page> <top> <bottom> out.png`
   (full-resolution page, 3×), never only from the reduced reading images.
9. Mark Arabic while transcribing: `﴿surah:ayah|text﴾` for ayat (the tool fills in the verified text) and `«…»` for
   hadith, dua, Arabic verse/sayings. Footnotes as `[حاشیہ: …]`. Editor's notes as `[حاشیہ: (از مرتب) …]`
   (use plain quotes "…" inside notes, not «»).
   Hand-marked ayat are re-checked by `mark_arabic.py` (fixed 2026-10-29: it used to skip any line already
   marked): matching ayat get the verified text; a differing wording becomes «…» and is listed under DIFFERS.
   Vol 2 corrections so far: see `reports/vol02-corrections.md` (p40, p95, p150 applied).

**Ayat (Qur'an) — owner's rule**
10. **Ayat on the site are Quran.com's Indo-Pak text (owner, 2026-12-06: "Use Quran.com for all Quranic
    verses")**, `reference/qurancom/indopak.json`, loaded by `tools/arabic.py` for every tool (mark_arabic,
    review tool). Spelling-level differences are corrected automatically. Exceptions, from the owner's own mushaf
    (2026-12-06; `OWNER_WORDS` in `tools/arabic.py`): 20:71 وَّلَاُوصَلِّبَـنَّكُمۡ (with و), 20:94 يَبۡنَؤُمَّ (no ا),
    4:142 خَادِعُهُمۡ (no و). Yā is written as Quran.com writes it: ى for alif maqṣūra and for the usual final yā
    (فِىۡ, الَّذِىۡ), as in printed Indo-Pak mushafs (this replaces the 2026-11-27 dotted-ي rule for ayat; Urdu text
    is unaffected). The text is cleaned only of Quran.com's font artefacts: its private-use pause signs are written
    with the Unicode signs, zero-width/bidi characters dropped, Urdu letter forms ک ی ہ ڪ written ك ي ه, and a dozen
    words it runs together or splits are divided as in the mushaf (`_SPACING`).
    `python3 -I tools/refresh_ayat.py --write` rewrote all 9,235 ayah marks of Vols 1–31 from it (2026-12-06;
    quotation start and end kept). Every ayah is cross-checked at the end of every volume:
    `python3 -I tools/verify_ayat.py > reports/ayat-check.md` — Quran.com: all 9,235 the same; Tanzil Uthmani:
    no wording difference (22 Indo-Pak spellings listed).
    (History: until 2026-12-06 the ayat came from the fawazahmed0 quran-api Indo-Pak text, not Tanzil as first
    planned; tanzil.net was blocked when the tool was built. Owner, 2026-11-27: keep the Indo-Pak script.)
11. **Every place where the book's ayah wording differs from the Qur'an must be flagged to the owner** with the
    3 closest ayat (`DIFFERS` in the report). Nothing is changed until the owner decides. Decisions go in
    `<vol dir>/quran-decisions.tsv` (`keep`, or reference + the Qur'an words to put in) and are applied by the tool.
12. **Every citation that names the wrong surah/ayah** (`CITE` in the report) is flagged to the owner. Owner's
    decision for Vol 1 (apply the same way unless told otherwise): correct the citation in the text and add a note
    `[حاشیہ: (از مرتب) کتاب میں اس آیت کا حوالہ "…" درج ہے؛ … اس لیے حوالہ درست کر دیا گیا ہے۔]` on that page.
    Ask before applying it in a new volume only if a case is different in kind.
13. When the same words occur in several ayat, the reference follows the book's citation, else the ayah under
    discussion nearby. Never split one quotation into separate ayah pieces.

**Owner's rule from 2026-10-30 (overrides "wait for the owner" in rules 11–12 and 14):** do not stop for
decisions. Apply the correction yourself — DIFFERS: put in the ayah the book means (its citation, else the
closest ayah, alt 1); CITE: correct the citation and add the editor's note; ahadith: correct reading errors and
clear wording slips to the collection's text — and log every change in `reports/volNN-corrections.md`
(page, kind, book had, applied, why). At the end of the volume send the owner that log; revert whatever the
owner rejects (DIFFERS decisions also go in quran-decisions.tsv so they survive reruns).

**Ahadith**
14. At the end of each volume run the hadith check; check every `differs` item against the scan (zoomed);
    fix real reading errors; the book's own wording stays as printed. Report the results to the owner.
15. Ahadith, duas and other Arabic are shown in the **same Arabic font as ayat** (Scheherazade New).

**Index**
16. 10 separate sections. Labels per term: `| heading` (a book heading), `| main` (main subject of the passage),
    unlabeled = mention. Heading/main page numbers are shown in bold.
17. A hadith/dua whose Arabic is not on the page (only translation/meaning) is listed under the sub-entry
    «ترجمہ یا مفہوم (عربی متن اس صفحے پر نہیں)».

**Site**
18. Per volume: contents (فہرست) where every heading and sub-heading links to its page; one printed page at a
    time like the book (buttons, arrow keys, swipe, go-to-page); linked index with sticky category buttons and
    search; an "report an error" link on every page (`REPORT_URL` in `tools/build_site.py`, the planned public repo
    `iatasadduq/thanvi-khutbat-site`, which must exist with Issues on before the link works).
    Index page links carry a locator (`#p164~3.12.4`): the page opens with the term highlighted (ayah by its
    reference, hadith/verse as the whole passage, otherwise the matching words). Returning to the index (top-bar
    button, the "back to index" button or the browser's back) restores the spot the reader clicked from.

## 3. Sequence for each volume (do in this order)

1. Check the page offset (PDF page vs printed page) and transcribe the فہرست into `toc.tsv`.
2. Extract page images (`pdfimages -png`, then `python3 -I tools/halves.py <imgdir> <outdir> <first> <last>` for
   enhanced half-page images; read these, not the two-page pairs), transcribe in batches of ≈8 pages with labelled `## terms`,
   using zoomed crops for Arabic/Persian (rule 8) and the markup of rule 9. Commit + push each batch.
3. `bash tools/get_reference.sh` if `reference/` is missing.
4. `python3 -I tools/mark_arabic.py "<vol dir>" > reports/volNN-quran-check.md`, read it, then `--write`.
5. `python3 -I tools/check_hadith.py "<vol dir>" > reports/volNN-hadith-check.md`; verify `differs` items on the scan.
6. Apply DIFFERS/CITE/hadith corrections yourself (rule 1a): DIFFERS decisions in `quran-decisions.tsv`, citation
   notes on the page, hadith slips fixed; log all in `reports/volNN-corrections.md`; rerun step 4 with `--write`.
7. `python3 -I tools/build_index.py "<vol dir>/page-notes" "<vol dir>" "<vol dir>/toc.tsv"`;
   add the volume to `VOLUMES` in `tools/khutbat_data.py` (moved there from `build_site.py`, 2026-12-10); `python3 -I tools/build_site.py site`; browser check;
   republish the preview.
8. Update this file (Status, Next steps), commit, push, and continue with the next volume (no waiting).
   Preview watches (2026-11-07): a session can watch at most 10 artifacts for comments sent to Claude. Keep the 10
   newest volume previews watched: after publishing a new volume's preview, stop watching the oldest
   (`ArtifactComments` watch `on: false`) and watch the new one. Now watched: Vols 9–18; Vols 1–8 are not.

## 4. Next steps

- Volume 24 (موت و حیات): done 2026-11-13 (see Status).
- **Volume 25 (حدود و قیود) — done 2026-11-13, awaiting the owner's review.** Folder `Vol 25 hudood o quyood/`; PDF
  `Khutbaat-i-Hakeem-ul-Ummat-Vol-25.pdf` (409 pages), PDF page = printed page + 1. Sermons (printed title page):
  الحدود والقیود 17, حرمات الحدود 77, التزاحم فی التراحم 147 (title verified on its title page), الباب لاولی الالباب 177,
  الرغبۃ المرغوبۃ والطلبۃ المطلوبۃ 229, التصدی للغیر 284, الاسراف 304, الغاء المجازفۃ 387; each sermon's file is named
  after its title pdf page (0018, 0078, 0148, 0178, 0230, 0285, 0305, 0388). Transcribed so far: الحدود والقیود complete (0018, pdf 18–77); حرمات الحدود complete (0078, pdf 78–147); التزاحم فی التراحم complete (0148, pdf 148–177); الباب لاولی الالباب complete (0178, pdf 178–229); الرغبۃ المرغوبۃ والطلبۃ المطلوبۃ complete (0230, pdf 230–284); التصدی للغیر complete (0285, pdf 285–304); الاسراف complete (0305, pdf 305–387); الغاء المجازفۃ complete (0388, pdf 388–409, ends «بحمد اللہ تم»). All page-notes written (2026-11-13).
  `toc.tsv` regenerated from the page headings (419 rows). mark_arabic: DIFFERS 0, CITE 0 (three Persian lines flagged as
  Arabic, pp. 34, 56, 269, left). Hadith check: `reports/vol25-hadith-check.md` (17 differs kept as the book's wording; one
  slip fixed, p. 379 «للمؤمنین» → «للمؤمن»). Corrections: `reports/vol25-corrections.md`. Index built (1479 entries).
  Added to `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v25.html`). Preview (private artifact, republish to
  the same URL): https://claude.ai/artifact/R9hQniafZBVkniWm4Beghb
- **Volume 26 (اصلاح اعمال) — done 2026-11-13, awaiting the owner's review.** Folder `Vol 26 islah e aamal/`; PDF
  `Khutbaat-i-Hakeem-ul-Ummat-Vol-26.pdf` (456 pages), PDF page = printed page + 1. Sermons (printed pages): الصالحون 17
  (with the مکالمہ before the sermon, p. 18), تسہیل الاصلاح 130, الاسعاد والابعاد 146 (no title page; text begins printed
  147), الخلط 201, المباح 228, السوال 256, ذم المکروہات 268, اصلاح النفس 373, الارتیاب والاغتیاب 399, علاج الکبر 436; files
  0018, 0131, 0148, 0202, 0229, 0257, 0269, 0374, 0400, 0437, all transcribed (text ends pdf 455; pdf 456 is a publisher's
  advertisement, not transcribed). `toc.tsv` regenerated from the page headings (475 rows; «# مکالمہ» in 0018 changed
  to «## مکالمہ» so it stays under الصالحون). mark_arabic: DIFFERS 0, CITE 0 (p. 202 citation التوبۃ ۱۰۶ → ۱۰۲ with
  editor's note; the printed translation is of 9:106 and was kept); two Urdu lines «اشرف المواعظ حصہ دوم» flagged as
  Arabic, left. Hadith check: `reports/vol26-hadith-check.md` (25 differs, all the book's wording or normalisation
  noise). Corrections: `reports/vol26-corrections.md` (owner rows e.g. p. 356 sentence breaks off, p. 425 garbled
  passage, p. 442 «لبا من», p. 454 «صبر یا» probably «کبریا»). Index built (1759 entries). Added to `VOLUMES` in
  `tools/build_site.py`; site rebuilt (`site/v26.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/9MYc2frQfRvCdC2XiSvMcj (watched in this session, with the Vol 23–25 previews).
- **Volume 27 (فضائل علم) — done 2026-11-14, awaiting the owner's review.** Folder `Vol 27 fazail e ilm/`; PDF
  `Khutbaat-i-Hakeem-ul-Ummat-Vol-27.pdf` (441 pages), PDF page = printed page + 1. Sermons (printed pages): تعظیم العلم 17,
  طلب العلم 86, الہدیٰ والمغفرۃ 104, ضرورۃ العمل فی الدین 149, تفاضل الاعمال 178, الفضل العظیم 204, اشرف العلوم 234,
  شکر المثوی 285, مظاہر الاحوال 314, مفتاح الخیر 360, تقلیل الکلام 381; files 0018, 0087, 0105, 0150, 0179, 0205, 0235,
  0286, 0315, 0361, 0382, all transcribed (text ends pdf 441). `toc.tsv` regenerated from the page headings (484 rows).
  mark_arabic: DIFFERS 0, CITE 0 (`reports/vol27-quran-check.md`). Hadith check: `reports/vol27-hadith-check.md` (25
  differs, all the book's wording or normalisation noise). Corrections: `reports/vol27-corrections.md` (owner rows e.g.
  p. 383 bottom of the scan cut off, words marked «[…]»; p. 344 «عرش اللعن» read «عرش الرحمٰن»; p. 370 list of eight
  cases misprinted; several Arabic takhrij notes of the جامع kept as printed). Index built (1830 entries). Added to
  `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v27.html`). Preview (private artifact, republish to the same
  URL): https://claude.ai/artifact/Ey7JDyz9zi8ZU1ENQ57XfA
- **Volume 28 (اصلاح ظاہر) — done 2026-11-14, awaiting the owner's review.** Folder `Vol 28 islah e zahir/`; PDF
  `Khutbaat-i-Hakeem-ul-Ummat-Vol-28.pdf` (449 pages), PDF page = printed page + 1. Sermons (اجمالی فہرست, printed pages):
  اسباب الفتنہ 17, الحج 93, النعم المرغوبۃ فی النعم المرکوبۃ 135, ترجیح المفسدہ علی المصلحہ 170, غض البصر 187,
  مظاہر الاقوال 217, ازالۃ الغین عن آلۃ العین 266, الظاہر 327, ادب الاعلام 417, ادب العشیر 433; each file named after its
  title pdf page (check each title page). `toc.tsv` has the 10 sermon rows. Page images in the scratchpad `h28/`.
  Corrections: `reports/vol28-corrections.md`. Transcribed so far: اسباب الفتنہ (file 0018, pdf 18–93), الحج (file 0094, pdf 94–135), النعم المرغوبۃ فی النعم المرکوبۃ (file 0136, pdf 136–169), ترجیح المفسدہ علی المصلحہ (file 0170, pdf 170–187), غض البصر (file 0188, pdf 188–217), مظاہر الاقوال (file 0218, pdf 218–265), ازالۃ الغین عن آلۃ العین (file 0266, pdf 266–327), الظاہر (file 0328, pdf 328–417), ادب الاعلام (file 0418, pdf 418–433), ادب العشیر (file 0434, pdf 434–449) done. All page notes written (text ends pdf 449). `toc.tsv` regenerated from the page headings (484 rows). mark_arabic: DIFFERS 0, CITE 0, ARABIC 0 (`reports/vol28-quran-check.md`). Hadith check: `reports/vol28-hadith-check.md` (14 differs, all the book's wording or normalisation noise). Corrections: `reports/vol28-corrections.md` (owner rows e.g. الظاہر p. 412 gloss «کل سے جز بڑا» reversed; ادب الاعلام p. 422 footnote belongs to الظاہر's hadith; ادب العشیر p. 443 date «۳۹ھ»; several misprints kept as printed). Index built (1707 entries). Added to `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v28.html`). Preview (private artifact, republish to the same URL): https://claude.ai/artifact/TS6Rbw8U6JPmWmuFtftURq
- **Volume 29 — done 2026-11-14, awaiting the owner's review.** Folder `Vol 29 tasawwuf/` (named by me; the cover lists the sermon titles only, no volume title seen yet); PDF `Khutbaat-i-Hakeem-ul-Ummat-Vol-29.pdf` (425 pages), PDF page = printed page + 1. Sermons (فہرست / title pages, printed pages): الرحیل الی الخلیل 17, سبیل السعید 75, اسباب الفضائل 99, الباطن 133, التوجہ 211, خواص الخشیۃ 241, ادب الطریق 269 (ادب الاعتدال is a heading inside it), العفۃ 297, حقیقت احسان 313, رجاء الغیوب المعروف صبح امید 343; files 0018, 0076, 0100, 0134, 0212, 0242, 0270, 0298, 0314, 0344. Corrections: `reports/vol29-corrections.md`. الرحیل الی الخلیل (file 0018, pdf 18–75) done. سبیل السعید (file 0076, pdf 76–99) done. اسباب الفضائل (file 0100, pdf 100–133) done. الباطن (file 0134, pdf 134–211; title and date on one page) done. التوجہ (file 0212, pdf 212–241) done. خواص الخشیۃ (file 0242, pdf 242–269) done. ادب الطریق (file 0270, pdf 270–297; contains ادب الاعتدال from pdf 282 and ادب الترک from pdf 294) done. العفۃ (file 0298, pdf 298–313; title and date on one page) done. حقیقت احسان (file 0314, pdf 314–343; title and date on one page) done. رجاء الغیوب المعروف صبح امید (file 0344, pdf 344–425; ends with the author's Arabic لب لباب; no back matter) done. All sermons transcribed (text ends pdf 425). `toc.tsv` regenerated from the page headings (439 rows). mark_arabic: every count 0 (`reports/vol29-quran-check.md`). Hadith check: `reports/vol29-hadith-check.md` (16 differs, all the book's wording or normalisation noise). Corrections: `reports/vol29-corrections.md` (owner rows e.g. volume title not found, «تصوف» used provisionally; التوبة ۵۵ «فلا» vs printed «ولا»; الواقعہ footnote numbers; الکہف «۸۹» for ۱۰۹; several misprints kept as printed). Index built (1450 entries). Added to `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v29.html`). Preview (private artifact, republish to the same URL): https://claude.ai/artifact/AN6yAgLpGYHkG8exGkE7DD. Next: Volume 30.
- **Volume 30 — done 2026-11-14, awaiting the owner's review.** Folder `Vol 30 khair ul aamal/` (title خیر الاعمال from the cover); PDF `Khutbaat-i-Hakeem-ul-Ummat-Vol-30.pdf` (481 pages), PDF page = printed page + 1. Sermons (اجمالی فہرست, printed pages): اختیار الخلیل 23, دعاۃ الامۃ وہداۃ الملۃ 42, تقلیل الطعام بصورۃ الصیام 59, العزۃ 119, انفاق المحبوب 169, ادب الاسلام 197, الاخلاص (حصہ اول) 223, الاخلاص (حصہ دوم) 252, ایواء الیتامیٰ 270, الاخوۃ 319, عمل الشکر 347, الذکر 376, درجات الاسلام 401, الاکرمیۃ بالاعملیۃ والاعلمیۃ 438; files named by first pdf page (0024, …). Corrections: `reports/vol30-corrections.md`. اختیار الخلیل (file 0024, pdf 24–42) done. دعاۃ الامۃ وہداۃ الملۃ (file 0043, pdf 43–59) done. تقلیل الطعام بصورۃ الصیام (file 0060, pdf 60–119; pdf 110–113 bound in reverse, written in printed order) done. العزۃ (file 0120, pdf 120–148) done. دعاء (file 0149, pdf 149–169; missing from the first toc, added) done. انفاق المحبوب (file 0170, pdf 170–197) done. ادب الاسلام (file 0198, pdf 198–223) done. الاخلاص (حصہ اول) (file 0224, pdf 224–252) done. الاخلاص (حصہ دوم) (file 0253, pdf 253–270) done. ایواء الیتامیٰ (file 0271, pdf 271–319) done. الاخوۃ (file 0320, pdf 320–347) done. عمل الشکر (file 0348, pdf 348–376) done. الذکر (file 0377, pdf 377–401) done. درجات الاسلام (file 0402, pdf 402–448) done. الاکرمیۃ بالاعملیۃ والاعلمیۃ (file 0449, pdf 449–481; toc said printed 438, actually 448; ends with an Arabic ملفوظ) done. All sermons transcribed (text ends pdf 481). `toc.tsv` regenerated from the page headings (541 rows). mark_arabic: every count 0 (`reports/vol30-quran-check.md`). Hadith check: `reports/vol30-hadith-check.md` (24 differs, the book's wording or normalisation noise). Corrections: `reports/vol30-corrections.md` (owner rows e.g. the 1329/1339 date conflict in الاخلاص, toc page 438 for الاکرمیۃ (actually 448), the scribe of الذکر, البقرة ۱۷۲ «انفقوا», several misprints kept as printed, the final Arabic ملفوظ normalised). Index built (1790 entries). Added to `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v30.html`). Preview (private artifact, republish to the same URL): https://claude.ai/artifact/DoZgyXowPZ443trvtLaCVm. Next: Volume 31.
- **Volume 31 — done 2026-11-20, awaiting the owner's review.** Folder `Vol 31 rahmat e do alam/` (title رحمت دو عالم from the cover and عرض ناشر); PDF `Khutbaat-i-Hakeem-ul-Ummat-Vol-31.pdf` (425 pages), PDF page = printed page + 1. Sermons (اجمالی فہرست, printed pages): الرحمۃ علی الامۃ 21, الحبور لنور الصدور 165, شکر النعمۃ بذکر الرحمۃ 178, السلام التحقیقی 206, فضائل العلم والخشیۃ 286, ملت ابراہیم علیہ السلام 336, پہلا وعظ 412, دوسرا وعظ 417, تیسرا وعظ 422 (the last three are the «تین نایاب مواعظ» added by the publisher); files named by first pdf page. Corrections: `reports/vol31-corrections.md`. Actual first pdf pages (pdf = printed + 1 throughout): الرحمۃ علی الامۃ 22, شکر النعمۃ بذکر الرحمۃ 97 (toc wrongly 178), الحبور لنور الصدور 166, السلام التحقیقی 207, فضائل العلم والخشیۃ 287, ملت ابراہیم 347 (toc wrongly 336), تین نایاب مواعظ 412. الرحمۃ علی الامۃ (file 0022) done, pdf 22–96. شکر النعمۃ بذکر رحمۃ الرحمۃ (file 0097) done, pdf 97–165. الحبور لنور الصدور (file 0166) done, pdf 166–206. السلام التحقیقی (file 0207, pdf 207–286) done. فضائل العلم والخشیۃ (file 0287, pdf 287–346) done. ملت ابراہیم علیہ السلام (file 0347, pdf 347–411; رنگون, 2 Jan 1920; ends «تمت بالخیر») done. تین نایاب مواعظ (file 0412, pdf 412–425; from رسالہ احوال و آثار, written down by مولانا ناظر حسن فاروقی تھانوی): پہلا وعظ (۲۳ ذی الحجہ ۱۳۱۲ھ, کیرانہ, 63:9) pdf 413–417, دوسرا وعظ (۲۴ ذی الحجہ ۱۳۱۴ھ, کیرانہ, 78:6–11) pdf 418–422, تیسرا وعظ (۱۰ شوال ۱۳۱۵ھ, کیرانہ, 17:1) pdf 423–425, breaking off at the end of the volume (logged). All transcribed. `toc.tsv` generated from the page headings (318 rows; «خطبہ ماثورہ» lines are not rows; the three نایاب sermons are rows under «تین نایاب مواعظ»). mark_arabic: every count 0 except ARABIC 1 (the Arabic couplet on p. 321), after joining a split word in 48:2 and filling one unfilled 2:2 mark (`reports/vol31-quran-check.md`). Hadith check: `reports/vol31-hadith-check.md` (23 differs, all the book's wording). Corrections: `reports/vol31-corrections.md` (owner rows e.g. «تہاجا کمانہ … کلا سوف تعلمون» p. 417 kept as 102:3, 78:9 printed with the translation of 78:10 p. 421, the publisher's gap for the third condition of justice p. 419, the incomplete third sermon, citations corrected with editor's notes at pp. 417 and 419). Index built (1477 entries). Added to `VOLUMES` in `tools/build_site.py`; site rebuilt (`site/v31.html`). Preview (private artifact, republish to the same URL): https://claude.ai/artifact/QTubWSWhYLVVtjm5m94a1t. Owner (2026-11-15): do not start Volume 32.
- Volume 22 (ذکر و فکر): done (see Status).
- Volume 23 (راہ نجات): done 2026-11-12/13 (see Status). Vol 23 work from p. 313 on was committed to the session
  branch `ccr-bb695273-iwt8zr` (based on `claude/intelligent-rubin-6nl3vu`); merge it into the main working branch.
- **Volume 24 (موت و حیات) — done 2026-11-13, awaiting the owner's review.** Folder `Vol 24 maut o hayat/`. PDF page
  = printed page + 1 (425 PDF pages); text printed pp. 18–424 (10 sermons + one appended ملفوظ: ذکر الموت 18 (file
  0019), رجاء اللقاء 38 (0039), السوق لاہل الشوق 79 (0080), خیر الحیات و خیر الممات 170 + ملفوظ «الطاحون لمن فر من
  الطلعون» 246 (0171), دواء العیوب المعروف بہ شام خورشید 252 (0253), الجمعین بین النفعین 298 (0299; incl. the appended
  Arabic notes «تحقیق معنی الطاعون…» from Fath al-Bari with Urdu translation, pp. 349–358, transcribed as printed),
  شوق اللقاء 359 (0360), احکام و مسائل متعلق موت 389 (0390), اشرف المواعظ (پہلا وعظ) 407 (0408), (دوسرا وعظ) 417
  (0418)). `toc.tsv` regenerated from page headings (532 rows). mark_arabic: DIFFERS 0, CITE 0 (two Urdu lines flagged
  as Arabic, left). Hadith check: `reports/vol24-hadith-check.md` (15 differs, all the book's wording). Corrections:
  `reports/vol24-corrections.md` (many misprints kept as printed; owner rows e.g. the garbled Fath al-Bari Arabic, pp.
  349–357; right margin cut off in the scan on pp. 422 and 424, letters supplied; «ہمارے بعض آریوں سے بدتر حالات»
  heading p. 274 probably «جواریوں»; «نہوت» p. 264). Index built (1585 entries). Added to `VOLUMES` in
  `tools/build_site.py`; site rebuilt (`site/v24.html`). Preview (private artifact, republish to the same URL):
  https://claude.ai/artifact/VHnTvvEbMECH1mNULCFeWk
- Environment note (2026-11-11): in a fresh container `python3 -I` may find a broken system Pillow; fix with
  `python3 -m pip install --break-system-packages --ignore-installed pillow`. `pdfimages -f/-l` numbers its output
  from 000, so rename to `p-<pdf page - 1>` before `halves.py`.
- The owner will review `reports/vol02-corrections.md` … `reports/vol21-corrections.md` at leisure; revert anything the owner rejects.
- Question answering (RAG) over the books: revised plan in `RAG_PLAN.md` (2026-11-06). **Phase 0 done 2026-12-10**
  (requested by Anas Tasadduq, branch `claude/project-thread-i2u3z6` on the fork `aitasadduq/thanvi-khutbat`):
  `tools/khutbat_data.py` is the one page-note reader (`read_pages`, `parse_terms`, `canonical_head`, `read_toc`,
  `normalise`, `VOLUMES`, `MERGE`, `PEOPLE_MERGE`, `TYPE_MAP`); `build_index.py` and `build_site.py` import it, and
  `build_site.volume_page_tokens(v)` + `locate()` give the RAG code the site's highlight links. Check: every
  `index.json`/`index.html` and every `site/vNN.html` rebuilt byte-identical, except `site/v29.html` p. 31, where the
  site used to hide a heading and 12 lines of text that follow a `## terms` block in `Vol 29 tasawwuf/page-notes/0018.txt`
  (the index already read them); now shown. Found while checking, not fixed (text for the owner): stray ayah tails
  after `## terms` (a term line split inside an ayah mark) in Vol 3 0317.txt and Vol 21 0059/0098/0116.txt — they are
  in no page's text; the committed `index.json` of 22 volumes is older than `build_index.py` (a rebuild changes them).
  Note for RAG: from Vol 17 on, terms carry a sub-heading tag instead of `| heading`/`| main`, so depth is mostly
  "mention" there.
  **Phase 1 data build done 2026-12-21** (go-ahead from Anas Tasadduq, owner, 2026-12-21; branch
  `claude/project-thread-coxv41` on the fork, based on the Phase 0 branch): `python3 -I rag/build.py [--vol N]
  [--no-links]` writes `rag/data/passages.jsonl`, `heads.jsonl` and `stats.json` (gitignored, ~105 MB; about
  2 min for Vols 1–31, 20 s with `--no-links`). Result for Vols 1–31: 21,333 passages (median 278 words, cap
  ~460; never across two sermons; split at sub-headings, a section under 80 words carried into the next one; a
  sentence cut by a page break kept whole and listed on both pages; footnotes moved after the sentence they
  interrupt; the خطبہ ماثورہ line dropped, since it is the same in every sermon), every one of the 88,702 page
  terms given to the passage on its page whose words fit it best (title-only pages: the passage that follows),
  21,286 passages with a highlight link `vNN.html#p<page>~<locator>` from `build_site.locate()`, and 98,529
  head rows (45,761 heads + 52,768 sub-entries, heads merged as in the index). Passage text covers the page
  text word for word except the dropped خطبہ ماثورہ lines (counts per volume in `stats.json`).
  **Phase 1 search page done 2026-12-25** (asked by Anas Tasadduq, same branch): `site/search.html` searches all
  volumes in the browser, with no server: list A (BM25 over passage words) and list C (BM25 over index heads and
  sub-entries, whose pages give passages), fused by reciprocal rank (k = 60) with heading/main as a small
  tie-break; ayah references (`2:183`, `۲:۱۸۳`, «البقرہ ۱۸۳») go straight to the passages quoting that ayah; a
  volume filter; results show the passage's best 55-word window with the query words marked, its matching index
  terms as badges, and a link that opens the page with the passage start highlighted. Every volume page's top bar
  and the home page link to it. Data: `python3 -I rag/build_search.py` (after `rag/build.py`, ~20 s) writes
  `site/search/` (~89 MB in many small files; gitignored like `rag/data/`, so it must be built before the site is
  published; a first search fetches about 2 MB, roughly 0.5 MB gzipped). The page's word normalisation is generated from
  `khutbat_data.normalise` and was checked identical to it on 801 sample texts. Checked in headless Chromium
  (desktop and phone): the plan's own examples come first (تلاوت فرض کفایہ → Vol 2 p. 16; انگریز حمائل →
  Vol 2 pp. 17–18), `2:183` finds 22 passages, no console errors. Limits: exact words only (no other word
  forms), Urdu script only; English and Roman Urdu need Phase 2 vectors.
  **Phase 2 code and test questions written 2026-12-31** (asked by Anas Tasadduq: "start phase two now. In a new
  branch, but do not start the embedding yet. Maybe I will do the rebuild before we start the embedding"; branch
  `claude/project-thread-eslij2` on the fork, on top of `claude/project-thread-coxv41` at 6ff9b17c). **Nothing is
  embedded and nothing in the repo was rebuilt.** Files: `rag/retrieve.py` (look-up of ayah references, volume + page
  and sermon titles; lists A, B, C; fusion; optional reranker), `rag/roman.py` (Roman Urdu to Urdu letters without a
  model), `rag/embed.py` (bge-m3 vectors; without `--run` it only reports; can stop and go on; embeds only changed text;
  vectors of another text version are refused), `rag/evaluate.py` + `rag/eval/` (145 rows of test questions, right
  answers by volume and page, not passage id; `--check` lists rows a text correction has moved), `rag/test_rag.py`
  (14 tests on made-up passages with a stand-in model). The real bge-m3 was run once on the four made-up test passages
  only: list B put the right one first for 5 of 5 English/Roman queries. Speed on this 4-core machine with made-up text:
  0.80 s per 290 words, 0.04 s per 12 words, so about 5.5 hours for everything on such a CPU (use `--minutes` and go on
  later). In the cloud environment set `HF_HUB_DISABLE_XET=1`, or the model download is refused.
  Baseline without vectors, on a temporary build of the 2026-12-31 text (hit@5, a right page in the first 5): ayat 1.00;
  readers' questions Urdu 0.59, Roman Urdu 0.65, English 0.00; reworded stories Urdu 0.36, English 0.00. Launch gate
  (§8.3): ayat met, stories and questions not. English cannot work before the vectors exist.
  To embed: 119,786 texts (21,333 passages + 98,453 index entries), 123 MB as int8.
  Next, in this order: the owner checks `rag/eval/questions.tsv` (drafted by Claude); review of the 281 ayat-scan
  entries; rebuild; `rag/evaluate.py --check`; the owner's go-ahead for the embedding and where it runs; `rag/embed.py
  --run`; `rag/evaluate.py --tune --write`; decide on the reranker. The GitHub Action of `RAG_PLAN.md` §9 is not written:
  it depends on where the embedding runs. Publishing the site still waits for the owner's approval of the public site
  repo. Transcription stays the priority.
  **2026-12-31 (asked by Anas Tasadduq):** `RAG_PLAN.md` §5.4 added: vectors are keyed by the hash of their input text, so
  a rebuild embeds only changed texts again, and page-number or id shifts cost nothing. `rag/embed.py` already worked
  this way; no code changed. The vector cache is not in git and must be kept wherever the embedding runs.
- Still open with the owner: the master heading list for the index (HANDOFF §2); creating the public site repo
  `iatasadduq/thanvi-khutbat-site` and turning on GitHub Pages (only after the owner approves).
