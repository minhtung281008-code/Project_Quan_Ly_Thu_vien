# Consolidated Copilot Skills Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one repository skill file containing the complete text of all 54 old and newly imported skills, then push the verified changes to `main`.

**Architecture:** Keep the 39 existing project skill directories intact and create `.github/skills/libra-all-in-one/SKILL.md` as a single consolidated reference. Build its sections from the 39 repository copies and 15 global-only Superpowers skills, with provenance labels and the full MIT license text for the Superpowers source.

**Tech Stack:** Markdown, Python or PowerShell for one-time assembly and integrity verification, Git.

**Spec:** `docs/superpowers/specs/2026-12-06-consolidated-copilot-skills-design.md`

## Global Constraints

- Keep the existing 39 skill directories and their supporting resources unchanged.
- The 15 previously installed skills are from `obra/superpowers` and use its MIT license. Include source attribution and the full MIT license text in the consolidated file. Licenses for the 39 vendored skills remain in their existing skill directories.
- Group the 39 repository skills first and the 15 previously installed skills second, alphabetically within each group. Preserve source text; add only section labels and separators.
- Preserve the original relative references verbatim; document that the 15 legacy skills' companion files are not included.
- Push to `origin main` without force-pushing.

## Review Focus

- Missing or duplicate skill sections: verify exactly 54 unique names and each source appears once.
- Unicode or newline changes: compare extracted section text with each source after normalizing line endings only.
- Nested source frontmatter: ensure it remains section content and only the bundle's first frontmatter block defines the Copilot skill.
- Legacy relative resource links: preserve them and make the clone limitation explicit in the manifest.
- License completeness: include the full Superpowers MIT license text and keep the original 39 license files untouched.

---

### Task 1: Building and publishing the consolidated skill

**Files:**
- Create: `.github/skills/libra-all-in-one/SKILL.md`
- Modify: `.github/skills/README.md`
- Include existing pending skill import: `.github/skills/` and `docs/superpowers/specs/2026-12-06-repo-level-copilot-skills-design.md`
- Include: `docs/superpowers/specs/2026-12-06-consolidated-copilot-skills-design.md`
- Create: `docs/superpowers/plans/2026-12-06-consolidated-copilot-skills.md`

**Interfaces:**
- Consumes: 39 source documents at `.github/skills/<name>/SKILL.md`; 15 legacy source documents at `C:\Users\AD\.copilot\skills\<name>\SKILL.md`.
- Produces: `.github/skills/libra-all-in-one/SKILL.md`, with one top-level skill identity and 54 labeled source sections.

- [ ] **Step 1: Check branch and source inventory**

Run `git status --short --branch`, `git fetch origin`, and compare local `main` with `origin/main`. Confirm the project has 39 existing skill directories and the global-only list has the 15 names recorded in the design. Stop and reconcile if `main` has diverged; never force-push.

- [ ] **Step 2: Assemble the bundle**

Create one outer frontmatter block with `name: libra-all-in-one` and a description directing Copilot to use only the relevant section. Append all 39 repository skill documents alphabetically under a “Newly imported skills” group, followed by all 15 global-only documents alphabetically under a “Previously installed skills” group. Label each section with its skill name and source path. Include the full `obra/superpowers` MIT license text and attribution after the skill sections.

- [ ] **Step 3: Update the skills manifest**

Update `.github/skills/README.md` to distinguish the 39 standalone skill directories from the 54-section all-in-one bundle. Identify `obra/superpowers` as the source for the 15 legacy sections and state that their companion resources are not bundled, so their relative references may not resolve in a fresh clone.

- [ ] **Step 4: Verify the assembled content**

Run a one-off integrity check against all 54 source files. Confirm the top-level frontmatter, exactly 54 unique labeled sections, every original source document included once with only line-ending normalization, the full MIT license text, and unchanged hashes for all 39 existing skill directories. Run `git diff --check` and `python -m unittest discover -s tests -v`.

Expected: 54/54 sections match; existing skill hashes are unchanged; no whitespace errors; all application tests pass.

- [ ] **Step 5: Commit and push**

Review `git diff --stat` and `git status --short`; stage only the intended skill and documentation paths. Commit with:

```text
docs: consolidate all repository copilot skills

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
```

Push with `git push origin main`. Verify the local commit equals `origin/main` and the worktree is clean.
