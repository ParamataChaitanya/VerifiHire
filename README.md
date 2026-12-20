# VerifiHire • HackBoys • HWA26-FJYH

A local Windows prototype for reviewing recruitment offers. Scores are evidence for manual review. Never use them to declare an employer fraudulent. Use fictional messages and accounts for demonstrations.

## Installation on Windows

Use **64-bit Python 3.12** with the Windows Python launcher. A CPU is enough. The trained text models are included, so you can run the app without downloading training data or retraining. The first setup needs internet access. No paid API key is required.

### 1. Download the project

Choose **Code → Download ZIP** on GitHub and extract it to a writable folder. Alternatively, with Git installed, open **Command Prompt** and run

```bat
git clone https://github.com/ParamataChaitanya/VerifiHire.git
cd VerifiHire
```

If you downloaded the ZIP, open the extracted folder containing `start.bat`. To run commands there, type `cmd` in File Explorer's address bar and press Enter.

### 2. Start VerifiHire

Double-click **start.bat** or run these commands in **Command Prompt** from the project folder.

```bat
py -3.12 --version
start.bat
```

The launcher creates `.venv`, installs the packages, prepares the English Faster-Whisper model, then starts FastAPI and Streamlit. Keep the terminal open. The first launch can take several minutes. If the speech download fails, the other checks remain available.

