# VerifiHire multilingual evaluation

This is a feasibility study. No independent native Telugu or Hindi recruitment fraud corpus was established. Treat these outputs as indicators for manual review. The historical split was already used in earlier experiments. The small synthetic scenarios were developed alongside the code. They cannot estimate real-world accuracy.

## Primary classifier comparison

Percentages rounded to one decimal. Positive means fraud label 1. Undefined precision is shown as a dash. The old word-only classifier uses its frozen 0.4086316419 threshold. An empty vocabulary match counts as no alert. The new column uses the deployed routing decision and a 0.5 threshold for the regional model. These are classifier comparisons, before the short-text guard, payment override or rules. The English Phase 2 calibrated estimator is a separate model with a different test split.


| Stratum | N | Accuracy | Precision | Recall | F1 | FPR | FNR | [[TN, FP], [FN, TP]] |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| English full original | 3174 | 95.6 | 50.7 | 81.1 | 62.4 | 3.7 | 18.9 | [[2918, 113], [27, 116]] |
| English full updated | 3174 | 95.6 | 50.7 | 81.1 | 62.4 | 3.7 | 18.9 | [[2918, 113], [27, 116]] |
| Historical English old | 2317 | 94.5 | 45.8 | 77.7 | 57.6 | 4.7 | 22.3 | [[2102, 103], [25, 87]] |
| Historical English new | 2317 | 94.5 | 45.8 | 77.7 | 57.6 | 4.7 | 22.3 | [[2102, 103], [25, 87]] |
| Telugu old | 12 | 50.0 | — | 0.0 | 0.0 | 0.0 | 100.0 | [[6, 0], [6, 0]] |
| Telugu new | 12 | 75.0 | 71.4 | 83.3 | 76.9 | 33.3 | 16.7 | [[4, 2], [1, 5]] |
| Hindi old | 12 | 50.0 | — | 0.0 | 0.0 | 0.0 | 100.0 | [[6, 0], [6, 0]] |
| Hindi new | 12 | 75.0 | 100.0 | 50.0 | 66.7 | 0.0 | 50.0 | [[6, 0], [3, 3]] |
| Romanized Telugu old | 12 | 50.0 | 50.0 | 33.3 | 40.0 | 33.3 | 66.7 | [[4, 2], [4, 2]] |
| Romanized Telugu new | 12 | 75.0 | 80.0 | 66.7 | 72.7 | 16.7 | 33.3 | [[5, 1], [2, 4]] |
| Romanized Hindi old | 12 | 75.0 | 71.4 | 83.3 | 76.9 | 33.3 | 16.7 | [[4, 2], [1, 5]] |
| Romanized Hindi new | 12 | 66.7 | 66.7 | 66.7 | 66.7 | 33.3 | 33.3 | [[4, 2], [2, 4]] |
| Telugu + English old | 12 | 41.7 | 44.4 | 66.7 | 53.3 | 83.3 | 33.3 | [[1, 5], [2, 4]] |
| Telugu + English new | 12 | 66.7 | 60.0 | 100.0 | 75.0 | 66.7 | 0.0 | [[2, 4], [0, 6]] |
| Hindi + English old | 12 | 41.7 | 44.4 | 66.7 | 53.3 | 83.3 | 33.3 | [[1, 5], [2, 4]] |
| Hindi + English new | 12 | 83.3 | 83.3 | 83.3 | 83.3 | 16.7 | 16.7 | [[5, 1], [1, 5]] |

## End-to-end review decisions

Medium or High is a review alert. Low or insufficient evidence counts as no alert. External checks off. Counts include the effect of rules. Each language has six fabricated scam scenarios and six benign ones. Translations of one scenario are correlated. Do not pool these rows for a larger sample size.

| Stratum | N | Accuracy | Precision | Recall | F1 | FPR | FNR | [[TN, FP], [FN, TP]] |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Telugu | 12 | 75.0 | 71.4 | 83.3 | 76.9 | 33.3 | 16.7 | [[4, 2], [1, 5]] |
| Hindi | 12 | 91.7 | 85.7 | 100.0 | 92.3 | 16.7 | 0.0 | [[5, 1], [0, 6]] |
| Romanized Telugu | 12 | 83.3 | 83.3 | 83.3 | 83.3 | 16.7 | 16.7 | [[5, 1], [1, 5]] |
| Romanized Hindi | 12 | 83.3 | 75.0 | 100.0 | 85.7 | 33.3 | 0.0 | [[4, 2], [0, 6]] |
| Telugu + English | 12 | 66.7 | 60.0 | 100.0 | 75.0 | 66.7 | 0.0 | [[2, 4], [0, 6]] |
| Hindi + English | 12 | 91.7 | 85.7 | 100.0 | 92.3 | 16.7 | 0.0 | [[5, 1], [0, 6]] |

## Separate public synthetic stress test

