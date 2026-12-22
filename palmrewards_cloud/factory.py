#!/usr/bin/env python3
"""Produce three distinct, review-only vertical shorts with licensed Pexels B-roll."""
from pathlib import Path
import hashlib
import json
import math
import os
import subprocess
import urllib.request
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)
WIDTH, HEIGHT, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Keep attribution for every B-roll source; stock footage is NOT claimed to show Palm Rewards itself.
CLIPS = {
    "gaming": ("https://videos.pexels.com/video-files/9071007/9071007-hd_1080_1920_25fps.mp4", "Yan Krukau", "https://www.pexels.com/video/a-man-playing-using-his-mobile-phone-9071007/"),
    "gaming2": ("https://videos.pexels.com/video-files/38410542/16310006_1080_1920_25fps.mp4", "Hamim Rony", "https://www.pexels.com/video/mobile-gaming-close-up-captures-intense-action-38410542/"),
    "phone": ("https://videos.pexels.com/video-files/7326698/7326698-hd_1080_1920_24fps.mp4", "PNW Production", "https://www.pexels.com/video/person-lying-on-sofa-while-using-a-cellphone-7326698/"),
    "shopping": ("https://videos.pexels.com/video-files/6898096/6898096-hd_1080_1920_25fps.mp4", "Mikhail Nilov", "https://www.pexels.com/video/person-shopping-online-6898096/"),
    "phone2": ("https://videos.pexels.com/video-files/8118109/8118109-hd_1080_1920_24fps.mp4", "Anna Pou", "https://www.pexels.com/video/a-man-reading-text-message-on-his-phone-8118109/"),
}
STORIES = [
    {"id": "gaming-milestone-tracking", "accent": (0, 237, 214), "shots": [
        ("gaming", "PLAYING MOBILE GAMES?", "Not every level earns points."),
        ("gaming2", "CHECK THE MILESTONE", "Read the level and time requirements."),
        ("phone2", "FINISH ELIGIBLE TASKS", "Only verified completions earn points."),
        ("gaming", "PLAY. TRACK. REDEEM.", "Availability varies by location."),
    ]},
    {"id": "surveys-in-real-life", "accent": (255, 188, 72), "shots": [
        ("phone", "YOUR NEXT BREAK", "Could include a survey that fits."),
        ("phone2", "CHECK ELIGIBILITY", "Your country and profile matter."),
        ("shopping", "COMPLETE IT CAREFULLY", "Provider verification is required."),
        ("phone", "REWARDS START HERE", "See eligible offers on the website."),
    ]},
    {"id": "rewards-store-preview", "accent": (183, 157, 255), "shots": [
        ("shopping", "SAVING FOR A REWARD?", "Pick a realistic goal first."),
        ("phone2", "EXPLORE FREE OFFERS", "Some tasks have specific conditions."),
        ("gaming2", "BUILD CONFIRMED POINTS", "Completion must be verified."),
        ("shopping", "CHECK THE REWARD STORE", "Available options vary by region."),
    ]},
]

