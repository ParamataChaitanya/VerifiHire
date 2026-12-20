"""Localised student flows, with no offer text sent to translation services."""
import asyncio, base64, html, re, sqlite3
from pathlib import Path
import streamlit as st
from fastapi import HTTPException
from pydantic import ValidationError
from local_auth import dashboard_login
import security
import i18n

LANGS = list(i18n.LANG_LABELS)


def _lang_idx(language=None):
    if language is None:
        return i18n.normalize_lang(st.session_state.get("language", 0))
    return i18n.normalize_lang(language)


def t(en, te, hi):
    return (en, te, hi)[_lang_idx()]


def _tr(key, language=None, fallback=None, **kwargs):
    return i18n.tr(key, _lang_idx(language), fallback=fallback, **kwargs)


def _sync_html_lang(code):
    sync = st.components.v2.component(
        "vh_lang_sync",
        html='<span class="vh-lang-sync" hidden></span>',
        js="""export default function({data:d}){
            if(d && d.lang){document.documentElement.lang=d.lang;}
            if(d && d.title){document.title=d.title;}
        }""",
    )
    sync(key="vh_lang_sync_node", data={"lang": code, "title": _tr("app.name") + " · " + _tr("app.subtitle")})


def switch():
    s = st.session_state
    n = _lang_idx()
    lang = st.segmented_control(
        _tr("app.lang_label", n),
        LANGS,
        default=LANGS[n],
        key="language_choice",
        label_visibility="collapsed",
    )
    if lang and lang in LANGS and n != LANGS.index(lang):
        s.language = LANGS.index(lang)
        st.rerun()
    _sync_html_lang(i18n.lang_code(n))


def reset(user=None):
    s = st.session_state
    lang = s.get("language", 0)
    admin = s.get("_admin_session", False)
    tour_seen = s.get("tour_seen", False) if user else False
    if not user and s.get("_local_user"):
        with security.transaction() as db:
            security.audit(db, s["_local_user"], "Dashboard logout")
    s.clear()
    s.language = lang
    if user:
        s["_local_user"] = user
        s["_admin_session"] = admin
        s["tour_seen"] = tour_seen
    st.rerun()


def _localize_login_error(message, language=None):
    mapping = {
        "Use 3–32 letters, numbers, dots, underscores or hyphens.": "login.error_username_format",
        "Use 12–128 characters for your password.": "login.error_password_length",
        "Passwords do not match.": "login.error_password_mismatch",
        "That username is taken. Choose another or sign in.": "login.error_username_taken",
        "Too many attempts. Try again in one minute.": "login.error_rate_limit",
        "Local accounts unavailable. Check folder permissions.": "login.error_unavailable",
    }
    key = mapping.get(message)
    return _tr(key, language) if key else _tr("login.error_credentials", language)


def login():
    lang = _lang_idx()
    st.title(_tr("app.name", lang))
    st.write(_tr("login.subtitle", lang))
    roles = [_tr("login.role_user", lang), _tr("login.role_admin", lang)]
    admin = st.radio(_tr("login.role_label", lang), roles, horizontal=True) == roles[1]
    signup = not admin and st.toggle(_tr("login.new_account", lang))
    with st.form("entry", clear_on_submit=True):
        name = st.text_input(_tr("login.username", lang), max_chars=32)
        password = st.text_input(_tr("login.password", lang), type="password", max_chars=128)
        confirm = st.text_input(_tr("login.confirm_password", lang), type="password") if signup else ""
        if st.form_submit_button(_tr("login.submit", lang)):
            try:
                user, err = dashboard_login(
                    dict(
                        username=name,
                        password=password,
                        confirm=confirm,
                        role="admin" if admin else "job_seeker",
                        mode="register" if signup else "login",
                    )
                )
                if user:
                    st.session_state["_admin_session"] = admin
                    reset(user)
                if err:
                    st.error(_localize_login_error(err, lang))
                    st.stop()
            except HTTPException as exc:
                st.error(str(exc.status_code) + " · " + _tr("login.error_role_or_limit", lang))
                st.stop()
            except (sqlite3.Error, OSError):
                st.error(_tr("login.error_unavailable", lang))
                st.stop()
            st.error(_tr("login.error_credentials", lang))
    st.stop()


