from datetime import timedelta
from django.test import TestCase, Client
from django.utils import timezone
from .models import Account, Job, Version, RecruitmentNotice as Notice


class NoticeTests(TestCase):
    def setUp(self):
        self.owner = Account.objects.create_superuser("owner@example.org", "test-only")
        self.client.force_login(self.owner)
        self.public = Client()
        self.data = dict(
            kind="result",
            sector="government",
            title="Rural officer shortlist",
            organisation="Sample Board",
            reference="SC-2026",
            released="2026-03-21",
            official_url="https://example.org/list.pdf",
        )
        self.path = "/admin/notices/"
        self.url = "/jobs/notices/"

    def test_owner_control(self):
        entry = Notice.objects.create(**self.data)
        self.assertEqual(self.public.get(self.path).status_code, 302)
        for recruiter in [True, False]:
            user = Account.objects.create_user(
                f"reader{recruiter}@example.org", "demo", recruiter=recruiter
            )
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.path).status_code, 403)
            for action in ("new/", f"{entry.pk}/", f"{entry.pk}/delete/"):
                self.assertEqual(
                    self.client.post(
                        self.path + action, dict(self.data, action="publish")
                    ).status_code,
                    403,
                )
        self.assertFalse(Notice.objects.get().published)

    def test_lifecycle(self):
        self.assertRedirects(
            self.client.post(self.path + "new/", dict(self.data, action="draft")),
            self.path,
        )
        entry = Notice.objects.get()
        edit = self.path + f"{entry.pk}/"
        detail = self.url + f"{entry.pk}/"
        self.assertContains(self.client.get(self.path), entry.title)
        self.assertNotContains(self.public.get(self.url), entry.title)
        self.assertEqual(self.public.get(detail).status_code, 404)
        self.assertRedirects(
            self.client.post(edit, dict(self.data, action="publish")), self.path
        )
        self.assertContains(self.public.get(detail), entry.official_url)
        self.assertContains(self.public.get(self.url), entry.title)
        self.assertRedirects(
            self.client.post(edit, dict(self.data, action="draft")), self.path
        )
        self.assertEqual(self.public.get(detail).status_code, 404)
        self.assertEqual(self.client.get(edit + "delete/").status_code, 405)
        self.assertRedirects(self.client.post(edit + "delete/"), self.path)
        self.assertFalse(Notice.objects.exists())

    def test_filters_and_pagination(self):
        for k in Notice.Kind.values:
            for sector in Notice.Sector.values:
                Notice.objects.create(
                    **dict(self.data, kind=k, sector=sector, published=True)
                )
                r = self.public.get(self.url, dict(q="sc-2026", kind=k, sector=sector))
                self.assertEqual(r.context["notices"].paginator.count, 1)
                row = r.context["notices"][0]
                self.assertEqual((row.kind, row.sector), (k, sector))
                self.assertContains(
                    self.public.get(self.url + f"{row.pk}/"), row.action_label
                )
        Notice.objects.create(**self.data, published=True)
        r = self.public.get(self.url, dict(q="Board"))
        self.assertEqual(len(r.context["notices"]), 6)
        self.assertContains(r, "q=Board&amp;page=2")
        self.assertEqual(
            len(
                self.public.get(self.url, dict(q="officer", page=2)).context["notices"]
            ),
            1,
        )
        self.assertContains(self.public.get(self.url, dict(q="zzz")), "No matches")

    def test_related_vacancy(self):
        version = Version.objects.create(
            title="Officer",
            organisation="Sample Board",
            location="India",
            description="Field work",
        )
        job = Job.objects.create(live=version, state="Published", owner=self.owner)
        self.assertRedirects(
            self.client.post(
                self.path + "new/", dict(self.data, job=job.pk, action="publish")
            ),
            self.path,
        )
        notice = Notice.objects.get()
        url = self.url + f"{notice.pk}/"
        self.assertContains(self.public.get(f"/jobs/{job.pk}/"), url)
        self.assertContains(self.public.get(url), "View related vacancy")
        version.deadline = timezone.localdate() - timedelta(days=1)
        version.save()
        self.assertNotContains(self.public.get(url), "View related vacancy")
        job.delete()
        self.assertContains(self.public.get(url), notice.official_url)

    def test_official_link_validation(self):
        for url in [
            "javascript:alert(1)",
            "ftp://example.org",
            "https://person@example.org/",
            "",
        ]:
            r = self.client.post(
                self.path + "new/", dict(self.data, official_url=url, action="publish")
            )
            self.assertIn("official_url", r.context["form"].errors)
        self.assertFalse(Notice.objects.exists())
