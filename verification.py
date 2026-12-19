"""Local URL evidence and opt-in lookups against fixed HTTPS providers."""
import asyncio
import ipaddress
import re
import time
from datetime import datetime, timezone
from difflib import SequenceMatcher
from urllib.parse import urlsplit, unquote

import httpx
from pydantic import HttpUrl, Field
from adapters import InputAdapter, NormalizedInput, TextRequest

class LinkRequest(TextRequest):
    url: HttpUrl
    text: str = Field("", max_length=30000)
    website: None = None


class LinkAdapter(InputAdapter[LinkRequest]):
    async def extract(self, source):
        from fastapi import HTTPException
        url = source.url
        if url.username or url.password:
            raise HTTPException(422, "Remove URL credentials.")
        return NormalizedInput(input_type="link", cleaned_text=source.text,
            company_name=source.company_name or "", website=str(url),
            contact_email=source.contact_email or "", monthly_inr=source.monthly_inr,
            extracted_urls=[str(url)], domains=[url.host],
            warnings=["URL only. No page visit, certificate or reputation check."])


def result(key, status, explanation, source="Local URL inspection"):
    return dict(check_name=key, status=status, source=source,
                timestamp=datetime.now(timezone.utc).isoformat(), explanation=explanation)


def inspect_urls(urls):
    hits = {}
    for url in urls[:10]:
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").lower().rstrip(".")
        except ValueError:
            continue
        labels = host.split(".")
        def add(key, message):
            hits[key] = result(key, "WARNING", message)
        if parts.scheme == "http":
            add("http_url","The submitted URL uses HTTP.")
        if parts.username is not None:
            add("userinfo","The URL includes a user-information field.")
        try:
            ipaddress.ip_address(host)
            add("ip_url","The host is a numeric IP address.")
        except ValueError:
            if len(labels) >= 6 or host.count("-") >= 4:
                add("complex_host","The host contains many labels or hyphens.")
        if host.removeprefix("www.") in {"bit.ly","tinyurl.com","t.co","is.gd","shorturl.at"}:
            add("short_url","A shortening service hides the destination.")
        if labels[-1] in {"click","top","xyz"}:
            add("tld","This suffix is on the demo watchlist. It is weak evidence.")
        if re.search(r"(?:^|[^a-z])(pay|fees?|register|payment)(?:[^a-z]|$)", unquote(parts.path).lower()):
            add("path","The URL path mentions registration or payment.")
        for brand in ("google","microsoft","amazon","infosys","wipro","tcs"):
            if host == brand+".com" or host.endswith("."+brand+".com"):
                continue
            for label in labels[:-1]:
                normal = label.translate(str.maketrans("01","ol"))
                if (brand+".com." in host or normal.startswith(brand+"-") or
                    (label != brand and SequenceMatcher(None,normal,brand).ratio() >= .88)):
                    add("lookalike",f"The name resembles {brand}.com. Check the exact address.")
    return list(hits.values())


# Positive lookup results only. Bounded process-local TTL cache, no offer text.
CACHE = {}
BACKOFF = {}


def eligible(host):
    return (len(host) <= 253 and "." in host and
            host.split(".")[-1] not in {"internal","local","localhost","test","example","invalid","onion","lan","home","arpa","corp"} and
            bool(re.fullmatch("[a-z]{2,63}",host.split(".")[-1])) and
            all(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in host.split(".")))


async def query(client, url, params):
    provider = urlsplit(url).hostname
    if BACKOFF.get(provider,0) > time.monotonic():
        raise ValueError()
    for attempt in range(2):
        try:
            r = await client.get(url, params=params)
            if r.status_code == 429:
                delay = r.headers.get("retry-after","")
                BACKOFF[provider] = time.monotonic()+ (int(delay) if delay.isdigit() else 60)
                raise ValueError()
            if (r.status_code >= 500 or r.status_code == 408) and not attempt:
                await asyncio.sleep(.2)
                continue
            r.raise_for_status()
            return r.json()
        except httpx.TransportError:
            if attempt:
                raise
            await asyncio.sleep(.2)


# Fixed registry origins only. Never follow a user-provided URL or registry redirect.
INDIA_SUFFIXES = frozenset("ac co edu ernet firm gen gov i ind mil net nic org res".split())
def registration_domain(host):
    labels=host.lower().rstrip(".").split(".")
    depth=3 if labels[-1]=="in" and len(labels)>=2 and labels[-2] in INDIA_SUFFIXES else 2
    return ".".join(labels[-depth:]) if len(labels)>=depth else ""

def email_comparison(item):
    """Display the existing exact or parent-domain comparison without adding risk twice."""
    host = (urlsplit(item.website or "").hostname or "").lower().removeprefix("www.").rstrip(".")
    mail = (item.contact_email or "").partition("@")[2].lower().rstrip(".")
    if not (eligible(host) and eligible(mail)):
        return None
    same = host == mail or host.endswith("."+mail) or mail.endswith("."+host)
    label = "MATCH" if same else "MISMATCH"
    note = "This does not verify the sender." if same else "Confirm the recruiter independently."
    return result("email_domain", "PASS" if same else "WARNING",
                  f"Email domain {label} · {mail} vs {host}. {note}", "Local comparison")


