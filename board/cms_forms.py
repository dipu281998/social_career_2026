"""Only explicitly declared public copy and appearance choices can be edited."""

import re
from io import BytesIO
from urllib.parse import urlsplit
from uuid import uuid4

from django import forms
from django.core.files.base import ContentFile
from django.core.validators import URLValidator
from PIL import Image, ImageOps

from .models import CMSAsset

PAGES = {
    "about": "About Us",
    "contact": "Contact Us",
    "privacy": "Privacy Policy",
    "terms": "Terms of Service",
}
SECTIONS = {
    "home": "Homepage",
    "jobs": "Jobs",
    "tips": "Career Tips",
    "notices": "Admit Cards & Results",
    "recruit": "Recruiter introduction",
    "navigation": "Navigation & buttons",
}
SEO_PAGES = {**dict(list(SECTIONS.items())[:4]), **PAGES}
ASSETS = {
    "logo": (
        "Desktop logo",
        "A wide logo on a transparent background, up to 1800 × 600 px.",
    ),
    "mobile": (
        "Mobile logo",
        "Optional. Up to 1000 × 600 px. Falls back to the desktop logo.",
    ),
    "favicon": ("Browser icon", "A square image between 32 and 512 px."),
    "banner": (
        "Homepage banner",
        "A wide landscape photo works best. Displayed behind the heading.",
    ),
    "second_banner": (
        "Second homepage banner",
        "Optional second photo. Visitors can switch between the two banners.",
    ),
    "recruit_image": (
        "Recruiter image",
        "Optional image above the recruiter introduction.",
    ),
    "share": ("Default social sharing image", "Recommended size 1200 × 630 px."),
    "image": (
        "Sharing image for this page",
        "Overrides the default social sharing image.",
    ),
}
BRAND_ASSETS = tuple(ASSETS)[:-1]
COLORS = [
    ("indigo", "Indigo"),
    ("violet", "Violet"),
    ("blue", "Blue"),
    ("teal", "Teal"),
    ("plum", "Plum"),
    ("navy", "Navy"),
]
DEFAULT = {
    "name": "Social Career",
    "tagline": "Find your next job in India and beyond.",
    "primary": "indigo",
    "secondary": "violet",
    "description": "",
    "copyright": "",
}
PLATFORMS = {
    "youtube": ("YouTube", ("youtube.com", "youtu.be")),
    "instagram": ("Instagram", ("instagram.com",)),
    "whatsapp": ("WhatsApp", ("whatsapp.com", "wa.me")),
    "telegram": ("Telegram", ("t.me", "telegram.me")),
}

COPY = {
    "home": {
        "heading": ("Main heading", "Your Career Journey\nStarts Here"),
        "subtitle": ("Subheading override", ""),
        "welcome": ("Welcome text", ""),
        "featured": ("Featured jobs heading", "Featured Jobs"),
        "tips_heading": ("Career Tips heading", "Career Tips & Insights"),
        "view_jobs": ("Jobs button", "View All Jobs"),
        "more_tips": ("Career Tips button", "Read More"),
        "search": ("Search prompt", "Search jobs and career tips"),
    },
    "jobs": {
        "heading": ("Page heading", "Find Your Dream Job"),
        "intro": ("Introductory text", ""),
        "section": ("Job list heading", "All Jobs"),
        "description": ("Section description", ""),
        "search": ("Search prompt", "Job title, organisation or location"),
        "empty": ("Empty list message", "New vacancies will appear here."),
    },
    "tips": {
        "heading": ("Page heading", "Career Tips & Insights"),
        "intro": ("Introductory text", ""),
        "section": ("Article list heading", "Career Tips & Insights"),
        "search": ("Search prompt", "Search career tips"),
        "empty": ("Empty list message", "New articles will appear here."),
    },
    "notices": {
        "heading": ("Page heading", "Admit Cards & Results"),
        "intro": (
            "Introductory text",
            "Find admit cards, recruitment results and answer keys for government and private jobs.",
        ),
        "section": ("Notice list heading", "Latest notices"),
        "empty": ("Empty list message", "No recruitment notices yet."),
    },
    "recruit": {
        "heading": ("Main heading", "Are You a Recruiter?"),
        "intro": (
            "Introductory text",
            "Share your vacancies with people looking for meaningful work.",
        ),
        "action": ("Button text", "Start Hiring Today"),
        "steps": ("Steps heading", "Find Your Best Candidate"),
        "registration": ("Registration introduction", ""),
    },
    "navigation": {
        "home": ("Home label", "Home"),
        "jobs": ("Jobs label", "Jobs"),
        "tips": ("Career Tips label", "Career Tips"),
        "openings": ("Openings tab", "Job Openings"),
        "notices": ("Notices tab", "Admit Cards & Results"),
        "start": ("Registration button", "Get Started"),
        "search": ("Search button", "Search"),
        "detail": ("Vacancy button", "View Details"),
        "read": ("Article button", "Read tip"),
        "post": ("Post a job link", "Post a Job"),
        "browse": ("Browse jobs link", "Browse Jobs"),
    },
}
for i, (title, detail) in enumerate(
    [
        ("Reach job seekers", "Post openings across India for free."),
        ("Manage your postings", "Track approvals and update your jobs."),
        ("Find the right candidates", "Choose multiple industries for each role."),
        ("Create Account", "Sign up as a recruiter in minutes"),
        ("Post Your Job", "Submit your vacancy for admin approval"),
        ("Find Talent", "Receive applications through your chosen channels"),
    ],
    1,
):
    label = f"Benefit {i}" if i < 4 else f"Step {i - 3}"
    COPY["recruit"][f"title{i}"] = (label + " heading", title)
    COPY["recruit"][f"text{i}"] = (label + " description", detail)


