from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    ArticleForm,
    NameForm,
    NotesForm,
    OptionForm,
    Posting,
    RecruiterProfile,
    RecruiterSignup,
    Signup,
)
from .models import Account, Article, Job, Option, Version


def restricted(admin=False):
    def decorate(view):
        @login_required
        @wraps(view)
        def inside(request, *args, **kwargs):
            if not request.user.can_post or (admin and not request.user.is_superuser):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return inside

    return decorate


def limited(view):
    @wraps(view)
    def inside(request, *args, **kwargs):
        if request.method == "POST":
            key = "auth:" + request.META.get("REMOTE_ADDR", "")
            cache.add(key, 0, 300)
            if cache.incr(key) > 25:
                return HttpResponse("Please try again in five minutes.", status=429)
        return view(request, *args, **kwargs)

    return inside


@limited
def signup(request, recruiter=False):
    if request.user.is_authenticated:
        return redirect("account")
    form = (RecruiterSignup if recruiter else Signup)(
        request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        user = form.save(commit=False)
        user.recruiter = recruiter
        user.save()
        login(request, user)
        return redirect("account")
    return render(
        request,
        "form.html",
        dict(
            form=form,
            title="Recruiter registration" if recruiter else "Job seeker registration",
            signup=True,
            button="Create free account",
        ),
    )


@login_required
def account(request):
    if request.user.can_post:
        return redirect("desk")
    return profile(request)


@login_required
def profile(request):
    form = (RecruiterProfile if request.user.recruiter else NameForm)(
        request.POST or None, instance=request.user
    )
    if form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(
        request,
        "form.html",
        dict(
            form=form,
            title="Organisation Profile" if request.user.recruiter else "My Profile",
            profile=True,
        ),
    )


def page(request, qs):
    return Paginator(qs, 6).get_page(request.GET.get("page"))


def public(request, area="home"):
    q = request.GET.get("q", "").strip()[:150]
    jobs = Job.objects.public()
    tips = Article.objects.filter(published=True)
    counts = jobs.count(), tips.count()
    if q:
        jobs = jobs.filter(
            Q(live__title__icontains=q)
            | Q(live__organisation__icontains=q)
            | Q(live__location__icontains=q)
            | Q(live__industries__name__icontains=q)
            | Q(live__description__icontains=q)
        ).distinct()
        tips = tips.filter(
            Q(title__icontains=q)
            | Q(body__icontains=q)
            | Q(summary__icontains=q)
            | Q(category__icontains=q)
            | Q(industries__name__icontains=q)
        ).distinct()
    filters = []
    if area == "jobs":
        for field, kind in [
            ("job_type", "Job Type"),
            ("experience", "Experience Level"),
            ("industries", "Industry"),
            ("work_mode", "Work Mode"),
        ]:
            choices = list(Option.objects.filter(kind=kind))
            ids = [x.pk for x in choices if str(x.pk) in request.GET.getlist(field)]
            filters.append((field, kind, choices, ids))
            if ids:
                cond = Q(**{"live__" + field + "__in": ids})
                if field == "experience":
                    if any(x.name == "Any Experience" and x.pk in ids for x in choices):
                        continue
                    if any(x.name == "Not Mentioned" and x.pk in ids for x in choices):
                        cond |= Q(live__experience=None)
                    if any(x.name != "Not Mentioned" and x.pk in ids for x in choices):
                        cond |= Q(live__experience__name="Any Experience")
                jobs = jobs.filter(cond).distinct()
    if area == "saved":
        jobs = jobs.filter(pk__in=request.user.saved.all())
    if area == "tips":
        jobs = jobs.none()
    if area in ("jobs", "saved"):
        tips = tips.none()
    if area == "home" and not q:
        jobs = jobs.order_by("-featured", "-published", "-pk")[:4]
        tips = tips[:3]
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "public.html",
        dict(
            area=area,
            q=q,
            job_count=counts[0],
            tip_count=counts[1],
            jobs=page(request, jobs),
            tips=page(request, tips),
            filters=filters,
            params=query.urlencode(),
            saved=set(request.user.saved.values_list("pk", flat=True))
            if request.user.is_authenticated
            else set(),
        ),
    )


