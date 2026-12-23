# Social Career · MySQL setup and upgrade guide · v2.1.0

The application uses Django 5.2 and MySQL Community Server 8.4. It includes a Super Admin CMS, public job listings, recruitment notices, Career Tips, user accounts, saved jobs, recruiter submissions, manual approvals and a protected admin dashboard. This is source code for review. No website, cloud resources, credentials or real listings are included.

## Start here

- **Existing V2 on Windows** — Read [Windows upgrade and rollback](WINDOWS-UPGRADE.md) first. Use the changes ZIP. Keep the existing project, database, .env and media volumes. No new administrator is needed.
- **Using the CMS** — [Administrator handbook](CMS-GUIDE.md) covers previews, uploads, publishing and SEO.
- **Before launch** — Complete the [legal and operational checklist](LEGAL-REVIEW.md). All four information pages start as private drafts.
- **Source and testing** — [Release notes](RELEASE.md) lists files, migration details, tests and GitHub steps.

## New installation

Install Docker Engine with Docker Compose v2 and Python 3. Extract the ZIP. Open a terminal in the inner `social-career` folder containing `compose.yaml` and `manage.py`. Make sure Docker is running. On Windows, use Docker Desktop with Linux containers and replace python3 with py.

Run these commands in order. The first command creates a private .env file with random passwords. Keep it safe. Starting MySQL with an existing volume uses the original passwords even if .env changes.

```sh
python3 init_env.py
docker compose build web
docker compose up -d --wait db
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py createsuperuser
docker compose up -d web
```

Enter your own admin email and password at the prompts. The password stays hidden. No default admin account exists.

Open http://127.0.0.1:8000/ and sign in. The administrator can open http://127.0.0.1:8000/admin/ directly. Public registration only offers job seeker and recruiter roles.

Run `docker compose stop` to stop the app and `docker compose up -d` to start it again. Keep the same folder and Compose project name. The database and article images are stored in separate named volumes. Removing those volumes will delete your data.

## Publish an admit card, result or answer key

1. Sign in as the Super Admin. Select **Dashboard → Admit Cards & Results → Add notice**. On mobile, expand **Super Admin menu**. The local management page is http://127.0.0.1:8000/admin/notices/ .
2. Select **Admit Card**, **Result** or **Answer Key** and choose **Government / PSU** or **Private**. Use separate notices for different stages of the same recruitment.
3. Enter the exam or recruitment title, organisation, release date and official page or PDF link. Check the link in a private browser window. Use a public employer link. Never include a candidate’s private document, session link, roll number or password.
4. Add a reference number, instructions or related vacancy if useful. A notice can stand alone. Linking an open vacancy shows the notice on its job page. Notices stay available when the vacancy closes or expires.
5. **Save draft** keeps a completed notice private. **Publish notice** makes it public immediately. The release date controls the displayed date and ordering, with the latest first. It does not schedule publication. To withdraw a published notice, choose **Edit → Save draft**. Deleting is permanent.
6. In a private browser window visit **Jobs → Admit Cards & Results** at http://127.0.0.1:8000/jobs/notices/ . Search by title, organisation or reference, and filter by type or sector. Six notices appear per page. Check the official link and **Copy Link**. The copied link opens the Social Career notice.

Visitors can browse without an account. Candidate sign-in and individual result lookup happen on the official site. Only the Super Admin manages notices. New notices are entered manually. The package includes no sample notices or automatic feeds.

## Review workflow

1. In a private window, choose Get Started and register a recruiter using fictional details. Submit a job with at least one industry and an application method.
2. In the administrator window, use Pending Approval or the recruiter account page to review it. Approve and confirm that the vacancy appears publicly.
3. Edit the post as the recruiter. The approved version remains public until a new version is approved, closed or expired. Check rejection reasons and resubmission.
4. Register a job seeker separately. Check bookmarks, profile and password changes. Reading and applying are public.
5. In the admin sidebar choose Career Tips, then Write Article. Upload a JPG, PNG or WebP up to 5 MB. Confirm drafts and their images are private. Publish the article and check the thumbnail.
6. Restart and check saved changes. The database starts with 73 filter options, site settings and no fictional posts. Homepage counters use published records.

## Planning for Oracle Cloud

MySQL Community Edition has no licence fee. This configuration runs the database and application together on a single VM. Check the console for an Always Free eligible shape, remaining resources, storage and actual estimated charges before creating anything. Aim for at least 2 GB RAM for an initial test. Confirm compatibility with the selected VM architecture. The review build was tested on Linux x86-64. Trial credits can expire.

Keep MySQL private. Compose publishes no database port. The web service is bound only to loopback. For a private review on an existing VM, install Docker with Compose and Python 3 there and run the setup on the VM. On your own computer, replace the key path, SSH username and public IP in the example below. Keep the SSH window open, then visit http://127.0.0.1:8000/ in your computer’s browser.

```sh
ssh -i /path/to/private-key -N -L 8000:127.0.0.1:8000 ubuntu@YOUR_VM_PUBLIC_IP
```

Use the SSH username assigned by the VM image. Do not expose the local review settings to public traffic.

Before a public launch, configure HTTPS on a host reverse proxy, set SC_LOCAL=0, list the actual domains in SC_HOSTS separated by commas, and set SC_TRUST_PROXY=1 only if the proxy overwrites X-Forwarded-Proto and direct access is prevented. Keep SC_SECRET and MySQL credentials private. Apply the changes by recreating the web container. Only HTTP and HTTPS should be public. Restrict SSH to trusted sources. Static files are served by WhiteNoise. Uploaded covers must stay private behind the publication check.

Run Django's deployment checks, review rate limiting at the proxy, test backup restoration and administrator recovery, set data retention and contact policies, review privacy and terms, and verify live application links. Email verification, notifications and self-service password reset are disabled. Administrators can use manage.py changepassword. This build uses simpler server-rendered forms than the HTML design reference.

## Backups and tests

Keep private backups of the MySQL database, the covers volume and .env, encrypted and separate from the VM. A database-only backup does not include covers. Windows users should follow WINDOWS-UPGRADE.md. In a maintenance window with writes stopped, on Linux use these commands from the project directory, saving outside it.

```sh
umask 077
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF -u social socialcareer' > ../socialcareer.sql
docker compose exec -T web tar -C /app/uploads -czf - . > ../socialcareer-covers.tar.gz
```

For tests use a separate local Compose project, never a live database. The normal application user has access only to socialcareer. In the disposable project grant it access to the isolated Django test database, then run the tests.

```sh
docker compose -p sc_tests up -d --wait db
docker compose -p sc_tests exec -T db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root -e "GRANT ALL PRIVILEGES ON test_socialcareer.* TO social"'
docker compose -p sc_tests run --rm --build web python manage.py test
docker compose -p sc_tests stop
```
