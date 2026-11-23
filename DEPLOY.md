# Deployment and PRD verification

## Update the current Django copy

Back up your local workspace, merge the source into the folder containing `manage.py`, and keep your local `.env`, virtual environment and database. Install the updated requirements and apply migrations. On Windows PowerShell:

```powershell
.\.venv_core\Scripts\python.exe -m pip install -r requirements.txt
.\.venv_core\Scripts\python.exe manage.py migrate
.\.venv_core\Scripts\python.exe manage.py check
.\.venv_core\Scripts\python.exe manage.py runserver
```

Run `seed_demo` if you want sample challenges in a fresh database. Create a separate staff account with `createsuperuser` for Django admin. Use a regular account for gameplay.

Moderation is on by default. For a local session without cloud credentials, set `CONTENT_SCREENING_ENABLED=false` in .env. To test the live filter, enable Cloud Natural Language API on the project, use Application Default Credentials with access to that API, and set it back to true. The threshold defaults to 0.8. If the cloud screening service is down, a publish or profile submission returns an error. An admin can approve or reject a requested review under **Content flags**. Approval allows a retry of the same text. Player reports are in **Challenge reports**. The remove action archives reported challenges and resolves their reports.

Firebase Auth needs each provider enabled in the Firebase console. For Facebook and Twitter, set up the provider apps, enter the OAuth credentials in Firebase, and register the Firebase callback URI shown in the console at each provider. Enable Email/Password and keep Google enabled. Verify each sign-in with an actual test account. Keep the Firebase project and server identity aligned.

## Firebase Hosting and Django

The prepared Google Cloud path uses Cloud Run for Django and Firebase Hosting as the public URL. A linked billing account is required for Cloud Run. The default Firebase Hosting address for your project is expected to be https://code-riddler.web.app once deployed.

1. Provision persistent storage and a runtime identity. The prepared Django deployment uses PostgreSQL via `DATABASE_URL`. For Cloud SQL, grant the runtime service account Cloud SQL Client and configure the service's Cloud SQL connection. Grant the identity the Firebase Auth user lookup permissions and Natural Language API access it needs. Put the database URL and Django secret in Secret Manager. Use Cloud Run Application Default Credentials rather than uploading a service-account key.
2. Build this directory's Dockerfile and deploy the container as Cloud Run service `code-riddler-api` in `us-central1`, accessible to Hosting. Configure `CLOUD_RUN=true`, `DJANGO_DEBUG=false`, `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_TRUSTED_ORIGINS`, the four `FIREBASE_*` web config settings, and `CONTENT_SCREENING_ENABLED=true`. Set allowed hosts to the exact Hosting and service hostnames passed to Django. Include the Hosting HTTPS origin in trusted origins. Keep the backend secrets in Secret Manager and begin with a staging database if available.
3. Run `python manage.py migrate` once using a Cloud Run job or deployment task configured with the same connection and secrets. Run `python manage.py seed_demo` once if you want the sample challenges. Test create, solve, and score persistence against the hosted database. A local SQLite file is instance-local on Cloud Run and unsuitable for the shared game.
4. Build React with the frontend teammate. Put the production output containing `index.html` in `frontend/dist`, or point the `public` setting at their actual build directory. Use relative `/api/` calls. Confirm the public hostname is under Firebase Authentication → Authorized domains.
5. Review the project and rewrites, then deploy Hosting with `firebase deploy --only hosting --project code-riddler`. Test login, desktop/mobile navigation, create/preview, solving, a score after reload, and sign-out from the public link in a fresh browser session.

### Django fallback

When React is unavailable, the fallback config routes pages, assets, and API to the same Django service. After verifying the Cloud Run service, deploy it with `firebase deploy --only hosting --config firebase.fallback.json --project code-riddler`. This changes the live Hosting configuration for that project. To keep React live during a fallback test, use a separate preview site or channel and authorize its exact hostname in Firebase Auth first.

Firebase Hosting forwards the `__session` cookie. With `CLOUD_RUN=true`, Django uses that cookie for sessions and stores CSRF tokens and flash messages in the server-side session. Verify the initial login POST and authenticated forms through the Hosting URL. The React API uses Firebase bearer tokens.

## What to verify before presenting

| Area | Status in this backend |
|---|---|
| M1 Accounts | All four Firebase flows are wired in the fallback UI. Google was previously confirmed on the original local build. The expanded providers require console setup and live verification. Profile includes badges and streak. |
| M2 Create | Create, pre-publish preview, owner editing and removal. Existing attempts retain the original riddles. Owners can see active and archived creations on their profile. Archiving a featured challenge closes it to play and preserves recorded results. |
| M3 Solve | Browse others, filter, answer in order, hints/reveals, points, immediate feedback on submission. |
| M4 Engagement | Weekly events are scheduled by staff in Django admin. Practice and weekly rankings are separate. Loop Solver badge and UTC streak derive from saved solves. Streak history starts with this release because old rows lack solve timestamps. |
| M5 Moderation | Cloud Natural Language screening, review requests, reports, and staff removal are wired. Verify the live API and exercise the moderator workflow with your own project credentials. |
| SR2 React | API and handoff provided. The team's React code, integration, and production build need verification. |
| SR5 Firestore | Open. The current Django ORM uses SQLite locally and accepts PostgreSQL for hosting. Firestore needs a persistence migration for users, riddles, challenges, and scores plus a concurrency review. If the professor requires Firestore for the demo, complete it before treating the system requirements as met. |
| SR6 / FR36 Launch | Cloud Run and Firebase Hosting configuration provided. Resources, billing, provider settings, and the live URL are pending. |
| SR1 / NF4–7 | Verify mobile layout, keyboard focus and navigation, color contrast, screen-reader flows, first-use play, and current Chrome, Safari, Firefox, and Edge on the final frontend. |
| SR8 / SR9 | Django tests and a GitHub Actions workflow are included. Put them in the shared repository, set the workflow working directory if Django is in a subdirectory, and require its check and a teammate review on the main branch. |

References: [Firebase Hosting and Cloud Run](https://firebase.google.com/docs/hosting/cloud-run), [Hosting cookies](https://firebase.google.com/docs/hosting/manage-cache#using_cookies), [Natural Language moderation](https://cloud.google.com/natural-language/docs/moderating-text), [Django on Cloud Run](https://cloud.google.com/python/django/run).
