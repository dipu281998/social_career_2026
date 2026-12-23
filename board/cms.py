"""Super Admin editing. All writes are version checked and logged."""

from functools import wraps

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import views
from .cms_forms import (
    ASSETS,
    COPY,
    DEFAULT,
    PAGES,
    PLATFORMS,
    SECTIONS,
    SEO,
    SEO_PAGES,
    Branding,
    Content,
    Images,
    PageForm,
    Social,
    Website,
)
from .cms_public import detail_info, formatted, target
from .models import CMS, CMSAudit, InfoPage, InfoRevision


def admin(fn):
    @never_cache
    @views.restricted(admin=True)
    @require_http_methods(["GET", "POST"])
    @wraps(fn)
    def secured(request, *args, **kwargs):
        with transaction.atomic():
            response = fn(request, *args, **kwargs)
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    return secured


def record(request, section, event):
    CMSAudit.objects.create(actor=request.user, section=section, event=event)


def stale(request, obj):
    return request.POST.get("version") != str(obj.version)


def conflict(request):
    messages.error(
        request, "Another change was saved. Review the latest version and try again."
    )
    return redirect(request.path)


def save(request, cms, title, event):
    cms.version += 1
    cms.save()
    record(request, title, event)
    messages.success(request, event + ".")


def home_preview(request, cms):
    request.preview_brand = cms.draft if cms.draft is not None else cms.brand
    request.site_config = cms
    request.brand_preview = True
    return views.public(request)


@admin
def preview(request):
    return home_preview(request, CMS.objects.get(pk=1))


@admin
def edit(request, area, key=None):
    post = request.method == "POST"
    cms = (CMS.objects.select_for_update() if post else CMS.objects).get(pk=1)
    initial = {**DEFAULT, **cms.brand}
    menu = {}
    hint = ""
    extra = ""
    if area == "brand":
        title = "Branding & Appearance"
        hint = "Preview privately on the homepage before publishing. Leave an image empty to keep it."
        initial = {**DEFAULT, **cms.draft} if cms.draft is not None else initial
        cls = Branding
    elif area == "settings":
        title = "Website Settings"
        hint = "Name, tagline and copyright are shared with Branding. Saving updates these three fields in any branding draft too."
        initial.update(cms.contact)
        cls = Website
    elif area == "social":
        title = "Social Media"
        hint = "Choose which icons appear. An enabled icon with no link is inactive. Preview a link before saving."
        initial = {**{f"show_{k}": True for k in PLATFORMS}, **cms.social}
        cls = Social
    elif area == "content":
        if key not in SECTIONS:
            raise Http404
        menu = {reverse("cms-content", args=[k]): v for k, v in SECTIONS.items()}
        title = "Website Content"
        extra = SECTIONS[key]
        hint = "Plain text only. Clear a field to use its default. Changes appear immediately when saved."
        initial = {
            k: cms.content.get(key, {}).get(k) or spec[1]
            for k, spec in COPY[key].items()
        }
        cls = Content
    elif area == "seo":
        menu = {reverse("cms-seo", args=[k]): v for k, v in SEO_PAGES.items()}
        title = "SEO Settings"
        if key in SEO_PAGES:
            extra = SEO_PAGES[key]
        else:
            kind, obj = target(key)
            extra = detail_info(kind, obj)[0]
        hint = "Blank fields use automatic metadata. For a specific job, article or notice, open its public details as Super Admin and choose Edit SEO."
        initial = cms.seo.get(key, {})
        cls = SEO
    else:
        raise Http404
    data = request.POST if post else None
    form = cls(
        *([key] if cls == Content else []),
        data,
        request.FILES if post else None,
        initial=initial,
    )
    if cls == SEO:
        form.host = request.get_host()
    if post:
        if stale(request, cms):
            return conflict(request)
        action = request.POST.get("action", "save")
        if area == "brand" and action in ("reset", "discard"):
            cms.draft = DEFAULT.copy() if action == "reset" else None
            save(
                request,
                cms,
                title,
                "Defaults ready for private preview"
                if action == "reset"
                else "Draft discarded",
            )
            return redirect("brand-preview" if action == "reset" else "branding")
        if action not in (
            ("publish", "preview", "draft") if area == "brand" else ("save",)
        ):
            return HttpResponseBadRequest()
        if form.is_valid():
            values = form.values() if isinstance(form, Images) else form.cleaned_data
            event = "Changes saved"
            if area == "brand":
                if action == "publish":
                    cms.brand = values
                    cms.draft = None
                    event = "Branding published"
                else:
                    cms.draft = values
                    event = "Private branding draft saved"
            elif area == "settings":
                shared = {k: values.pop(k) for k in ("name", "tagline", "copyright")}
                cms.brand.update(shared)
                if cms.draft is not None:
                    cms.draft.update(shared)
                cms.contact = values
            elif area == "social":
                cms.social = values
            elif area == "content":
                cms.content[key] = values
            else:
                cms.seo[key] = values
            save(request, cms, title + (" / " + key if key else ""), event)
            return (
                redirect("brand-preview")
                if action == "preview"
                else redirect(request.path)
            )
    assets = [
        (ASSETS[k][0], initial[k]) for k in getattr(form, "slots", ()) if initial.get(k)
    ]
    return render(
        request,
        "cms.html",
        dict(
            section=area,
            form=form,
            heading=title,
            hint=hint,
            extra=extra,
            menu=menu,
            assets=assets,
            version=cms.version,
            has_draft=cms.draft is not None,
        ),
    )