def age_result(host, stamp, registrar, source, now=None):
    from dateutil.relativedelta import relativedelta
    created = datetime.fromisoformat(stamp)
    if created.tzinfo is None:
        raise ValueError("Missing registration timezone")
    created = created.astimezone(timezone.utc)
    now = now or datetime.now(timezone.utc)
    days = (now-created).days
    if days < 0:
        raise ValueError("Future registration")
    delta = relativedelta(now, created)
    age = ", ".join(f"{n} {unit}" + ("" if n == 1 else "s")
                    for n,unit in [(delta.years,"year"),(delta.months,"month"),(delta.days,"day")])
    return result("recent_domain","WARNING" if days < 90 else "PASS",
                  f"Domain age · {host}: {age} ({days:,} days). Registered {created.date()} UTC. "
                  f"Registrar: {registrar or 'unavailable'}. Age alone cannot verify a company.", source)


async def registration(client, host, source):
    suffix = host.split(".")[-1]
    if suffix not in ("com","net","in"):
        return result("recent_domain","UNKNOWN","Registration lookups support .in, .com and .net.",source)
    endpoint = "https://rdap.nixiregistry.in/rdap/" if suffix=="in" else f"https://rdap.verisign.com/{suffix}/v1/"
    try:
        async with asyncio.timeout(5):
            data = await query(client,endpoint+"domain/"+host,{})
            if data["ldhName"].lower().rstrip(".") != host:
                raise ValueError("Inconsistent registry response")
            stamp = next(e["eventDate"] for e in data["events"] if e.get("eventAction")=="registration")
            registrar = next((field[3] for e in data.get("entities",[]) if "registrar" in e.get("roles",[])
                              for field in e.get("vcardArray",[None,[]])[1] if len(field)>3 and field[0]=="fn"),"unavailable")
            return age_result(host,stamp,registrar,source)
    except (TimeoutError,httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,StopIteration,IndexError,OverflowError):
        pass
    backup = "Who-Dat (who-dat.as93.net)"
    try:
        async with asyncio.timeout(5):
            data = await query(client,"https://who-dat.as93.net/"+host,{})
            if data["domain"].lower().rstrip(".") != host or data["isRegistered"] is not True:
                raise ValueError("Unconfirmed registration")
            return age_result(host,data["dates"]["created"],(data.get("registrar") or {}).get("name"),backup)
    except (TimeoutError,httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError):
        return result("recent_domain","UNKNOWN",f"Domain age unavailable for {host}. Neither source confirmed a date. No risk added.",source+" / "+backup)


async def lookup(client, kind, host):
    source = ("NIXI RDAP" if host.endswith(".in") else "Verisign RDAP") if kind=="recent_domain" else "Google Public DNS"
    now = time.monotonic()
    for key in list(CACHE):
        if CACHE[key][0] <= now:
            del CACHE[key]
    if (kind,host) in CACHE:
        return dict(CACHE[kind,host][1], cached=True)
    try:
        if not eligible(host):
            raise ValueError()
        if kind=="recent_domain":
            out = await registration(client,host,source)
            if out["status"]=="UNKNOWN":
                return out
        else:
            async with asyncio.timeout(4):
                record = "MX" if kind=="mail" else "A"
                data = await query(client,"https://dns.google/resolve",{"name":host,"type":record})
                if data["Status"] != 0:
                    raise ValueError()
                answers = [x["data"] for x in data.get("Answer",[]) if x["type"]==({"MX":15,"A":1}[record])]
                if not answers or record=="MX" and not any(a.split()[-1]!="." for a in answers):
                    raise ValueError()
                out = result(kind,"PASS",f"{record} record found. This does not verify ownership.",source)
        if len(CACHE)>=128:
            CACHE.pop(next(iter(CACHE)))
        CACHE[kind,host]=(time.monotonic()+300,out)
        return out
    except Exception:
        return result(kind,"UNKNOWN","Lookup unavailable or inconclusive. No risk added.",source)


async def verify(item):
    host = urlsplit(item.extracted_urls[0]).hostname if item.extracted_urls else ""
    mail = item.contact_email.partition("@")[2].lower()
    host = (host or mail).rstrip(".")
    if not eligible(host):
        yield result("domain","UNKNOWN","No supported public domain to check.","Local validation")
        return
    root = registration_domain(host)
    jobs = [("address",host),("recent_domain",root)]
    if mail:
        jobs.append(("mail",mail))
    async with httpx.AsyncClient(timeout=5.0, follow_redirects=False, trust_env=False) as client:
        tasks = [asyncio.create_task(lookup(client,*job)) for job in jobs]
        try:
            for task in asyncio.as_completed(tasks):
                yield await task
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