def guide():
    """Interactive 5-step first-run onboarding with replay support."""
    s = st.session_state
    lang = _lang_idx()
    steps = i18n.onboarding_steps(lang)
    total = len(steps)
    s.setdefault("tour_seen", False)
    s.setdefault("tour_step", 0)
    if s.tour_step < 0 or s.tour_step >= total:
        s.tour_step = 0

    if s.tour_seen:
        if st.button(_tr("tour.replay", lang), key="tour_replay_btn", icon=":material/help:"):
            s.tour_seen = False
            s.tour_step = 0
            st.rerun()
        return

    step = s.tour_step
    title, body = steps[step]
    with st.container(border=True, key="vh_onboarding"):
        st.caption(f"{_tr('tour.title', lang)} · {_tr('tour.step_progress', lang, current=step + 1, total=total)}")
        st.progress((step + 1) / total)
        st.subheader(title)
        st.write(body)
        if step == 0:
            cols = st.columns(2)
            with cols[0]:
                if st.button(_tr("tour.skip", lang), key="tour_skip_btn", width="stretch"):
                    s.tour_seen = True
                    s.tour_step = 0
                    st.rerun()
            with cols[1]:
                if st.button(_tr("tour.next", lang), key="tour_next_btn", type="primary", width="stretch"):
                    s.tour_step = min(total - 1, step + 1)
                    st.rerun()
        else:
            cols = st.columns(3)
            with cols[0]:
                if st.button(_tr("tour.prev", lang), key="tour_prev_btn", width="stretch"):
                    s.tour_step = max(0, step - 1)
                    st.rerun()
            with cols[1]:
                if st.button(_tr("tour.skip", lang), key="tour_skip_btn", width="stretch"):
                    s.tour_seen = True
                    s.tour_step = 0
                    st.rerun()
            with cols[2]:
                if step < total - 1:
                    if st.button(_tr("tour.next", lang), key="tour_next_btn", type="primary", width="stretch"):
                        s.tour_step = min(total - 1, step + 1)
                        st.rerun()
                else:
                    if st.button(_tr("tour.finish", lang), key="tour_finish_btn", type="primary", width="stretch"):
                        s.tour_seen = True
                        s.tour_step = 0
                        st.rerun()


def build_speech_text(d, language=None):
    """Build a concise, accessible readout string for TTS in the selected language."""
    lang = _lang_idx(language)
    level = d.get("risk_level", "Insufficient evidence")
    score = d.get("risk_score")
    parts = [i18n.tr(f"tts.level_{level}", lang, fallback=i18n.risk_label(level, lang))]
    if score is not None:
        parts.append(i18n.tr("tts.score_phrase", lang, score=score))

    rules = d.get("triggered_rules") or []
    if rules:
        top_labels = [
            i18n.rule_label(r["id"], lang, fallback=r.get("description", r["id"]))
            for r in rules[:3]
        ]
        parts.append(f"{i18n.tr('tts.reasons_prefix', lang)} " + ", ".join(top_labels) + ".")

    if d.get("conflict_detected"):
        parts.append(i18n.tr("tts.warning_conflict", lang))

    if rules:
        first = rules[0]
        next_action = i18n.rule_action(first["id"], lang, fallback=first.get("action", ""))
    elif d.get("recommended_actions") and lang == 0:
        next_action = d["recommended_actions"][0]
    else:
        next_action = i18n.tr("result.safe_advice", lang)

    if next_action:
        parts.append(f"{i18n.tr('tts.next_action_prefix', lang)} {next_action}")

    return " ".join(p.strip() for p in parts if p and str(p).strip())