def vacancy(request, pk):
    job = get_object_or_404(Job.objects.public(), pk=pk)
    request.public_object = job
    related = (
        Job.objects.public()
        .filter(live__industries__in=job.live.industries.all())
        .exclude(pk=pk)
        .distinct()[:3]
    )
    return render(
        request,
        "job.html",
        dict(
            job=job,
            d=job.live,
            notices=job.notices.filter(published=True),
            related=related,
            saved=request.user.is_authenticated
            and request.user.saved.filter(pk=pk).exists(),
        ),
    )


@login_required
@require_POST
def bookmark(request, pk):
    job = get_object_or_404(Job.objects.public(), pk=pk)
    if request.POST.get("remove"):
        request.user.saved.remove(job)
    else:
        request.user.saved.add(job)
    from django.utils.http import url_has_allowed_host_and_scheme

    path = request.POST.get("back", "")
    if path.startswith("/") and url_has_allowed_host_and_scheme(path, set()):
        return redirect(path)
    return redirect("vacancy", pk)


def story(request, pk):
    tips = Article.objects.filter(published=True)
    request.public_object = get_object_or_404(tips, pk=pk)
    return render(
        request,
        "tip.html",
        dict(article=request.public_object, related=tips.exclude(pk=pk)[:2]),
    )


def cover(request, pk):
    item = get_object_or_404(Article, pk=pk)
    if not item.cover or (not item.published and not request.user.is_superuser):
        raise Http404
    response = FileResponse(item.cover.open("rb"), content_type="image/webp")
    response["Cache-Control"] = "private, no-store"
    return response


def owned(request):
    qs = Job.objects.select_related("live", "proposal", "owner")
    return qs if request.user.is_superuser else qs.filter(owner=request.user)


@restricted()
def desk(request, person=None):
    qs = owned(request).order_by("-updated")
    member = None
    if person:
        if not request.user.is_superuser:
            raise PermissionDenied
        member = get_object_or_404(Account, pk=person, is_superuser=False)
        qs = qs.filter(owner=member)
    rows = list(qs)
    filters = ["All", "Pending", "Published", "Rejected", "Expired", "Closed", "Draft"]
    state = request.GET.get("status", "All")
    panels = [
        (
            s,
            len([j for j in rows if j.public])
            if s == "Published"
            else sum(j.status == s for j in rows),
        )
        for s in filters[1:5]
    ]
    if state == "Published":
        rows = [j for j in rows if j.public]
    elif state in filters[1:]:
        rows = [j for j in rows if j.status == state]
    return render(
        request,
        "desk.html",
        dict(
            rows=rows,
            member=member,
            panels=panels,
            filters=filters,
            state=state,
            notes=NotesForm(instance=member) if member else None,
        ),
    )


@restricted()
def edit_job(request, pk=None):
    obj = get_object_or_404(owned(request), pk=pk) if pk else None
    admin = request.user.is_superuser
    current = obj.latest if obj else None
    initial = {
        "organisation": request.user.organisation,
        "official_website": request.user.website,
    }
    form = Posting(
        request.POST or None, instance=current, initial=initial if not obj else None
    )
    if request.method == "POST" and form.is_valid():
        draft = request.POST.get("action") == "draft"
        if form.instance.expired and not draft:
            form.add_error("deadline", "Choose a future date or leave the date blank.")
        else:
            with transaction.atomic():
                job = (
                    get_object_or_404(owned(request).select_for_update(), pk=pk)
                    if pk
                    else Job(owner=request.user)
                )
                if pk and request.POST.get("stamp") != job.updated.isoformat():
                    return HttpResponse(
                        "This job changed. Reload before editing.", status=409
                    )
                # Insert an independent snapshot. Never mutate the current public version.
                version = Version.objects.create(
                    **{
                        field.name: form.cleaned_data[field.name]
                        for field in Version._meta.fields
                        if field.name in form.cleaned_data
                    }
                )
                version.industries.set(form.cleaned_data["industries"])
                version.education.set(form.cleaned_data["education"])
                job.proposal = version
                job.reason = ""
                if admin and not draft:
                    job.publish()
                else:
                    job.state = "Draft" if draft else "Pending"
                    if job.closed:
                        job.live = None
                        job.closed = False
                job.save()
            messages.success(
                request,
                "Draft saved."
                if draft
                else "Job published."
                if admin
                else "Submitted for manual approval.",
            )
            return redirect("desk")
    return render(
        request,
        "form.html",
        dict(
            form=form,
            job=obj,
            posting=True,
            title="Edit Job" if obj else "Post a Job",
            button="Publish Job" if admin else "Submit for Approval",
        ),
    )


