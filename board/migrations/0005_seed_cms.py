"""Seed private drafts. Never publish a statement on the operator's behalf."""

from django.db import migrations

PAGES = {
    "about": (
        "About Us",
        """Social Career helps people explore jobs and career information in India and beyond. We focus on social development, rural livelihoods, agriculture, CSR and research, alongside opportunities in other industries.

## Our purpose
It can take time to find a vacancy, work out who can apply and check the closing date. We bring those details together and point readers to the organisation responsible for recruitment.

## Our mission
Make job information easy to understand and help employers reach people interested in their work.

## Our vision
We want people across cities, towns and rural communities to find relevant opportunities and make informed career choices.

## For job seekers
- Search openings by keyword and filter by industry, job type and experience.
- Save vacancies to return to later with a free account.
- Check qualifications, dates and application instructions before applying directly with the employer.

## For recruiters
Employers and recruitment agencies can submit vacancies for review and manage their postings. Please keep requirements and application details accurate and up to date.

## Career information and recruitment updates
Career Tips provides practical guidance. Our recruitment notices link to official admit cards, answer keys and results. Always check the latest announcement from the recruiting organisation.

## Get in touch
For questions or corrections, use the published contact details. Include the relevant page link so we can find it.""",
    ),
    "contact": (
        "Contact Us",
        """For a question about Social Career, a listing correction or an account request, use the contact options on this page. Include the relevant job title or page link and a short description.

## Recruitment enquiries
Contact the recruiting organisation directly for application status, exam access or selection decisions.

## Protect your information
Never send passwords, one-time codes, full identity documents or payment details with an enquiry.""",
    ),
    "privacy": (
        "Privacy Policy",
        """This notice explains how Social Career uses personal information when you browse the website, register, save jobs or post an opportunity. You can browse public vacancies, Career Tips and recruitment notices without an account.

## Information we use and why
- Account information includes your name, email address and a password hash. We use it to create your account, sign you in and manage access.
- When you save a job, we connect the job to your account so you can find it later.
- Recruiter profiles include an organisation, job title, mobile number and optional website. We use these details to administer recruiter accounts and review submissions.
- Job submissions may include names, application email addresses, phone numbers, venues and links. We use them to review, manage and display vacancies. Submit only information you are authorised to publish.
- Administrators can add article covers, website images, recruitment notices and editorial content. Published images and text can be viewed and copied by visitors.
- We use session cookies to keep you signed in and security tokens to check form requests. Blocking cookies can affect these functions. Server logs may include IP addresses, page addresses and request times. We use request information to operate the service and limit repeated sign-in attempts.
- If you contact us, we use the contact details and information you provide to handle the enquiry. Please share only what we need to respond.

## Who can see information
Authorised administrators can manage accounts, review postings and see administrative records. Public postings and published contact details may appear in search engines. The website does not display a public list of your saved jobs.

## Applying for a job
Applications may take place on another website, by email, by phone or in person. The employer or external service handles information you send to it under its own practices. For results and admit cards, enter candidate details only on the official portal. Social media links also lead to outside services.

## Keeping information
Account records, saved jobs, previous submissions, administrative history and backup copies can persist after an item disappears from public view. Contact us for information about the records we hold or to request erasure. Some information may need to be kept to meet legal obligations.

## Your choices and rights
You can update profile information and remove saved jobs. Through the published privacy contact you can ask for a summary of personal data and processing, request access, correction, completion, updating or erasure, or raise a grievance. Where processing relies on consent you can withdraw it. This may affect services that need the data. Where applicable you may nominate someone to exercise your rights if you die or become incapacitated.

We may need to verify your identity before acting. Use the contact information below for a complaint. Where applicable, after using the grievance process you may approach the Data Protection Board of India.

## Young visitors
If you are under 18, ask a parent or lawful guardian for help. Do not create an account or submit personal information until the required permission and verification process is available.

## Privacy enquiries
Use the contact details below and identify your request as a privacy enquiry. Never send your password or a one-time code.""",
    ),
    "terms": (
        "Terms of Service",
        """Social Career provides job listings, career information and links to recruitment notices. Read these terms before using an account or submitting content.

## Using the service
Browse opportunities and check original announcements. Career guidance is general information. A listing or its review does not guarantee a vacancy, interview, exam outcome, salary or appointment. The recruiting organisation makes hiring decisions.

## Your account
Provide accurate details, keep your credentials private and contact us if you suspect misuse. Use only an account you are authorised to operate. If you are under 18, do not register until any required parental permission and age checks are in place.

## Posting a vacancy
- Post only for organisations you are authorised to represent.
- Give accurate duties, requirements, closing dates and application instructions. Correct or close outdated vacancies promptly.
- Do not submit fraudulent, misleading, unlawful or discriminatory material, impersonate others or ask applicants for passwords or one-time codes.
- Use only text, logos, images and personal contact details you have permission to publish.

You allow us to store, review, format and display your submissions to operate the service. Administrators may reject submissions, remove inappropriate material or restrict accounts in response to misuse. A previous approved version may remain visible while changes are reviewed.

## Applying and checking results
Use official links and check the latest employer instructions. Be cautious about requests for money or sensitive documents. Check any official exam fee with the recruiting authority. External websites, email services and social platforms have their own terms and privacy practices.

## Responsible use
Do not try to access another account, disrupt the service, distribute harmful files or collect personal information without authority. Respect the rights of content owners.

## Corrections and complaints
Use the published contact details to report an inaccurate listing, suspected fraud, a rights concern or an account issue. Include a page link and the reason for your concern. Do not send confidential documents unless a suitable process has been arranged.

## Changes
Check the date on this page for updates. These terms do not take away rights that applicable law gives you.""",
    ),
}


def seed(apps, schema_editor):
    alias = schema_editor.connection.alias

    def rows(name):
        return apps.get_model("board", name).objects.using(alias)

    old = rows("Settings").get(pk=1)
    rows("CMS").get_or_create(
        pk=1,
        defaults={
            "brand": {"tagline": old.tagline},
            "contact": {"email": old.contact},
            "social": {
                "youtube": old.youtube,
                "instagram": old.instagram,
                "show_youtube": True,
                "show_instagram": True,
            },
        },
    )
    for slug, (title, body) in PAGES.items():
        page, created = rows("InfoPage").get_or_create(slug=slug)
        if created:
            page.draft = rows("InfoRevision").create(
                page=page, title=title, body=body, action="Initial draft"
            )
            page.save(using=alias)


class Migration(migrations.Migration):
    dependencies = [("board", "0004_cms")]
    operations = [migrations.RunPython(seed)]