def speak(d, language=None):
    lang = _lang_idx(language)
    text = build_speech_text(d, lang)
    level = d.get("risk_level", "Insufficient evidence")
    score = d.get("risk_score")
    summary_line = i18n.tr(f"tts.level_{level}", lang, fallback=i18n.risk_label(level, lang))
    if score is not None:
        summary_line += f" ({score}/100)"
    st.write(summary_line)

    code = i18n.lang_code(lang)
    voice_name = f"{code}-{level.split()[0]}.wav"
    voice = Path(__file__).parent / "frontend" / "voices" / voice_name
    audio = ""
    if voice.is_file():
        audio = "data:audio/wav;base64," + base64.b64encode(voice.read_bytes()).decode("ascii")

    widget = st.components.v2.component(
        "vh_voice",
        html=(
            '<div class="vh-tts" role="group">'
            '<button type="button" class="vh-tts-play"></button>'
            '<button type="button" class="vh-tts-stop"></button>'
            '<button type="button" class="vh-tts-replay"></button>'
            '<span class="vh-tts-status" role="status" aria-live="polite"></span>'
            "</div>"
        ),
        css="""
        .vh-tts{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0}
        .vh-tts button{background:#17366e;color:#f5f8ff;padding:10px 16px;min-height:44px;min-width:44px;
          border:1px solid #729aff;border-radius:22px;cursor:pointer;font:600 14px/1.2 system-ui,sans-serif;
          transition:background .15s,border-color .15s}
        .vh-tts button:hover{background:#234c95;border-color:#9fc0ff}
        .vh-tts button:focus-visible{outline:3px solid #7ec8ff;outline-offset:2px}
        .vh-tts-stop{background:#25324a;border-color:#697da3}
        .vh-tts-replay{background:#122c58;border-color:#628fe8}
        .vh-tts-status{font:13px/1.4 system-ui,sans-serif;color:#c9d8f2;flex-basis:100%}
        @media(max-width:420px){.vh-tts button{flex:1 1 auto}}
        """,
        js="""export default function({parentElement:r,data:d}){
        r._vhData=d;
        const playBtn=r.querySelector('.vh-tts-play');
        const stopBtn=r.querySelector('.vh-tts-stop');
        const replayBtn=r.querySelector('.vh-tts-replay');
        const status=r.querySelector('.vh-tts-status');
        playBtn.textContent=d.label;playBtn.lang=d.lang;playBtn.setAttribute('aria-label',d.playAria);
        stopBtn.textContent=d.stopLabel;stopBtn.lang=d.lang;stopBtn.setAttribute('aria-label',d.stopAria);
        replayBtn.textContent=d.replayLabel;replayBtn.lang=d.lang;replayBtn.setAttribute('aria-label',d.replayAria);
        const grp=r.querySelector('.vh-tts');if(grp)grp.setAttribute('aria-label',d.playAria);
        if(r._vhBound)return;
        r._vhBound=true;
        const stopAll=(announce)=>{
          if(r._clip){try{r._clip.pause();r._clip.currentTime=0;}catch{}r._clip=null;}
          if(window.speechSynthesis){try{window.speechSynthesis.cancel();}catch{}}
          playBtn.dataset.playing='false';
          if(announce && r._vhData)status.textContent=r._vhData.stopped;
        };
        const pickVoice=(tag)=>{
          if(!window.speechSynthesis)return null;
          const voices=window.speechSynthesis.getVoices()||[];
          const norm=tag.replace('_','-').toLowerCase();
          const prefix=norm.slice(0,2);
          return voices.find(v=>v.lang.replace('_','-').toLowerCase()===norm)
              || voices.find(v=>v.lang.replace('_','-').toLowerCase().startsWith(prefix))
              || null;
        };
        const startPlay=()=>{
          const cur=r._vhData;
          if(!cur)return;
          stopAll(false);
          const fallback=()=>{
            if(!cur.audio){status.textContent=cur.error;return;}
            const a=new Audio(cur.audio);
            r._clip=a;
            a.onplaying=()=>{playBtn.dataset.playing='true';status.textContent=cur.fallbackPlaying;};
            a.onended=()=>{playBtn.dataset.playing='false';status.textContent='';};
            a.onerror=()=>{playBtn.dataset.playing='false';status.textContent=cur.error;};
            a.play().catch(()=>{playBtn.dataset.playing='false';status.textContent=cur.error;});
          };
          if(!window.speechSynthesis||typeof SpeechSynthesisUtterance==='undefined'){fallback();return;}
          const v=pickVoice(cur.lang);
          if(!v){fallback();return;}
          try{
            const u=new SpeechSynthesisUtterance(cur.text);
            u.lang=cur.lang;u.voice=v;u.rate=0.95;
            u.onstart=()=>{playBtn.dataset.playing='true';status.textContent=cur.speaking;};
            u.onend=()=>{playBtn.dataset.playing='false';status.textContent='';};
            u.onerror=()=>fallback();
            window.speechSynthesis.speak(u);
          }catch{fallback();}
        };
        playBtn.onclick=startPlay;
        replayBtn.onclick=startPlay;
        stopBtn.onclick=()=>stopAll(true);
        }""",
    )
    widget(
        key="read_risk",
        data=dict(
            text=text,
            audio=audio,
            lang=i18n.locale_tag(lang),
            label=_tr("tts.play", lang),
            stopLabel=_tr("tts.stop", lang),
            replayLabel=_tr("tts.replay", lang),
            playAria=_tr("tts.play_aria", lang),
            stopAria=_tr("tts.stop_aria", lang),
            replayAria=_tr("tts.replay_aria", lang),
            speaking=_tr("tts.speaking", lang),
            fallbackPlaying=_tr("tts.fallback_playing", lang),
            stopped=_tr("tts.stopped", lang),
            error=_tr("tts.error", lang),
        ),
    )