@restricted(admin=True)
@transaction.atomic
def review(request, pk):
    job = get_object_or_404(
        Job.objects.select_for_update(), pk=pk, state="Pending", closed=False
    )
    if request.method == "POST":
        if str(job.proposal_id) != request.POST.get("revision"):
            return HttpResponse(
                "Submission changed. Review the latest version.", status=409
            )
        if request.POST.get("action") == "approve":
            if job.proposal.expired:
                return HttpResponse(
                    "Deadline has passed. Request a new deadline.", status=400
                )
            job.publish()
        elif (
            request.POST.get("action") == "reject"
            and request.POST.get("reason", "").strip()
        ):
            job.reason = request.POST["reason"].strip()
            job.state = "Rejected"
        else:
            return HttpResponse("A reason is required for rejection.", status=400)
        job.save()
        return redirect("desk")

    def value(v, field):
        if not v:
            return ""
        if field.many_to_many:
            return ", ".join(map(str, getattr(v, field.name).all()))
        return str(getattr(v, field.name) or "")

    rows = []
    for f in Posting(instance=job.proposal):
        field = Version._meta.get_field(f.name)
        before, after = value(job.live, field), value(job.proposal, field)
        if before or after:
            rows.append((f.label, before, after))
    return render(request, "review.html", dict(job=job, rows=rows))


@restricted()
@require_POST
@transaction.atomic
def action(request, pk):
    job = get_object_or_404(owned(request).select_for_update(), pk=pk)
    if request.POST.get("stamp") != job.updated.isoformat():
        return HttpResponse("Job changed. Refresh and try again.", status=409)
    op = request.POST.get("action")
    if op == "close":
        job.closed = True
        job.featured = False
        job.state = "Closed"
        job.save()
    elif request.user.is_superuser and op == "feature" and job.public:
        if not job.featured and Job.objects.public().filter(featured=True).count() >= 4:
            messages.error(request, "Unfeature one job before adding another.")
        else:
            job.featured = not job.featured
            job.save()
    elif request.user.is_superuser and op == "delete":
        job.delete()
    else:
        raise PermissionDenied
    return redirect("desk")


@restricted(admin=True)
def people(request):
    return render(
        request,
        "people.html",
        {
            "members": Account.objects.filter(is_superuser=False).order_by(
                "-date_joined"
            )
        },
    )


@restricted(admin=True)
@require_POST
def member_update(request, person):
    member = get_object_or_404(Account, pk=person, is_superuser=False)
    if request.POST.get("toggle"):
        member.is_active = not member.is_active
        member.save(update_fields=["is_active"])
        if not member.is_active:
            from django.contrib.sessions.models import Session
            from django.utils import timezone

            for session in Session.objects.filter(
                expire_date__gte=timezone.now()
            ).iterator():
                if session.get_decoded().get("_auth_user_id") == str(member.pk):
                    session.delete()
    else:
        form = NotesForm(request.POST, instance=member)
        if form.is_valid():
            form.save()
    return redirect("member", person)


@restricted(admin=True)
def articles(request):
    return render(request, "articles.html", {"articles": Article.objects.all()})


@restricted(admin=True)
def editor(request, kind, pk=None):
    cls, model, title, dest = {
        "article": (ArticleForm, Article, "Article", "articles"),
        "option": (OptionForm, Option, "Category or filter", "options"),
    }[kind]
    obj = get_object_or_404(model, pk=pk) if pk else None
    form = cls(request.POST or None, request.FILES or None, instance=obj)
    if kind == "option" and pk:
        form.fields["kind"].disabled = True
    if form.is_valid():
        item = form.save(commit=False)
        if kind == "article":
            item.published = request.POST.get("action") == "publish"
        item.save()
        form.save_m2m()
        messages.success(request, "Saved.")
        return redirect(dest)
    return render(
        request,
        "form.html",
        dict(
            title=title,
            form=form,
            article=kind == "article",
            item=obj,
            button="Publish article" if kind == "article" else "Save",
        ),
    )


@restricted(admin=True)
def options(request):
    return render(
        request, "options.html", dict(items=Option.objects.order_by("kind", "id"))
    )
