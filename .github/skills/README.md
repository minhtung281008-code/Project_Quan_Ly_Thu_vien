# Copilot skills in this repository

GitHub Copilot discovers project skills from `.github/skills/<skill-name>/SKILL.md`. Imported folders keep their upstream references, scripts, required data, assets, and license files. Generated coverage artifacts are excluded.

## Upstream sources

| Repository | Source branch | Included |
|---|---|---:|
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | `main` | 6 skills |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | `main` | 25 skills |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `main` | 7 skills |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | `v8` | 1 skill |
| **Total** |  | **39 skills** |

These are vendored snapshots and do not update automatically. Review upstream changes and preserve each skill's required accompanying files and license notices when updating them.

Only skill directories are included; plugins, lifecycle hooks, agent personas, and package dependencies are not installed. The Agent Skills repository's `test-driven-development` skill is omitted because that name was already present in the user's global Copilot skills. The Graphify skill instructions are included, but the `graphifyy` CLI is not.