def _highlight_localized(text, flags, lang):
    if not text or not flags:
        return
    patterns = {
        "free_email": r"@(?:gmail|hotmail|outlook|yahoo)\.com",
        "mismatch": r"@[\w.-]+",
        "pay": r"(?:₹|INR|Rs\.?)\s*[\d,]+",
        "http_url": r"http://",
        "spelling": r"\b(?:recieve|congratultions|oppurtunity|immediatly|regestration|salery|interveiw|compny)\b",
        "payment": r"\b(?:pay|deposit|registration fee|processing fee|payment|शुल्क|जमा|చెల్లి|ఫీజు)\b",
        "urgency": r"\b(?:immediately|urgent|act now|today only|within \d+ (?:minutes?|hours?))\b|తక్షణ|వెంటనే|ఇప్పుడే|तुरंत|अभी",
        "sensitive": r"\b(?:bank details|bank account|otp|passport|aadhaar|pan card|id proof)\b|ఓటీపీ|బ్యాంకు|ओटीपी|बैंक|आधार",
        "chat_only": r"\b(?:whatsapp|telegram)\b|వాట్సాప్|व्हाट्सएप",
        "path": r"\b(?:pay|register|fee|payment)\b",
    }
    pattern = "|".join(patterns[f["id"]] for f in flags if f["id"] in patterns)
    if pattern and re.search(pattern, text, re.I):
        parts = re.split("(" + pattern + ")", text, flags=re.I)
        with st.expander(_tr("result.highlighted_heading", lang), expanded=False):
            st.html(
                "<p>"
                + "".join("<mark>" + html.escape(v) + "</mark>" if i % 2 else html.escape(v) for i, v in enumerate(parts))
                + "</p>"
            )


