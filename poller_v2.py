import re
import os
import json
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone

def load_env(path=".env"):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()

load_env()

PRESETS = {
    "secure": {
        "state": "secure",
        "ring_color": "#0ea5e9",
        "sphere_light": "#7dd3fc",
        "sphere_mid": "#0284c7",
        "sphere_dark": "#082f49",
        "sphere_rim": "#38bdf8",
        "hex_tag": "0x4F_SECURE",
        "emoji": "🔐",
        "mode": "none"
    },
    "conflict": {
        "state": "conflict",
        "ring_color": "#f59e0b",
        "sphere_light": "#fde047",
        "sphere_mid": "#d97706",
        "sphere_dark": "#78350f",
        "sphere_rim": "#f59e0b",
        "hex_tag": "0x7C_CONFLICT",
        "emoji": "🧐",
        "mode": "conflict-active"
    },
    "anxious": {
        "state": "anxious",
        "ring_color": "#f97316",
        "sphere_light": "#fdba74",
        "sphere_mid": "#ea580c",
        "sphere_dark": "#7c2d12",
        "sphere_rim": "#fb923c",
        "hex_tag": "0x9D_VOLATILE",
        "emoji": "⚡",
        "mode": "pulse-fast"
    },
    "fortified": {
        "state": "fortified",
        "ring_color": "#a855f7",
        "sphere_light": "#e9d5ff",
        "sphere_mid": "#7e22ce",
        "sphere_dark": "#3b0764",
        "sphere_rim": "#c084fc",
        "hex_tag": "0x1A_FORTIFIED",
        "emoji": "🔮",
        "mode": "none"
    },
    "vigilant": {
        "state": "vigilant",
        "ring_color": "#06b6d4",
        "sphere_light": "#a5f3fc",
        "sphere_mid": "#0891b2",
        "sphere_dark": "#164e63",
        "sphere_rim": "#22d3ee",
        "hex_tag": "0x5B_VIGILANT",
        "emoji": "🧿",
        "mode": "none"
    },
    "neutral": {
        "state": "neutral",
        "ring_color": "#94a3b8",
        "sphere_light": "#e2e8f0",
        "sphere_mid": "#64748b",
        "sphere_dark": "#1e293b",
        "sphere_rim": "#cbd5e1",
        "hex_tag": "0x3E_NEUTRAL",
        "emoji": "🧩",
        "mode": "none"
    },
    "blackout": {
        "state": "blackout",
        "ring_color": "#64748b",
        "sphere_light": "#94a3b8",
        "sphere_mid": "#334155",
        "sphere_dark": "#0f172a",
        "sphere_rim": "#475569",
        "hex_tag": "0x00_BLACKOUT",
        "emoji": "🌑",
        "mode": "none"
    },
    "breach": {
        "state": "breach",
        "ring_color": "#ef4444",
        "sphere_light": "#fca5a5",
        "sphere_mid": "#dc2626",
        "sphere_dark": "#7f1d1d",
        "sphere_rim": "#f43f5e",
        "hex_tag": "0xFF_BREACH_RISK",
        "emoji": "🚨",
        "mode": "glitch-active"
    }
}

def fetch_farcaster_casts():
    api_key = os.getenv("NEYNAR_API_KEY", "")
    if not api_key or api_key == "your_neynar_key_here":
        return []
    try:
        params = urllib.parse.urlencode({"q": "quantum", "limit": 8})
        host = "api.neynar.com"
        path = "/v2/farcaster/cast/search"
        url = f"https://{host}{path}?{params}"
        req = urllib.request.Request(url, headers={"accept": "application/json", "api_key": api_key})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            return [f"[Farcaster] {c.get('text', '')}" for c in data.get("result", {}).get("casts", [])]
    except Exception as e:
        print("Farcaster fetch warning:", e)
        return []

def fetch_hackernews_posts():
    try:
        params = urllib.parse.urlencode({
            "query": "quantum cryptography OR post-quantum OR elliptic curve",
            "tags": "(story,comment)",
            "hitsPerPage": 8
        })
        host = "hn.algolia.com"
        path = "/api/v1/search_by_date"
        url = f"https://{host}{path}?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "KryptografieBot/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            results = []
            for h in data.get("hits", []):
                text = h.get("title") or h.get("comment_text") or ""
                if text:
                    results.append(f"[HackerNews] {text[:220]}")
            return results
    except Exception as e:
        print("HackerNews fetch warning:", e)
        return []

import hashlib
import urllib.error

LAST_HASH = ""

