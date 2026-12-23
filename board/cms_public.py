"""Public CMS data, metadata and publication checks."""

import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape, format_html, format_html_join
from django.utils.text import Truncator
from django.views.decorators.cache import never_cache

from .cms_forms import BRAND_ASSETS, COPY, DEFAULT, PAGES, PLATFORMS, social_url
from .models import CMS, Article, CMSAsset, InfoPage, Job, RecruitmentNotice

DETAILS = {
    "vacancy": ("Job", lambda: Job.objects.public()),
    "story": ("Career Tip", lambda: Article.objects.filter(published=True)),
    "notice": (
        "Recruitment notice",
        lambda: RecruitmentNotice.objects.filter(published=True),
    ),
}
PUBLIC_KEYS = {"home", "jobs", "tips", "notices"}


def detail_info(kind, item):
    if kind == "vacancy":
        v = item.live
        return f"{v.title} · {v.organisation}", f"{v.location} — {v.description}", None
    if kind == "story":
        return (
            item.title,
            item.summary,
            reverse("cover", args=[item.pk]) if item.cover else None,
        )
    return (
        f"{item.title} · {item.get_kind_display()}",
        f"{item.organisation} · {item.get_kind_display()} · {item.released:%d %B %Y}. {item.instructions}",
        None,
    )


def target(key):
    kind, _, num = key.partition("-")
    if kind not in DETAILS or not re.fullmatch("[1-9][0-9]{0,17}", num):
        raise Http404
    return kind, get_object_or_404(DETAILS[kind][1](), pk=int(num))


def live_image(cms, pk):
    if any(cms.brand.get(k) == pk for k in BRAND_ASSETS):
        return True
    for key, data in cms.seo.items():
        if data.get("image") != pk:
            continue
        if key in PUBLIC_KEYS:
            return True
        if key in PAGES:
            return InfoPage.objects.filter(slug=key, live__isnull=False).exists()
        try:
            target(key)
        except Http404:
            return False
        return True
    return False


