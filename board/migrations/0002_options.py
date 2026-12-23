from django.db import migrations

choices = [
    [
        "Job Type",
        "Full-time",
        "Part-time",
        "Permanent",
        "Contractual",
        "Temporary",
        "Internship",
        "Fellowship",
        "Consultancy",
        "Freelance",
        "Volunteer",
        "Apprenticeship",
        "Walk-in Interview",
        "Other",
    ],
    [
        "Experience Level",
        "Fresher / No Experience",
        "Less than 1 year",
        "1–2 years",
        "2–3 years",
        "3–5 years",
        "5–7 years",
        "7–10 years",
        "10–15 years",
        "15+ years",
        "Any Experience",
        "Not Mentioned",
    ],
    [
        "Industry",
        "Development Sector",
        "Social Sector",
        "NGO / Non-Profit",
        "Rural Development",
        "Agriculture & Allied Sectors",
        "CSR",
        "Government / PSU",
        "Private Sector",
        "Healthcare & Public Health",
        "Education & Skill Development",
        "Research & Development",
        "Banking & Finance",
        "IT & Software",
        "Livelihood & Entrepreneurship",
        "Environment & Climate Change",
        "Microfinance & Financial Inclusion",
        "FPO / CBO / Cooperatives",
        "International Development",
        "Consulting & Advisory",
        "Human Resources",
        "Manufacturing & Engineering",
        "Sales & Marketing",
        "Media & Communication",
        "Other Industries",
    ],
    [
        "Education",
        "10th Pass",
        "12th Pass",
        "ITI",
        "Diploma",
        "Undergraduate (Pursuing)",
        "Graduate",
        "Postgraduate",
        "MSW / BSW",
        "MBA / PGDM",
        "B.Tech / M.Tech",
        "B.Sc / M.Sc Agriculture",
        "Rural Development / Rural Management",
        "Social Sciences",
        "Medical / Nursing",
        "Law",
        "CA / CS / CMA",
        "PhD",
        "Any Graduate",
        "Any Postgraduate",
        "Other",
        "Not Mentioned",
    ],
    ["Work Mode", "On-site", "Remote", "Hybrid", "Field-based"],
]


def populate(apps, schema_editor):
    Option = apps.get_model("board", "Option")
    for kind, *names in choices:
        for name in names:
            Option.objects.get_or_create(kind=kind, name=name)
    apps.get_model("board", "Settings").objects.get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("board", "0001_initial")]
    operations = [migrations.RunPython(populate, migrations.RunPython.noop)]
