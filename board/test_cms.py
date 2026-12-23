import tempfile
from io import BytesIO
from xml.etree import ElementTree

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import (
    CMS,
    Account,
    Article,
    CMSAsset,
    CMSAudit,
    InfoPage,
    Job,
    RecruitmentNotice,
    Version,
)


def upload(size=(80, 80), fmt="PNG"):
    stream = BytesIO()
    Image.new("RGB", size, "blue").save(stream, fmt)
    return SimpleUploadedFile(
        "logo." + fmt.lower(), stream.getvalue(), content_type="image/" + fmt.lower()
    )


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class WebsiteManagement(TestCase):
    def setUp(self):
        self.staff = Account.objects.create_superuser("manager@example.org", "test")
        self.client.force_login(self.staff)
        self.guest = Client()
        self.image_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.image_dir.cleanup)
        storage = override_settings(MEDIA_ROOT=self.image_dir.name)
        storage.enable()
        self.addCleanup(storage.disable)
        self.brand = dict(
            name="Field Careers",
            tagline="Work for change",
            primary="blue",
            secondary="plum",
            action="publish",
        )
        self.privacy = InfoPage.objects.get(slug="privacy")

    def post(self, path, **data):
        return self.client.post(
            "/admin/" + path + "/", {"version": CMS.objects.get().version, **data}
        )

    def page(self, action, **changes):
        obj = InfoPage.objects.get(slug="privacy")
        return self.post(
            "pages/privacy",
            **dict(
                dict(
                    action=action,
                    version=obj.version,
                    title="Our privacy policy",
                    body="Private review",
                ),
                **changes,
            ),
        )

    def test_roles_and_csrf(self):
        paths = [
            "branding",
            "branding/preview",
            "social",
            "settings",
            "content/home",
            "seo/jobs",
            "pages",
            "pages/privacy",
            f"pages/privacy/preview/{self.privacy.draft_id}",
            "activity",
        ]
        for role in ("reader", "recruiter"):
            user = Account.objects.create_user(
                role + "@example.org", recruiter=role == "recruiter"
            )
            self.client.force_login(user)
            for key in paths:
                url = "/admin/" + key + "/"
                self.assertEqual(self.guest.get(url).status_code, 302)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(
                    self.client.post(url, dict(version=1, name="New")).status_code, 403
                )
        checked = Client(enforce_csrf_checks=True)
        checked.force_login(self.staff)
        self.assertEqual(
            checked.post("/admin/settings/", {"version": 1}).status_code, 403
        )
        self.assertFalse(CMSAudit.objects.exists())

    def test_menu_and_forms(self):
        for url in [
            "branding",
            "settings",
            "social",
            "content/home",
            "content/jobs",
            "content/recruit",
            "content/tips",
            "content/navigation",
            "content/notices",
            "seo/home",
            "pages",
            "pages/about",
            "pages/contact",
            "pages/terms",
            "activity",
        ]:
            r = self.client.get("/admin/" + url + "/")
            self.assertContains(r, "Branding &amp; Appearance")
            self.assertIn("noindex", r.headers["X-Robots-Tag"])
            self.assertIn("no-store", r.headers["Cache-Control"])

    def test_brand_draft_and_images(self):
        fields = dict(
            self.brand,
            action="preview",
            logo=upload(),
            mobile=upload(fmt="WEBP"),
            favicon=upload(),
            banner=upload(fmt="JPEG"),
            second_banner=upload(),
            share=upload(),
            recruit_image=upload(),
        )
        res = self.post("branding", **fields)
        self.assertRedirects(res, "/admin/branding/preview/")
        draft = CMS.objects.get().draft
        path = reverse("cms-image", args=[draft["logo"]])
        self.assertEqual(self.guest.get(path).status_code, 404)
        self.assertNotContains(self.guest.get("/"), "Field Careers")
        preview = self.client.get("/admin/branding/preview/")
        self.assertContains(preview, "Field Careers")
        self.assertContains(preview, path)
        self.assertContains(preview, "noindex")
        self.post("branding", **self.brand)
        home = self.guest.get("/")
        self.assertContains(home, path)
        self.assertContains(home, 'data-primary="blue"')
        self.assertContains(home, 'rel="icon"')
        self.assertContains(home, "Change banner")
        self.assertContains(home, "srcset=")
        self.assertContains(home, "og:image")
        self.assertEqual(self.guest.get(path)["Content-Type"], "image/webp")
        self.assertEqual(
            self.guest.get("/branding/%s/" % draft["favicon"])["Content-Type"],
            "image/png",
        )
        self.post("branding", **self.brand, logo=upload((100, 40)), remove_favicon="on")
        self.assertEqual(self.guest.get(path).status_code, 404)
        self.assertNotContains(self.guest.get("/"), 'rel="icon"')
        self.post("branding", **self.brand, remove_logo="on", remove_mobile="on")
        self.assertNotContains(self.guest.get("/"), "<picture>")

    def test_reset_requires_publish(self):
        self.post("branding", **self.brand)
        self.post("branding", action="reset")
        self.assertContains(
            self.client.get("/admin/branding/preview/"), "Social Career"
        )
        self.assertContains(self.guest.get("/"), "Field Careers")
        self.post("branding", action="discard")
        self.assertIsNone(CMS.objects.get().draft)

    def test_upload_checks(self):
        for f in [
            SimpleUploadedFile("attack.png", b'<svg onload="alert(1)"/>'),
            upload((32, 12)),
            upload((513, 513)),
            SimpleUploadedFile("a.jpg", b"x" * (4 * 1024 * 1024 + 1)),
        ]:
            r = self.post("branding", **self.brand, favicon=f)
            self.assertIn("favicon", r.context["form"].errors)
        r = self.post("branding", **dict(self.brand, primary="red;display:none"))
        self.assertIn("primary", r.context["form"].errors)
        self.assertFalse(CMSAsset.objects.exists())

    def test_copy_and_version_check(self):
        for key, path, field in [
            ("home", "/", "heading"),
            ("jobs", "/jobs/", "description"),
            ("tips", "/career-tips/", "intro"),
            ("notices", "/jobs/notices/", "intro"),
            ("navigation", "/", "home"),
            ("recruit", "/", "title1"),
        ]:
            value = "Text " + key
            self.post("content/" + key, **{field: value})
            self.assertContains(self.guest.get(path), value)
        self.post(
            "content/home", heading="<script>bad()</script>", password="unexpected"
        )
        self.post("content/home", version=1, heading="Stale")
        home = self.guest.get("/")
        self.assertContains(home, "&lt;script&gt;")
        self.assertNotContains(home, "Stale")
        self.assertNotIn("password", CMS.objects.get().content["home"])
        self.assertEqual(CMSAudit.objects.count(), 7)

    def test_settings_visibility(self):
        self.assertNotContains(self.guest.get("/"), "mailto:")
        fields = dict(
            name="Social Career",
            phone="+91 90000 00000",
            email="team@mydomain.in",
            whatsapp_number="+91 90000 00001",
            hours="Monday",
            address="Test address",
            footer="Footer note",
            copyright="Copyright {year}",
        )
        self.post("settings", **fields)
        self.assertNotContains(self.guest.get("/"), fields["email"])
        self.post("settings", **fields, visible="on")
        home = self.guest.get("/")
        for expected in (
            "mailto:team@mydomain.in",
            "tel:+91",
            "wa.me/919000000001",
            "Monday",
            "Test address",
            "Footer note",
            f"Copyright {timezone.localdate().year}",
        ):
            self.assertContains(home, expected)
        self.post("settings", **fields, visible="on", hide_email="on")
        self.assertNotContains(self.guest.get("/"), fields["email"])
        self.assertContains(self.guest.get("/"), fields["address"])
        self.post("settings", name="Social Career", visible="on")
        self.assertNotContains(self.guest.get("/"), "mailto:")
        self.assertIn(
            "phone",
            self.post("settings", name="Social Career", phone="invalid")
            .context["form"]
            .errors,
        )

    def test_social(self):
        for value in [
            "javascript:alert(1)",
            "http://youtube.com/channel",
            "https://youtube.com.example.com/",
            "https://a@youtube.com/",
            "https://foo.invalid/",
        ]:
            self.assertIn(
                "youtube", self.post("social", youtube=value).context["form"].errors
            )
        urls = dict(
            youtube="https://www.youtube.com/@demo",
            instagram="https://instagram.com/demo",
            whatsapp="https://wa.me/1234567",
            telegram="https://t.me/demo",
        )
        self.post("social", **urls, **{"show_" + k: "on" for k in urls})
        home = self.guest.get("/")
        for url in urls.values():
            self.assertContains(
                home, f'href="{url}" target="_blank" rel="noopener noreferrer"'
            )
        self.post("social", **urls, show_telegram="on")
        home = self.guest.get("/")
        self.assertNotContains(home, "footer-youtube")
        self.assertContains(home, "footer-telegram")
        self.post("social", show_whatsapp="on")
        self.assertContains(self.guest.get("/"), "WhatsApp, link unavailable")

    def test_page_drafts_and_formatting(self):
        self.assertEqual(InfoPage.objects.filter(live=None).count(), 4)
        for slug in ["about", "contact", "privacy", "terms"]:
            self.assertEqual(self.guest.get("/pages/" + slug + "/").status_code, 404)
            self.assertNotContains(
                self.guest.get("/sitemap.xml"), "/pages/" + slug + "/"
            )
        r = self.page(
            "preview",
            body="## Your choices\n- First\n- Second\n\n[Read](https://example.org/doc) <script>bad()</script> [Bad](javascript:alert)",
        )
        preview = self.client.get(r.url)
        for s in [
            "<h2>Your choices</h2>",
            "<li>First</li>",
            'href="https://example.org/doc"',
            "&lt;script&gt;",
            "noindex",
        ]:
            self.assertContains(preview, s)
        self.assertNotContains(preview, 'href="javascript:')
        self.assertEqual(self.guest.get(r.url).status_code, 302)
        self.page("publish")
        self.assertEqual(self.guest.get("/pages/privacy/").status_code, 404)

    def test_publish_restore_unpublish(self):
        self.page("publish", reviewed="yes", body="Initial public version")
        live = InfoPage.objects.get(slug="privacy").live_id
        self.page("draft", body="Confidential draft")
        self.assertContains(self.guest.get("/pages/privacy/"), "Initial public version")
        self.assertNotContains(self.guest.get("/pages/privacy/"), "Confidential draft")
        self.assertContains(self.guest.get("/sitemap.xml"), "/pages/privacy/")
        self.assertContains(self.guest.get("/"), 'href="/pages/privacy/"')
        other = InfoPage.objects.get(slug="contact")
        self.assertEqual(self.page("restore", revision=other.draft_id).status_code, 404)
        self.page("restore", revision=self.privacy.draft_id)
        self.privacy.refresh_from_db()
        self.assertEqual(self.privacy.live_id, live)
        self.assertEqual(self.privacy.draft.title, "Privacy Policy")
        self.assertEqual(self.privacy.history.count(), 4)
        self.page("unpublish")
        self.assertEqual(self.guest.get("/pages/privacy/").status_code, 404)
        self.assertNotContains(self.guest.get("/sitemap.xml"), "/pages/privacy/")

    def test_seo(self):
        self.post(
            "seo/home",
            title="Work and grow",
            description="Learn more",
            og_title="Explore roles",
            og_description="Share this",
            image=upload(),
        )
        home = self.guest.get("/")
        for part in [
            "<title>Work and grow</title>",
            'content="Learn more"',
            'content="Explore roles"',
            'content="Share this"',
            'property="og:image"',
            'rel="canonical" href="http://testserver/"',
        ]:
            self.assertContains(home, part)
        self.assertContains(self.guest.get("/login/"), "noindex")
        self.assertContains(self.guest.get("/?q=sample"), "noindex")
        self.assertContains(self.guest.get("/robots.txt"), "Sitemap:")
        self.assertIn(
            "canonical",
            self.post("seo/home", canonical="https://elsewhere.org/")
            .context["form"]
            .errors,
        )
        self.post("seo/privacy", image=upload())
        self.assertEqual(
            self.guest.get(
                "/branding/%s/" % CMS.objects.get().seo["privacy"]["image"]
            ).status_code,
            404,
        )

    def test_dynamic_seo(self):
        v = Version.objects.create(
            title="Development job",
            description="Field experience",
            organisation="Board",
            location="City",
        )
        job = Job.objects.create(
            owner=self.staff, live=v, state="Published", published=timezone.now()
        )
        article = Article.objects.create(
            title="Career planning", summary="Helpful advice", published=True
        )
        notice = RecruitmentNotice.objects.create(
            title="Final shortlist",
            kind="result",
            sector="government",
            organisation="Board",
            published=True,
        )
        paths = [
            reverse(k, args=[x.pk])
            for k, x in [("vacancy", job), ("story", article), ("notice", notice)]
        ]
        for path, title in zip(paths, [v.title, article.title, notice.title]):
            self.assertContains(
                self.guest.get(path), 'property="og:title" content="' + title
            )
            self.assertContains(self.guest.get("/sitemap.xml"), path)
        self.post("seo/story-" + str(article.pk), title="Find a path")
        self.assertContains(self.guest.get(paths[1]), "<title>Find a path</title>")
        job.closed = True
        job.save()
        article.published = notice.published = False
        article.save()
        notice.save()
        sitemap = self.guest.get("/sitemap.xml")
        ElementTree.fromstring(sitemap.content)
        for path in paths:
            self.assertNotContains(sitemap, path)
            self.assertEqual(self.guest.get(path).status_code, 404)

    def test_v2_schema_and_seed_compatibility(self):
        """Exercise the real seed against historical V2 rows inside a rolled-back test."""
        from importlib import import_module

        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        loader = MigrationExecutor(connection).loader
        legacy = loader.project_state([("board", "0003_recruitmentnotice")]).apps
        upgraded = loader.project_state([("board", "0004_cms")]).apps
        old_settings = legacy.get_model("board", "Settings").objects.get(pk=1)
        old_settings.tagline = "Established V2 tagline"
        old_settings.contact = "old@example.org"
        old_settings.instagram = "https://instagram.com/previous"
        old_settings.save()
        old_user = legacy.get_model("board", "Account").objects.get(pk=self.staff.pk)
        old_job = legacy.get_model("board", "Job").objects.create(owner=old_user)
        old_user.saved.add(old_job)
        # Reserve the pre-seeded test row at a different ID, never reverse migrations.
        CMS.objects.filter(pk=1).update(id=2)
        seed = import_module("board.migrations.0005_seed_cms").seed
        seed(upgraded, connection.schema_editor())
        seed(upgraded, connection.schema_editor())
        site = CMS.objects.get(pk=1)
        self.assertEqual(site.brand["tagline"], old_settings.tagline)
        self.assertEqual(site.social["instagram"], old_settings.instagram)
        self.assertEqual(site.contact["email"], old_settings.contact)
        self.assertNotContains(self.guest.get("/"), old_settings.contact)
        self.assertEqual(self.staff.saved.get().pk, old_job.pk)
        self.assertEqual(self.staff.password, old_user.password)
        self.assertTrue(self.staff.is_superuser)
        self.assertEqual(InfoPage.objects.filter(live=None).count(), 4)