@never_cache
def image(request, pk):
    if not request.user.is_superuser and not live_image(CMS.objects.get(pk=1), pk):
        raise Http404
    asset = get_object_or_404(CMSAsset, pk=pk)
    try:
        f = asset.image.open("rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(
        f,
        content_type="image/png" if asset.image.name.endswith(".png") else "image/webp",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["X-Robots-Tag"] = "noindex"
    return response


def current(request):
    if not hasattr(request, "site_config"):
        request.site_config = CMS.objects.get(pk=1)
    return request.site_config


def metadata(request, cms, brand, words):
    match = request.resolver_match
    route = match.url_name if match else ""
    item = getattr(request, "public_object", None)
    image_path = None
    if route in PUBLIC_KEYS:
        key = route
        title = words[key]["heading"].replace("\n", " ")
        desc = (
            words[key].get("intro")
            or words[key].get("welcome")
            or brand["description"]
            or brand["tagline"]
            or title
        )
    elif route in DETAILS and item:
        key = f"{route}-{item.pk}"
        title, desc, image_path = detail_info(route, item)
    elif route == "info" and item:
        key = item.page.slug
        title = item.title
        desc = re.sub(r"(?m)^#+ |^- ", "", item.body)
    else:
        return {}
    data = cms.seo.get(key, {})
    title = data.get("title") or f"{title} | {brand['name']}"
    description = data.get("description") or Truncator(" ".join(desc.split())).chars(
        165
    )
    photo = data.get("image") or (
        None if image_path else brand.get("share") or brand.get("banner")
    )
    if photo:
        image_path = reverse("cms-image", args=[photo])
    canonical = data.get("canonical")
    if (
        not canonical
        or urlsplit(canonical).netloc.lower() != request.get_host().lower()
    ):
        canonical = request.build_absolute_uri(request.path)
    return {
        "title": title,
        "description": description,
        "og_title": data.get("og_title") or title,
        "og_description": data.get("og_description") or description,
        "canonical": canonical,
        "image": request.build_absolute_uri(image_path) if image_path else "",
        "key": key,
    }


def site_context(request):
    cms = current(request)
    brand = {**DEFAULT, **getattr(request, "preview_brand", cms.brand)}
    brand["copyright"] = (brand["copyright"] or "© {year} " + brand["name"]).replace(
        "{year}", str(timezone.localdate().year)
    )
    contact = cms.contact if cms.contact.get("visible") else {}
    fields = {
        k: contact[k]
        for k in ("email", "phone", "whatsapp_number", "address", "hours")
        if contact.get(k) and not contact.get("hide_" + k)
    }
    if fields.get("whatsapp_number"):
        fields["digits"] = re.sub("[^0-9]", "", fields["whatsapp_number"])
    links = {
        k: social_url(k, cms.social.get(k))
        for k in PLATFORMS
        if cms.social.get("show_" + k, True)
    }
    words = {
        group: {
            k: cms.content.get(group, {}).get(k) or spec[1] for k, spec in items.items()
        }
        for group, items in COPY.items()
    }
    pages = dict(
        InfoPage.objects.filter(live__isnull=False).values_list("slug", "live__title")
    )
    return dict(
        site=brand,
        contacts=fields,
        footer_text=cms.contact.get("footer", ""),
        alert_text=cms.contact.get("announcement", ""),
        social=links,
        words=words,
        pages=pages,
        meta=metadata(request, cms, brand, words),
    )


def links(line):
    parts = []
    pos = 0
    for m in re.finditer(r"\[([^\[\]\n]{1,150})\]\((https://[^\s()]{1,1000})\)", line):
        label, url = m.groups()
        try:
            URLValidator(schemes=["https"])(url)
            if urlsplit(url).username is not None or "\\" in url:
                continue
        except (ValueError, ValidationError):
            continue
        parts.extend(
            [
                escape(line[pos : m.start()]),
                format_html(
                    '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>',
                    url,
                    label,
                ),
            ]
        )
        pos = m.end()
    parts.append(escape(line[pos:]))
    return format_html_join("", "{}", ((part,) for part in parts))


def formatted(body):
    blocks = []
    last = ""
    for raw in body.splitlines():
        line = raw.strip()
        if not line:
            last = ""
            continue
        kind = (
            "heading"
            if line.startswith("## ")
            else "list"
            if line.startswith("- ")
            else "paragraph"
        )
        if kind != last or kind == "heading":
            blocks.append((kind, []))
        blocks[-1][1].append(
            links(line[{"heading": 3, "list": 2, "paragraph": 0}[kind] :])
        )
        last = kind
    return blocks


def info(request, slug):
    page = get_object_or_404(
        InfoPage.objects.select_related("live"), slug=slug, live__isnull=False
    )
    rev = page.live
    request.public_object = rev
    return render(
        request,
        "information.html",
        dict(rev=rev, slug=slug, blocks=formatted(rev.body)),
    )


def robots(request):
    return HttpResponse(
        "User-agent: *\nDisallow: /admin/\nDisallow: /dashboard/\nDisallow: /account/\nDisallow: /saved/\nSitemap: "
        + request.build_absolute_uri("/sitemap.xml")
        + "\n",
        content_type="text/plain",
    )


def sitemap(request):
    paths = [reverse(k) for k in sorted(PUBLIC_KEYS)]
    paths.extend(
        reverse("info", args=[s])
        for s in InfoPage.objects.filter(live__isnull=False).values_list(
            "slug", flat=True
        )
    )
    for k, (_, query) in DETAILS.items():
        paths.extend(
            reverse(k, args=[pk])
            for pk in query()
            .prefetch_related(None)
            .order_by("pk")
            .values_list("pk", flat=True)
            .iterator()
        )
    if len(paths) > 40000 and "part" not in request.GET:
        locs = (
            request.build_absolute_uri(f"/sitemap.xml?part={i + 1}")
            for i in range((len(paths) + 39999) // 40000)
        )
        root, tag = "sitemapindex", "sitemap"
    else:
        part = request.GET.get("part", "1")
        if not re.fullmatch("[1-9][0-9]{0,5}", part):
            raise Http404
        start = (int(part) - 1) * 40000
        if start >= len(paths):
            raise Http404
        locs = (request.build_absolute_uri(p) for p in paths[start : start + 40000])
        root, tag = "urlset", "url"
    entries = "".join(f"<{tag}><loc>{escape(loc)}</loc></{tag}>" for loc in locs)
    return HttpResponse(
        f'<?xml version="1.0" encoding="UTF-8"?><{root} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</{root}>',
        content_type="application/xml",
    )
