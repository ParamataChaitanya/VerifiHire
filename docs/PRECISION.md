# VerifiHire precision experiment

Added 576 fictional benign Indian recruitment messages from 48 handwritten templates. No real candidate data were collected. The new rows are training only. The 10,052 training rows include 8,756 historical and 1,296 synthetic examples. The 3,109 validation and 3,157 test rows retain the previous assignments. Exact normalized overlap was checked. Templates and vocabulary overlap across scenarios, and the existing tests were previously reported.

Both models use the prior training-only TF-IDF vocabulary and IDF. We compared refitting the vocabulary with keeping it fixed. For each candidate the highest common threshold retaining at least the previous 100 historical and 96 synthetic validation true positives was used. We prioritized candidates preserving precision in both groups, then mean precision. Logistic regression (C=15, new rows weighted 2 before class balancing, cutoff 0.213577) won. Forest needed a low threshold to preserve recall and flagged 893 historical validation negatives. Only the selected model was compared with the previous India logistic on test.

|Test|Precision before / after|Recall before / after|False alarms before / after|
|---|---|---|---|
|Historical|65.54% / 66.67%|78.23% / 79.03%|51 / 49|
|Synthetic Indian|53.57% / 67.04%|100% / 100%|104 / 59|
|Extra 24 fictional messages|80% / 84.62%|100% / 91.67%|3 / 2|

These are classifier metrics. The extra check missed the screen-sharing request involving a bank login. The Indian test still flagged 59 of 120 legitimate examples. The small historical difference could reflect sampling noise. Use fresh consented messages before rollout. In a separate app copy 39 of 41 unit tests passed. Two expected risk levels failed.

For reproduction use the existing VerifiHire environment with scikit-learn 1.8.0 and the original results/india splits and trusted model artifacts. From a clean project copy without results/precision_guarded run python train_guarded.py and then python train_guarded.py --final. The challenge CSV was scored separately using prepare.clean and each pipeline's saved threshold. Keep historical examples private. The live model is unchanged.
