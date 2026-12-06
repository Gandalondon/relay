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
import json, os, sys, urllib.request, urllib.error

pkg, aab, code, name = sys.argv[1:5]
track = sys.argv[5] if len(sys.argv) > 5 else "internal"
token = os.environ["PLAY_TOKEN"]
api = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
upload_api = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}"


def call(method, url, body=None, content_type="application/json"):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            text = r.read().decode()
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Play API {method} {url} failed: {e.code} {e.read().decode()}")


edit = call("POST", f"{api}/edits", {})["id"]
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
req = urllib.request.Request(f"{api}/edits/{edit}:commit", data=b"", method="POST")
req.add_header("Authorization", f"Bearer {token}")
try:
    urllib.request.urlopen(req, timeout=120).read()
    print(f"Committed: {name} is on {track}")
except urllib.error.HTTPError as e:
    msg = e.read().decode()
    if "changesNotSentForReview" in msg:
        call("POST", f"{api}/edits/{edit}:commit?changesNotSentForReview=true", b"")
        print(f"Committed without sending for review: {name} waits on {track} for Send for review in Play Console")
    else:
        raise SystemExit(f"Commit failed: {e.code} {msg}")
