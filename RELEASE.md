# Social Career 2.1.0 | CMS release and GitHub handover

This release builds on the 50-file Social Career V2 package with the updated footer. The full ZIP contains 66 files in one social-career folder. The changes ZIP contains 35 files with board and config directly at its root. Applying that ZIP over the original, reviewed or footer V2 source produces the same 66 files. No existing source file is deleted.

## Migration notes

- Keep 0001_initial, 0002_options and 0003_recruitmentnotice unchanged.
- **0004_cms** adds board_cms, board_cmsasset, board_infopage, board_inforevision and board_cmsaudit. The application stores configuration, validated asset references, page slots, revisions and administrative events. The existing account is used to attribute actions.
- **0005_seed_cms** copies the old tagline and contact email plus the previous YouTube and Instagram settings. Contact display starts off. Four information pages start as drafts. No existing business records are replaced. Template-only URLs do not transfer. Subsequent website settings are managed by the CMS. The original settings row remains for compatibility with V2.
- Uploaded files remain in the original Compose covers volume at /app/uploads. Article images stay under covers/ and site images under branding/. Existing article publication checks remain in force. There is no public file directory. Back up both data and media.
- No reverse seed operation is provided. See WINDOWS-UPGRADE.md for the previous-image fallback and separate, data-preserving recovery plan. Never assume a code rollback reverses MySQL DDL or recovers later changes.

## Verification

**Automated Django checks on Linux.** Django 5.2.20 with the existing pinned requirements and a temporary MySQL Community 8.4.13 Docker service. 23 tests passed, comprising 10 previous workflows and 13 CMS tests. System checks and migration-drift checks passed. Coverage includes registration, recruiter submission and version approvals, permissions, saved jobs, article covers, notice filters, CSRF, CMS menus, colours, logo and favicon validation, draft isolation, reset and removal, escaped content, stale saves, contact visibility, social domains, revision restore, withdrawal, metadata, robots and sitemap publication rules.

**Automated upgrade exercise.** A separate V2 database was populated with fictional Super Admin, recruiter and job seeker accounts, a role, bookmark, article with cover, settings and a linked result. The two new migrations applied. Deterministic before/after checks of all 13 existing board tables and the cover bytes matched. A test SQL dump was also restored into an isolated MySQL schema. No real user database was accessed.

**Package isolation checks.** Git included all 66 source and documentation files. An offline Docker COPY probe included exactly the 56 required application files. Both checks excluded 65 synthetic private and unnecessary files. No GitHub operation was performed.

**Automated browser checks.** Headless Chromium checked seven public screens and ten administration or preview screens for horizontal overflow at 320, 390, 768, 1024 and 1366 pixels. A separate 375-pixel session exercised private image previews, publishing, banner switching, social settings, contact hours, homepage copy, SEO, formatting controls, publishing, restoration and withdrawal.

**Visual inspection and limits.** Desktop and mobile screenshots were inspected separately. The browser exercises used automation. There was no hands-on test on a physical phone or the owner's Windows PC. The database ran in Docker and Python ran in an isolated Linux environment. The Compose configuration and Docker build context were checked. A full Windows web-image rebuild, actual Docker Desktop volume recreation, public deployment, penetration test and independent legal sign-off are outside these results.

## GitHub workflow after local acceptance

Use a fresh clone of the existing social_career_2026 repository in a separate private working folder. Preserve all history. Keep the operating project, its .env, backups and both ZIPs outside the clone. Do not reinitialise the repository. Check the owner, visibility, active branch and automated workflows before any push. These instructions assume Git for Windows and a standard HTTPS clone URL copied from GitHub.

```powershell
$Address = Read-Host 'HTTPS clone URL for the existing repository'
git clone -- $Address social-career-review
Set-Location social-career-review
git remote -v
git status --short --branch
git branch -a
git ls-files
```

Stop on errors. If history exists, start from the current clean default branch and run `git switch -c feature/super-admin-cms`. An entirely empty repository needs its first commit on its initial branch before a pull request can be opened.

- If this is the first import, expand the full ZIP outside the checkout. Copy the clean social-career folder into the clone only if no app is already present. Keep existing root README, licence, .github and other files. Check for 66 source files in the added folder.
- If V2 is present, compare in place and apply the changes ZIP to its actual application directory on your branch. Preserve custom edits and merge ignore rules where necessary. Review any existing tracked secrets separately. With the app at repository root, scope commands to the release paths listed below.
- Run the tests and review changes. The following example assumes a social-career subfolder and a clean clone. Inspect the staged files before any commit.

```powershell
git status --short --ignored
git add -- social-career/
git diff --cached --name-status
git diff --cached --check
git ls-files -ci --exclude-standard
git diff --cached
```

Stop on secrets, unrelated changes or unexpected ignored tracked files. Ignore rules cannot protect credentials pasted into source or remove them from history. Use repository secret scanning and push protection when available. Never force-add ignored files or force-push.

Only after explicit approval, commit the reviewed change, push the review branch and open a pull request into the actual default branch. For an empty repository first publish the approved initial branch. Test the accepted commit and check existing tags before creating the recommended annotated release tag **v2.1.0**. Do not move an existing tag. Future changes start from an updated default branch using a new feature branch, tests and review. Preserve existing migrations. Include new source paths in .gitignore and runtime paths in .dockerignore. Standard numbered Django migrations are already covered.

## Exact changes compared with footer V2

| Path | Change |
| --- | --- |
| `.dockerignore` | Updated |
| `.gitignore` | Updated |
| `CMS-GUIDE.md` | New |
| `LEGAL-REVIEW.md` | New |
| `README.md` | Updated |
| `RELEASE.md` | New |
| `WINDOWS-UPGRADE.md` | New |
| `board/cms.py` | New |
| `board/cms_forms.py` | New |
| `board/cms_public.py` | New |
| `board/forms.py` | Updated |
| `board/migrations/0004_cms.py` | New |
| `board/migrations/0005_seed_cms.py` | New |
| `board/models.py` | Updated |
| `board/notices.py` | Updated |
| `board/static/site.css` | Updated |
| `board/static/site.js` | Updated |
| `board/templates/base.html` | Updated |
| `board/templates/cms.html` | New |
| `board/templates/cms_log.html` | New |
| `board/templates/cms_page.html` | New |
| `board/templates/cms_pages.html` | New |
| `board/templates/contacts.html` | New |
| `board/templates/form.html` | Updated |
| `board/templates/information.html` | New |
| `board/templates/job_tabs.html` | Updated |
| `board/templates/manage.html` | Updated |
| `board/templates/notice_list.html` | Updated |
| `board/templates/notices.html` | Updated |
| `board/templates/public.html` | Updated |
| `board/templates/recruit.html` | Updated |
| `board/test_cms.py` | New |
| `board/views.py` | Updated |
| `config/settings.py` | Updated |
| `config/urls.py` | Updated |

The Dockerfile, compose.yaml, dependency pins, authentication model, existing migration files and volume names remain unchanged. The improved allowlists are extended for the CMS. A site with local edits needs a comparison before applying these files.
