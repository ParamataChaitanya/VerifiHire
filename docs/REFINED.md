# VerifiHire | Refined classifier experiment

The active workspace still uses the earlier model. The separate VerifiHire-Refined.zip runs this candidate by placing both refined pipelines and their metadata at the normal results/local/models path in that archive only. Extract into a new folder. Never merge it into the live installation. The real postings, account database and speech weights are excluded. Use the source dataset and derived files privately until reuse rights are confirmed.

## Data quality

No synthetic training data. The supplied CSV contained 17,880 postings, 866 marked fraudulent. After normalization, 2,008 repeated full postings, one missing description, three conflicting rows and 1,278 further repeated descriptions were excluded. For identical description text with the same label, keep the longest combined posting. This can drop jobs with different terms but shared templates. Labels were preserved.

The remaining 14,590 postings include 622 positives (4.26%). The split joins prior full-posting clusters with description-only TF-IDF cosine clusters at 0.90, then applies stratified group folds with seed 2026. Duplicate screening uses all texts without labels and discards its vectorizers. Full texts, description hashes and group IDs were checked for pairwise disjointness. The 12,467 groups do not guarantee distinct employers or campaigns. Training has 8,756 rows (374 positives), validation 2,917 (124), test 2,917 (124).

## Model selection

Both balanced classifiers use training-only word TF-IDF, unigrams and bigrams, 30,000 features. Each cutoff maximizes validation F2. Prefer logistic regression within 0.01 F2.

| Validation | Cutoff | Precision | Recall | F1 | F2 | ROC-AUC | Average precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic regression | .4981 | .6929 | .7823 | .7348 | .7626 | .9762 | .7874 |
| Random forest | .2290 | .4251 | .7097 | .5317 | .6259 | .9463 | .5432 |

On the held-out split for this experiment the selected classifier caught 86 frauds, missed 38, correctly rejected 2,742 negatives and flagged 51 negatives. Precision 62.77%, recall 69.35%, F1 65.90%, F2 67.93%, ROC-AUC 0.9614, average precision 0.7646. The test set was not used for model or threshold selection. A reload of the selected artifact reproduced every validation metric.

The previous split used the same source pool. Some new holdout examples may have been used in previous experiments. Different splits prevent a direct comparison. Do not tune on these test results. The classifier is uncalibrated. No end-to-end performance is implied for rules, links, audio, OCR or current Indian recruiter chats. Before promotion, evaluate both versions on the same new consented examples from unseen employers, agree on a minimum recall and select thresholds using validation only.

## Reproduce in a fresh experiment folder

From the active project root with requirements.txt installed, run

    python refine.py ../dataset/fake_job_postings.csv --out results/reproduction
    python refine.py --out results/reproduction --final

The original local split files provide the existing duplicate groups when available. Otherwise the script reconstructs them. Final evaluation verifies split hashes before scoring. Keep joblib files from trusted sources only.
