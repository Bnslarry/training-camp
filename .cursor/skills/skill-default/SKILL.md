---
name: skill-default
description: Document the default configuration for installing and creating new Skills, including the standard install location. Use when setting Skill defaults, onboarding, or deciding where to place a new Skill.
---

# Skill Default

This Skill documents the default configuration for Skill installation and creation in this workspace.

## Default location

All new Skills should be created under the project directory:

```
.cursor/skills/<skill-name>
```

This is the default path for both installing a new Skill and creating a new Skill from scratch.

## When to use this Skill

Use this Skill when:
- Deciding where to install a new Skill
- Creating a new Skill and choosing its directory
- Standardizing Skill paths for this project
- Onboarding collaborators to the Skill layout

## Instructions

1. **Always use the project default path**
   - Create new Skills under `.cursor/skills/`
   - Directory name must match the Skill `name` in frontmatter

2. **Create the Skill structure**

```bash
mkdir -p .cursor/skills/skill-name
```

3. **Add a SKILL.md with frontmatter**

```yaml
---
name: skill-name
description: Brief description of what this does and when to use it
---
```

4. **If a Skill exists elsewhere, move it to the default path**

```bash
mv /path/to/skill-name .cursor/skills/skill-name
```

## Examples

Create a new Skill:

```bash
mkdir -p .cursor/skills/skill-example
```

Verify location:

```bash
ls .cursor/skills/skill-example/SKILL.md
```

## Notes

- The default install and creation directory for this project is `.cursor/skills`.
- Use lowercase, hyphenated names for Skill directories and `name` fields.
