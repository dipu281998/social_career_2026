from urllib.parse import urlsplit

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Job, RecruitmentNotice as Notice
from .views import page, restricted


class VacancyChoice(forms.ModelChoiceField):
    def label_from_instance(self, job):
        return f"#{job.pk} · {job.live.title} · {job.live.organisation}"


class NoticeForm(forms.ModelForm):
    job = VacancyChoice(
        queryset=Job.objects.exclude(live=None)
        .select_related("live")
        .order_by("-published"),
        required=False,
        label="Related vacancy",
        empty_label="No linked vacancy",
        help_text="Optional. Previously published vacancies, including closed ones, can be linked.",
    )
    official_url = forms.URLField(
        label="Official page or PDF link",
        assume_scheme="https",
        max_length=1500,
        help_text=Notice._meta.get_field("official_url").help_text,
    )

    class Meta:
        model = Notice
        exclude = ["published", "updated"]
        widgets = {
            "released": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        }

    def clean_official_url(self):
        url = self.cleaned_data["official_url"]
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or parsed.username is not None
            or "\\" in url
        ):
            raise forms.ValidationError(
                "Enter a public HTTP or HTTPS address without login credentials."
            )
        return url


def listing(request, managing=False):
    notices = (
        Notice.objects.all() if managing else Notice.objects.filter(published=True)
    )
    q = request.GET.get("q", "").strip()[:150]
    kind = request.GET.get("kind", "")
    sector = request.GET.get("sector", "")
    if q:
        notices = notices.filter(
            Q(title__icontains=q)
            | Q(organisation__icontains=q)
            | Q(reference__icontains=q)
        )
    if kind in Notice.Kind.values:
        notices = notices.filter(kind=kind)
    if sector in Notice.Sector.values:
        notices = notices.filter(sector=sector)
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "notice_admin.html" if managing else "notices.html",
        dict(
            area="jobs",
            notices=page(request, notices),
            kinds=Notice.Kind.choices,
            sectors=Notice.Sector.choices,
            kind=kind,
            sector=sector,
            q=q,
            params=query.urlencode(),
            managing=managing,
        ),
    )


@restricted(admin=True)
def manage(request):
    return listing(request, managing=True)


def detail(request, pk):
    item = get_object_or_404(
        Notice.objects.select_related("job__live"), pk=pk, published=True
    )
    request.public_object = item
    return render(
        request,
        "notice.html",
        dict(area="jobs", item=item, host=urlsplit(item.official_url).hostname),
    )


@restricted(admin=True)
def edit(request, pk=None):
    item = get_object_or_404(Notice, pk=pk) if pk else None
    form = NoticeForm(request.POST if request.method == "POST" else None, instance=item)
    if request.method == "POST" and form.is_valid():
        notice = form.save(commit=False)
        notice.published = request.POST.get("action") == "publish"
        notice.save()
        messages.success(
            request,
            "Notice published."
            if notice.published
            else "Draft saved. This notice is private.",
        )
        return redirect("manage-notices")
    return render(
        request,
        "form.html",
        dict(
            form=form,
            notice=True,
            item=item,
            title="Edit recruitment notice" if item else "Add recruitment notice",
            button="Publish notice",
        ),
    )


@restricted(admin=True)
@require_POST
def remove(request, pk):
    get_object_or_404(Notice, pk=pk).delete()
    messages.success(request, "Notice deleted.")
    return redirect("manage-notices")
