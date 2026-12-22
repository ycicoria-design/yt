#!/usr/bin/env python3
"""Direct official YouTube API uploader. PRIVATE ONLY, opt-in, never a scheduler.
Requires an owner-reviewed individual manifest and an OAuth secret. Does not use vidIQ.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

CHANNEL_ID = "UCkTL2aoPtLohMBKpbcFRn9w"
SCOPE = ["https://www.googleapis.com/auth/youtube.upload",
         "https://www.googleapis.com/auth/youtube.readonly"]

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def save_atomic(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    os.replace(tmp, path)

def connect():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    secret = os.environ.get("YOUTUBE_AUTHORIZED_USER_JSON", "")
    if not secret:
        raise RuntimeError("Owner OAuth secret missing; uploader remains disabled.")
    creds = Credentials.from_authorized_user_info(json.loads(secret), scopes=SCOPE)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds.valid:
        raise RuntimeError("OAuth invalid; reauthorize on owner's device.")
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    result = youtube.channels().list(part="id,contentDetails", mine=True).execute()
    owned = result.get("items", [])
    if len(owned) != 1 or owned[0]["id"] != CHANNEL_ID:
        raise RuntimeError("Connected YouTube account is not the authorized Palm Rewards channel.")
    return youtube, owned[0]["contentDetails"]["relatedPlaylists"]["uploads"]

def duplicate_on_channel(youtube, playlist_id, creative_id, digest):
    """Scan the owned uploads playlist. Fail closed if YouTube cannot be read."""
    cursor = None
    checked = 0
    needle = "Palm creative reference: " + creative_id
    while True:
        args = {"part":"contentDetails","playlistId":playlist_id,"maxResults":50}
        if cursor:
            args["pageToken"] = cursor
        listing = youtube.playlistItems().list(**args).execute()
        ids = [entry["contentDetails"]["videoId"] for entry in listing.get("items",[])]
        if ids:
            videos = youtube.videos().list(part="snippet",id=",".join(ids)).execute()
            for video in videos.get("items", []):
                description = video.get("snippet", {}).get("description", "")
                if needle in description or ("Palm source SHA256: " + digest) in description:
                    return video["id"]
        checked += len(ids)
        cursor = listing.get("nextPageToken")
        if not cursor:
            return None
        if checked >= 5000:
            raise RuntimeError("Channel duplicate scan capped at 5000 uploads; manual reconciliation required.")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",required=True)
    parser.add_argument("--video",required=True)
    parser.add_argument("--execute-private",action="store_true")
    options=parser.parse_args()
    manifest_path=Path(options.manifest).resolve()
    video=Path(options.video).resolve()
    record=json.loads(manifest_path.read_text())
    if not video.is_file() or video.suffix.lower() != ".mp4":
        raise SystemExit("A valid finished MP4 is required.")
    digest=sha256(video)
    if record.get("sha256") != digest:
        raise SystemExit("SHA256 differs from the approved master. HALT.")
    creative_id=record.get("story")
    if not isinstance(creative_id,str) or not creative_id or len(creative_id)>90:
        raise SystemExit("Missing unique creative ID.")
    if record.get("status") != "RENDERED_NOT_UPLOADED":
        raise SystemExit("Unexpected upload status. Manual review required.")
    if record.get("reviewed") is not True or record.get("private_upload_approved") is not True:
        raise SystemExit("No individual video review AND approval. PRIVATE UPLOAD BLOCKED.")
    if not isinstance(record.get("made_for_kids"),bool) or not isinstance(record.get("contains_synthetic_media"),bool):
        raise SystemExit("Both YouTube disclosure flags must be individually reviewed and explicitly set.")
    title=record.get("title", "")
    if not (0<len(title)<=100):
        raise SystemExit("Invalid title.")
    desc=record.get("description","")
    if "palmrewards.com/signup?" not in desc or "utm_content="+creative_id not in desc:
        raise SystemExit("Missing unique signup UTM description.")
    if not record.get("source_rights_verified"):
        raise SystemExit("Footage and soundtrack rights must be checked before uploading.")
    if not record.get("content_claims_verified"):
        raise SystemExit("Rewards and eligibility claims must be checked before uploading.")
    ledger=manifest_path.parent/"upload_receipts.private.json"
    entries=json.loads(ledger.read_text()) if ledger.exists() else {}
    if digest in entries:
        raise SystemExit("Existing/uncertain submission for same SHA; inspect Studio, never retry blindly.")
    print("Validated private-only upload candidate:", creative_id, digest[:16])
    if not options.execute_private:
        print("DRY RUN: Nothing uploaded. Explicit --execute-private and owner OAuth are required.")
        return
    youtube, uploads=connect()
    seen=duplicate_on_channel(youtube,uploads,creative_id,digest)
    if seen:
        raise SystemExit("Duplicate already on YouTube: "+seen+". No upload made.")
    description = desc+"\n\nPalm creative reference: "+creative_id+"\nPalm source SHA256: "+digest
    body={"snippet":{"title":title,"description":description,"categoryId":"22",
                     "tags":["PalmRewards","EarnMoneyOnline","Rewards"]},
          "status":{"privacyStatus":"private","selfDeclaredMadeForKids":record["made_for_kids"],
                    "containsSyntheticMedia":record["contains_synthetic_media"]}}
    entries[digest]={"state":"SUBMISSION_UNCERTAIN","creative_id":creative_id,
                     "timestamp":datetime.now(timezone.utc).isoformat()}
    save_atomic(ledger,entries)  # The durable ledger must survive every run.
    from googleapiclient.http import MediaFileUpload
    request=youtube.videos().insert(part="snippet,status",body=body,media_body=MediaFileUpload(
        str(video),mimetype="video/mp4",chunksize=8*1024*1024,resumable=True))
    response=None
    while response is None:
        _,response=request.next_chunk()
    vid=response["id"]
    entries[digest].update({"state":"UPLOADED_PRIVATE","video_id":vid,
                            "timestamp":datetime.now(timezone.utc).isoformat()})
    save_atomic(ledger,entries)
    print("Verified PRIVATE upload:",vid,"https://www.youtube.com/watch?v="+vid)

if __name__=="__main__":
    main()
