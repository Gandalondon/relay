"""Upload a signed app bundle to a Google Play track (internal testing by default).

Shared by all Ganda London apps. Runs inside GitHub Actions after
google-github-actions/auth has signed in keylessly as
github-play-uploader@ganda-play-publishing.iam.gserviceaccount.com
(see android-release/play-publishing-setup.md). That account can only
release to testing tracks: production stays a manual promote in Play Console.

Usage: python3 play_upload.py <package> <aab> <version code> <release name> [track]
Needs env PLAY_TOKEN (an OAuth access token with the androidpublisher scope).
Optional env RELEASE_NOTES (en-GB text for the release).
"""
import json, os, sys, time, urllib.request, urllib.error

pkg, aab, code, name = sys.argv[1:5]
track = sys.argv[5] if len(sys.argv) > 5 else "internal"
token = os.environ["PLAY_TOKEN"]
api = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
upload_api = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}"


def call(method, url, body=None, content_type="application/json"):
    """One Play API call; retries Google's temporary 5xx errors (a 503 on commit, 6 Dec 2026)."""
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    for attempt in range(5):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {token}")
        if data is not None:
            req.add_header("Content-Type", content_type)
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                text = r.read().decode()
                return json.loads(text) if text else {}
        except urllib.error.HTTPError as e:
            msg = e.read().decode()
            if e.code >= 500 and attempt < 4:
                print(f"Play API {e.code}, trying again in {15 * (attempt + 1)} s")
                time.sleep(15 * (attempt + 1))
                continue
            raise PlayError(e.code, msg)


class PlayError(Exception):
    def __init__(self, code, msg):
        super().__init__(f"{code} {msg}")
        self.code, self.msg = code, msg


try:
    edit = call("POST", f"{api}/edits", {})["id"]
except PlayError as e:
    raise SystemExit(f"Could not open an edit: {e}")
print(f"Edit {edit} opened")
with open(aab, "rb") as f:
    bundle = call("POST", f"{upload_api}/edits/{edit}/bundles?uploadType=media", f.read(), "application/octet-stream")
print(f"Uploaded bundle, version code {bundle['versionCode']}")
if str(bundle["versionCode"]) != str(code):
    raise SystemExit(f"Bundle version code {bundle['versionCode']} is not the expected {code}")

release = {"name": name, "versionCodes": [str(code)], "status": "completed"}
notes = os.environ.get("RELEASE_NOTES", "").strip()
if notes:
    release["releaseNotes"] = [{"language": "en-GB", "text": notes[:500]}]
call("PUT", f"{api}/edits/{edit}/tracks/{track}", {"track": track, "releases": [release]})
print(f"Release {name} set on the {track} track")

# Commit. If Play says the change has to go through review, commit it without sending for review,
# so Tony sends it himself from Play Console.
try:
    call("POST", f"{api}/edits/{edit}:commit", b"")
    print(f"Committed: {name} is on {track}")
except PlayError as e:
    if "changesNotSentForReview" in e.msg:
        call("POST", f"{api}/edits/{edit}:commit?changesNotSentForReview=true", b"")
        print(f"Committed without sending for review: {name} waits on {track} for Send for review in Play Console")
    else:
        raise SystemExit(f"Commit failed: {e}")
