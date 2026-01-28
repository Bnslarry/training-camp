---
name: skill-lookup
description: Find and install remote Agent Skills from GitHub when no local Skill can handle the request. Use when the user asks to search for skills, install a skill, discover reusable capabilities, or mentions that no local Skill exists for a needed feature.
---

# Skill Lookup

Use this Skill to search GitHub for SKILL.md files, recommend top matches, and install a selected Skill into `.cursor/skills/`.

## Quick start

Search GitHub and show two Top 3 lists (best match + most stars):

```bash
python .cursor/skills/skill-lookup/scripts/skill_search.py "pdf form filling"
```

Install a selected Skill from the results:

```bash
python .cursor/skills/skill-lookup/scripts/skill_install.py --repo owner/repo --skill-path path/to/skill-dir
```

## Workflow

1. Translate non-English queries to English (via online translation). If translation fails, fall back to the original query, then search GitHub for candidate Skills with `scripts/skill_search.py`.
2. Present two recommendation lists:
   - Top 3 most relevant matches
   - Top 3 highest-starred matches
3. Ask the user which Skill to install (unless they already chose one).
4. Install the chosen Skill into `.cursor/skills/<skill-name>/` using `scripts/skill_install.py`.
5. Confirm the installed path and the Skill name.

## Output format

Always output two lists, even if they overlap:

1. **Top matches (relevance)**: 3 items, sorted by match score
2. **Top stars**: 3 items, sorted by repo stars

Each item should include:
- Skill name
- Description (from frontmatter)
- Repo and path
- Star count
- Install command

## Notes

- This Skill does not depend on MCP.
- GitHub API rate limits may apply; keep searches concise.
- Install only after the user confirms the target Skill.
