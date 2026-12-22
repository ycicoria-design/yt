# Palm Rewards — direct YouTube uploads (no vidIQ)

This work-in-review uses the **official YouTube Data API**, not vidIQ, Metricool, TinyFish, TikTok or a home PC. No paid services or billing are configured.

## What already works
- The existing GitHub Actions workflow renders licensed-stock vertical ads and saves review artifacts.
- A separate `direct_youtube_upload.py` can perform **one individually owner-approved PRIVATE upload** after the owner safely authorizes YouTube with OAuth.
- The uploader fails if SHA256, individual review approval, explicit creator disclosures, video usage rights, claims, or correct Palm Rewards OAuth channel do not match.
- It checks uploads for creative/hash duplication, writes a submission record *before* making any network request, and does **not** retry ambiguous uploads.
- There is **no public publishing/scheduling code**. Any later release requires separate approval and YouTube policy checks.
- A missing OAuth secret means no upload can happen.

## What still requires owner action (phone is enough)
1. In Google Cloud Console (https://console.cloud.google.com/apis/library/youtube.googleapis.com), choose or create the owner's own isolated project and enable **YouTube Data API v3**. The default project video-upload quota is documented as 100/day in December 2026, **not** a guarantee of 100/day on the channel. Avoid enabling paid billing or purchasing quotas.
2. Create the OAuth consent configuration and a client. Authorize **youtube.upload** and **youtube.readonly** for the Palm Rewards channel. This must be completed by the owner in a trusted flow and may require Google's OAuth verification/consent prerequisites. **Never share OAuth secrets, client JSON, authorization codes, or refresh tokens in ChatGPT or public GitHub.**
3. Supply an authorized-user JSON secret through secure GitHub Actions repository secret `YOUTUBE_AUTHORIZED_USER_JSON` **only after** the owner approves the cloud execution route. The current connected vidIQ OAuth does *not* transfer. A public GitHub repository must never store auth bytes in committed files.
4. Review each newly generated candidate MP4. Its manifest must explicitly set `reviewed: true`, `private_upload_approved: true`, `source_rights_verified: true`, `content_claims_verified: true`, and the booleans `made_for_kids` and `contains_synthetic_media`. These are **intentionally not set by the renderer**, so nothing auto-uploads.
5. Keep the `upload_receipts.private.json` ledger persistent between runs, secure and not committed in this public repository. If an upload is uncertain, check channel Studio before making any further attempt.
6. Install the optional dependencies from `youtube-requirements.txt`. With the approved manifest + its matching MP4 locally in the cloud runner, run:
   - Dry run: `python palmrewards_cloud/direct_youtube_upload.py --manifest path/to/approved.json --video path/to/video.mp4`
   - Explicit, approved private upload only: add `--execute-private`.
   
## Safeguards and hard limits
- **No uploader workflow or credentials are activated yet.** This is a safe implementation staged in an unmerged GitHub draft PR. It does not upload just because a renderer ran.
- YouTube may enforce separate channel-level daily limits, independent of the default API-project 100/day bucket. Do not circumvent these or force mass-produced videos.
- Keep the existing 17 historical scheduled entries and older drafts unchanged. Do not reupload the protected Expansion 02/03 IDs or the three December 21 private IDs.
- The separate hourly renderer must not recycle the same three videos. A finite editorial bank will correctly stop generating when no genuinely distinct stories are left; ongoing 2–3/h requires continuous fresh footage, scripts and actual QA.
- Palm Guard authorization remains independent. Do not merge this PR or modify palmrewards.com, Cloudflare or Supabase without the necessary approval.

Official sources:
- https://developers.google.com/youtube/data/reference/rest/v3/videos/insert
- https://developers.google.com/youtube/data/determine_quota_cost
- https://developers.google.com/youtube/data/guides/uploading_a_video
