"""Fetch live GitHub & Bangalore weather data and regenerate Pixel Studio README assets."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from hero_renderer import render_hero_gif
from svg_cards import (
    render_about_svg,
    render_activity_svg,
    render_projects_divider_svg,
    render_repo_card_svg,
    render_stats_svg,
)

USERNAME = "Abhishek-Gond-1387"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
CACHE_PATH = ROOT_DIR / "scripts" / "cache_snapshot.json"

FEATURED_REPOS = [
    ("Abacus", "abacus", "abacus", "Python", "Research prototype for checking precise claims about Python functions."),
    ("SafarSetu", "safarsetu", "safarsetu", "Python", "Multimodal Transit Assistant for Delhi/NCR with routing & live vehicles."),
    ("TBO_Multi_Supplier_Optimization", "tbo", "tbo", "HTML", "Multi-supplier optimization platform for Hotels & Sightseeing discovery."),
    ("Leetcode-Solutions", "leetcode", "leetcode", "Java", "A collection of LeetCode questions to ace the coding interview!"),
    ("DSV_LAB_EXP", "dsv", "dsv", "Jupyter Notebook", "DSV Lab Experiments 01-10 in Jupyter Notebooks."),
    ("Abhishek-Gond-1387", "profile", "mascot", "Markdown", "GitHub Profile README & Pixel Studio showcase."),
]

SHORT_REPO = {
    "TBO_Multi_Supplier_Optimization": "TBO",
    "Leetcode-Solutions": "LC",
    "CodeForces-Solutions": "CF",
    "DSA-Code-Submission": "DSA",
    "Abhishek-Gond-1387": "PROFILE",
}


def _http_get(url: str, accept: str = "application/vnd.github+json") -> tuple[bytes, dict[str, str]]:
    headers = {"User-Agent": "PixelStudio-Generator/1.0", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read(), {k.lower(): v for k, v in resp.headers.items()}


def _format_commit_line(repo_name: str, msg: str) -> str:
    tag = SHORT_REPO.get(repo_name, repo_name[:10])
    clean_msg = re.sub(r"^(feat|fix|chore|docs)\([^)]*\):\s*", "", msg, flags=re.I)
    return f"{tag}: {clean_msg}"[:20].rstrip()


def _parse_contributions(html_text: str) -> tuple[int, int, int, list[list[int]]]:
    m_tot = re.search(r"(\d[\d,]*)\s+contributions\s+in\s+the\s+last\s+year", html_text)
    this_year = int(m_tot.group(1).replace(",", "")) if m_tot else 0

    days = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html_text)
    if not days:
        raw = re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html_text)
        days = [(d, lvl) for lvl, d in raw]
    days.sort()

    best_streak = 0
    cur = 0
    for _, lvl in days:
        if int(lvl) > 0:
            cur += 1
            best_streak = max(best_streak, cur)
        else:
            cur = 0

    current_streak = 0
    for idx, (_, lvl) in enumerate(reversed(days)):
        if int(lvl) > 0:
            current_streak += 1
        elif idx == 0:
            continue
        else:
            break

    weeks: list[list[int]] = []
    cur_week: list[int] = []
    for d_str, lvl in days:
        dt = datetime.strptime(d_str, "%Y-%m-%d")
        dow = (dt.weekday() + 1) % 7
        if not cur_week and dow > 0:
            cur_week.extend([0] * dow)
        cur_week.append(int(lvl))
        if len(cur_week) == 7:
            weeks.append(cur_week)
            cur_week = []
    if cur_week:
        while len(cur_week) < 7:
            cur_week.append(0)
        weeks.append(cur_week)

    return this_year, current_streak, best_streak, weeks


def fetch_github_data(username: str) -> dict:
    cached = {}
    if CACHE_PATH.exists():
        cached = json.loads(CACHE_PATH.read_text(encoding="utf-8"))

    try:
        user_bytes, _ = _http_get(f"https://api.github.com/users/{username}")
        user = json.loads(user_bytes.decode("utf-8"))
        repos_bytes, _ = _http_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
        repos = json.loads(repos_bytes.decode("utf-8"))
        repo_map = {r["name"]: r for r in repos}
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)

        total_commits = 0
        recent_commits: list[tuple[str, str, str]] = []
        lang_counts: dict[str, int] = {}

        for r in repos:
            rname = r["name"]
            if r.get("language"):
                lang_counts[r["language"]] = lang_counts.get(r["language"], 0) + 1
            c_bytes, hdrs = _http_get(f"https://api.github.com/repos/{username}/{rname}/commits?per_page=3")
            c_list = json.loads(c_bytes.decode("utf-8"))
            link = hdrs.get("link", "")
            m = re.search(r'page=(\d+)>; rel="last"', link)
            if m:
                # per_page=3 -> estimate exact count with per_page=1 only when needed
                p1_bytes, p1_hdrs = _http_get(f"https://api.github.com/repos/{username}/{rname}/commits?per_page=1")
                m1 = re.search(r'page=(\d+)>; rel="last"', p1_hdrs.get("link", ""))
                total_commits += int(m1.group(1)) if m1 else len(c_list)
            else:
                total_commits += len(c_list)
            for c in c_list:
                msg = c["commit"]["message"].splitlines()[0].strip()
                dt = c["commit"]["author"]["date"]
                recent_commits.append((dt, rname, msg))

        recent_commits.sort(reverse=True)
        commit_lines = [_format_commit_line(rname, msg) for _, rname, msg in recent_commits[:8]]

        pr_bytes, _ = _http_get(f"https://api.github.com/search/issues?q=author:{username}+type:pr")
        pull_reqs = int(json.loads(pr_bytes.decode("utf-8")).get("total_count", 0))

        top_langs = [k for k, _ in sorted(lang_counts.items(), key=lambda kv: -kv[1])]
        for extra in ("Python", "JavaScript", "TypeScript", "Java", "HTML", "Jupyter Notebook"):
            if extra not in top_langs:
                top_langs.append(extra)

        data = {
            "name": user.get("name") or username,
            "followers": int(user.get("followers", 0)),
            "public_repos": int(user.get("public_repos", len(repos))),
            "total_stars": total_stars,
            "total_commits": total_commits,
            "pull_reqs": pull_reqs,
            "commit_lines": commit_lines,
            "languages": top_langs,
            "repo_map": {
                k: {
                    "language": v.get("language"),
                    "description": v.get("description"),
                    "stargazers_count": v.get("stargazers_count", 0),
                }
                for k, v in repo_map.items()
            },
        }
        avatar_url = user.get("avatar_url")
    except Exception as exc:
        if not cached:
            raise
        print(f"Using cached GitHub REST snapshot ({exc})")
        data = dict(cached)
        avatar_url = None

    # Always try live GitHub contributions HTML (no API rate limit!)
    try:
        contrib_bytes, _ = _http_get(f"https://github.com/users/{username}/contributions", accept="text/html")
        this_year, current_streak, best_streak, weeks = _parse_contributions(
            contrib_bytes.decode("utf-8", errors="replace")
        )
        data["this_year"] = this_year
        data["current_streak"] = current_streak
        data["best_streak"] = best_streak
        data["weeks"] = weeks
    except Exception as exc:
        if "weeks" not in data:
            raise
        print(f"Using cached contributions snapshot ({exc})")

    avatar_path = ASSETS_DIR / "avatar.jpg"
    if avatar_url:
        try:
            av_bytes, _ = _http_get(avatar_url, accept="image/*")
            avatar_path.write_bytes(av_bytes)
        except Exception:
            pass
    data["avatar_path"] = str(avatar_path)

    # Persist snapshot (without avatar_path object) for offline/rate-limit resilience
    snap = {k: v for k, v in data.items() if k != "avatar_path"}
    CACHE_PATH.write_text(json.dumps(snap, indent=2), encoding="utf-8")
    return data


def fetch_bangalore_weather() -> tuple[int, bool, int, int]:
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    weather_code = 3
    is_day = 6 <= now_ist.hour < 18
    try:
        w_bytes, _ = _http_get(
            "https://api.open-meteo.com/v1/forecast?latitude=12.9716&longitude=77.5946"
            "&current=weather_code,is_day&timezone=Asia%2FKolkata",
            accept="application/json",
        )
        cur = json.loads(w_bytes.decode("utf-8")).get("current", {})
        weather_code = int(cur.get("weather_code", weather_code))
        is_day = bool(cur.get("is_day", 1 if is_day else 0))
    except Exception:
        pass
    return weather_code, is_day, now_ist.hour, now_ist.minute


def main():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    gh = fetch_github_data(USERNAME)
    weather_code, is_day, hour, minute = fetch_bangalore_weather()

    render_hero_gif(
        ASSETS_DIR / "hero.gif",
        name_text=gh["name"],
        commit_lines=gh["commit_lines"],
        languages=gh["languages"],
        weather_code=weather_code,
        is_day=is_day,
        hour=hour,
        minute=minute,
    )

    bio = "CSE student & AI/Data Science developer. Building Abacus, SafarSetu & Finance."
    avatar_path = Path(gh["avatar_path"])
    for theme in ("dark", "light"):
        render_about_svg(
            ASSETS_DIR / f"about-{theme}.svg",
            theme_name=theme,
            name=gh["name"],
            bio=bio,
            location="Bangalore, Karnataka, India",
            followers=gh["followers"],
            repos=gh["public_repos"],
            stars=gh["total_stars"],
            avatar_path=avatar_path,
        )
        render_stats_svg(
            ASSETS_DIR / f"stats-{theme}.svg",
            theme_name=theme,
            commits=gh["total_commits"],
            pull_reqs=gh["pull_reqs"],
            stars=gh["total_stars"],
            best_streak=gh["best_streak"],
        )
        render_projects_divider_svg(ASSETS_DIR / f"projects-divider-{theme}.svg", theme_name=theme)

        for repo_name, slug, icon_key, fallback_lang, fallback_desc in FEATURED_REPOS:
            meta = gh["repo_map"].get(repo_name, {})
            lang = meta.get("language") or fallback_lang
            raw_desc = meta.get("description") or fallback_desc
            clean_desc = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw_desc).strip()
            stars = int(meta.get("stargazers_count", 0))
            render_repo_card_svg(
                ASSETS_DIR / f"repo-{slug}-{theme}.svg",
                theme_name=theme,
                name=repo_name,
                description=clean_desc,
                language=lang,
                stars=stars,
                icon_key=icon_key,
            )

        render_activity_svg(
            ASSETS_DIR / f"activity-{theme}.svg",
            theme_name=theme,
            weeks=gh["weeks"],
            current_streak=gh["current_streak"],
            best_streak=gh["best_streak"],
            this_year=gh["this_year"],
        )

    print("Generated all Pixel Studio assets in", ASSETS_DIR)


if __name__ == "__main__":
    main()
