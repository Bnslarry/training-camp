#!/usr/bin/env python3

import argparse
import json
import os
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request


GITHUB_API_BASE = "https://api.github.com"
USER_AGENT = "skill-lookup/1.0"


def get_token():
    token = os.environ.get("GITHUB_TOKEN")
    return token.strip() if token else None


def build_headers(accept_json=False):
    headers = {
        "User-Agent": USER_AGENT,
    }
    if accept_json:
        headers["Accept"] = "application/vnd.github+json"
    token = get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_json(url):
    request = urllib.request.Request(
        url,
        headers=build_headers(accept_json=True),
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore") if exc.fp else ""
        raise RuntimeError(f"GitHub API error {exc.code}: {body}") from exc


def fetch_text(url):
    request = urllib.request.Request(
        url,
        headers=build_headers(),
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return ""


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    frontmatter = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            frontmatter[key] = value
    return frontmatter


def normalize_keywords(query):
    raw = query.replace("/", " ").replace("_", " ")
    tokens = [token.strip().lower() for token in raw.split() if token.strip()]
    return tokens


def contains_non_ascii(text):
    return any(ord(ch) > 127 for ch in text)


def translate_query(query):
    encoded = urllib.parse.quote_plus(query)
    url = f"https://api.mymemory.translated.net/get?q={encoded}&langpair=auto|en"
    payload = fetch_json(url)
    data = payload.get("responseData", {})
    translated = (data.get("translatedText") or "").strip()
    if translated:
        return " ".join(translated.split())
    return query


def score_candidate(candidate, keywords):
    score = 0
    name = (candidate.get("name") or "").lower()
    description = (candidate.get("description") or "").lower()
    repo = (candidate.get("repo") or "").lower()
    path = (candidate.get("path") or "").lower()
    for token in keywords:
        if token in name:
            score += 5
        if token in description:
            score += 3
        if token in repo:
            score += 2
        if token in path:
            score += 1
    phrase = " ".join(keywords)
    if phrase and phrase in description:
        score += 5
    if candidate.get("name"):
        score += 2
    return score


def build_raw_url(repo_full_name, ref, path):
    safe_ref = urllib.parse.quote(ref, safe="/")
    safe_path = urllib.parse.quote(path, safe="/")
    return f"https://raw.githubusercontent.com/{repo_full_name}/{safe_ref}/{safe_path}"


def search_skills(query, limit):
    if not get_token():
        raise RuntimeError(
            "GITHUB_TOKEN is required for GitHub code search. Set GITHUB_TOKEN and retry."
        )
    encoded_query = urllib.parse.quote_plus(f"filename:SKILL.md {query}")
    url = f"{GITHUB_API_BASE}/search/code?q={encoded_query}&per_page={limit}"
    payload = fetch_json(url)
    return payload.get("items", [])


def get_repo_stars(repo_full_name, repo_api_url, cache):
    if repo_full_name in cache:
        return cache[repo_full_name]
    stars = None
    if repo_api_url:
        try:
            payload = fetch_json(repo_api_url)
            stars = payload.get("stargazers_count")
        except Exception:
            stars = None
    cache[repo_full_name] = stars
    return stars


def format_stars(stars):
    if stars is None:
        return "unknown"
    if stars >= 1000:
        value = stars / 1000
        if value >= 100:
            return f"{int(round(value))}k"
        return f"{value:.1f}k"
    return str(stars)


def format_item(item):
    stars = item.get("stars")
    stars_display = format_stars(stars)
    return textwrap.dedent(
        f"""
        - {item.get('name') or 'unknown'}
          description: {item.get('description') or 'n/a'}
          repo: {item.get('repo')} ({stars_display})
          path: {item.get('path')}
          install: python .cursor/skills/skill-lookup/scripts/skill_install.py --repo {item.get('repo')} --skill-path {item.get('skill_path')}
        """
    ).strip()


def main():
    parser = argparse.ArgumentParser(description="Search GitHub for SKILL.md files.")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--limit", type=int, default=20, help="Max results to fetch")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    query = args.query
    if contains_non_ascii(query):
        try:
            query = translate_query(query)
        except Exception:
            query = args.query
    items = search_skills(query, args.limit)
    if not items:
        print("No results found.")
        return

    candidates = []
    keywords = normalize_keywords(query)

    repo_star_cache = {}
    for item in items:
        repo = item.get("repository", {})
        repo_full_name = repo.get("full_name")
        repo_api_url = repo.get("url")
        default_branch = repo.get("default_branch") or "main"
        path = item.get("path")
        if not repo_full_name or not path:
            continue
        raw_url = build_raw_url(repo_full_name, default_branch, path)
        content = fetch_text(raw_url)
        frontmatter = parse_frontmatter(content)
        name = frontmatter.get("name")
        description = frontmatter.get("description")
        if not name:
            name = path.split("/")[-2] if "/" in path else "unknown"
        skill_path = path[:-len("/SKILL.md")] if path.endswith("/SKILL.md") else path
        stars = repo.get("stargazers_count")
        if stars is None:
            stars = get_repo_stars(repo_full_name, repo_api_url, repo_star_cache)
        candidate = {
            "name": name,
            "description": description,
            "repo": repo_full_name,
            "path": path,
            "skill_path": skill_path,
            "stars": stars,
        }
        candidate["score"] = score_candidate(candidate, keywords)
        candidates.append(candidate)

    if not candidates:
        print("No valid SKILL.md results found.")
        return

    top_matches = sorted(
        candidates,
        key=lambda item: (item.get("score", 0), item.get("stars") or 0),
        reverse=True,
    )[:3]
    top_stars = sorted(
        candidates,
        key=lambda item: (item.get("stars") or 0, item.get("score", 0)),
        reverse=True,
    )[:3]

    if args.json:
        print(
            json.dumps(
                {
                    "query": args.query,
                    "total": len(candidates),
                    "top_matches": top_matches,
                    "top_stars": top_stars,
                    "candidates": candidates,
                },
                indent=2,
            )
        )
        return

    print(f"Query: {args.query}")
    if query != args.query:
        print(f"Translated query: {query}")
    print(f"Candidates: {len(candidates)}")
    print("\nTop matches (relevance):")
    for item in top_matches:
        print(format_item(item))
    print("\nTop stars:")
    for item in top_stars:
        print(format_item(item))


if __name__ == "__main__":
    main()
