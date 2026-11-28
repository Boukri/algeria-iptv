import subprocess
import sys
import urllib.request

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 1. EPTV State Channels (TV1, TV3, TV5, TV6) with required Referer headers
EPTV_CHANNELS = [
    {
        "id": "TV1.dz",
        "name": "TV1 (Programme National)",
        "group": "Algeria National",
        "url": "http://185.9.2.18/chid_346/index.m3u8",
        "referrer": "http://entv.dz/",
        "always_include": True,  # Keep even if GitHub US runner is geo-blocked
    },
    {
        "id": "TV1.entv.dz",
        "name": "TV1 (ENTV Official Web)",
        "group": "Algeria National",
        "url": "https://ch1.entv.dz/live/index.m3u8",
        "referrer": "https://www.entv.dz/",
        "always_include": False,  # Intermittent / event-based stream
    },
    {
        "id": "TV3.dz",
        "name": "TV3 (Algérie 3)",
        "group": "Algeria National",
        "url": "http://185.9.2.18/chid_348/index.m3u8",
        "referrer": "http://entv.dz/",
        "always_include": True,
    },
    {
        "id": "TV5.dz",
        "name": "TV5 (Coran TV)",
        "group": "Algeria Religious",
        "url": "http://185.9.2.18/chid_350/index.m3u8",
        "referrer": "http://entv.dz/",
        "always_include": True,
    },
    {
        "id": "TV6.dz",
        "name": "TV6 (El Djazairia Youth/Sport)",
        "group": "Algeria National",
        "url": "http://185.9.2.18/chid_351/index.m3u8",
        "referrer": "http://entv.dz/",
        "always_include": True,
    },
]

# 2. Verified YouTube Live Channels
YOUTUBE_CHANNELS = [
    {
        "id": "ennahar",
        "name": "Ennahar TV",
        "group": "Algeria News",
        "url": "https://www.youtube.com/@Ennahartvonline/live",
    },
    {
        "id": "echorouk_news",
        "name": "Echorouk News",
        "group": "Algeria News",
        "url": "https://www.youtube.com/@Echourouk_news/live",
    },
    {
        "id": "elbilad",
        "name": "El Bilad TV",
        "group": "Algeria News",
        "url": "https://www.youtube.com/@elbiladtvofficiel/live",
    },
    {
        "id": "echorouk_tv",
        "name": "Echorouk TV",
        "group": "Algeria General",
        "url": "https://www.youtube.com/@echorouktvextra/live",
    },
    {
        "id": "elheddaf",
        "name": "El Heddaf TV",
        "group": "Algeria Sports",
        "url": "https://www.youtube.com/@ElheddafTVCompte/live",
    },
    {
        "id": "samira_tv",
        "name": "Samira TV",
        "group": "Algeria Lifestyle",
        "url": "https://www.youtube.com/@SamiraTvPrincipale/live",
    },
]

IPTV_ORG_DZ_URL = "https://iptv-org.github.io/iptv/countries/dz.m3u"


def verify_hls_stream(url: str, referrer: str) -> bool:
    """Verify the URL responds with HTTP 200 and a valid #EXTM3U manifest."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": DEFAULT_UA,
                "Referer": referrer,
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = resp.read(512).decode("utf-8", errors="ignore")
            return resp.status == 200 and "#EXTM3U" in body
    except Exception as exc:
        print(f"[WARN] Verification failed for {url}: {exc}", file=sys.stderr)
        return False


def resolve_youtube_hls(yt_url: str) -> str | None:
    """Resolve a live YouTube URL into a direct .m3u8 manifest URL."""
    cmd = [
        "yt-dlp",
        "--no-warnings",
        "--no-playlist",
        "--extractor-args",
        "youtube:player_client=ios,android",
        "-g",
        "-f",
        "best[protocol^=m3u8]/best",
        yt_url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        if res.returncode != 0:
            print(
                f"[WARN] yt-dlp failed for {yt_url}: {res.stderr.strip()}",
                file=sys.stderr,
            )
            return None
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        return lines[0] if lines and lines[0].startswith("http") else None
    except Exception as exc:
        print(f"[WARN] Exception resolving {yt_url}: {exc}", file=sys.stderr)
        return None


def fetch_upstream_dz() -> list[str]:
    """Fetch existing working Algerian channels (TV2, TV4, AL24) from iptv-org."""
    try:
        req = urllib.request.Request(
            IPTV_ORG_DZ_URL, headers={"User-Agent": DEFAULT_UA}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
        return [
            line
            for line in raw.splitlines()
            if line.strip() and not line.startswith("#EXTM3U")
        ]
    except Exception as exc:
        print(f"[WARN] Failed to fetch iptv-org dz.m3u: {exc}", file=sys.stderr)
        return []


def main():
    output = ["#EXTM3U"]

    # 1. EPTV State Channels (TV1, TV3, TV5, TV6)
    for ch in EPTV_CHANNELS:
        reachable = verify_hls_stream(ch["url"], ch["referrer"])
        if reachable or ch.get("always_include"):
            status_tag = "verified" if reachable else "unverified-from-gh-runner"
            print(f"[INFO] Adding {ch['name']} ({status_tag})", file=sys.stderr)
            output.append(
                f'#EXTINF:-1 tvg-id="{ch["id"]}" group-title="{ch["group"]}",{ch["name"]}'
            )
            output.append(f'#EXTVLCOPT:http-referrer={ch["referrer"]}')
            output.append(f"#EXTVLCOPT:http-user-agent={DEFAULT_UA}")
            output.append(ch["url"])

    # 2. Upstream verified streams (TV2 Canal Algérie, TV4, AL24 News)
    output.extend(fetch_upstream_dz())

    # 3. Live YouTube HLS streams
    for ch in YOUTUBE_CHANNELS:
        hls_url = resolve_youtube_hls(ch["url"])
        if hls_url:
            print(f"[INFO] Resolved YouTube live: {ch['name']}", file=sys.stderr)
            output.append(
                f'#EXTINF:-1 tvg-id="{ch["id"]}" group-title="{ch["group"]}",{ch["name"]}'
            )
            output.append(hls_url)

    print("\n".join(output))


if __name__ == "__main__":
    main()