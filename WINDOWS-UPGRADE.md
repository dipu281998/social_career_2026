# Social Career 2.1 | Windows upgrade from a running V2

Keep this guide open. Use the **changes ZIP** for D:\SocialCareer. Keep the full source ZIP separately. These instructions assume Docker Desktop with Linux containers, Compose v2, the original V2 service names `web` and `db`, and the original project in `D:\SocialCareer`. If you originally launched Compose with a custom project name or extra configuration, keep using the same options. Do not proceed if the existing containers are missing or the volumes differ.

Use one PowerShell window for all steps. Copy one block at a time. Stop if any command fails or you see an error. The Windows commands were reviewed for Windows PowerShell 5.1 and newer. They were not executed on your machine.

## 1. Check the project

Save `social-career-2.1-changes.zip` in Downloads. Do not extract it over your running website. Close other editing sessions and pause all sign-ups, content edits and other writes until verification is complete. This guide assumes the site is private on your own computer. Use a private, access-controlled backup location on D: with enough space. Keep an additional encrypted backup on separate storage, especially if Docker data is on the same drive.

```powershell
$ErrorActionPreference = 'Stop'
$Project = 'D:\SocialCareer'
$Zip = Join-Path $HOME 'Downloads\social-career-2.1-changes.zip'
$Backup = 'D:\SocialCareer-private-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$Stage = Join-Path $Backup 'incoming'
Set-Location -LiteralPath $Project
if (!(Test-Path '.\compose.yaml') -or !(Test-Path '.\.env')) { throw 'Check the project folder.' }
if (!(Test-Path -LiteralPath $Zip)) { throw 'Check the ZIP path.' }
docker compose config -q
if ($LASTEXITCODE) { throw 'Compose configuration error.' }
docker compose ps
docker compose exec -T web python manage.py showmigrations board
Get-FileHash -LiteralPath $Zip -Algorithm SHA256
```

Confirm both existing services are running, your local website still shows your own data and the first three migrations are checked. Compare the archive hash with `SHA256SUMS.txt` from the same release. Never share the contents of .env, a full expanded Compose configuration or your database backup.

## 2. Save your previous files and data

The next block checks the incoming files against the expected update list. It also checks the files about to be replaced against the original downloadable V2 variants. A mismatch can be caused by your own edits or even different line endings. If it stops, keep your existing work and compare it before merging. In particular, record any social URLs you manually edited in base.html and enter them through Social Media after the upgrade.

