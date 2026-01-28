#!/usr/bin/env python3

import argparse
import json
import os
import sys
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


def fetch_bytes(url):
    request = urllib.request.Request(
        url,
        headers=build_headers(),
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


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


def build_raw_url(repo_full_name, ref, path):
    safe_ref = urllib.parse.quote(ref, safe="/")
    safe_path = urllib.parse.quote(path, safe="/")
    return f"https://raw.githubusercontent.com/{repo_full_name}/{safe_ref}/{safe_path}"


def normalize_skill_path(path):
    trimmed = path.strip().lstrip("/")
    lower = trimmed.lower()
    if lower.endswith("/skill.md"):
        trimmed = trimmed[: -len("/skill.md")]
    return trimmed.rstrip("/")


def resolve_skill_md_path(skill_path):
    trimmed = skill_path.strip().lstrip("/")
    if trimmed.lower().endswith(".md"):
        return os.path.dirname(trimmed).rstrip("/"), trimmed
    normalized = normalize_skill_path(trimmed)
    return normalized, f"{normalized}/SKILL.md"


def ensure_directory(path):
    os.makedirs(path, exist_ok=True)


def install_skill(repo, skill_path, dest_root, ref=None, force=False):
    repo_url = f"{GITHUB_API_BASE}/repos/{repo}"
    repo_payload = fetch_json(repo_url)
    default_branch = repo_payload.get("default_branch") or "main"
    ref = ref or default_branch

    skill_path, skill_md_path = resolve_skill_md_path(skill_path)
    raw_skill_url = build_raw_url(repo, ref, skill_md_path)
    try:
        skill_md_bytes = fetch_bytes(raw_skill_url)
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and not skill_md_path.lower().endswith("/skill.md"):
            fallback_path = f"{skill_path}/skill.md"
            raw_skill_url = build_raw_url(repo, ref, fallback_path)
            skill_md_bytes = fetch_bytes(raw_skill_url)
            skill_md_path = fallback_path
        else:
            raise
    skill_md_text = skill_md_bytes.decode("utf-8", errors="replace")
    frontmatter = parse_frontmatter(skill_md_text)

    skill_name = frontmatter.get("name") or os.path.basename(skill_path)
    if not skill_name:
        raise RuntimeError("Unable to determine skill name from SKILL.md")

    dest_dir = os.path.join(dest_root, skill_name)
    if os.path.exists(dest_dir):
        if not force:
            raise RuntimeError(f"Destination already exists: {dest_dir}")
    ensure_directory(dest_dir)

    tree_url = f"{GITHUB_API_BASE}/repos/{repo}/git/trees/{urllib.parse.quote(ref)}?recursive=1"
    tree_payload = fetch_json(tree_url)
    tree = tree_payload.get("tree", [])
    prefix = f"{skill_path}/"
    files = [item for item in tree if item.get("type") == "blob" and item.get("path", "").startswith(prefix)]
    if not files:
        raise RuntimeError("No files found for the specified skill path.")

    for item in files:
        rel_path = item["path"][len(prefix) :]
        target_path = os.path.join(dest_dir, rel_path)
        ensure_directory(os.path.dirname(target_path))
        raw_url = build_raw_url(repo, ref, item["path"])
        data = fetch_bytes(raw_url)
        with open(target_path, "wb") as handle:
            handle.write(data)

    installed_skill_md = os.path.join(dest_dir, "SKILL.md")
    if not os.path.exists(installed_skill_md):
        raise RuntimeError("Install completed but SKILL.md is missing.")

    return dest_dir, skill_name


def main():
    parser = argparse.ArgumentParser(description="Install a Skill from GitHub.")
    parser.add_argument("--repo", required=True, help="GitHub repo in owner/repo format")
    parser.add_argument("--skill-path", required=True, help="Path to the skill directory or SKILL.md")
    parser.add_argument("--ref", help="Git ref (branch, tag, or SHA)")
    parser.add_argument("--dest-root", default=".cursor/skills", help="Destination root directory")
    parser.add_argument("--force", action="store_true", help="Overwrite if destination exists")
    args = parser.parse_args()

    try:
        dest_dir, skill_name = install_skill(
            args.repo, args.skill_path, args.dest_root, ref=args.ref, force=args.force
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Installed skill '{skill_name}' to {dest_dir}")


if __name__ == "__main__":
    main()
