# Schmidt 1708 – deterministic Latin word check (no Gemini)

Analyzer: Whitaker's Words 1.99 (original Ada, built from github.com/mk270/whitakers-words with gnat) + Clementine Vulgate vocabulary (46,313 forms) + pycollatinus as third opinion.

## Stats
```json
{
 "files": 83,
 "tokens_analysed": 623715,
 "greek_hebrew_tokens_skipped": 158,
 "roman_numeral_tokens_skipped": 1503,
 "unique_forms_lowercase_raw": 50701,
 "unique_forms_folded": 49945,
 "accepted_occurrences_by_source": {
  "whitaker": 595499,
  "collatinus": 1209,
  "clementine": 4635
 },
 "accepted_occurrences_by_rule": {
  "0:lig-alt": 3300,
  "0:lig": 593322,
  "3:collatinus": 1209,
  "2:orth": 2399,
  "1:q-abbrev": 1097,
  "1:enclitic": 16
 },
 "unknown_unique_forms_by_class": {
  "unknown": 279,
  "rare_capitalized": 2468,
  "abbrev_candidate": 198,
  "probable_name": 1014
 },
 "unknown_occurrences_by_class": {
  "unknown": 445,
  "rare_capitalized": 3042,
  "abbrev_candidate": 2005,
  "probable_name": 16880
 },
 "unknown_hapaxes_by_class": {
  "unknown": 231,
  "rare_capitalized": 1894,
  "abbrev_candidate": 158
 },
 "flagged_for_review_unique_forms": 2747,
 "flagged_for_review_occurrences": 3487,
 "flagged_hapaxes": 2125,
 "accepted_but_suspicious_forms": 735,
 "accepted_but_suspicious_occurrences": 868,
 "flagged_occurrence_rate": 0.559
}
```

Priorities in unknown_tokens.tsv: P1 likely error (141 forms), P2 unknown (152), P3 rare capitalised near a known name (1,117), P4 rare capitalised (1,337), P5 abbreviation? (198). Probable names (capitalised, 3+ times) are in probable_names.tsv (1,014 forms, 16,880 tokens).

## Top 50 suspicious

rank | token | ref | page | guess
--|--|--|--|--
1 | fum | Amos 4:12 | p.257/phys 1153 | sum
2 | excelForum | 2-Kings 17:29 | p.533/phys 557 | excelsorum
3 | perfequeris | Acts 22:8 | p.198/phys 1602 | persequeris
4 | Altiffimum | Daniel 7:25 | p.232/phys 1128 | Altissimum
5 | claufum | Judges 3:15 | p.334/phys 358 | clausum
6 | gavifus | Isaiah 10:6 | p.8/phys 902 | gavisus
7 | Ufsijah | Isaiah 6:1 | p.6/phys 900 | Ussijah
8 | Jisfachar | Deuteronomy 33:18 | p.293/phys 317 | Jissachar
9 | fexcentos | 2-Maccabees 11:11 | p.182/phys 1378 | sexcentos
10 | fexcenti | Numbers 26:41 | p.226/phys 250 | sexcenti
11 | Moyfe | 2-Maccabees 2:8 | p.165/phys 1361 | Moyse
12 | audiviffent | 1-Samuel 7:7 | p.380/phys 404 | audivissent
13 | infequenti | Joel 1:3 | p.250/phys 1146 | insequenti
14 | intraffet | Ruth 4:13 | p.370/phys 394 | intrasset
15 | oppreffione | Psalms 42:10 | p.753/phys 777 | oppressione
16 | defolationis | Ezekiel 29:10 | p.189/phys 1085 | desolationis
17 | fulphure | Luke 17:29 | p.112/phys 1516 | sulphure
18 | Menfi | Exodus 16:18 | p.100/phys 124 | Mensi
19 | baoth | Habakkuk 2:13 | p.276/phys 1172 | (delete: repeated line-end fragment of "Zebaoth")
20 | divit | 1-Samuel 4:19 | p.377/phys 401 | (delete: repeated line-end fragment of "audivit")
21 | gamur | 1-Corinthians 11:32 | p.239/phys 1643 | (delete: repeated line-end fragment of "castigamur")
22 | gis | 2-Chronicles 23:3 | p.619./phys 643 | (delete: repeated line-end fragment of "Regis")
23 | gisti | 1-Kings 10:48 | p.476/phys 500 | (delete: repeated line-end fragment of "elegisti")
24 | lius | Luke 4:3 | p.85/phys 1489 | (delete: repeated fragment of "Filius")
25 | lu | Exodus 6:14 | p.84/phys 108 | (delete: repeated line-end fragment of "Pallu")
26 | pens | 1-Kings 19:11 | p.497/phys 521 | (delete: repeated line-end fragment of "dirumpens")
27 | phum | Psalms 100:2 | p.779/phys 803 | (delete: repeated line-end fragment of "Josephum")
28 | pter | 1-Kings 5:22 | p.468/phys 492 | (delete: repeated line-end fragment of "propter")
29 | ritur | Sirach 14:20 | p.70/phys 1266 | (delete: repeated fragment of "moritur")
30 | tens | Isaiah 30:25 | p.28/phys 922 | (delete: repeated line-end fragment of "metens")
31 | unt | Daniel 9:25 | p.235/phys 1131 | erunt
32 | càm | Nehemiah 12:28 | p.673/phys 697 | tàm
33 | omnibns | Deuteronomy 19:9 | p.271/phys 295 | omnibus
34 | tha | 1-Chronicles 1:9 | p.548/phys 572 | Sabtha (join with preceding "Sab")
35 | dixesunt | Mark 12:14 | p.58/phys 1472 | dixerunt
36 | quemamodum | John 10:26 | p.144/phys 1548 | quemadmodum
37 | vestr's | Ezekiel 13:20 | p.166/phys 1060 | vestris
38 | poteit | Isaiah 59:14 | p.61/phys 955 | potest
39 | sifit | 2-Kings 7:2 | p.515/phys 539 | si fecerit? (check image)
40 | tradideruut | John 20:35 | p.156/phys 1560 | tradiderunt
41 | deseruisli | Psalms 110:12 | p.799/phys 823 | deseruisti
42 | peperunt | Genesis 6:4 | p.8/phys 32 | pepererunt
43 | domestieos | Front-matter-and-Praefatio 0:33 | p./phys 15 | domesticos
44 | desatigatus | Micah 6:13 | p.270/phys 1166 | defatigatus
45 | permanum | 1-Chronicles 29:5 | p.588/phys 612 | per manum
46 | faciendumte | Daniel 10:14 | p.236/phys 1132 | faciendum te
47 | descenderuntad | Jeremiah 50:15 | p.133/phys 1027 | descenderunt ad
48 | cū | 1-Maccabees 12:47 | p.154/phys 1350 | cum
49 | verbũ | John 10:37 | p.140/phys 1544 | verbum
50 | verbū | Daniel 10:11 | p.236/phys 1132 | verbum

