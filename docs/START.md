# VerifiHire • HackBoys • HWA26-FJYH

A local Windows prototype for reviewing recruitment offers. Scores are evidence for manual review. Never use them to declare an employer fraudulent. Use fictional messages and accounts for demonstrations.

## Run from Windows Command Prompt

Install 64-bit Python 3.12 with the Python launcher, extract the full package to a short writable path such as C:\VH and open the folder containing start.bat. Keep localhost ports 8504 and 8000 free. Run

    start.bat

Allow time for the first package and optional English speech model downloads. The launcher starts the API on 127.0.0.1:8000 and Streamlit at http://127.0.0.1:8504. Select Create account, then use a unique demo username and a 12–128 character password. Choose English, తెలుగు or हिन्दी above sign-in. The replayable tour explains the main flow. Ctrl+C stops the processes. No paid services or API keys are required. Run start.bat --verify for a self-terminating startup check on alternate ports.

If the virtual environment is already installed, run .venv\Scripts\python.exe launch.py to start offline. The original Streamlit-only launch still works with python -m streamlit run streamlit_app.py. The extension requires the API.

Optional environment variables are VERIFIHIRE_WHISPER (path to a local CTranslate2 base.en model) and VH_DATABASE (SQLite path shared by both processes). By default accounts live in .local/accounts.sqlite3. No signing key is needed. Never distribute local credentials, database files or private recordings. Only load trusted joblib files.

## Demo sequence

1. Register three fictional accounts in different browser sessions. One trusted operator can grant an existing account admin rights from the local console. Replace demo_admin with the actual demo username.

       .venv\Scripts\python.exe security.py --promote demo_admin

2. Reopen the community area or sign in again. Only an admin can moderate and read the log. To test publication submit a fictional domain such as careers.example. Share the private code with two independent reviewers. Each checks the category and confirms once. The public list remains empty until both confirm. Reports are unverified allegations. This prototype counts accounts, which cannot establish real-world independence.
3. Run .venv\Scripts\python.exe demo.py for the three fictional examples. The existing gauge is a review priority (Low 13, High 65, Medium 42 in the original demo). The Phase 2 text estimate is shown separately. Click a disclosure for detailed SHAP evidence. For screenshots and audio, review the extracted words first. The microphone control selects an audio file. PDF, Word and video analysis are unavailable.
4. For an extension demo open chrome://extensions, enable Developer mode, choose Load unpacked and select browser_extension. Open an HTTP(S) page you are allowed to check. Select a short excerpt and click the extension. Remove any private text, enter local credentials and the employer's legal name, then check. To demonstrate an MCA match use Infosys Limited with a neutral fictional recruitment message. Only the origin and the reviewed content are sent to the local API. Do not paste credentials into the offer. If live checks are selected, domain labels are sent to the named providers.
5. Use the Telugu and Hindi tabs and play the result. Local recorded alerts generated with eSpeak NG are used if browser voices are missing. UI translation does not retrain the English text model. Review English transcripts carefully. Audio is optional and runs locally. OCR requires Windows English OCR or Tesseract English on PATH.
6. Use test.bat and the benchmark command below. The role and rate tests deliberately exercise 401, 403, 409 and 429 using temporary accounts. Use the community panel for the admin audit demo.

## Tests

    test.bat
    .venv\Scripts\python.exe benchmark.py

The first command runs unittest with coverage and enforces a 60% line coverage gate. Reports appear under evidence. Coverage includes the application runtime, UI and model scoring code. It excludes training-only scripts listed in .coveragerc, test code, tools and setup. Test databases are temporary. The benchmark measures five local requests of each type after startup, including OCR for images, excluding human review, external network calls and browser rendering. Results vary with hardware and load. Browser checks use a separate isolated test environment. See evidence/accessibility.json.

## System design

[One-page architecture PDF](architecture.pdf) · [SVG](architecture.svg) · [Measured metrics](../evidence/validation_audit.json)

