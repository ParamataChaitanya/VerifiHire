# Local checks

Use test.bat and .venv/Scripts/python.exe benchmark.py from the project directory. The first run creates a temporary database. Coverage counts executable lines in the configured application files.

For optional UI testing with Edge installed use Python 3.12 in the installed project virtual environment.

    python -m pip install -r requirements/requirements-browser.txt
    python -m playwright install chromium --no-shell
    python tools/phase_ui.py
    python tools/extension_check.py

The UI script creates an isolated demo account and records test screenshots under .local/browser-proof. The extension test loads a temporary copy with the API port changed to 8276, fills the popup manually, authenticates and verifies a historical MCA match. The same capture function was exercised on a controlled local HTTP page in Chromium. Third-party layouts and permissions may differ. Both translated FastAPI helper pages were exercised with the sample image and a reserved example domain. The score breakdown and consented checks in live external services depend on the input and available network.

In accessibility.json each screen has measured document width, viewport width and axe violations. Edge was tested at 1280 and 360 CSS pixels. Browser checks verified that the Hindi and Telugu WAV fallback reached the playing state without a matching system voice. They do not establish pronunciation quality. The screen reader, operating system file dialogs and every possible error message have not been audited. These checks use axe-core, not a Lighthouse score. Static WAV alerts are bundled so no TTS model or speech API is required. Regeneration is optional using espeakng-loader 0.2.4 and tools/create_alerts.py.

## Recheck

The clean setup trial used start.bat --verify in a new Windows folder with Python 3.12, no virtual environment and no cached Whisper weights. The package installer may reuse pip wheels. See setup.txt and fresh_tests.txt. The browser timings in browser_latency.json include click through visible verdict. Each image trial lists OCR, submit and their combined duration in seconds, excluding time spent manually reviewing. Online lookups were off. During package installation one concurrent run took 5.47 seconds for the image (during_setup.json). Under ordinary load the maximum of three image trials was 1.542 seconds. This is not a worst-case latency guarantee.

The NIXI service origin for .in was checked against https://www.iana.org/domains/root/db/in. Only the registration domain goes to https://rdap.nixiregistry.in/rdap/ with user consent. Unsupported or missing records remain UNKNOWN.

The independent audit in tools/validate_scores.py needs the original dataset and existing team training splits. It matches normalized historical text to India locations. There are 147 matches in base training, 48 more in validation used to fit the final logistic layer and 59 in the historical test. Only one historical Indian test posting was fraudulent and it was missed. No test examples moved. The four-segment log-odds map in results/phase2b/reliability.json preserves rank. The cutoff uses the same transform. All 3,157 test decisions matched. The original calibration.json remains the fallback. See validation_audit.json for current scores and calibration_before.json for the earlier evaluation.

## Reproducing the probability audit

From the project directory with the training splits, original source and virtual environment available, run:

    python tools/crossfit.py ../../work/calibration-review
    python tools/fit_calibration.py ../../work/calibration-review/development.npz

Compare candidate.json in the review directory with results/phase2b/reliability.json. The scripts leave the deployed calibration unchanged. Run python tools/validate_scores.py to audit the deployed map.

Development selection minimized log loss weighted to match the validation source mix. The four grouped splits generated 13,161 held-out predictions. The second stage reuses folds and training rows overlap across fits, so its selection results are exploratory. In the 75–85% band, 53 of 69 development examples and only 3 of 11 evaluation examples were fraudulent. The band changed membership after calibration. This is weak local evidence despite lower overall log loss, Brier score and ten-bin expected calibration error. The evaluation data have appeared in earlier reports. Collect independently verified offers before judging reliability at 80%.