| Open | What to expect |
| --- | --- |
| [Dashboard](http://127.0.0.1:8504/) | Language selection and local sign-in |
| [API health](http://127.0.0.1:8000/health) | JSON with `"status": "ok"` |
| [API documentation](http://127.0.0.1:8000/docs) | API routes and request formats |

### 3. Try an offer

Select English, తెలుగు or हिन्दी, then **Create account**. Use a new local username (3–32 characters) and a password of 12–128 characters. Sign in and try this fictional offer.

> Pay a registration fee immediately to confirm your internship. WhatsApp only.

Expect a high-priority warning about payment. To try company checks in English, open **Session & history → Use classic input tabs → Text → Optional employer details**. Enter the employer name, recruiter email and website. Select **Run live domain checks** only if you agree to share the domain names with the listed providers. Choose **Assess risk** and open **Verification results**. Email matching runs locally. Domain age requires internet and supports .com, .net and .in (including .co.in).

### 4. Stop and restart

Press **Ctrl+C** in the launcher terminal to stop both services. After installation you can start without reinstalling packages by running

```bat
.venv\Scripts\python.exe launch.py
```

Local analysis works offline. Live domain checks need a connection. After pulling an update, run `start.bat` again to install any new dependencies.

### Troubleshooting

| Problem | What to do |
| --- | --- |
| Python launcher unavailable | Install Python 3.12 with the launcher, reopen Command Prompt and check `py -3.12 --version`. |
| Dashboard does not open | Check the health link. Stop any previous VerifiHire launcher before restarting. Ports 8000 and 8504 must be free. |
| Screenshot extraction fails | Enable Windows English OCR or install Tesseract with English data and put it on PATH. Use a single PNG or JPEG up to 5 MiB and 12 megapixels. |
| Audio model unavailable | Retry `start.bat` online or point `VERIFIHIRE_WHISPER` to an existing CTranslate2 base.en folder containing `model.bin`. |
| Domain age shows UNKNOWN | Check the domain suffix and connection. If neither provider confirms a date, no risk points are added. |

To check startup without leaving servers running, use `start.bat --verify`. It checks the API and dashboard on alternate ports 8278 and 8528, then exits.

### Optional configuration

Use the command for your shell **before** starting the launcher in the same window. Replace the sample path with your local speech model folder.

**Command Prompt**

```bat
set "VERIFIHIRE_WHISPER=C:\Models\whisper-base-en"
start.bat
```

**PowerShell**

```powershell
$env:VERIFIHIRE_WHISPER = 'C:\Models\whisper-base-en'
.\start.bat
```

Accounts and community reports are stored locally in `.local/accounts.sqlite3`. Set `VH_DATABASE` to override the shared SQLite path. Keep credentials, databases and private recordings out of Git. Only load trusted joblib files.

## Experimental multilingual analysis

Text uses the bundled English and regional models. Hindi, Telugu, mixed scripts and Romanized wording are supported experimentally. See [evaluation, limitations and training commands](docs/MULTILINGUAL.md). Use the report language selector to choose Auto Detect, English, తెలుగు or हिन्दी independently of the interface language.

After the initial setup, run this optional command once in PowerShell to install three OCR packs and multilingual CPU speech models (roughly 750 MB plus dependencies). Stop and restart the app after installation.

```powershell
.\setup-multilingual.bat
.\start.bat
```

Use **Image and audio language** before uploading or the media selector on the classic tabs. Choose the actual spoken language when automatic detection is uncertain. Always correct OCR and transcripts before approval, especially amounts, negatives and code-switching. The default install without the optional media packs retains the English fallback. The local speech models are [Faster-Whisper small](https://huggingface.co/Systran/faster-whisper-small) and [Telugu small CT2](https://huggingface.co/ukta-app/whisper-telugu-ct2). The OCR language files are from [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast). Optional VERIFIHIRE_MULTILINGUAL_WHISPER overrides the default .local/whisper-small directory.

## User and admin sign-in

Choose **User** to create a job-seeker account or sign in to check offers. The **Admin** tab accepts existing administrators only. Selecting a role never grants it.

On a trusted Windows host, run `start.bat` first. Then double-click `setup-admin.bat` once to create a new first administrator. Choose an unused username and type the password twice in the local console. Password input stays hidden. There is no shared password. Use the same `VH_DATABASE` for setup and the app if you override the default. Only trusted operators should have write access to the app and database directories.

Sign out, select **Admin**, then sign in. Use **Moderation** to filter reports, confirm removal and hide a fictional report. Search **Audit log** by username, action or the displayed reference. New entries use a non-secret reference. Old codes are masked on read, but legacy database rows may still contain them. **Check an offer** opens the original dashboard.

API clients can send an optional `role` of `job_seeker` or `admin` to `POST /auth/login`. A role mismatch returns 403 after password verification. Existing clients can omit the field and receive the stored role. Authentication uses local password hashes and random session tokens. No external credentials are required.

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

[One-page architecture PDF](docs/architecture.pdf) · [SVG](docs/architecture.svg) · [Measured metrics](evidence/validation_audit.json)

Two numbers serve different purposes. The existing 0–100 review priority uses the original classifier and weighted rules. Its thresholds are 30 and 65. Explicit fees can force High. It is not a probability. For every scored decision the exact two-group SHAP calculation averages the marginal contributions of model evidence and rule evidence across both possible orders with zero signal as reference. It includes overrides. An abstention has no score to explain.

The supplementary Phase 2 classifier combines word TF-IDF logistic regression, training-only cosine similarities, length, a character SVM and recruitment cues. A logistic calibration layer fitted on validation features estimates the text probability. A monotone four-segment adjustment was selected on grouped development predictions. Exact single-reference SHAP enumerates all 1,024 subsets of the ten features relative to their validation mean. Contributions and baseline reconstruct the adjusted log odds. The original top words are an additional explanation of the original model only.

Training included 8,756 refined historical examples and 1,296 fictional Indian examples. The prior word model reuses a train-only vocabulary. The calibration and threshold partition has 3,109 rows. Four-fold grouped validation favoured the extended feature set over the simpler one. The 3,157-row evaluation partition was excluded from fitting but has been reported in earlier experiments. A fresh independent Indian evaluation is still needed. At a validation-selected cutoff of 0.52079 the Phase 2 text classifier measured the following results.

| Slice | Precision | Recall | Fraud F1 | Brier |
|---|---:|---:|---:|---:|
| Pooled | 90.31% | 84.02% | 87.05% | .01673 |
| Historical | 89.58% | 69.35% | 78.18% | .01384 |
| Synthetic Indian | 90.84% | 99.17% | 94.82% | .05176 |

These are text classifier results. The test does not establish real-world Indian accuracy or the accuracy of the safety gauge. The 75–85% band contained 11 offers. The mean prediction was 80.2% and three were fraudulent. The data cannot support a guarantee of accurate individual probabilities. Synthetic cases share templates and language. Avoid pooling additional synthetic rows to inflate metrics.

Reproduction requires the team's separately held, licensed EMSCAD-style data and original training splits. The runnable release omits those raw rows. See docs/INDIA.md and docs/PRECISION.md, then run phase_model.py in a separate training workspace with results/india and results/precision_guarded available and no pre-existing results/phase2b folder. The desktop model files remain unchanged.

## API and privacy

POST /auth/login takes username and password for an existing local account. Send the returned token in Authorization with the Bearer scheme. POST /auth/logout invalidates it. Sessions expire after one hour. Login limits apply per client address and action limits apply per account and route group per minute. POST /analyze/text, /analyze/image, /analyze/audio, /analyze/link and /analyze/link/events require login. POST /extract/image accepts PNG/JPEG. POST /extract/audio requires X-Audio-Consent set to true and a supported audio type. Both have 5 MiB limits. Review and confirm before analysis. See /docs for request shapes. GET /health and the helper page shells are public. Requests from the old API client now require authentication.

Community endpoints are /reports, /reports/{code}, /reports/{code}/confirm, /admin/reports, /admin/reports/{code}/hide and /admin/audit. Only participants with a private code can preview an unpublished report outside the owner/admin views. Do not publish private codes. Accounts, hashed tokens, audit events, counters, domains, categories, report owners and confirmations persist. The server does not store submitted offers in the account database. Original screenshots and recordings are processed locally. Feedback and history remain in the dashboard session. Close the session when finished.

URL checks inspect submitted addresses locally without fetching their pages. The extension reads the currently opened page after user activation. Optional verification uses Google Public DNS and NIXI RDAP (.in, including .co.in) and Verisign RDAP (.com and .net), with a five-second RDAP budget, a transient-error retry within that budget and a five-minute success cache. If RDAP cannot confirm a date, the registration domain alone is sent to Who-Dat (who-dat.as93.net) for up to five more seconds. Email domain comparison is local. A match does not authenticate the sender. UNKNOWN adds no points. The [MCA sample](https://www.mca.gov.in/Ministry/pdf/llpreg_1981.pdf#page=69) is a six-entry historical extract. It verifies a name match only. No company endorsement, live registration or recruiter identity is established. Official reporting links lead to the [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/Webform/Index.aspx) and [suspect reporting form](https://cybercrime.gov.in/Webform/cyber_suspect.aspx).

## Final submission

Keep credentials and datasets private. Confirm permission to share trained artifacts before public release. Each team member should commit their own contributions and be ready to explain them. The team must push the actual repository history and tag phase2-final after approval. No commit history is generated by this package.

## R5 / Phase-2 Accessibility & Multilingual Upgrade

- **Centralized translations (`i18n.py`, `locales/en.json`, `locales/te.json`, `locales/hi.json`)**: Full English, Telugu (`తెలుగు`), and Hindi (`हिन्दी`) UI dictionaries with key parity, English fallback for missing keys, and dynamic `<html lang>` + page title synchronization. Original user-submitted text, names, phone numbers, URLs, and amounts are preserved verbatim.
- **Text-to-speech (`languages.py`)**: Pure `build_speech_text()` builds a concise readout of risk level, score (if available), top triggered reasons, conflict warning, and recommended next action in the active language (`en-IN`, `te-IN`, `hi-IN`). Controls include **Play / Read result aloud**, **Stop**, and **Replay**, with `aria-label` descriptions, `role="status"` announcements, exact-locale voice preference, no auto-play on rerun, and graceful fallback to bundled offline WAV alerts (`frontend/voices/{en,te,hi}-*.wav`).
- **Interactive 5-step onboarding (`languages.py`)**: Auto-opens on first visit with **Previous**, **Next**, **Skip**, and **Finish** navigation, progress bar, and localized content in English, Telugu, and Hindi. Completion state is persisted in `st.session_state["tour_seen"]` and can be replayed at any time using the visible **Replay tutorial** (`పరిచయం మళ్లీ చూడండి` / `परिचय फिर देखें`) button.
- **Mobile responsiveness & accessibility (`frontend/dashboard.css`, `languages.py`, `frontend/link.html`, `frontend/image.html`)**: `overflow-x: clip`, wrapping radio/segmented controls, `min-height: 44px` touch targets, `:focus-visible` outlines, high-contrast primary buttons (`#1857c7` / `#ffffff`), and an accessible inline SVG gauge fallback when running on Streamlit versions without `st.echarts_chart`.
- **One-command verification & performance**:
  - Start locally: `start.bat` (or `python launch.py --verify` for a headless health check)
  - Full tests + coverage gate (`>= 60%`): `test.bat` or `python check.py`
  - Performance benchmark: `python benchmark.py` (reports `total`, `mean`, `median`, `p95`, `max`, `success_count`, and `failure_count` for English/Telugu/Hindi text, link, and image checks, excluding cold startup, human review, and opt-in live DNS/RDAP/Who-Dat network lookups)
- **Measured verification results**:
  - Tests: `python check.py` → 82 tests passed (4 optional OCR/speech tests skipped), **74% line coverage** (target `>= 60%`).
  - Performance (`benchmark.py`, local only): `setup_seconds` 3.476s; `text` median 0.0223s (p95 0.1054s); `text_te` median 0.0199s (p95 0.8285s, includes first lazy load of multilingual model); `text_hi` median 0.0218s (p95 0.0252s); `link` median 0.0112s (p95 0.0135s); `image` median 0.4839s (p95 0.5226s). All 25/25 checks under 3 seconds.
  - Responsive viewports: **0 horizontal overflow** at `360`, `375`, `390`, `768`, and `1280` px across English login, Telugu login, onboarding, English result, Telugu result, and Hindi result.
  - Accessibility: **axe-core** reported 0 critical, 0 serious, and 0 color-contrast violations (only moderate landmark `region` / `heading-order` notices from Streamlit's wrapper); **Lighthouse** on `http://127.0.0.1:8530/` scored **Accessibility 100**, **Best Practices 100**, **Performance 88**.
- **Environment variables & limitations**: `VH_DATABASE` overrides `.local/accounts.sqlite3`; `VERIFIHIRE_WHISPER` / `VERIFIHIRE_MULTILINGUAL_WHISPER` point to optional local speech models. No API keys or secrets are required or committed. Regional language ML estimates remain experimental. Browser Web Speech quality depends on OS voices installed for `te-IN`/`hi-IN`; bundled eSpeak NG WAV alerts provide offline fallback.