def render_gauge(score, level_text, alt_text):
    """Render ECharts gauge when available, or an accessible responsive SVG fallback."""
    if hasattr(st, "echarts_chart"):
        st.echarts_chart(
            {
                "series": [
                    {
                        "type": "gauge",
                        "startAngle": 180,
                        "endAngle": 0,
                        "center": ["50%", "80%"],
                        "radius": "135%",
                        "axisLine": {
                            "lineStyle": {
                                "width": 16,
                                "color": [[0.3, "#15836b"], [0.65, "#df961a"], [1, "#ca4343"]],
                            }
                        },
                        "axisLabel": {"show": False},
                        "splitLine": {"show": False},
                        "axisTick": {"show": False},
                        "pointer": {"length": "70%", "width": 4},
                        "detail": {
                            "offsetCenter": [0, "12%"],
                            "fontSize": 17,
                            "formatter": "{value}/100 · " + level_text,
                        },
                        "data": [{"value": score}],
                    }
                ]
            },
            height=185,
            alt=alt_text,
        )
        return
    import math
    clamped = max(0, min(100, float(score)))
    angle = math.pi * (1 - clamped / 100.0)
    px = round(100 + 68 * math.cos(angle), 1)
    py = round(100 - 68 * math.sin(angle), 1)
    color = "#ca4343" if clamped >= 65 else "#df961a" if clamped >= 30 else "#15836b"
    safe_alt = html.escape(alt_text)
    safe_label = html.escape(f"{int(round(clamped))}/100 · {level_text}")
    st.html(
        f'<div role="img" aria-label="{safe_alt}" style="max-width:340px;margin:8px auto 12px;text-align:center">'
        '<svg viewBox="0 0 200 120" width="100%" style="max-height:175px;display:block;margin:auto" aria-hidden="true">'
        '<path d="M 20 100 A 80 80 0 0 1 66.4 27.4" fill="none" stroke="#15836b" stroke-width="14"/>'
        '<path d="M 66.4 27.4 A 80 80 0 0 1 133.6 27.4" fill="none" stroke="#df961a" stroke-width="14"/>'
        '<path d="M 133.6 27.4 A 80 80 0 0 1 180 100" fill="none" stroke="#ca4343" stroke-width="14"/>'
        f'<line x1="100" y1="100" x2="{px}" y2="{py}" stroke="#f5f8ff" stroke-width="3.5" stroke-linecap="round"/>'
        '<circle cx="100" cy="100" r="5" fill="#f5f8ff"/>'
        f'<text x="100" y="116" text-anchor="middle" fill="{color}" font-size="12" font-weight="700" font-family="system-ui,sans-serif">{safe_label}</text>'
        "</svg></div>"
    )


def _render_score_legend(lang):
    with st.expander(_tr("legend.title", lang)):
        for color, lbl, detail in [
            ("green", _tr("legend.low", lang), _tr("legend.low_detail", lang)),
            ("orange", _tr("legend.medium", lang), _tr("legend.medium_detail", lang)),
            ("red", _tr("legend.high", lang), _tr("legend.high_detail", lang)),
        ]:
            st.badge(lbl, color=color)
            st.caption(detail)
        st.caption(_tr("legend.note", lang))