```powershell
New-Item -ItemType Directory -Path $Backup | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Stage
$Expected = @(
    '.dockerignore'
    '.gitignore'
    'CMS-GUIDE.md'
    'LEGAL-REVIEW.md'
    'README.md'
    'RELEASE.md'
    'WINDOWS-UPGRADE.md'
    'board\cms.py'
    'board\cms_forms.py'
    'board\cms_public.py'
    'board\forms.py'
    'board\migrations\0004_cms.py'
    'board\migrations\0005_seed_cms.py'
    'board\models.py'
    'board\notices.py'
    'board\static\site.css'
    'board\static\site.js'
    'board\templates\base.html'
    'board\templates\cms.html'
    'board\templates\cms_log.html'
    'board\templates\cms_page.html'
    'board\templates\cms_pages.html'
    'board\templates\contacts.html'
    'board\templates\form.html'
    'board\templates\information.html'
    'board\templates\job_tabs.html'
    'board\templates\manage.html'
    'board\templates\notice_list.html'
    'board\templates\notices.html'
    'board\templates\public.html'
    'board\templates\recruit.html'
    'board\test_cms.py'
    'board\views.py'
    'config\settings.py'
    'config\urls.py'
)
$Prior = @{
    '.dockerignore' = @('61e11067374b9b39d53a252da23f545d6905d48817940609669f5796bdbbad00', '85ae2d64afd11ec20d4ca26055c421badf7e98d1d5f5332bd7c634cd2651c97d')
    '.gitignore' = @('2a10994e4b03a874a062c276a7db46ab033b36bc0380d1dbaa0505f8f72c58a0', '3243a67bf30451443b3f367d638507b1a7098cdbbed532f6dd67b4026a7c4836')
    'README.md' = @('25b915b2f7beef9fe5368b33e884a541db0bc354b3719bfa685ba5e844950d3b')
    'board\forms.py' = @('e1e105ab3a886c07e9ab8885bf0e143684de0df6700631e430d879e0d9f97b6f')
    'board\models.py' = @('6736c90d727a970b3afd92be5cbd0450362abf5ee05fde0a841ee65bcfe6ae35')
    'board\notices.py' = @('648f2eb8ebb50cdc3371441cb320bcb46dbc784a416d970f07808fa497e75d37')
    'board\static\site.css' = @('0c54c274183a64eb36aabe43326b2ae803bad94c409dbb7303ac9e22694f493a', '5c6cdddc4295c36eb4c0a3a23539dc0d346d41aef85952845a47f68964360b15')
    'board\static\site.js' = @('a7eb95d7db1225407248d003da73f6e89254abfb0a21dca8e583781df66ad66b')
    'board\templates\base.html' = @('654db00ba94ce7afce9980d2729decf92fd1a3afa37a54a7b3876e3366b6f9c9', 'b9c41c5a3b1f7ab18fd1aa50fd4d19590fefcd5561ab3ef67cc95d2c09140161')
    'board\templates\form.html' = @('5f27cc1e48ef28b5b121f8af108ac96df1f8b11eeeb305ccacd1f4c99d54645b')
    'board\templates\job_tabs.html' = @('38a30148bf6e4718dc189257f1538e9341141d8de1628f0d0af3660cee04c2d1')
    'board\templates\manage.html' = @('b0a02383b9a6a20457e9f2bf74d980fffa5ca878b3c7ded4501966b41a42d99d')
    'board\templates\notice_list.html' = @('ae99f043cb52c0c30ba46eb84a1590f27f877b947a18e46f061cc6f6f1b7c1e2')
    'board\templates\notices.html' = @('774fce33a394d1f1861264e682dbe9c87fcbc36b2908e807ff3eb576f5fa504f')
    'board\templates\public.html' = @('7d74c37661d15da009fea2502f507170eb7a5718e8449d9e131c179a2756c055')
    'board\templates\recruit.html' = @('8b50212dbf4ac570faa24499279db8066bfd64692f69b03d9c539e752b7e21b9')
    'board\views.py' = @('aaf851a5058334b3c8cbf32edd0800105c20ae1c9613339a900794db6cbe8c94')
    'config\settings.py' = @('15cde0e55bdc7e4947e12bc3688002a52766c480a31df3522fd77b7e3579fde2')
    'config\urls.py' = @('6aac28e0a362a3401c4da60da9040797171a8b7a6535286f7da54202f45ef896')
}
$Files = @(Get-ChildItem -LiteralPath $Stage -Recurse -Force -File)
$Relative = @($Files | ForEach-Object { $_.FullName.Substring($Stage.Length + 1) })
if (Compare-Object $Expected $Relative) { throw 'Unexpected package. Stop.' }
foreach ($Path in $Expected) {
    $Destination = Join-Path $Project $Path
    if ($Prior.ContainsKey($Path)) {
        $Digest = (Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash
        if ($Prior[$Path] -notcontains $Digest) { throw "Local changes found in $Path. Stop and compare." }
    } elseif (Test-Path -LiteralPath $Destination) {
        throw "A new file already exists at $Path. Stop and compare."
    }
}
$Before = Join-Path $Backup 'before'
New-Item -ItemType Directory -Path $Before | Out-Null
Copy-Item -LiteralPath '.\.env' -Destination "$Backup\.env"
$EnvHash = (Get-FileHash '.\.env').Hash
if ((Get-FileHash "$Backup\.env").Hash -ne $EnvHash) { throw 'Private backup did not match.' }
foreach ($Item in @('board','config','manage.py','init_env.py','requirements.txt','Dockerfile','compose.yaml','.gitignore','.dockerignore','README.md')) {
    Copy-Item -LiteralPath (Join-Path $Project $Item) -Destination $Before -Recurse -Force
}
$OldWeb = docker compose ps -q web
$OldDb = docker compose ps -q db
if (!$OldWeb -or !$OldDb) { throw 'Could not identify both running services.' }
$OldImage = docker inspect --format '{{.Image}}' $OldWeb
if ($LASTEXITCODE -or !$OldImage) { throw 'Could not identify the web image.' }
$OldTag = 'social-career-local:before-' + (Get-Date -Format 'yyyyMMddHHmmss')
docker image tag $OldImage $OldTag
if ($LASTEXITCODE) { throw 'Could not preserve the old web image.' }
Set-Content -LiteralPath "$Backup\rollback.yaml" -Value "services:`n  web:`n    image: $OldTag" -Encoding ascii
Write-Host "Keep this backup folder private: $Backup"
```