[Ridham115 Indian Scam SMS](https://huggingface.co/datasets/Ridham115/indian-scam-sms-synthetic-audited) under CC BY 4.0. Evaluated labels only, with no training or redistribution. The full file contained 797 scam and 783 safe examples, no blank required fields and no exact duplicate texts. The job topic contained 112 scam and 98 safe rows, of which 185 were marked unreviewed. The table restricts evaluation to supported language tags after cross-training and within-sample similarity filtering. Vendor labels are not verified incidents. One Hindi abstention counted as no alert.

| Stratum | N | Accuracy | Precision | Recall | F1 | FPR | FNR | [[TN, FP], [FN, TP]] |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| te_en | 12 | 41.7 | 50.0 | 57.1 | 53.3 | 80.0 | 42.9 | [[1, 4], [3, 4]] |
| hinglish | 88 | 80.7 | 85.7 | 76.6 | 80.9 | 14.6 | 23.4 | [[35, 6], [11, 36]] |
| en | 38 | 84.2 | 80.0 | 95.2 | 87.0 | 29.4 | 4.8 | [[12, 5], [1, 20]] |
| hi | 21 | 90.5 | 90.0 | 90.0 | 90.0 | 9.1 | 10.0 | [[10, 1], [1, 9]] |

## Data and leakage controls

The local historical CSV contains 17,880 labelled postings corresponding to the [EMSCAD research dataset](https://www.icsd.aegean.gr/publication_files/290421648.pdf). Check the local copy's licence before redistributing data or artifacts. The existing preparation removed 2,008 exact repetitions. Its training split has 9,095 benign and 427 fraudulent postings. The 3,176 validation rows remain separate. The original test split has 3,031 benign and 143 fraudulent postings. No training or test row had missing text or an exact within-split duplicate. No Telugu or Devanagari script was found in these historical splits.

The classifier uses the historical training rows plus 132 supplementary examples in tools/indic_examples.tsv. Each authored family has six language variants of one scenario. The fixed split has 22 train and 12 test families balanced by design. Some Romanized messages also contain English terms. Native language hints are heuristic, especially for other languages using Devanagari. The detected routing counts are in the JSON.

The stricter historical audit excludes 857 test rows with exact or high word TF-IDF similarity to training or repeat normalized text. Historical comparison uses the same remaining 2,317 rows before and after. Short scenarios are checked with a separate word and character similarity index including unseen tokens and token-set overlap against the historical pool. No translated test family crossed the 0.8 threshold. The screening index is never passed to the classifier. The grouping and similarity heuristic cannot exclude all paraphrases. No claims of new independent performance follow from these prior experiments.

We screened [BSIS](https://huggingface.co/datasets/harshcasper/bsis), [Scam Ham India](https://huggingface.co/datasets/anmolshrivastav/scam-ham-india) and [Hinglish scam text](https://huggingface.co/datasets/Yash1072006/hinglish-scam-text-dataset). These were not used for fitting. General phishing, synthetic or mixed-origin spam labels are insufficient evidence of real recruitment fraud.

## Interpretation

The full historical primary classifier retained its decision on all 3,174 rows. The largest gaps are Romanized Hindi classifier recall and false alerts for Telugu mixed with English. In the independent synthetic Telugu-English subset, four of five benign examples were flagged and three of seven scams missed. Gather consented real recruitment messages, obtain independent bilingual labels and split by campaign and source before tuning thresholds. Keep a fresh evaluation set separate.

## OCR and speech

The five rendered job screenshots in samples/indic are artificial fixtures. English and Hindi payment wording survived the test. Telugu lost marks in some words, and mixed-script text sometimes produced Latin noise. Manual review is required. A recognisable script or a passing pipeline test does not establish a low transcription error rate.

The Telugu and Hindi WAV fixtures are eSpeak NG generated recruitment messages. The mixed clip uses Hindi speech with English loanwords. Auto recognition sometimes selects English for synthetic Hindi. Explicit Telugu with a specialized model recovered more words than the generic model, but misheard the amount. One natural test clip per language from [Google FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY, hi_in 10011266027513218401.wav and te_in 10054709042905280078.wav) was used to check ASR only. Both language IDs were detected, with word errors in both transcripts. These are general speech samples. No real recruiter-call accuracy is claimed. No FLEURS clips are bundled.

## Files and reproduction

- indic.py handles Unicode normalization, language hints, regional rules and inference. analyze.py, rules.json, adapters.py and api.py integrate with the existing fusion and report. Personal entities stay in the active UI session.
- tools/train_indic.py fits the alternate CPU classifier using training-only features. NFKC, case folding, decimal folding and selected spelling normalization preserve combining marks. Word 1–2 grams (55k limit) and character-boundary 3–5 grams (85k) are concatenated. No stopword list. Feature fitting repeats the short training texts 12 extra times to retain rare vocabulary. Logistic regression uses C=4 with separate positive and negative weight totals of 4,500 each for historical rows and 750 each for regional rows. Only the first 1,600 normalized characters feed this model. Rules see the entire message. Reports retain original source text for correction.
- results/multilingual/logistic.joblib is separate. The original English model files are unchanged. A regional model failure falls back to rules. It has no calibrated probability. The existing validation calibrator is English-only.
- image_adapter.py, audio_validator.py, audio_transcriber.py, setup_multilingual.py and setup-multilingual.bat handle optional local media. languages.py, streamlit_app.py and frontend/composer.js provide preferences and explanations. The original English details and external evidence are preserved alongside summaries. Report language is independent of the input.
- tests/test_multilingual.py, samples/indic, evidence/multilingual.json, evidence/indic_sms.json and tools/audit_indic_sms.py contain tests, supplementary examples and results. .gitignore allows only the new classifier in its model subfolder.

Run in the project directory in PowerShell. Training needs the local results/local/train.csv and test.csv from the original preparation process. The public runtime distribution omits these CSVs. Use the same split as the evidence for comparisons. Training stores a backup of a previously installed regional model when using --replace. Evaluation reads the saved classifier without refitting.

```powershell
.\.venv\Scripts\python.exe tools/train_indic.py --evaluate
.\.venv\Scripts\python.exe tools/train_indic.py --replace
.\.venv\Scripts\python.exe tools/audit_indic_sms.py
.\test.bat
```

The audit downloads the checksum-verified public SMS file. The JSON files contain exact metrics and hashes. This document is a snapshot.
