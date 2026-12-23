import re
import uuid
from io import BytesIO

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from .models import Account, Article, Option, Version


class EmailLogin(AuthenticationForm):
    username = forms.EmailField(label="Email")

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class Signup(BaseUserCreationForm):
    class Meta:
        model = Account
        fields = ["full_name", "email"]

    def clean_email(self):
        return self.cleaned_data["email"].lower()


class OrgDetails:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for k in ("organisation", "mobile", "designation"):
            self.fields[k].required = True

    def clean_mobile(self):
        value = re.sub(r"[ ()-]", "", self.cleaned_data["mobile"])
        if not re.fullmatch(r"\+?[0-9]{7,15}", value):
            raise forms.ValidationError("Enter a valid mobile number.")
        return value


org_fields = ["organisation", "designation", "mobile", "website"]


class RecruiterSignup(OrgDetails, Signup):
    class Meta(Signup.Meta):
        fields = Signup.Meta.fields + org_fields


class RecruiterProfile(OrgDetails, forms.ModelForm):
    class Meta:
        model = Account
        fields = ["full_name"] + org_fields


class Posting(forms.ModelForm):
    class Meta:
        model = Version
        exclude = ["created"]
        widgets = {
            "industries": forms.CheckboxSelectMultiple,
            "education": forms.CheckboxSelectMultiple,
            "deadline": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def clean(self):
        d = super().clean()
        if not any(
            d.get(k)
            for k in (
                "application_email",
                "instructions",
                "notification",
                "apply_link",
                "walk_in",
                "postal_address",
                "whatsapp",
            )
        ):
            self.add_error(
                "instructions",
                "Provide application instructions, an application method or an official notice.",
            )
        if d.get("subject") and not d.get("application_email"):
            self.add_error(
                "application_email", "Enter the recipient or clear the subject."
            )
        for k in ("official_website", "apply_link", "notification"):
            if d.get(k) and not d[k].lower().startswith(("https://", "http://")):
                self.add_error(k, "Use an HTTP or HTTPS link.")
        if (
            d.get("education")
            and len(d["education"]) > 1
            and any(x.name == "Not Mentioned" for x in d["education"])
        ):
            self.add_error("education", "Choose qualifications or Not Mentioned.")
        return d


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        exclude = ["published", "updated"]
        widgets = {
            "industries": forms.CheckboxSelectMultiple,
            "summary": forms.Textarea(attrs={"rows": 3}),
            "cover": forms.FileInput(
                attrs={"accept": "image/png,image/jpeg,image/webp"}
            ),
        }

    remove_cover = forms.BooleanField(required=False, label="Remove existing cover")

    def clean_cover(self):
        f = self.files.get("cover")
        if not f:
            return self.cleaned_data.get("cover")
        if (
            f.size > 5242880
            or f.image.format not in ("PNG", "JPEG", "WEBP")
            or f.image.width * f.image.height > 20000000
        ):
            raise forms.ValidationError(
                "Choose a JPG, PNG or WebP up to 5 MB and 20 megapixels."
            )
        try:
            f.seek(0)
            image = ImageOps.exif_transpose(Image.open(f))
            image.thumbnail((1600, 1200))
            buf = BytesIO()
            image.convert("RGB").save(buf, format="WEBP", quality=86)
            return ContentFile(buf.getvalue(), name=uuid.uuid4().hex + ".webp")
        except (OSError, ValueError) as exc:
            raise forms.ValidationError(
                "The uploaded image could not be read."
            ) from exc

    def clean(self):
        d = super().clean()
        if d.get("remove_cover") and "cover" not in self.files:
            d["cover"] = False
        return d


OptionForm = forms.modelform_factory(Option, fields=["kind", "name"])
NameForm = forms.modelform_factory(Account, fields=["full_name"])
NotesForm = forms.modelform_factory(Account, fields=["internal_notes"])
