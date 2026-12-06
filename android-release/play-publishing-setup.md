# Keyless Play publishing from GitHub (set up 3 to 6 Dec 2026)

Shared by all Ganda London apps (Sniff, Relay, Intel, Hlid, Forn and future ones). No Mac needed to build, sign or upload.

## Google side
- Google Cloud project: ganda-play-publishing (number 132320628530), owner tony@gandalondon.com, no billing
- Google Play Android Developer API: enabled
- Service account: github-play-uploader@ganda-play-publishing.iam.gserviceaccount.com (no key file, on purpose)
- Workload identity provider: projects/132320628530/locations/global/workloadIdentityPools/github/providers/github
- Trusts GitHub Actions from repos owned by Gandalondon only (attribute condition repository_owner == Gandalondon)
- Play Console (Ganda London, Users and permissions): the service account has account-wide View app information and Release apps to testing tracks (6 Dec). It cannot release to production, edit listings, see money or manage users.

## Per repo
- Secrets UPLOAD_KEYSTORE_B64 (the upload .jks, base64) and UPLOAD_KEY_PASS (store and key password). Paste-ready values on Tony's Mac in android-release/signing/GITHUB-SECRETS-<app>.txt (git-ignored).
- Workflow: decode the key, sign in Gradle, then google-github-actions/auth (keyless, access token with the androidpublisher scope) and .github/scripts/play_upload.py to the internal track.
- Upload only runs when the commit message contains [play] or on a manual run with "play" ticked.

## Releasing
1. Push the release commit to the app's build branch with [play] in the message.
2. The build lands on internal testing as "<version> (<run>)".
3. Tony promotes it to production in Play Console (phone app is fine) and sends for review.

## Status
- Sniff: done 6 Dec 2026 (2.8.2 (50) went to internal testing)
- Relay: done 6 Dec 2026
- Intel, Forn: upload keys not found yet; Hlid's is in ~/Hlid/_archive-pre-github