@admin
def pages(request):
    rows = InfoPage.objects.select_related("draft", "live").order_by("pk")
    return render(
        request, "cms_pages.html", {"entries": [(PAGES[p.slug], p) for p in rows]}
    )


def new_revision(request, page, title, body, event):
    rev = InfoRevision.objects.create(
        page=page, author=request.user, title=title, body=body, action=event
    )
    page.draft = rev
    return rev


@admin
def page_editor(request, slug):
    post = request.method == "POST"
    page = get_object_or_404(
        InfoPage.objects.select_for_update() if post else InfoPage.objects.all(),
        slug=slug,
    )
    current = page.draft or page.live
    form = PageForm(
        request.POST if post else None,
        initial={"title": current.title, "body": current.body} if current else {},
    )
    if post:
        if stale(request, page):
            return conflict(request)
        action = request.POST.get("action", "draft")
        event = None
        if action == "restore":
            number = request.POST.get("revision", "")
            if not (number.isascii() and number.isdigit() and len(number) <= 18):
                raise Http404
            selected = get_object_or_404(page.history, pk=int(number))
            event = f"Restored revision {selected.pk} as draft"
            new_revision(request, page, selected.title, selected.body, event)
        elif action == "unpublish" and page.live_id:
            event = "Page unpublished"
            page.live = None
        elif action in ("draft", "preview", "publish"):
            if form.is_valid():
                if action == "publish" and request.POST.get("reviewed") != "yes":
                    form.add_error(
                        None, "Confirm that you reviewed the page before publishing."
                    )
                else:
                    event = "Page published" if action == "publish" else "Draft saved"
                    rev = new_revision(request, page, **form.cleaned_data, event=event)
                    if action == "publish":
                        page.live = rev
        else:
            return HttpResponseBadRequest()
        if event:
            page.version += 1
            page.save()
            record(request, PAGES[slug], event)
            messages.success(request, event + ".")
            if action == "preview":
                return redirect("revision", slug, rev.pk)
            return redirect(request.path)
    history = Paginator(
        page.history.select_related("author").order_by("-pk"), 10
    ).get_page(request.GET.get("page"))
    return render(
        request,
        "cms_page.html",
        dict(entry=page, form=form, heading=PAGES[slug], history=history),
    )


@admin
def revision(request, slug, pk):
    rev = get_object_or_404(
        InfoRevision.objects.select_related("page"), page__slug=slug, pk=pk
    )
    return render(
        request,
        "information.html",
        dict(rev=rev, slug=slug, blocks=formatted(rev.body), private=True),
    )


@admin
def audit(request):
    events = Paginator(CMSAudit.objects.select_related("actor"), 25).get_page(
        request.GET.get("page")
    )
    return render(request, "cms_log.html", dict(events=events))