# This finite review-only editorial reserve must be replenished with genuinely new footage.
# Source-checked against public Palm Rewards guides on 2026-12-21.
STORIES.extend([
 {"id":"before-your-first-offer","accent":(41,229,190),"title":"Earn Money Online? Check Your First Offer Rules #Shorts","source_reference":"https://palmrewards.com/guides/first-offer","blurb":"Check your eligible offer's requirements and follow its tracked link. Only confirmed eligible completions earn redeemable Palm Points.","shots":[("phone2","BEFORE YOU START","Eligible offers have specific rules."),("shopping","CHECK REQUIREMENTS","Device, deadlines and reward details."),("gaming","USE THE TRACKED LINK","Some offers require first-time installs."),("phone2","VERIFIED POINTS","Explore eligible activities for free.")]},
 {"id":"why-surveys-screen-you-out","accent":(245,180,85),"title":"Why Paid Surveys Screen You Out #Shorts","source_reference":"https://palmrewards.com/guides/how-paid-surveys-work","blurb":"Surveys seek specific audiences. Accepted eligible survey completions can earn Palm Points; not every survey is available to every person.","shots":[("phone","NOT EVERY SURVEY FITS","Researchers need specific audiences."),("phone2","SCREEN-OUTS HAPPEN","Some surveys close or reach quotas."),("shopping","ANSWER HONESTLY","Follow provider instructions."),("phone","CONFIRMED SURVEYS","Earn eligible Palm Points.")]},
 {"id":"real-video-task-or-random-view","accent":(145,176,255),"title":"Can Watching Videos Earn Money Online? #Shorts","source_reference":"https://palmrewards.com/guides/earn-money-watching-youtube-videos","blurb":"Watching random videos does not earn Palm Points. Only eligible provider-listed video tasks correctly tracked and verified can count.","shots":[("phone2","RANDOM VIDEOS? NO.","Normal viewing does not earn points."),("phone","FIND ELIGIBLE TASKS","Participating provider offers only."),("shopping","FOLLOW THE TASK RULES","Tracking and verification matter."),("phone2","EARN CONFIRMED POINTS","Check available offers at Palm Rewards.")]},
 {"id":"reward-availability-by-country","accent":(236,152,255),"title":"Gift Cards and Game Rewards Vary by Country #Shorts","source_reference":"https://palmrewards.com/guides/earn-gift-cards-online","blurb":"Gift cards and gaming rewards vary by region, provider and inventory. Review today's available store and its point requirements.","shots":[("shopping","REWARDS VARY","Country and stock can change options."),("phone2","CHECK YOUR REGION","Different offers may appear."),("shopping","VIEW REWARD COSTS","Use the current store for details."),("phone","JOIN FREE","Earn verified Palm Points on eligible tasks.")]},
 {"id":"game-install-tracking","accent":(0,212,255),"title":"Earn Rewards Playing Games? Track Your Install #Shorts","source_reference":"https://palmrewards.com/guides/get-paid-to-play-games","blurb":"Eligible game offers may require a tracked first-time install and specific milestones. Start from the offer and read all terms.","shots":[("gaming","WAIT BEFORE INSTALLING","Some offers require a new user."),("gaming2","OPEN THE OFFER FIRST","Use the tracked provider link."),("phone2","CHECK YOUR MILESTONE","Level, device and deadline matter."),("gaming","COMPLETE. VERIFY. EARN.","Eligible completions add Palm Points.")]}
])

SHOT_SECONDS = 4.8

