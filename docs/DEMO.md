> Phase 2 uses both a safety priority and a calibrated text estimate. See [the current guide](../README.md) for Phase 2 results. The following script describes the original safety model.

# VerifiHire | Three-minute demo

## 0:00 · Problem
A student gets an urgent internship offer. What should they check before sending money or identity documents? VerifiHire shows the evidence, uncertainty and a practical next step.

## 0:20 · Three fictional offers
Use Text with blank optional fields and live checks off. Show the breakdown each time. Run python demo.py as an offline backup.

**Routine offer · Low 13**

Join our software engineering team for a supervised internship. You will write Python tests, review pull requests and document features with your mentor. Apply through our careers page. We never request fees.

**Payment scam · High 65**

Pay a registration fee immediately to confirm your internship. WhatsApp only.

Point out the payment override. The model alone estimated about 34%. The demand to pay warrants caution even when the classifier is unsure.

**Borderline · Medium 42**

Please send your bank details before the interview.

Explain that payroll information may be appropriate after hiring. Verify the recruiter and timing before sharing.

## 1:30 · Beyond pasted text
Upload samples/sample.png in Image. Correct the OCR before confirming. Try https://micros0ft-careers.example/pay in Link with live checks off. Show the zero replacing the letter o. The example is fictional. For live verification use https://example.com with consent. An unavailable lookup is neutral. A working domain cannot prove a recruiter is genuine.

## 2:10 · What we measured

| Validation | Precision | Recall | F1 | F2 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic regression |60.3%|77.6%|67.9%|73.4%|0.969|
| Random forest |36.1%|79.0%|49.6%|63.8%|0.947|

The forest caught two more validation frauds but produced 200 false alarms versus 73. Logistic regression won on F2 and supports word contributions.

The selected classifier at its fixed 0.4086 cutoff caught 116 of 143 fraud-labelled postings on test. It missed 27 and flagged 113 of 3,031 legitimate postings. Precision was 50.7%, recall 81.1%, F1 62.4%, ROC-AUC 0.971 and average precision 0.787. These results cover historical text only. The live dashboard uses additional heuristics and has no measured end-to-end accuracy.

## Questions judges may ask

**Why avoid a verdict?** Nearly half the classifier alerts on test were false positives. The app recommends verification and avoids accusing employers.

**What prevents leakage?** We grouped similar postings before splitting and trained the vocabulary on training rows only. Similarity grouping is imperfect.

**Does it work for Indian students?** INR and local document rules are included. We still need consented contemporary Indian examples, including chat screenshots and multilingual messages.

**What would you improve next?** Validate the combined score, calibrate probabilities, audit false alarms and evaluate recent offers from unseen employers.