## Cost
```json
{
 "A_unknown_P1+P2": {
  "reocr_flagged_pages_only_credits": 478,
  "reocr_flagged_pages_only_usd": 2.39,
  "occurrences": 445,
  "distinct_pages": 348,
  "distinct_verses": 424,
  "avg_verse_tokens": 83,
  "per_occurrence_crop_usd": [
   0.4,
   0.68
  ],
  "per_page_batch_usd": [
   0.46,
   0.86
  ],
  "per_verse_crop_usd": 0.41,
  "credits_per_occurrence_crop": [
   80,
   136
  ],
  "credits_per_page_batch": [
   92,
   172
  ],
  "credits_per_verse": 82
 },
 "D_A+accepted_but_suspicious(recommended tier 1)": {
  "reocr_flagged_pages_only_credits": 1144,
  "reocr_flagged_pages_only_usd": 5.72,
  "occurrences": 1298,
  "distinct_pages": 834,
  "distinct_verses": 1224,
  "avg_verse_tokens": 61,
  "per_occurrence_crop_usd": [
   1.14,
   1.96
  ],
  "per_page_batch_usd": [
   1.14,
   2.12
  ],
  "per_verse_crop_usd": 1.17,
  "credits_per_occurrence_crop": [
   228,
   392
  ],
  "credits_per_page_batch": [
   228,
   424
  ],
  "credits_per_verse": 233
 },
 "B_A+rare_capitalised_names(P3+P4)": {
  "reocr_flagged_pages_only_credits": 1273,
  "reocr_flagged_pages_only_usd": 6.37,
  "occurrences": 3487,
  "distinct_pages": 928,
  "distinct_verses": 2503,
  "avg_verse_tokens": 52,
  "per_occurrence_crop_usd": [
   3.04,
   5.24
  ],
  "per_page_batch_usd": [
   1.7,
   3.07
  ],
  "per_verse_crop_usd": 2.37,
  "credits_per_occurrence_crop": [
   608,
   1047
  ],
  "credits_per_page_batch": [
   341,
   613
  ],
  "credits_per_verse": 474
 },
 "C_B+accepted_but_suspicious": {
  "reocr_flagged_pages_only_credits": 1700,
  "reocr_flagged_pages_only_usd": 8.5,
  "occurrences": 4340,
  "distinct_pages": 1239,
  "distinct_verses": 3274,
  "avg_verse_tokens": 52,
  "per_occurrence_crop_usd": [
   3.78,
   6.52
  ],
  "per_page_batch_usd": [
   2.2,
   3.98
  ],
  "per_verse_crop_usd": 3.1,
  "credits_per_occurrence_crop": [
   756,
   1303
  ],
  "credits_per_page_batch": [
   441,
   796
  ],
  "credits_per_verse": 620
 },
 "full_text_pass_reference": {
  "pages": 1760,
  "usd_per_page": 0.00686,
  "credits_per_page": 1.37,
  "total_usd": 12.08,
  "total_credits": 2415
 }
}
```