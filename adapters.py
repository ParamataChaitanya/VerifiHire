"""Adapters keep input-specific handling outside the detection engine."""
import re
from abc import ABC, abstractmethod
from typing import Generic, Literal, TypeVar
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

EMAIL = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"


class TextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=30000)
    live: bool = Field(False, strict=True, description="Send first host and contact domain to Google Public DNS and registration domain to NIXI or Verisign RDAP, with Who-Dat (who-dat.as93.net) as fallback.")
    company_name: str | None = Field(None, max_length=180)
    contact_email: str | None = Field(None, max_length=254, pattern="^"+EMAIL+"$")
    website: HttpUrl | None = None
    monthly_inr: int | None = Field(None, gt=0, strict=True)

    @field_validator("text")
    @classmethod
    def meaningful(cls, value):
        if not any(c.isalnum() for c in value):
            raise ValueError("Include offer text.")
        return value

    @field_validator("website")
    @classmethod
    def public_format(cls, value):
        if value and (value.username or value.password):
            raise ValueError("Remove URL credentials.")
        return value


class NormalizedInput(BaseModel):
    input_type: Literal["text", "image", "link", "audio"]
    cleaned_text: str
    company_name: str = ""
    contact_email: str = ""
    website: str = ""
    monthly_inr: int | None = None
    extracted_urls: list[str] = Field(default_factory=list)
    extracted_emails: list[str] = Field(default_factory=list)
    extracted_phones: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


Source = TypeVar("Source")


class InputAdapter(ABC, Generic[Source]):
    @abstractmethod
    async def extract(self, source: Source) -> NormalizedInput:
        raise NotImplementedError


class ReviewedAudio(TextRequest):
    confirmed: bool = Field(strict=True)


class AudioAdapter(InputAdapter[ReviewedAudio]):
    async def extract(self, source: ReviewedAudio) -> NormalizedInput:
        from fastapi import HTTPException
        if not isinstance(source, ReviewedAudio) or not source.confirmed:
            raise HTTPException(422, "Review and confirm the transcript first.")
        item = await TextAdapter().extract(source)
        item.input_type = "audio"
        item.warnings.append("Speakers are not identified. The classifier was trained on written postings.")
        return item


def unique(values):
    return list(dict.fromkeys(v for v in values if v))


class TextAdapter(InputAdapter[TextRequest]):
    async def extract(self, source: TextRequest) -> NormalizedInput:
        raw = source.text
        text = " ".join(raw.split())
        label = re.search(r"(?im)^\s*(?:company|employer|organisation|organization|कंपनी|संस्था|नियोक्ता|కంపెనీ|సంస్థ|యజమాని)[ \t]*[:=-][ \t]*([^\n\r|;]{1,180})", raw)
        emails = unique([source.contact_email, *re.findall(EMAIL, text)])
        phones = unique(re.findall(r"(?<!\w)\+?\d(?:[ ().-]?\d){8,14}(?!\w)", text))
        urls, hosts, warnings = [], [], []
        for link in re.findall(r"(?i)\b(?:https?://|www\.)[^\s<>]+", text):
            link = link.rstrip(".,;:!?)।")
            if link.lower().startswith("www."):
                link = "https://" + link
            try:
                host = urlsplit(link).hostname
            except ValueError:
                host = None
            if host:
                urls.append(link)
                hosts.append(host)
            else:
                warnings.append("Could not parse a link.")
        # A form or tracking link is not necessarily the employer's website.
        website = str(source.website or "")
        if website:
            hosts.insert(0, source.website.host)
        if len(emails) > 1:
            warnings.append("Multiple emails found. Only the selected or first email was checked.")
        return NormalizedInput(input_type="text", cleaned_text=text,
            company_name=source.company_name or (label[1].strip() if label else ""),
            contact_email=emails[0] if emails else "", website=website,
            monthly_inr=source.monthly_inr, extracted_emails=emails,
            extracted_urls=unique([website, *urls]), extracted_phones=phones,
            domains=unique([h.removeprefix("www.") for h in hosts] + [e.split("@")[1].lower() for e in emails]),
            warnings=unique(warnings))

