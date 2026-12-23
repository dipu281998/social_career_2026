import tempfile
from io import BytesIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from .models import Account, Article, Job, Option


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class Workflows(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = Account.objects.create_superuser("owner@example.org", "AdminDemo!")
        self.hr = Account.objects.create_user("hr@example.org", "demo", recruiter=True)
        self.other = Account.objects.create_user(
            "other@example.org", "other", recruiter=True
        )
        self.seeker = Account.objects.create_user("reader@example.org", "reader")
        self.guest = Client()
        self.payload = dict(
            title="Programme Officer",
            organisation="Testing",
            location="Ranchi",
            industries=list(
                Option.objects.filter(kind="Industry").values_list("pk", flat=True)[:2]
            ),
            description="Field support",
            availability="Not Mentioned",
            application_email="test@example.org",
        )
        self.client.force_login(self.hr)

    def post_job(self):
        r = self.client.post("/dashboard/new/", self.payload)
        self.assertEqual(
            r.status_code, 302, getattr(r, "context", None) and r.context.get("form")
        )
        return Job.objects.get()

    def test_signup(self):
        c = self.guest
        data = dict(
            email="Asha@example.org",
            full_name="Asha",
            password1="sample-pass-8822!",
            password2="sample-pass-8822!",
            is_superuser="1",
            recruiter="1",
        )
        self.assertEqual(c.post("/register/", data).status_code, 302)
        user = Account.objects.get(email="asha@example.org")
        self.assertFalse(user.can_post)
        self.assertTrue(user.check_password(data["password1"]))
        self.assertContains(c.get("/account/"), "Change Password")
        c.post("/logout/")
        self.assertEqual(
            c.post(
                "/login/", dict(username=data["email"], password=data["password1"])
            ).status_code,
            302,
        )
        c.post("/logout/")
        data.update(email="new@example.org", organisation="Demo", designation="Manager")
        self.assertEqual(c.post("/register/recruiter/", data).status_code, 200)
        data.update(mobile="+91 9999999999")
        self.assertEqual(c.post("/register/recruiter/", data).status_code, 302)
        self.assertTrue(Account.objects.get(email=data["email"]).recruiter)

    def test_permissions(self):
        j = self.post_job()
        for path in [
            "/admin/",
            "/admin/accounts/",
            "/admin/articles/new/",
            "/admin/options/",
            "/admin/settings/",
            f"/dashboard/{j.pk}/review/",
        ]:
            self.assertEqual(self.guest.get(path).status_code, 302)
            self.assertEqual(self.client.get(path).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f"/dashboard/{j.pk}/edit/").status_code, 404)
        self.assertEqual(
            self.client.post(
                f"/dashboard/{j.pk}/action/", dict(action="close")
            ).status_code,
            404,
        )
        self.client.force_login(self.seeker)
        self.assertEqual(
            self.client.post("/dashboard/new/", self.payload).status_code, 403
        )
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/register/", {}).status_code, 403
        )

    def test_versions(self):
        j = self.post_job()
        url = f"/jobs/{j.pk}/"
        edit = f"/dashboard/{j.pk}/edit/"
        review = f"/dashboard/{j.pk}/review/"
        self.assertEqual(self.guest.get(url).status_code, 404)
        self.assertNotContains(self.guest.get("/jobs/"), j.proposal.title)
        admin = Client()
        admin.force_login(self.admin)
        self.assertContains(admin.get(f"/admin/accounts/{self.hr.pk}/"), review)
        self.assertContains(admin.get(review), j.proposal.title)
        original = j.proposal_id
        admin.post(review, dict(action="approve", revision=original))
        j.refresh_from_db()
        self.assertContains(self.guest.get(url), "Apply via Email")
        for option in self.payload["industries"]:
            self.assertContains(
                self.guest.get("/jobs/", {"industries": option}), j.live.title
            )
        self.guest.force_login(self.seeker)
        self.guest.post(url + "save/")
        self.assertContains(self.guest.get("/saved/"), j.live.title)
        self.assertNotContains(self.client.get("/saved/"), j.live.title)
        changed = {
            **self.payload,
            "stamp": j.updated.isoformat(),
            "title": "Different title",
        }
        self.assertEqual(self.client.post(edit, changed).status_code, 302)
        self.assertEqual(self.client.post(edit, changed).status_code, 409)
        j.refresh_from_db()
        self.assertNotEqual(j.proposal_id, original)
        self.assertEqual(
            admin.post(review, dict(action="approve", revision=original)).status_code,
            409,
        )
        self.assertContains(self.guest.get(url), "Programme Officer")
        self.assertNotContains(self.guest.get(url), "Different title")
        self.assertEqual(
            admin.post(
                review, dict(action="reject", revision=j.proposal_id)
            ).status_code,
            400,
        )
        admin.post(
            review, dict(action="reject", revision=j.proposal_id, reason="Missing info")
        )
        j.refresh_from_db()
        self.assertContains(self.client.get("/dashboard/"), "Missing info")
        self.assertNotContains(self.guest.get(url), "Missing info")
        self.client.post(edit, {**changed, "stamp": j.updated.isoformat()})
        j.refresh_from_db()
        admin.post(review, dict(action="approve", revision=j.proposal_id))
        self.assertContains(self.guest.get(url), "Different title")
        self.assertNotContains(self.guest.get(url), "Programme Officer")
        j.refresh_from_db()
        self.client.post(
            f"/dashboard/{j.pk}/action/",
            dict(action="close", stamp=j.updated.isoformat()),
        )
        self.assertEqual(self.guest.get(url).status_code, 404)
        self.assertNotContains(self.guest.get("/saved/"), "Different title")

    def test_admin(self):
        self.client.force_login(self.admin)
        self.post_job()
        self.assertEqual(Job.objects.public().count(), 1)
        for path in [
            "/",
            "/career-tips/",
            "/jobs/",
            "/dashboard/",
            "/admin/accounts/",
            "/admin/articles/",
            "/admin/articles/new/",
            "/admin/options/",
            "/admin/settings/",
            "/admin/options/new/",
            "/password/",
        ]:
            self.assertEqual(self.client.get(path).status_code, 200)
        self.client.post(f"/admin/accounts/{self.hr.pk}/update/", {"toggle": "1"})
        self.assertFalse(Client().login(email=self.hr.email, password="demo"))

    def test_blog(self):
        self.client.force_login(self.admin)
        with (
            tempfile.TemporaryDirectory() as storage,
            override_settings(MEDIA_ROOT=storage),
        ):
            f = BytesIO()
            Image.new("RGB", (10, 10)).save(f, "PNG")
            data = dict(
                title="Interview",
                summary="Practise",
                body="Some text",
                category="Hiring",
            )
            self.client.post(
                "/admin/articles/new/",
                {
                    **data,
                    "cover": SimpleUploadedFile(
                        "cover.png", f.getvalue(), content_type="image/png"
                    ),
                },
            )
            a = Article.objects.get()
            for url in [f"/cover/{a.pk}/", f"/career-tips/{a.pk}/"]:
                self.assertEqual(self.guest.get(url).status_code, 404)
            self.client.post(f"/admin/articles/{a.pk}/", {**data, "action": "publish"})
            self.assertContains(self.guest.get("/career-tips/"), "Interview")
            self.assertEqual(self.guest.get(f"/cover/{a.pk}/").status_code, 200)
            self.assertContains(self.guest.get(f"/career-tips/{a.pk}/"), "Some text")