def classify_sentiment(posts):
    or_key = os.getenv("OPENROUTER_API_KEY", "")
    if not or_key or or_key == "your_openrouter_key_here":
        return "conflict", "STATE: SPLIT_DEBATE // LIVE_HN_FEED_READY"

    prompt = (
        "Analyze these combined live posts from Farcaster (crypto community) and Hacker News (security engineers) "
        "regarding cryptography and quantum computing. Classify the blended sentiment into one of these states:\n"
        "- 'fortified': major post-quantum breakthrough or upgrade shipped\n"
        "- 'secure': calm/confident in current encryption\n"
        "- 'vigilant': active security audits or cautious monitoring\n"
        "- 'neutral': quiet or routine technical discussion\n"
        "- 'conflict': split debate or mixed opinions\n"
        "- 'breach': TOP PRIORITY OVERRIDE — choose 'breach' immediately whenever ANY post reports an active exploit, live cyberattack breach, broken encryption, or acute emergency alert (overrides 'anxious')\n"
        "- 'anxious': SECOND PRIORITY — choose 'anxious' whenever ANY post mentions CEO/industry warnings, funds moving/fleeing vulnerable addresses, wallet migration, or active migration talk (e.g. 'ACTIVE MIGRATION TALK'), even if other posts are neutral or split\n"
        "- 'breach': active exploit, broken encryption, or acute emergency alert\n"
        "Respond ONLY with valid JSON: {\"state\": \"fortified|secure|vigilant|neutral|conflict|anxious|breach\", \"summary\": \"SHORT_CAPS_STATUS_MAX_22_CHARS\"}\n\n"
        "Live Feed:\n" + "\n- ".join(posts[:14])
    )
    payload = json.dumps({
        "model": os.getenv("LLM_MODEL", "google/gemini-2.0-flash-001"),
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}, "reasoning": {"enabled": False}
    }).encode()

    or_url = "https://" + "openrouter" + ".ai" + "/api/v1/chat/completions"
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                or_url,
                data=payload,
                headers={
                    "Authorization": f"Bearer {or_key}",
                    "Content-Type": "application/json"
                }
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                res = json.loads(resp.read().decode())
                parsed = json.loads(res["choices"][0]["message"]["content"])
                state = parsed.get("state", "conflict")
                if state not in PRESETS:
                    state = "conflict"
                raw_sum = parsed.get("summary", "DUAL_FEED_SYNCED").rstrip("_")
                summary = raw_sum if len(raw_sum) <= 30 else raw_sum[:30].rsplit(" ", 1)[0]
                return state, f"STATE: {state.upper()} // {summary}"
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(10 * (attempt + 1))
                continue
            raise

def update_state_file():
    fc_posts = fetch_farcaster_casts()
    hn_posts = fetch_hackernews_posts()
    combined = fc_posts + hn_posts
    print(f"Fetched {len(fc_posts)} Farcaster + {len(hn_posts)} HackerNews posts.")

    if not combined:
        combined = ["No live posts fetched; holding baseline state."]

    global LAST_HASH
    feed_hash = hashlib.sha256("\n".join(combined).encode()).hexdigest()
    if feed_hash == LAST_HASH and os.path.exists("state.json"):
        print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}] No new posts — keeping current state (0 API calls).")
        return
    state_key, label = classify_sentiment(combined)
    LAST_HASH = feed_hash
    output = dict(PRESETS[state_key])
    output["label"] = label
    output["sources"] = {"farcaster_count": len(fc_posts), "hackernews_count": len(hn_posts)}
    output["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    live_top = fc_posts[0] if fc_posts else (hn_posts[0] if hn_posts else "")
    if live_top:
        clean_top = re.sub(r"<[^>]+>", " ", live_top)
        clean_top = " ".join(clean_top.split())
        output["top_reply"] = clean_top
    elif os.path.exists("state.json"):
        try:
            old_data = json.load(open("state.json"))
            if "top_reply" in old_data:
                output["top_reply"] = old_data["top_reply"]
        except Exception:
            pass

    with open("state.json", "w") as f:
        json.dump(output, f, indent=2)

    hue_names = {
        "fortified": "Royal Violet",
        "secure": "Sapphire Blue",
        "vigilant": "Cyan Blue",
        "neutral": "Silver Slate",
        "conflict": "Amber Yellow",
        "anxious": "Solar Orange",
        "breach": "Crimson Red",
        "blackout": "Obsidian Void"
    }
    meta = {
        "name": "Quantum Mood Rings ($KRYPT)",
        "description": "Quantum Mood Rings ($KRYPT) by iAIProductions — A living 3D onchain mood ring on Base that shifts color, energy, and traits every 5 minutes from real-time Farcaster and Hacker News quantum sentiment.",
        "image": "https://tsudhonihm.github.io/kryptografie/krypt_coa-token.gif",
        "animation_url": "https://tsudhonihm.github.io/kryptografie/index.html",
        "external_url": "https://tsudhonihm.github.io/kryptografie/",
        "attributes": [
            {"trait_type": "Network", "value": "Base"},
            {"trait_type": "Sentiment State", "value": state_key.capitalize()},
            {"trait_type": "Mood Ring Hue", "value": hue_names.get(state_key, output.get("ring_color", "Amber Yellow"))},
            {"trait_type": "Kinetic Mode", "value": output.get("mode", "").replace("-", " ").title()},
            {"trait_type": "Hex Signature", "value": output.get("hex_tag", "")},
            {"trait_type": "Signal Emblem", "value": output.get("emoji", "")},
            {"trait_type": "Farcaster Signal", "value": f"{len(fc_posts)} Casts"},
            {"trait_type": "Hacker News Signal", "value": f"{len(hn_posts)} Posts"}
        ]
    }
    with open("metadata.json", "w") as f:
        json.dump(meta, f, indent=2)

    print(f"[{output['updated_at']}] Updated state.json & metadata.json -> {state_key} ({label})")
    os.system('git add state.json metadata.json && git commit -m "Sync live sentiment & metadata" --quiet && git push --quiet')

if __name__ == "__main__":
    print("Kryptografie ($KRYPT) Dual-Source Poller started (5-min cycle)...")
    while True:
        try:
            update_state_file()
        except Exception as e:
            print("Poll error:", e)
        time.sleep(300)