def localized(user):
    from api import assess
    from adapters import TextAdapter, TextRequest, AudioAdapter, ReviewedAudio
    from image_adapter import recognize, ImageAdapter, ReviewedImage
    from audio_validator import transcribe
    from verification import LinkAdapter, LinkRequest
    from community import community

    s = st.session_state
    lang = _lang_idx()
    st.title(_tr("app.name", lang))
    with st.container(horizontal=True, key="vh_top_actions"):
        if st.button(_tr("app.clear_session", lang), key="vh_clear_btn"):
            reset(user)
        if st.button(_tr("app.sign_out", lang), key="vh_logout_btn"):
            reset()
    guide()
    st.header(_tr("check.heading", lang))
    kinds = [
        _tr("check.kind_message", lang),
        _tr("check.kind_image", lang),
        _tr("check.kind_link", lang),
        _tr("check.kind_audio", lang),
        _tr("check.kind_document", lang),
    ]
    mode = kinds.index(st.radio(_tr("check.input_type", lang), kinds, horizontal=True, key="loc_mode"))
    try:
        initial = ""
        file = None
        hint = media_choice() if mode in (1, 3) else "auto"
        if mode == 1:
            st.caption(_tr("check.image_limit", lang))
        elif mode == 2:
            st.caption(_tr("check.link_note", lang))
        elif mode == 3:
            st.caption(_tr("check.audio_limit", lang))
        if mode in (1, 3, 4):
            file = st.file_uploader(
                _tr("check.choose_file", lang),
                type={1: ["png", "jpg", "jpeg"], 3: ["wav", "mp3", "m4a", "ogg"], 4: ["txt", "md"]}[mode],
                key="file" + str(mode),
            )
            if mode == 3 and not st.checkbox(_tr("check.audio_consent", lang), key="loc_audio_consent"):
                file = None
            if file:
                key = (mode, file.file_id, hint)
                if s.get("filekey") != key:
                    security.limit(user + ":extract")
                    with st.spinner(_tr("check.reading_file", lang)):
                        if mode == 4:
                            try:
                                words = file.getvalue().decode("utf-8-sig")
                            except UnicodeDecodeError:
                                st.error(_tr("check.error_decode", lang))
                                words = ""
                        else:
                            info = (
                                recognize(file.getvalue(), hint)
                                if mode == 1
                                else transcribe(file.getvalue(), file.type, file.name, hint)
                            )
                            words = info["text"]
                            s.media_engine = info["engine"] + " · " + info.get("language", "")
                            s.media_notes = info.get("warnings", [])
                    s.filekey = key
                    s.words = words
                initial = s.words
                if mode in (1, 3):
                    st.caption(s.get("media_engine", ""))
                    st.caption(_tr("check.extract_hint", lang))
                    if any("Only English" in note or "English OCR fallback" in note for note in s.get("media_notes", [])):
                        st.warning(_tr("check.english_only_warning", lang))
        text = st.text_area(
            _tr("check.offer_or_link", lang),
            initial,
            max_chars=30000,
            placeholder=_tr("check.offer_placeholder", lang),
            key=str((mode, getattr(file, "file_id", None), hint)),
        )
        ready = mode not in (1, 3) or (
            file and st.checkbox(_tr("check.review_confirm", lang), key="review" + str((file.file_id, hash(text))))
        )
        with st.expander(_tr("check.employer_details", lang)):
            company = st.text_input(_tr("check.company_name", lang), key="loc_company")
            mail = st.text_input(_tr("check.email", lang), key="loc_email")
            site = st.text_input(_tr("check.website", lang), key="loc_site") if mode != 2 else ""
            pay = st.text_input(_tr("check.monthly_inr", lang), key="loc_pay")
        live = st.checkbox(_tr("check.live_domains", lang), key="loc_live")
        st.caption(_tr("check.live_domains_note", lang))
        remember = st.checkbox(_tr("check.save_history", lang), key="loc_remember")
        signature = (mode, text, company, mail, site, pay, live, ready)
        if signature != s.get("signature"):
            s.pop("translated_result", None)
        if st.button(_tr("check.submit", lang), disabled=not ready, type="primary", width="stretch"):
            if not text.strip():
                st.warning(_tr("check.offer_placeholder", lang))
                monthly_val = -1
            else:
                clean_pay = pay.replace(",", "").strip()
                monthly_val = None
                if clean_pay:
                    if not clean_pay.isdigit() or int(clean_pay) < 1:
                        st.error(_tr("check.error_salary", lang))
                        monthly_val = -1
                    else:
                        monthly_val = int(clean_pay)
            if monthly_val != -1:
                security.limit(user + ":analyze")
                fields = dict(
                    company_name=company or None,
                    contact_email=mail or None,
                    website=site or None,
                    monthly_inr=monthly_val,
                    live=live,
                )
                if mode == 2:
                    a, x = LinkAdapter(), LinkRequest(url=text, **fields)
                elif mode == 1:
                    a, x = ImageAdapter(), ReviewedImage(text=text, confirmed=True, **fields)
                elif mode == 3:
                    a, x = AudioAdapter(), ReviewedAudio(text=text, confirmed=True, **fields)
                else:
                    a, x = TextAdapter(), TextRequest(text=text, **fields)

                async def run():
                    item = await a.extract(x)
                    return local_report((await assess(item, live)).model_dump(), item)

                with st.spinner(_tr("check.running", lang)):
                    s.translated_result = asyncio.run(run())
                s.signature = signature
                s.loc_serial = s.get("loc_serial", 0) + 1
                if remember:
                    s.setdefault("local_scores", []).append((mode, s.translated_result["risk_level"], s.translated_result["risk_score"]))
        if "translated_result" in s:
            d = s.translated_result
            st.header(_tr("result.heading", lang))
            score = d["risk_score"]
            level_text = i18n.risk_label(d["risk_level"], lang)
            if score is None:
                st.warning(_tr("result.insufficient", lang))
            else:
                st.html(
                    f'<div role="status" data-vh-result="{s.get("loc_serial", 1)}" style="font-weight:700;font-size:1.1rem">'
                    f'{html.escape(_tr("result.score_out_of", lang, level=level_text, score=score))}</div>'
                )
                render_gauge(score, level_text, f"{level_text}, {score}/100")
            explain(d)
            _highlight_localized(text, d["triggered_rules"], lang)
        else:
            _render_score_legend(lang)
        with st.expander(_tr("check.history_title", lang)):
            if st.button(_tr("check.history_clear", lang), key="loc_clear_hist"):
                s.local_scores = []
            entries = s.get("local_scores", [])
            if not entries:
                st.caption(_tr("check.history_empty", lang))
            for entry in entries:
                if len(entry) == 3:
                    i, lvl, score = entry
                    lbl = kinds[i] if isinstance(i, int) and 0 <= i < len(kinds) else str(i)
                    st.text(f"{lbl} · {i18n.risk_label(lvl, lang)} · {score if score is not None else '—'}")
                else:
                    i, score = entry
                    lbl = kinds[i] if isinstance(i, int) and 0 <= i < len(kinds) else str(i)
                    st.text(f"{lbl} · {score}")
    except (ValueError, HTTPException, sqlite3.Error, OSError, ValidationError):
        st.error(_tr("check.error_invalid", lang))
    st.caption(_tr("app.disclaimer", lang))
    community(user, t)
    st.stop()


