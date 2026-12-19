# VerifiHire | Indian recruitment experiment

Experimental candidate for local evaluation. Keep the refined baseline available. The new classifier flags too many legitimate short messages for rollout.

## Data
The supplied historical job postings retain their refined split assignments. We added 1,152 fictional messages (576 per label) across 48 paired scenarios. Salaries, roles, locations and channels are shared between legitimate and fraudulent variants. Examples include UPI requests, stipend discussions and Hinglish chats. The synthetic balance does not estimate actual prevalence.

|Split|Historical|Synthetic|Total|
|---|---:|---:|---:|
|Train|8756|720|9476|
|Validation|2917|192|3109|
|Test|2917|240|3157|

fraudulent is 1 for fraud and 0 for legitimate. Combined files contain cleaned text, fraudulent, group and source. india.csv contains the original generated messages, scenario, channel, split, label and source. Do not append this file again. Keep historical data private until redistribution rights are verified. Source hashes are checked before merging. Exact text and group IDs cannot cross splits. Synthetic scenarios are held together, though shared wrappers and vocabulary limit generalization.

## Model selection
Fit unigram and bigram TF-IDF on training only with balanced sample weights. Compare three logistic configurations and one 100-tree forest. Choose thresholds by historical validation F1 subject to recall >= .80 and precision >= .60 where possible, otherwise F2. Rank by 85% historical and 15% synthetic validation F2 with logistic preferred within .01. Historical validation precision/recall was 68.5%/80.6% for selected logistic and 36.8%/79.0% for forest.

## Classifier test results
|Set and model|Precision|Recall|F1|ROC AUC|Average precision|TN|FP|FN|TP|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Historical refined|62.77%|69.35%|65.90%|.9614|.7646|2742|51|38|86|
|Historical augmented|65.54%|78.23%|71.32%|.9698|.8148|2742|51|27|97|
|Synthetic refined|58.49%|25.83%|35.84%|.6118|.6167|98|22|89|31|
|Synthetic augmented|53.57%|100%|69.77%|.9808|.9829|16|104|0|120|

The refined and augmented cutoffs were .49813 and .25697. Training settings and thresholds changed, so the gain cannot be attributed solely to augmentation. The historical test was previously reported. These figures cover classifiers only. No real Indian field evaluation has been performed. Collect consented legitimate short messages and scams, calibrate on representative validation data and reserve fresh independent examples before deployment.

## Reproduction
From the project root with requirements.txt installed, place the original refined splits and audit.json in results/refined alongside the trusted refined models directory. In a fresh copy without results/india run python train_india.py then python train_india.py --final once. The candidate archive maps results/india/models into results/local/models for inference. See validation.json for configuration scores and hashes and test.json for comparisons.