def command(argv):
    result = subprocess.run(argv, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return result.stdout

def footage(key):
    target = OUT / (key + ".mp4")
    if target.exists() and target.stat().st_size > 100000:
        return target
    request = urllib.request.Request(CLIPS[key][0], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response, open(target, "wb") as output:
        remaining = 55 * 1024 * 1024
        while True:
            data = response.read(min(1024 * 1024, remaining + 1))
            if not data:
                break
            output.write(data)
            remaining -= len(data)
            if remaining < 0:
                raise RuntimeError("Source exceeds 55MB limit")
    if target.stat().st_size < 100000:
        raise RuntimeError("Invalid licensed footage")
    return target

def wrap(draw, text, font, max_width):
    lines, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] > max_width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines[:3]

def graphic(path, headline, detail, accent):
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((70, 1090, 1010, 1605), radius=46,
                           fill=(6, 15, 30, 214), outline=(*accent, 242), width=4)
    draw.rounded_rectangle((120, 1140, 145, 1190), radius=8, fill=(*accent, 255))
    big = ImageFont.truetype(FONT, 73)
    small = ImageFont.truetype(FONT, 39)
    for i, line in enumerate(wrap(draw, headline, big, 770)):
        draw.text((125, 1210 + 87 * i), line, font=big,
                  fill=(246, 251, 255), stroke_width=1, stroke_fill=(12, 22, 30))
    for i, line in enumerate(wrap(draw, detail, small, 770)):
        draw.text((126, 1460 + 55 * i), line, font=small, fill=(213, 230, 239))
    draw.text((90, 1700), "PALMREWARDS.COM",
              font=ImageFont.truetype(FONT, 48), fill=(*accent, 255))
    draw.text((90, 1774), "Free to join | Eligibility applies",
              font=ImageFont.truetype(FONT, 31), fill=(233, 237, 239))
    img.save(path)

def original_audio(path, seconds, seed):
    rate = 44100
    t = np.arange(round((seconds + 0.5) * rate), dtype=np.float32) / rate
    tone = sum(np.sin(2 * math.pi * f * t + 0.2 * np.sin(t * .5))
               for f in (110 + seed * 6, 165 + seed * 7, 220 + seed * 5)) / 3
    kick = np.zeros_like(t)
    hat = np.zeros_like(t)
    rng = np.random.default_rng(seed)
    for beat in np.arange(0, seconds, .5):
        start = int(beat * rate)
        end = min(len(t), start + int(.17 * rate))
        offset = t[start:end] - beat
        kick[start:end] += np.sin(2 * math.pi * (65 - 30 * offset) * offset) * np.exp(-27 * offset)
    for beat in np.arange(.25, seconds, .5):
        start = int(beat * rate)
        end = min(len(t), start + int(.055 * rate))
        offset = t[start:end] - beat
        hat[start:end] += rng.standard_normal(len(offset)).astype(np.float32) * np.exp(-100 * offset)
    envelope = np.clip(np.minimum(t / .35, 1) * np.minimum((seconds - t) / .8, 1), 0, 1)
    sound = np.clip((.09 * tone + .16 * kick + .016 * hat) * envelope, -.9, .9)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes((sound * 32767).astype("<i2").tobytes())

def make(story, index):
    folder = OUT / story["id"]
    folder.mkdir(exist_ok=True)
    segments, credits = [], {}
    for j, (key, title, detail) in enumerate(story["shots"]):
        source = footage(key)
        credits[key] = {"photographer": CLIPS[key][1], "source": CLIPS[key][2]}
        overlay = folder / ("overlay_%d.png" % j)
        graphic(overlay, title, detail, story["accent"])
        segment = folder / ("segment_%d.mp4" % j)
        filters = (
            "[0:v]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,eq=contrast=1.07:saturation=1.16,"
            "unsharp=5:5:0.4:3:3:0[base];"
            "[1:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,"
            "fade=t=out:st=4.4:d=0.35:alpha=1[txt];"
            "[base][txt]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        command(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-stream_loop", "-1", "-i", str(source),
                 "-loop", "1", "-framerate", "30", "-i", str(overlay),
                 "-filter_complex", filters, "-map", "[v]", "-an",
                 "-frames:v", str(round(SHOT_SECONDS * FPS)),
                 "-c:v", "libx264", "-preset", "faster", "-crf", "19",
                 "-pix_fmt", "yuv420p", "-r", "30", str(segment)])
        segments.append(segment)
    concat = folder / "concat.txt"
    concat.write_text("".join("file " + repr(str(s.resolve())) + "\n" for s in segments))
    joined = folder / "joined.mp4"
    command(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(joined)])
    seconds = len(story["shots"]) * SHOT_SECONDS
    audio = folder / "original-music.wav"
    original_audio(audio, seconds, index + 1)
    final = OUT / (story["id"] + ".mp4")
    command(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(joined), "-i", str(audio),
             "-map", "0:v:0", "-map", "1:a:0", "-t", str(seconds),
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-movflags", "+faststart", str(final)])
    probe = json.loads(command(["ffprobe", "-v", "quiet", "-show_streams",
                                "-of", "json", str(final)]))
    assert any(x.get("codec_type") == "video" and x.get("width") == WIDTH
               and x.get("height") == HEIGHT for x in probe["streams"])
    assert any(x.get("codec_type") == "audio" for x in probe["streams"])
    manifest = {
        "story": story["id"], "filename": final.name,
        "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
        "credits": list(credits.values()),
        "title": story.get("title", story["id"].replace("-", " ").title() + " | Palm Rewards #Shorts"),
        "description": ("Join Palm Rewards free: https://palmrewards.com/signup?utm_source=youtube&utm_medium=video&utm_campaign=palm_rewards&utm_content=" + story["id"] + "\n\n" + story.get("blurb", "Explore eligible Palm Rewards tasks and redeem confirmed Palm Points for available rewards.") + "\n\nEligibility and availability vary. No guaranteed earnings.\n\n#EarnMoneyOnline #PalmRewards #Shorts"),
        "source_reference": story.get("source_reference"),
        "privacy": "private", "status": "RENDERED_NOT_UPLOADED",
        "reviewed": False, "length_seconds": seconds
    }
    (OUT / (story["id"] + ".json")).write_text(json.dumps(manifest, indent=2))
    print("RENDERED:", final.name, final.stat().st_size)

if __name__ == "__main__":
    start = max(0, int(os.environ.get("PALM_BATCH_OFFSET", "0")))
    count = max(0, min(int(os.environ.get("PALM_BATCH_COUNT", "5")), len(STORIES) - start))
    selected = STORIES[start:start + count]
    for index, storyboard in enumerate(selected, start=start):
        make(storyboard, index)
    (OUT / "batch-index.json").write_text(json.dumps({"candidate_ids": [story["id"] for story in selected], "rendered_count": len(selected), "requires_manual_qa": True, "never_autopublish": True}, indent=2))
    if not selected:
        print("EDITORIAL_BANK_EXHAUSTED: no new concepts; will not repeat previous Shorts")
