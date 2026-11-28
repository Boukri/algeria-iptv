import subprocess
import urllib.request

# 1. Verified YouTube Live channels (using updated handles)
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


def resolve_youtube_hls(yt_url: str) -> str | None:
    """Resolve a live YouTube URL into a direct .m3u8 manifest URL."""
    cmd = [
        "yt-dlp",
        "--no-warnings",
        "--no-playlist",
        "-g",
        "-f",
        "best[protocol^=m3u8]/best",
        yt_url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        if res.returncode != 0:
            return None
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        return lines[0] if lines and lines[0].startswith("http") else None
    except Exception:
        return None


def fetch_upstream_dz() -> list[str]:
    """Fetch existing working Algerian channels (TV2, TV4, AL24) from iptv-org."""
    try:
        req = urllib.request.Request(
            IPTV_ORG_DZ_URL, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
        return [
            line
            for line in raw.splitlines()
            if line.strip() and not line.startswith("#EXTM3U")
        ]
    except Exception:
        return []


def main():
    output = ["#EXTM3U"]

    # Append verified static streams from iptv-org (Canal Algérie, TV4, AL24 News)
    output.extend(fetch_upstream_dz())

    # Resolve live YouTube HLS streams
    for ch in YOUTUBE_CHANNELS:
        hls_url = resolve_youtube_hls(ch["url"])
        if hls_url:
            output.append(
                f'#EXTINF:-1 tvg-id="{ch["id"]}" group-title="{ch["group"]}",{ch["name"]}'
            )
            output.append(hls_url)

    print("\n".join(output))


if __name__ == "__main__":
    main()