def result(d, language):
    lang = _lang_idx(language)
    speak(d, lang)
    st.caption(_tr("app.report_disclaimer", lang))
    if d["calibrated"]:
        st.metric(_tr("result.calibrated_label", lang), f"{d['calibrated']['probability']:.1%}")
    if d["shap_points"]:
        a = d["shap_points"]
        st.text(_tr("result.shap_label", lang) + f" {a['model']:+g} / {a['rules']:+g}")
    st.write(_tr("result.warnings_heading", lang))
    for flag in d["triggered_rules"]:
        lbl = i18n.rule_label(flag["id"], lang, fallback=flag.get("description", flag["id"]))
        st.text(f"+{flag['weight']} · {lbl}")
    if d["top_terms"]:
        st.caption(_tr("result.top_words_heading", lang))
        for term in d["top_terms"]:
            st.text(f"{term['term']} +{term['contribution']:.3f}")
    if d["triggered_rules"]:
        st.subheader(_tr("result.recommended_heading", lang))
        for flag in d["triggered_rules"]:
            act = i18n.rule_action(flag["id"], lang, fallback=flag.get("action", ""))
            if act:
                st.markdown(f"• {act}")
    for c in d["live_verification"]:
        code = c["check_name"]
        label = i18n.check_name_label(code, lang)
        status = i18n.check_status_label(c["status"], lang)
        st.text(f"{label} · {status} · {c['timestamp'][:10]}")
        st.caption(c["source"])
        st.text(c["explanation"])
    st.info(_tr("result.safe_advice", lang))
    links = d.get("reporting_links") or ["https://cybercrime.gov.in/Webform/Index.aspx"]
    link_md = f"[{_tr('result.report_cybercrime', lang)}]({links[0]})"
    if len(links) > 1:
        link_md += f" · [{_tr('result.report_suspect', lang)}]({links[1]})"
    st.markdown(link_md)
    if st.session_state.get("language", 0):
        st.caption(_tr("result.feedback_prompt", lang))
        if st.feedback("thumbs", key=f"loc_fb_{lang}_{d.get('risk_score')}") is not None:
            st.caption(_tr("result.feedback_saved", lang))