Two numbers serve different purposes. The existing 0–100 review priority uses the original classifier and weighted rules. Its thresholds are 30 and 65. Explicit fees can force High. It is not a probability. For every scored decision the exact two-group SHAP calculation averages the marginal contributions of model evidence and rule evidence across both possible orders with zero signal as reference. It includes overrides. An abstention has no score to explain.

The supplementary Phase 2 classifier combines word TF-IDF logistic regression, training-only cosine similarities, length, a character SVM and recruitment cues. A logistic calibration layer fitted on validation features estimates the text probability. Interventional linear SHAP is computed exactly in log odds as each coefficient times the difference from the mean validation feature. Each contribution plus the baseline reconstructs the logit. The primary algorithm uses closed-form SHAP without importing an external SHAP package. The original top words are an additional explanation of the original model only.

Training included 8,756 refined historical examples and 1,296 fictional Indian examples. The prior word model reuses a train-only vocabulary. The calibration and threshold partition has 3,109 rows. Four-fold grouped validation favoured the extended feature set over the simpler one. The 3,157-row evaluation partition was excluded from fitting but has been reported in earlier experiments. A fresh independent Indian evaluation is still needed. At a validation-selected cutoff of 0.56528 the Phase 2 text classifier measured the following results.

| Slice | Precision | Recall | Fraud F1 | Brier |
|---|---:|---:|---:|---:|
| Pooled | 90.31% | 84.02% | 87.05% | .01694 |
| Historical | 89.58% | 69.35% | 78.18% | .01391 |
| Synthetic Indian | 90.84% | 99.17% | 94.82% | .05365 |

These are text classifier results. The test does not establish real-world Indian accuracy or the accuracy of the safety gauge. The 75–85% band contained 10 offers. The mean prediction was 80.2% and three were fraudulent. The data cannot support a guarantee of accurate individual probabilities. Synthetic cases share templates and language. Avoid pooling additional synthetic rows to inflate metrics.

Reproduction requires the team's separately held, licensed EMSCAD-style data and original training splits. The runnable release omits those raw rows. See docs/INDIA.md and docs/PRECISION.md, then run phase_model.py in a separate training workspace with results/india and results/precision_guarded available and no pre-existing results/phase2b folder. The desktop model files remain unchanged.

## API and privacy

POST /auth/login takes username and password for an existing local account. Send the returned token in Authorization with the Bearer scheme. POST /auth/logout invalidates it. Sessions expire after one hour. Login limits apply per client address and action limits apply per account and route group per minute. POST /analyze/text, /analyze/image, /analyze/audio, /analyze/link and /analyze/link/events require login. POST /extract/image accepts PNG/JPEG. POST /extract/audio requires X-Audio-Consent set to true and a supported audio type. Both have 5 MiB limits. Review and confirm before analysis. See /docs for request shapes. GET /health and the helper page shells are public. Requests from the old API client now require authentication.

Community endpoints are /reports, /reports/{code}, /reports/{code}/confirm, /admin/reports, /admin/reports/{code}/hide and /admin/audit. Only participants with a private code can preview an unpublished report outside the owner/admin views. Do not publish private codes. Accounts, hashed tokens, audit events, counters, domains, categories, report owners and confirmations persist. The server does not store submitted offers in the account database. Original screenshots and recordings are processed locally. Feedback and history remain in the dashboard session. Close the session when finished.

URL checks inspect submitted addresses locally without fetching their pages. The extension reads the currently opened page after user activation. Optional verification uses Google Public DNS and NIXI RDAP (.in, including .co.in) and Verisign RDAP (.com and .net), with short timeouts and a five-minute cache. UNKNOWN adds no points. The [MCA sample](https://www.mca.gov.in/Ministry/pdf/llpreg_1981.pdf#page=69) is a six-entry historical extract. It verifies a name match only. No company endorsement, live registration or recruiter identity is established. Official reporting links lead to the [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/Webform/Index.aspx) and [suspect reporting form](https://cybercrime.gov.in/Webform/cyber_suspect.aspx).

## Final submission

Keep credentials and datasets private. Confirm permission to share trained artifacts before public release. Each team member should commit their own contributions and be ready to explain them. The team must push the actual repository history and tag phase2-final after approval. No commit history is generated by this package.