def text(label, length=160, help_text="", lines=0, required=False):
    return forms.CharField(
        label=label,
        required=required,
        max_length=length,
        help_text=help_text,
        widget=forms.Textarea(attrs={"rows": lines}) if lines else forms.TextInput(),
    )


def upload(label):
    return forms.FileField(
        label=ASSETS[label][0],
        help_text=ASSETS[label][1],
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/png,image/webp,image/jpeg"}),
    )


def clean_image(file, key):
    if not file.name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        raise forms.ValidationError("Choose a PNG, JPEG or WebP image.")
    if file.size > 4 * 1024 * 1024:
        raise forms.ValidationError("Choose an image under 4 MB.")
    try:
        with Image.open(file, formats=["PNG", "JPEG", "WEBP"]) as im:
            w, h = im.size
            if w * h > 8000000 or max(w, h) > 5000 or getattr(im, "n_frames", 1) != 1:
                raise forms.ValidationError(
                    "Use a single still image up to 8 megapixels and 5000 px per side."
                )
            if key == "favicon" and (w != h or not 32 <= w <= 512):
                raise forms.ValidationError(
                    "Choose a square icon from 32 to 512 pixels."
                )
            im.load()
            clean = ImageOps.exif_transpose(im).convert("RGBA")
            if key in ("logo", "mobile") and (
                clean.width > (1800 if key == "logo" else 1000) or clean.height > 600
            ):
                raise forms.ValidationError(
                    "Logo dimensions exceed the displayed limits."
                )
            clean.thumbnail((2000, 1600))
            clean.info.clear()
            out = BytesIO()
            clean.save(out, format="PNG" if key == "favicon" else "WEBP", quality=90)
    except (
        Image.DecompressionBombError,
        OSError,
        ValueError,
        SyntaxError,
        OverflowError,
        EOFError,
    ):
        raise forms.ValidationError(
            "Upload a valid PNG, JPEG or WebP. SVG and animated images are not accepted."
        )
    if out.tell() > 5 * 1024 * 1024:
        raise forms.ValidationError("Choose a smaller image.")
    return ContentFile(
        out.getvalue(), name=uuid4().hex + (".png" if key == "favicon" else ".webp")
    )


class Images(forms.Form):
    slots = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial = self.initial.copy()
        self.existing = {key: self.initial.pop(key, None) for key in self.slots}
        for key in self.slots:
            self.fields[key] = upload(key)
            if self.existing.get(key):
                self.fields["remove_" + key] = forms.BooleanField(
                    label="Remove " + ASSETS[key][0].lower(), required=False
                )

    def clean(self):
        data = super().clean()
        for k in self.slots:
            if data.get(k):
                if data.get("remove_" + k):
                    self.add_error(k, "Choose replace or remove, not both.")
                else:
                    try:
                        data[k] = clean_image(data[k], k)
                    except forms.ValidationError as e:
                        self.add_error(k, e)
        return data

    def values(self):
        values = {
            k: v
            for k, v in self.cleaned_data.items()
            if k not in self.slots and not k.startswith("remove_")
        }
        for key in self.slots:
            if self.cleaned_data.get(key):
                values[key] = CMSAsset.objects.create(image=self.cleaned_data[key]).pk
            elif self.existing.get(key) and not self.cleaned_data.get("remove_" + key):
                values[key] = self.existing[key]
        return values


class Identity(forms.Form):
    name = text("Website name", 45, required=True)
    tagline = text(
        "Tagline", 140, "Used on the homepage unless a custom subheading is set."
    )
    copyright = text(
        "Copyright line",
        150,
        "Leave empty for the current year and website name. Use {year} for an automatic year.",
    )