The following helper copies the exact bytes of the MySQL dump and media archive. It avoids the encoding changes that can occur with PowerShell text redirection. Passwords stay inside the database container. It does not require MySQL on Windows.

```powershell
function Save-SocialCareerStream {
    param([string]$Arguments, [string]$File)
    $Info = New-Object System.Diagnostics.ProcessStartInfo
    $Info.FileName = 'docker.exe'
    $Info.WorkingDirectory = $Project
    $Info.Arguments = $Arguments
    $Info.UseShellExecute = $false
    $Info.RedirectStandardOutput = $true
    $Process = [System.Diagnostics.Process]::Start($Info)
    $OutputFile = [System.IO.File]::Open($File, [System.IO.FileMode]::CreateNew)
    try { $Process.StandardOutput.BaseStream.CopyTo($OutputFile) }
    finally { $OutputFile.Dispose() }
    $Process.WaitForExit()
    if ($Process.ExitCode -ne 0 -or (Get-Item -LiteralPath $File).Length -eq 0) {
        throw "Backup failed for $File. Do not continue."
    }
}
Save-SocialCareerStream 'compose exec -T db sh -c "export MYSQL_PWD=$MYSQL_PASSWORD && exec mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF --hex-blob -u social socialcareer"' "$Backup\socialcareer.sql"
Save-SocialCareerStream 'compose exec -T web tar -C /app/uploads -czf - .' "$Backup\uploads.tar.gz"
if (!(Select-String -LiteralPath "$Backup\socialcareer.sql" -Pattern 'CREATE TABLE .board_account.' -Quiet)) { throw 'Account table missing in backup.' }
tar.exe -tzf "$Backup\uploads.tar.gz" | Select-Object -First 12 -Wait
if ($LASTEXITCODE) { throw 'Could not verify uploaded files archive.' }
Get-Item "$Backup\socialcareer.sql","$Backup\uploads.tar.gz" | Select-Object Name,Length
```

Confirm the sizes, archive contents and private backup folder. An empty uploads directory can contain just a dot. Test restoring valuable backups in a separate isolated project before relying on them. The uploaded files archive covers article covers and future CMS images. A database dump by itself does not include images.

## 3. Apply the checked files and rebuild

This copies just the listed files into the existing folder, preserving their relative paths. The package includes the two updated ignore files. It does not contain an .env file. The original web service continues using the old image while the new one builds.

```powershell
foreach ($Path in $Expected) {
    $Destination = Join-Path $Project $Path
    $Parent = Split-Path -Path $Destination -Parent
    if (!(Test-Path $Parent)) { New-Item -ItemType Directory -Path $Parent | Out-Null }
    Copy-Item -LiteralPath (Join-Path $Stage $Path) -Destination $Destination -Force
}
if ((Get-FileHash '.\.env').Hash -ne $EnvHash) { throw 'Unexpected credential file change. Stop.' }
docker compose build web
if ($LASTEXITCODE) { throw 'Build failed. Your old container is still running.' }
docker compose run --rm --no-deps web python manage.py check
if ($LASTEXITCODE) { throw 'Django check failed.' }
docker compose run --rm --no-deps web python manage.py migrate --plan
if ($LASTEXITCODE) { throw 'Migration plan failed.' }
```

