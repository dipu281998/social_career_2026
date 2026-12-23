from django.contrib.auth import views as auth
from django.contrib.auth.decorators import login_required
from django.urls import path

from board import cms, cms_public as web, notices, views as v
from board.forms import EmailLogin

urlpatterns = [
    path("jobs/notices/", notices.listing, name="notices"),
    path("jobs/notices/<int:pk>/", notices.detail, name="notice"),
    path("admin/notices/", notices.manage, name="manage-notices"),
    path("admin/notices/new/", notices.edit, name="new-notice"),
    path("admin/notices/<int:pk>/", notices.edit, name="edit-notice"),
    path("admin/notices/<int:pk>/delete/", notices.remove, name="delete-notice"),
    path("", v.public, name="home"),
    path("jobs/", v.public, {"area": "jobs"}, name="jobs"),
    path("jobs/<int:pk>/", v.vacancy, name="vacancy"),
    path("jobs/<int:pk>/save/", v.bookmark, name="bookmark"),
    path("saved/", login_required(v.public), {"area": "saved"}, name="saved"),
    path("career-tips/", v.public, {"area": "tips"}, name="tips"),
    path("career-tips/<int:pk>/", v.story, name="story"),
    path("cover/<int:pk>/", v.cover, name="cover"),
    path("register/", v.signup, name="signup"),
    path(
        "register/recruiter/", v.signup, {"recruiter": True}, name="register-recruiter"
    ),
    path(
        "login/",
        v.limited(
            auth.LoginView.as_view(
                template_name="form.html",
                authentication_form=EmailLogin,
                extra_context={"title": "Login", "button": "Log in", "signin": True},
            )
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("account/", v.account, name="account"),
    path("profile/", v.profile, name="profile"),
    path(
        "password/",
        v.limited(
            auth.PasswordChangeView.as_view(
                template_name="form.html",
                success_url="/account/",
                extra_context={"title": "Change Password", "button": "Update Password"},
            )
        ),
        name="password",
    ),
    path("dashboard/", v.desk, name="desk"),
    path("admin/", v.restricted(admin=True)(v.desk), name="admin"),
    path("recruiter/", v.desk, name="recruiter"),
    path("dashboard/new/", v.edit_job, name="new"),
    path("dashboard/<int:pk>/edit/", v.edit_job, name="edit"),
    path("dashboard/<int:pk>/review/", v.review, name="review"),
    path("dashboard/<int:pk>/action/", v.action, name="action"),
    path("admin/accounts/", v.people, name="people"),
    path("admin/accounts/<int:person>/", v.desk, name="member"),
    path("admin/accounts/<int:person>/update/", v.member_update, name="member_update"),
    path("admin/articles/", v.articles, name="articles"),
    path("admin/articles/new/", v.editor, {"kind": "article"}, name="write"),
    path("admin/articles/<int:pk>/", v.editor, {"kind": "article"}, name="article"),
    path("admin/settings/", cms.edit, {"area": "settings"}, name="settings"),
    path("admin/branding/", cms.edit, {"area": "brand"}, name="branding"),
    path("admin/branding/preview/", cms.preview, name="brand-preview"),
    path("admin/social/", cms.edit, {"area": "social"}, name="social"),
    path(
        "admin/content/<slug:key>/", cms.edit, {"area": "content"}, name="cms-content"
    ),
    path("admin/seo/<slug:key>/", cms.edit, {"area": "seo"}, name="cms-seo"),
    path("admin/pages/", cms.pages, name="cms-pages"),
    path("admin/pages/<slug:slug>/", cms.page_editor, name="page-editor"),
    path("admin/pages/<slug:slug>/preview/<int:pk>/", cms.revision, name="revision"),
    path("admin/activity/", cms.audit, name="cms-log"),
    path("pages/<slug:slug>/", web.info, name="info"),
    path("branding/<int:pk>/", web.image, name="cms-image"),
    path("robots.txt", web.robots, name="robots"),
    path("sitemap.xml", web.sitemap, name="sitemap"),
    path("admin/options/", v.options, name="options"),
    path("admin/options/new/", v.editor, {"kind": "option"}, name="option_new"),
    path("admin/options/<int:pk>/", v.editor, {"kind": "option"}, name="option"),
]
