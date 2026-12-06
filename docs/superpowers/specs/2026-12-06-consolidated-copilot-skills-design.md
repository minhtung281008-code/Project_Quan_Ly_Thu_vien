# Consolidated Copilot Skills — Design

## Intent

Create one repository skill file that is easy to show to a reviewer and provides a single place to browse the user's old and newly imported skill instructions.

## Approaches

1. **Combine all 54 full `SKILL.md` files into one skill (selected).** Keep each source's full text under a clearly labeled section in one `.github/skills/libra-all-in-one/SKILL.md`. This meets the user's request for one file containing the old and new skills.
2. **Create a short catalog/router.** This would be lighter for Copilot and keep links to each complete skill, but would not put the full instructions in one file.
3. **Keep the skills separate.** This preserves the best per-skill discovery and resource resolution, but does not provide the requested consolidated file.

## Goals

- Include all 54 skills available in the user's global skill directory: the 39 already vendored in this repo and 15 previously installed skills that are not yet in the repo.
- Preserve the full text of every source `SKILL.md`, including its original metadata, and label each section with its skill name and source.
- Keep the existing 39 skill directories and their supporting resources unchanged.
- Document the consolidated file and its scope in `.github/skills/README.md`.
- Commit and push the verified changes to the existing `main` branch without force-pushing.

## Non-goals

- Replace or delete the individually vendored skills.
- Copy all support assets or resource directories for the 15 previously installed skills.
- Rewrite, summarize, reconcile, or modernize upstream skill instructions.
- Change application code, install dependencies, or run skill scripts.

## Constraints and limitations

- The 54 source `SKILL.md` files total about 630 KB and 13,259 lines.
- The new file has one Copilot skill identity and a top-level description; it cannot provide 54 separate skill triggers. Its sections are a consolidated reference, while the existing 39 skills remain individually discoverable.
- Relative references in the source text are retained as written. Companion files for the 15 previously installed skills are not included, so those references may not resolve in a fresh clone.
- The 15 previously installed skills are from `obra/superpowers` and use its MIT license. Include source attribution and the full MIT license text in the consolidated file. Licenses for the 39 vendored skills remain in their existing skill directories.
- Group the 39 repository skills first and the 15 previously installed skills second, alphabetically within each group. Preserve source text; add only section labels and separators.

## Acceptance criteria

- `.github/skills/libra-all-in-one/SKILL.md` contains all 54 unique source skill documents, each exactly once and under a visible name/source heading.
- The consolidated skill has one valid top-level frontmatter block with a name and a description that instructs Copilot to use only the relevant section.
- Attribution and applicable license notices are present, and the original 39 skill directories remain unchanged.
- `.github/skills/README.md` explains the aggregate file, its source groups, and the resource-reference limitation.
- The existing application tests pass, and the consolidated content is checked against every source file before commit and push.
