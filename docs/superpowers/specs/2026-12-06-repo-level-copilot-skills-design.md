# Repo-Level Copilot Skills — Design

## Intent

Make the 39 newly installed skills from the four selected repositories available to Copilot in this project, rather than only in the user's global skills folder.

## Approaches

1. **Copy all 39 complete skill directories into `.github/skills/` (selected).** Preserve each skill's references, scripts, required data, assets, and license files so relative resources continue to work. Exclude generated coverage artifacts that are not referenced by a skill.
2. **Copy only each `SKILL.md`.** This is smaller, but skills that depend on bundled files may not work.
3. **Add only a list of the repositories to project documentation.** This records provenance but does not make the skills available to Copilot.

## Goals

- Add the 39 skills already installed globally: Ponytail (6), Agent Skills (25), UI UX Pro Max (7), and Graphify (1).
- Keep each skill in its own Copilot-compatible directory and preserve its supporting files and license notices.
- Omit the unreferenced generated coverage files `ui-styling/scripts/.coverage` and `ui-styling/scripts/tests/coverage-ui.json`; they are test outputs, not skill resources.
- Add a small source manifest at `.github/skills/README.md` with repository, branch, and skill-count details.
- Leave application code and existing project behavior unchanged.

## Non-goals

- Add packages, run skill scripts, install plugins or hooks, or configure always-on agent instructions.
- Copy the pre-existing global `test-driven-development` skill; it was not part of the 39 newly installed skills because that name already existed globally.
- Push or publish the change without a separate user instruction.

## Constraints

- The project currently has no skill directory. `.github/skills/<skill-name>/SKILL.md` is the project-level location selected for GitHub Copilot.
- Source files are the already installed user-level skill copies under `C:\Users\AD\.copilot\skills`.
- These are vendored snapshots and will not update automatically when upstream repositories change.

## Acceptance criteria

- `.github/skills/` contains exactly the 39 selected skill directories, each with a `SKILL.md`.
- Bundled required relative resources and license notices are preserved; unreferenced generated coverage artifacts are omitted; no existing project files are overwritten.
- The source manifest identifies all four upstream repositories and their source branches.
- The existing Python test suite still passes.
