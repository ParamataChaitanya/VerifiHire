# VerifiHire • Mentor checklist

Use fictional accounts and offers. The supplied package includes the runtime models. Do not share data from real applicants.

| Check | Evidence and demo action |
|---|---|
| R1 | Run demo.py, paste the examples from the script, and try samples/sample.png. Highlighting supports fees, identity data, urgency, chat-only demands, personal email, domain mismatch, high pay, HTTP, spelling and path terms. Open the reporting links without filing a real complaint. See evidence/latency.json. |
| R2 | Open the text SHAP panel and evidence/validation_audit.json. Report 87.05% fraud F1 across 3,157 evaluation rows and 94.82% on the 240 synthetic Indian rows. Historical-only F1 is 78.18%. Calibration bins are counts, mean predicted probability and observed fraud fraction. The 0–100 policy score is separate. |
| R3 | Load browser_extension. Use a neutral sample and the legal name Infosys Limited. For contact consistency supply both recruiter email and employer website. Opt in to check supported domains. Inspect a pending fictional report using its private code, then confirm from two independent accounts. |
| R4 | Sign in as job seeker and admin. Check moderation controls, the action log and tests/test_phase2.py. Only an admin may hide a report. The test validates a 403 refusal, 429 throttle, session revocation and two distinct confirmations. |
| R5 | Start in Telugu or Hindi, review an English offer on a 360 px viewport, click the speaker and reopen the tour. See evidence/accessibility.json and mobile captures. |
| NFR | Run start.bat, test.bat and .venv/Scripts/python.exe benchmark.py. Warm checks exclude startup and optional internet waits. The setup check used a fresh Windows environment with an empty speech model cache and a newly downloaded English model. |

## Boundaries for judging

- The Indian cases are synthetic. Their acceptance is the mentors’ decision. The original dataset licence and permission to publish derivative artifacts must be verified before publishing.
- A handful of high-score bins contain too few examples to claim exact calibration. Additional independent Indian labels are needed. Rules-only results make no probability claim.
- Community confirmation counts distinct accounts rather than verified people. Keep the demo local.
- The package contains the application, a narrated screenshot walkthrough, documentation and test evidence. The team is responsible for real member commits, the final repository tag and submission.
