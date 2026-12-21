# Palm Rewards — cloud-rendered short-form video (review-first)

A stand-alone project inside the existing `yt` repository. No changes to Palm Rewards, Supabase, Cloudflare, or the existing analytics Flask app. No PC required: GitHub-hosted Ubuntu Actions runs FFmpeg and saves MP4s as workflow artifacts.

The manually triggered GitHub Action also runs once when the project files change. Its generated videos are **NOT uploaded or published to YouTube**: a human must inspect each finished video, validate claims and footage licensing, then independently approve its use. All footage shown is generic licensed lifestyle B-roll, not footage of a real Palm Rewards balance, real rewards store, or real payouts. This is a prototype, not 2–3 videos/hour production.

- Render target: 1080×1920, 30fps, H.264 CRF 19, AAC with original procedural underscore.
- Three different concepts: gaming-milestone-tracking, surveys-in-real-life, and rewards-store-preview.
- Four camera shots per video from Pexels; the manifest records photographers and source links. Credit photographers in any YouTube description using their source links.
- Claims are restrained: no guaranteed money, fake cashouts, inflated reward balance, or unconditional eligibility.
- Each manifest sets `reviewed: false` and `status: RENDERED_NOT_UPLOADED` until actually reviewed and separately published.
- B-roll is external and downloads from Pexels. If it fails, the render fails instead of substituting generic fake content.
- A public repository's standard GitHub-hosted Actions runtime is generally included at zero cost, but there are execution/storage limits and no guarantee of continuous capacity.

## How to get the files on your phone

Open the [GitHub Actions](https://github.com/ycicoria-design/yt/actions/workflows/palmrewards_cloud.yml) workflow and choose a successful run. Download the `palmrewards-premium-shorts` workflow artifact, or use your connected GitHub integration to read artifacts. MP4s are kept for **3 days** to minimize storage.

## Direct YouTube uploads and limits

GitHub can run direct official YouTube Data API uploads only after an **independent owner-approved OAuth flow**. The connected vidIQ account's existing OAuth access cannot be copied into this repository, and the read-only `GOOGLE_API_KEY` already used by this repo cannot upload. Do not put OAuth tokens into repo files or chat messages; use GitHub Actions secrets after authorizing an account on the phone. Only then should a separate, tested uploader be added with duplicate protection, quotas, and private-by-default settings.

Google's API project has a default 100 uploads/day API allowance, but the YouTube channel itself has an independent upload cap across all upload methods; no uploader legitimately eliminates it. Without direct YouTube OAuth and channel eligibility, **2–3/hour is not live**. High quality also requires more unique approved stories and assets before automating dozens per day. Do not reupload the same three videos on a schedule.