For current V2 expect **0004_cms** and **0005_seed_cms**. Stop if the plan is different. They create five new tables and seed configuration and private drafts. No password reset, initialisation, new administrator or new database is needed.

## 4. Briefly stop web, migrate and restart

Keep MySQL running. The throwaway command container uses the same application configuration. Its removal does not remove the database or covers volumes.

```powershell
docker compose stop web
if ($LASTEXITCODE) { throw 'Web did not stop.' }
docker compose run --rm --no-deps web python manage.py migrate --noinput
if ($LASTEXITCODE) { throw 'Migration failed. Stop and see recovery instructions.' }
docker compose up -d --no-deps web
if ($LASTEXITCODE) { throw 'Web restart failed.' }
docker compose exec -T web python manage.py showmigrations board
docker compose exec -T web python manage.py check
docker compose ps
if ((docker compose ps -q db) -ne $OldDb) { throw 'Database container identity changed. Investigate before editing.' }
if ((Get-FileHash '.\.env').Hash -ne $EnvHash) { throw 'Credential file changed. Investigate.' }
```

## 5. Verify before accepting new data

1. Confirm all five board migrations have [X]. Open http://127.0.0.1:8000/ and press Ctrl + F5. If startup takes a moment, try again.
2. Sign in using the same Super Admin. Check previous users, a saved job, recruiter submission and approval, article cover and recruitment notice. If anything is missing, stop writes and verify the Compose project and volume identities.
3. Open Dashboard → Website management. Confirm the four information pages are drafts. A logged-out visitor must receive a missing-page response for /pages/privacy/ until approved.
4. Preview a logo privately and compare with a private browser window. Review Website Settings and Social Media before enabling any public contact details. Check /sitemap.xml and /robots.txt.
5. Once satisfied, keep the backup private, make another current backup and resume edits. Do not commit the backup or the staging folder.

## 6. Recovery and rollback

If you stopped before copying the patch, no application files changed. A failed build leaves the existing web container running. For later failures inspect `docker compose logs --tail=60 web` privately. Preserve the exact error and migration status. Do not repeat a failed MySQL schema migration blindly. MySQL DDL can leave a partial schema even if the migration is not marked applied.

To temporarily run the preserved V2 web image, first pause all writes. Set `$Backup` to the exact timestamped folder printed in step 2 if the PowerShell window changed. The following command uses the original Compose file first to keep the original project and named volumes. It assumes the standard V2 project and no extra Compose overrides. It does not change any database tables.

```powershell
Set-Location 'D:\SocialCareer'
Get-Content -LiteralPath "$Backup\rollback.yaml"
docker compose -f .\compose.yaml -f "$Backup\rollback.yaml" up -d --no-deps --no-build web
docker compose ps
```

The old image can read the original V2 tables on an otherwise healthy database because this update leaves them intact. CMS settings and drafts stay in their extra tables and are invisible to V2. The old website settings, previous footer and previously stored contact information can reappear. Keep the site private. Avoid changes in the old version while deciding how to recover. Newly added source files remain on disk. Do not rebuild until you have fixed the problem or prepared a separate clean V2 source tree from the saved **before** folder.

**Schema rollback is separate.** The seed migration deliberately has no reverse operation. Do not unapply migrations or discard CMS tables. When a full restoration is necessary, import the matching SQL and media backups into separate recovery storage with the matching application and credentials. Verify counts, login, uploaded files and publication state there before switching. Preserve the current database, media and any newer writes for reconciliation. Seek experienced MySQL help before any production cutover. Never delete the existing volumes.