class Branding(Identity, Images):
    slots = BRAND_ASSETS
    description = text(
        "Short description",
        250,
        "Default description for search and social previews.",
        3,
    )
    primary = forms.ChoiceField(label="Primary colour", choices=COLORS)
    secondary = forms.ChoiceField(label="Secondary colour", choices=COLORS)


class Website(Identity):
    footer = text("Footer description", 260, "Optional. Shown below the icons.", 3)
    announcement = text(
        "Public announcement",
        200,
        "Optional message about planned maintenance. This does not take the site offline.",
        2,
    )
    email = forms.EmailField(label="Public email", required=False, max_length=200)
    phone = text("Public phone", 24, "Include the country or area code.")
    whatsapp_number = text(
        "WhatsApp contact number",
        24,
        "Include + and country code. This is separate from the social icon.",
    )
    address = text("Verified office address", 320, lines=3)
    hours = text("Working hours", 120)
    visible = forms.BooleanField(
        label="Show verified contact details on the website",
        required=False,
        help_text="Only completed fields are displayed. Clear a field to hide that detail.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ("email", "phone", "whatsapp_number", "address", "hours"):
            self.fields["hide_" + field] = forms.BooleanField(
                label="Hide " + self.fields[field].label.lower(), required=False
            )

    def clean(self):
        data = super().clean()
        for k in ("phone", "whatsapp_number"):
            if data.get(k):
                number = re.sub(r"[ ()-]", "", data[k])
                if not re.fullmatch(r"\+?[0-9]{7,15}", number) or (
                    k == "whatsapp_number" and not number.startswith("+")
                ):
                    self.add_error(
                        k,
                        "Enter a valid number with 7 to 15 digits. Include + and country code for WhatsApp.",
                    )
        if data.get("visible") and data.get("email", "").lower().split("@")[-1] in (
            "example.com",
            "example.org",
            "example.net",
        ):
            self.add_error(
                "email", "Use an official email address or leave this blank."
            )
        return data


def social_url(k, value):
    if not value:
        return ""
    try:
        URLValidator(schemes=["https"])(value)
        p = urlsplit(value)
        host = p.hostname or ""
        if (
            p.username is None
            and p.port in (443, None)
            and "\\" not in value
            and not re.search(r"\s", value)
            and any(host == d or host.endswith("." + d) for d in PLATFORMS[k][1])
        ):
            return value
    except (ValueError, forms.ValidationError):
        pass
    return ""


class Social(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for k, (name, hosts) in PLATFORMS.items():
            self.fields[k] = text(
                name + " URL", 500, "Official HTTPS link on " + " or ".join(hosts)
            )
            self.fields["show_" + k] = forms.BooleanField(
                label="Show " + name + " in footer", required=False
            )

    def clean(self):
        data = super().clean()
        for k in PLATFORMS:
            if data.get(k) and not social_url(k, data[k]):
                self.add_error(k, "Enter a public HTTPS link on the listed platform.")
        return data


class Content(forms.Form):
    def __init__(self, section, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key, (label, default) in COPY[section].items():
            long = key in ("intro", "welcome", "description", "registration")
            size = (
                18
                if section == "navigation" and key in ("home", "jobs", "tips", "start")
                else 45
                if section == "navigation"
                else 600
                if long
                else 140
            )
            self.fields[key] = text(
                label,
                size,
                ""
                if default or key != "subtitle"
                else "Blank uses the website tagline.",
                3 if long else 2 if key == "heading" else 0,
            )
            self.fields[key].widget.attrs["placeholder"] = default


class SEO(Images):
    slots = ("image",)
    title = text("SEO title", 110)
    description = text("Meta description", 300, lines=3)
    og_title = text("Open Graph title", 120)
    og_description = text("Open Graph description", 350, lines=3)
    canonical = forms.URLField(
        label="Canonical URL",
        required=False,
        max_length=500,
        assume_scheme="https",
        help_text="Optional HTTPS URL on this website. Leave blank to use the current page address.",
    )

    def clean_canonical(self):
        raw = self.cleaned_data["canonical"]
        if raw:
            p = urlsplit(raw)
            if (
                p.scheme != "https"
                or p.netloc.lower() != self.host.lower()
                or p.query
                or p.fragment
                or "\\" in raw
            ):
                raise forms.ValidationError(
                    "Use a clean HTTPS address on the current website, without query or fragment."
                )
        return raw


class PageForm(forms.Form):
    title = text("Page title", 110, required=True)
    body = text(
        "Page content",
        40000,
        "Use the formatting buttons or type plain text. Blank lines separate paragraphs. HTML is displayed as text.",
        18,
        True,
    )
