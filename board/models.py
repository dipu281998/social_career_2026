from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Manager(UserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email required")
        account = self.model(email=email.strip().lower(), **extra)
        account.set_password(password)
        account.save(using=self._db)
        return account

    def create_superuser(self, email, password, **extra):
        return self.create_user(
            email, password, is_staff=True, is_superuser=True, **extra
        )


class Account(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = Manager()
    full_name = models.CharField(max_length=120)
    recruiter = models.BooleanField(default=False)
    organisation = models.CharField(max_length=160, blank=True)
    designation = models.CharField(max_length=120, blank=True)
    mobile = models.CharField(max_length=24, blank=True)
    website = models.URLField(blank=True)
    internal_notes = models.TextField(blank=True)
    saved = models.ManyToManyField("Job", blank=True)

    @property
    def can_post(self):
        return self.is_superuser or self.recruiter


class Option(models.Model):
    kinds = [
        (x, x)
        for x in ("Job Type", "Experience Level", "Industry", "Education", "Work Mode")
    ]
    kind = models.CharField(max_length=25, choices=kinds)
    name = models.CharField(max_length=120)

    class Meta:
        ordering = ["pk"]
        unique_together = ("kind", "name")

    def __str__(self):
        return self.name


class Version(models.Model):
    title = models.CharField(max_length=130)
    organisation = models.CharField(max_length=160)
    location = models.CharField(
        max_length=300, help_text="Separate multiple locations with commas."
    )
    industries = models.ManyToManyField(
        Option, limit_choices_to={"kind": "Industry"}, related_name="+"
    )
    education = models.ManyToManyField(
        Option, limit_choices_to={"kind": "Education"}, related_name="+", blank=True
    )
    job_type = models.ForeignKey(
        Option,
        models.PROTECT,
        limit_choices_to={"kind": "Job Type"},
        related_name="+",
        blank=True,
        null=True,
    )
    experience = models.ForeignKey(
        Option,
        models.PROTECT,
        limit_choices_to={"kind": "Experience Level"},
        related_name="+",
        blank=True,
        null=True,
    )
    work_mode = models.ForeignKey(
        Option,
        models.PROTECT,
        limit_choices_to={"kind": "Work Mode"},
        related_name="+",
        blank=True,
        null=True,
    )
    salary = models.CharField(max_length=100, blank=True)
    deadline = models.DateField(
        blank=True,
        null=True,
        help_text="If you enter a date, it takes priority. Deadlines use India time.",
    )
    availability = models.CharField(
        max_length=40,
        default="Not Mentioned",
        choices=[
            (v, v)
            for v in ("Not Mentioned", "Open until filled", "Rolling applications")
        ],
    )
    description = models.TextField(max_length=30000)
    about = models.TextField("About the organisation", blank=True)
    responsibilities = models.TextField(blank=True)
    qualifications = models.TextField(blank=True)
    skills = models.TextField("Experience and skills", blank=True)
    benefits = models.TextField(blank=True)
    additional = models.TextField("Additional information", blank=True)
    instructions = models.TextField("Application instructions", blank=True)
    documents = models.TextField("Required documents", blank=True)
    apply_link = models.URLField(max_length=1000, blank=True)
    notification = models.URLField(
        "Official notification link", max_length=1000, blank=True
    )
    application_email = models.EmailField(blank=True)
    subject = models.CharField("Email subject", max_length=180, blank=True)
    official_website = models.URLField(blank=True)
    whatsapp = models.CharField(max_length=24, blank=True)
    walk_in = models.TextField("Walk-in date, time and venue", blank=True)
    postal_address = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

    @property
    def expired(self):
        return self.deadline and self.deadline < timezone.localdate()

    @property
    def sections(self):
        for k in (
            "about",
            "description",
            "responsibilities",
            "qualifications",
            "skills",
            "benefits",
            "additional",
        ):
            if getattr(self, k):
                yield (
                    self._meta.get_field(k).verbose_name.capitalize(),
                    getattr(self, k),
                )


class Listings(models.QuerySet):
    def public(self):
        return (
            self.filter(closed=False, live__isnull=False)
            .filter(
                Q(live__deadline=None) | Q(live__deadline__gte=timezone.localdate())
            )
            .select_related(
                "live", "live__experience", "live__work_mode", "live__job_type"
            )
            .prefetch_related("live__education", "live__industries")
            .order_by("-published", "-pk")
        )


class Job(models.Model):
    objects = Listings.as_manager()
    owner = models.ForeignKey(Account, models.PROTECT)
    live = models.ForeignKey(
        Version, models.PROTECT, related_name="+", blank=True, null=True
    )
    proposal = models.ForeignKey(
        Version, models.PROTECT, related_name="+", blank=True, null=True
    )
    state = models.CharField(max_length=20, default="Draft")
    reason = models.TextField(blank=True)
    closed = models.BooleanField(default=False)
    featured = models.BooleanField(default=False)
    published = models.DateTimeField(null=True)
    updated = models.DateTimeField(auto_now=True)

    @property
    def latest(self):
        return self.proposal or self.live

    @property
    def public(self):
        return self.live_id and not self.closed and not self.live.expired

    @property
    def status(self):
        if self.closed:
            return "Closed"
        if self.state == "Published" and not self.public:
            return "Expired"
        return self.state

    def publish(self):
        if not self.live_id or self.closed:
            self.published = timezone.now()
        self.live = self.proposal
        self.proposal = None
        self.closed = False
        self.state = "Published"
        self.reason = ""


class Article(models.Model):
    title = models.CharField(max_length=180)
    category = models.CharField(max_length=80)
    summary = models.TextField(max_length=500)
    cover = models.ImageField(upload_to="covers/", blank=True)
    alt = models.CharField("Image description", max_length=300, blank=True)
    body = models.TextField("Article text")
    industries = models.ManyToManyField(
        Option, limit_choices_to={"kind": "Industry"}, blank=True
    )
    published = models.BooleanField(default=False)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated"]


class Settings(models.Model):
    tagline = models.CharField(
        max_length=140, default="Find your next job in India and beyond."
    )
    contact = models.EmailField(blank=True)
    instagram = models.URLField(blank=True)
    youtube = models.URLField(blank=True)


class RecruitmentNotice(models.Model):
    class Kind(models.TextChoices):
        ADMIT = "admit-card", "Admit Card"
        RESULT = "result", "Result"
        KEY = "answer-key", "Answer Key"

    class Sector(models.TextChoices):
        PUBLIC = "government", "Government / PSU"
        PRIVATE = "private", "Private"

    kind = models.CharField("Notice type", max_length=16, choices=Kind)
    sector = models.CharField("Employer sector", max_length=16, choices=Sector)
    title = models.CharField("Exam or recruitment title", max_length=180)
    organisation = models.CharField("Organisation or recruiting board", max_length=160)
    reference = models.CharField(
        "Advertisement or reference number", max_length=100, blank=True
    )
    released = models.DateField("Release date", default=timezone.localdate)
    official_url = models.URLField(
        "Official page or PDF link",
        max_length=1500,
        help_text="Use the public link from the employer. Never paste a personal login link or an individual candidate’s document.",
    )
    instructions = models.TextField(
        "Instructions or important dates", blank=True, max_length=5000
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="notices",
        verbose_name="Related job (optional)",
        help_text="You can post a notice even if the vacancy was never listed on Social Career.",
    )
    published = models.BooleanField(default=False)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-released", "-pk"]
        indexes = [models.Index(fields=["published", "released"])]

    @property
    def action_label(self):
        return {
            self.Kind.ADMIT: "Get Admit Card",
            self.Kind.RESULT: "Check Result",
            self.Kind.KEY: "View Answer Key",
        }[self.kind]


class CMS(models.Model):
    """One configuration row, with a separate private branding draft."""

    brand = models.JSONField(default=dict)
    draft = models.JSONField(null=True, blank=True)
    contact = models.JSONField(default=dict)
    social = models.JSONField(default=dict)
    content = models.JSONField(default=dict)
    seo = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=1)


class CMSAsset(models.Model):
    image = models.FileField(upload_to="branding/")
    created = models.DateTimeField(auto_now_add=True)


class InfoPage(models.Model):
    slug = models.SlugField(unique=True)
    live = models.ForeignKey(
        "InfoRevision", on_delete=models.PROTECT, null=True, related_name="+"
    )
    draft = models.ForeignKey(
        "InfoRevision", on_delete=models.PROTECT, null=True, related_name="+"
    )
    version = models.PositiveIntegerField(default=1)


class InfoRevision(models.Model):
    page = models.ForeignKey(InfoPage, on_delete=models.CASCADE, related_name="history")
    title = models.CharField(max_length=110)
    body = models.TextField()
    author = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True)
    created = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=80)


class CMSAudit(models.Model):
    actor = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True)
    section = models.CharField(max_length=140)
    event = models.CharField(max_length=160)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