def media_choice(on_change=None):
    lang = _lang_idx()
    codes = ["auto", "en", "te", "hi"]
    display = {
        "auto": _tr("check.auto_detect", lang),
        "en": "English",
        "te": "తెలుగు",
        "hi": "हिन्दी",
    }
    return st.selectbox(
        _tr("check.media_language", lang),
        codes,
        format_func=display.get,
        on_change=on_change,
    )


def local_report(report, item):
    # Only in the signed-in UI. Keep personal details out of the HTTP report and audit trail.
    amounts = re.findall(
        r"(?:₹|INR|Rs[.]?)\s*[\d,]+|[\d,]+\s*(?:రూపాయలు|रुपये|रुपए|rupees|rupaye)",
        item.cleaned_text,
        re.I,
    )
    report["_entities"] = list(
        dict.fromkeys(
            v
            for v in [
                item.company_name,
                item.contact_email,
                item.website,
                *item.extracted_emails,
                *item.extracted_phones,
                *item.extracted_urls,
                *amounts,
            ]
            if v
        )
    )
    report["_original"] = item.cleaned_text
    return report


def explain(d):
    options = ["Auto Detect", *LANGS]
    ui = _lang_idx()
    display = {opt: (_tr("check.auto_detect", ui) if opt == "Auto Detect" else opt) for opt in options}
    pref = st.selectbox(
        _tr("check.report_language", ui),
        options,
        format_func=display.get,
        index=ui + 1 if ui else 0,
        key="report_language",
    )
    code = d.get("detected_language", "unknown")
    lang = (
        options.index(pref) - 1
        if pref != "Auto Detect"
        else {"hi": 2, "te": 1}.get(code.split("+")[0].split("_")[0], ui if code == "unknown" else 0)
    )
    names = {
        "hi": "हिन्दी",
        "te": "తెలుగు",
        "en": "English",
        "te_latn": "తెలుగు (Latin)",
        "hi_latn": "हिन्दी (Latin)",
        "unknown": _tr("check.uncertain", lang),
    }
    st.caption(
        _tr("check.detected_input", lang)
        + " · "
        + " + ".join(names.get(k, k) for k in code.split("+"))
    )
    if lang:
        result(d, lang)
    else:
        speak(d, 0)
        if ui:
            st.text(d["explanation"])
            for f in d["triggered_rules"]:
                st.text(f"+{f['weight']} · {f['description']}")
            for c in d["live_verification"]:
                st.text(c["status"] + " · " + c["explanation"] + " · " + c["source"])
            for advice in d["recommended_actions"]:
                st.text(advice)
            st.caption(d["disclaimer"])
    if ui and not lang:
        st.caption(_tr("result.feedback_prompt", ui))
        if st.feedback("thumbs", key=f"loc_fb_en_{d.get('risk_score')}") is not None:
            st.caption(_tr("result.feedback_saved", ui))
    if d["ml_probability"] is not None:
        st.caption(_tr("result.model_score_before_rules", lang) + f" · {d['ml_probability']:.1%}")
    else:
        st.caption(_tr("result.rules_only", lang))
    if d.get("model_family") == "multilingual":
        st.caption(_tr("result.multilingual_note", lang))
    if d["conflict_detected"]:
        st.warning(_tr("result.conflict_warning", lang))
    if lang:
        ids = {f["id"] for f in d["triggered_rules"]}
        if "sensitive" in ids:
            st.warning(_tr("result.sensitive_warning", lang))
        if ids & {"mismatch", "free_email", "lookalike", "recent_domain", "chat_only"}:
            st.info(_tr("result.official_channel_info", lang))
        if ids & {"pay", "guarantee", "payment"}:
            st.info(_tr("result.verify_terms_info", lang))
    if lang and not d["triggered_rules"]:
        st.caption(_tr("result.no_flags", lang))
    if d.get("_entities") or d.get("_original"):
        with st.expander(_tr("result.original_evidence", lang)):
            for v in d.get("_entities", []):
                st.text(v)
            st.text(d.get("_original", ""))
