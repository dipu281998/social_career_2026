# Social Career | Super Admin handbook

Sign in with the existing Super Admin account. Choose Dashboard. On small screens tap **Super Admin menu** to expand it. All times shown in page history use India time. Recruiters and job seekers cannot use the website management screens.

## Start with Website Settings

Confirm the name, tagline and copyright. Leave the copyright field blank for the current year and website name or type a custom line containing `{year}`. A footer description and public announcement are optional. The announcement displays a message only. Login and public access stay available.

The previous contact email is copied into the private form. Verify it before enabling **Show verified contact details**. Add only information you are authorised to publish. Leave unused fields blank or tick **Hide** for an individual field. Phone numbers may contain spaces, parentheses or hyphens. Use the international + prefix for WhatsApp. Office hours and address are optional. These details appear in the footer and on published information pages. They are separate from a vacancy's application details.

Settings, Social Media, Website Content and SEO changes take effect when saved. Changing the shared name, tagline or copyright in Website Settings also updates those fields in a pending branding draft. If someone else saves a change first, reload and recheck your edits before trying again.

## Branding & Appearance

1. Choose a name, short description and two colours. Indigo and Violet are the original combination.
2. Upload images only where needed. The desktop logo replaces the header name and icon. Use a complete wordmark. An optional mobile logo is used up to 730 px. If there is only one logo both sizes use it.
3. Add one or two decorative homepage photos. Two photos enable a manual Change banner button. Put important words in the heading, not in the image. The recruiter photo and social sharing image are optional.
4. **Save & preview** opens a private homepage with the saved draft. Use the link above it to return. Other public pages still show the live version. Check the name, phone layout and image contrast.
5. **Publish branding** applies the form. To replace a picture choose a new file. Tick Remove to stop using it. **Discard draft** leaves the current site unchanged. **Preview default branding** replaces the private draft. Publish it to restore the original branding. This does not reset page content, contact details, jobs or user accounts.

Use a single-frame PNG, JPEG or WebP up to 4 MiB and 8 million pixels. Neither side can exceed 5000 pixels. Desktop logo maximum 1800 × 600, mobile maximum 1000 × 600, square favicon 32–512 px. A sharing card of 1200 × 630 works well. Images are decoded, re-encoded, stripped of metadata and stored under generated names. Favicon output is PNG and other images use WebP. SVG, animation and arbitrary files are rejected. Export vector artwork as PNG first. Large images can be resized. Optimise images before upload. Browsers may cache an older favicon.

The existing covers volume holds both covers and branding in different folders. Removed, replaced or abandoned image files can remain on disk. The public route checks current publication before serving them. Do not expose the volume as a public media folder. Plan supervised cleanup and retention with backups. Administrators can inspect stored assets. Never upload personal documents.

## Website Content

Select Homepage, Jobs, Career Tips, Admit Cards & Results, Recruiter introduction, or Navigation & buttons. Use plain text. Clearing a field restores its default or hides optional text. The homepage subheading takes priority over the tagline. Use a line break in the main heading for two lines. The homepage form links to Branding for banner uploads. Keep navigation labels short and review the mobile layout. The editor cannot change system errors, permissions, authentication or database settings.

## Social Media

Use an official HTTPS link, tick Show and choose **Save changes**. The preview link opens a new tab. Check the destination before saving. Supported domains include YouTube and youtu.be, Instagram, WhatsApp and wa.me, Telegram and t.me. A checked icon with no valid address is inactive. Untick Show to hide it. A legacy address outside the supported domains must be updated or cleared. Private invitation links become public if published. Social URLs entered directly into an older local template must be re-entered here.

## Legal & Information Pages

There are four fixed page slots. Open one, replace the draft as needed, and save or preview. The first approved publication creates its public page. Review all starter content. **About Us**, **Contact Us**, **Privacy Policy** and **Terms of Service** are private until separately approved.

- Select words and press Heading or Bullet list. Use Paragraph for ordinary text. Insert link asks for a label and a full HTTPS URL. Raw HTML is escaped. Without JavaScript, start a heading with `## `, each list item with `- `, use blank lines to separate paragraphs, and use `[label](HTTPS address)` for links. Encode literal parentheses in URLs.
- **Save & preview** saves a private revision. The current live version stays unchanged. Verify the contact details on the page.
- Tick approval only after review and click **Publish page**. The page gets a last-updated date, a Resources link and a sitemap entry. Resources appears when at least one page is live. Public routes use /pages/about/, /pages/contact/, /pages/privacy/ and /pages/terms/.
- Use **Unpublish page** to withdraw a page. Revision history lets you preview or copy an earlier version to a new private draft. Publish separately to replace the live version.
- **Change history** records who saved website settings, assets, copy, SEO or page revisions and when. Only the four editorial pages have complete text revisions. Keep backups of the other settings. This log is stored in MySQL and is not an immutable compliance archive.

## SEO Settings

Use the page selector for the four main screens and four information pages. To change an individual published job, article or recruitment notice, view the public detail page as Super Admin and choose **Edit SEO**. Blank values generate titles and descriptions. Sharing images use the specific SEO upload, then the published article cover where available, then the default sharing image or first banner.

Leave the canonical URL blank on Windows. Address generation follows the current allowed host. An override must be a clean HTTPS address on that host. Recheck metadata after any host change. Search and filtered URLs are marked noindex. Private pages are access-controlled. /sitemap.xml lists eligible public URLs, and /robots.txt points to it. Search engines and social platforms may cache old content.

## Contact enquiries

V2 has no contact submission form. Start with a monitored public contact channel. A future form is useful only if someone will handle it. Define responsibility, response times, privacy notice, lawful purpose, retention and deletion. Require server-side validation, CSRF controls, rate limiting, spam checks and an access-controlled queue. Avoid attachments initially. Plan secure notifications before enabling email delivery.
