# Fh_Report plugin — notes for Claude

## Version layout (do not break)

- `PLUGIN_RELEASE` in `plugins/fh_report/version.py` is the single source of the release version.
  `__version__` in the same file is DCSServerBot's database-schema version: leave it at `"1.0"`
  (the core expects `major.minor` there and logs `migrated to version ...` when it changes).
- `commands.py` keeps the **bridge line** `FH_REPORT_RELEASE = "x.y.z"`, equal to `PLUGIN_RELEASE`
  (a test checks it). Installations older than 14.6.1 validate a downloaded release by
  reading that exact line, so every release must carry it or `/fh_report upgrade` refuses to
  jump straight to it. Bump it together with `PLUGIN_RELEASE`; never rename it.
- The older upgrade also copies only the files it knows. Do not add files under `plugins/fh_report/`
  without reading the compatibility tests at the end of `tests/test_release_version.py`.

## Commit titles and GitHub Actions (do not break)

- Start the first line of every commit with the release it carries: `14.6.25 · what changed`. That line is
  the title of the run in the Actions list and the end of a long one is cut off, so the version must come
  first, never in brackets at the end.
- The jobs of `build-config-editor.yml` carry the version too (`Tests (Ver. x)`, `Build exe (Ver. x)`, read from
  `PLUGIN_RELEASE`); that only shows inside a run. The workflow runs only for commits that touch `tools/`, the
  schema or the workflow itself.

## Describing an option (do not break)

- Every option of `fh_report.yaml` is described once, in `tools/fh_report_options.yaml` (section, one
  line `desc`, default, release it appeared in, and its `help`: the exact comment text of the header). Change
  it there and run `python tools/sync_option_docs.py`: it writes the `desc` lines of the schema, the copy of
  the schema inside `migrate_config.py`, `HEADER_COMMENT` in `migrate_config.py` and the header of
  `config/plugins/fh_report.yaml`. Do not edit those by hand. A test fails if they are out of date.
- The README option table is written by hand (grouped rows, links); a test only checks that every option is in it.
- pykwalify refuses unknown keys in a schema rule (only `desc` and `example` are allowed), so sections and
  release numbers live in the catalog only. Add a new option to the catalog, the schema, `migrate_config.py`
  and the README together; the tests say which one is missing.

## Pending: retire the bridge line at the next major release (15.x.x)

Decision of the owner (do it only when the owner publishes 15.x.x; ask first):

1. Remove the `FH_REPORT_RELEASE` line and its comment from `commands.py`.
2. Remove from `tests/test_release_version.py` the bridge tests (`test_bridge_*`,
   `test_the_bridge_line_is_not_used_by_the_code`) and the compatibility tests at the end of the
   file (`OLD_UPGRADE_FILES`, `DELIVERED_BY_MIGRATE_CONFIG`).
3. Update the "Versioning" part of `README.md` and the comment above the line.
4. Say it in the release notes: anyone coming from a version older than the **first published
   release that carries the bridge line** (the first release published after 14.6.0) must
   update with `install.cmd`, not with `/fh_report upgrade`, which refuses that jump.

## Contributions to DCSServerBot (decisions of the owner)

Fh_Report now lives in DCSServerBot as the `foothold` plugin; changes go there as pull requests against its
`development` branch, from the owner's fork.

- Ask for the owner's express confirmation before pushing to the fork or preparing a pull request.
- Commits are authored by the owner alone: no `Co-Authored-By` and no session line.
- The pull request description ends with exactly: `Tests prepared with AI assistance (Claude), passed.`
  Only use it when the tests really passed; if one did not, say so before writing it.
- The owner opens the pull request themselves, step by step; send a Spanish translation of any English text
  given to them.

### How DCSServerBot does things (check before coding there)

Learned from Special K's review of the migration pull request. Before writing anything, look at `core/plugin.py`
and at how another plugin of the bot solves the same thing, and use that place instead of inventing one.

- One-time work and migrations of files go in `async def install(self) -> bool`: call `super().install()` first,
  return its result, and reload with `self.locals = self.read_locals()` if the configuration changed. Do not
  override `read_locals()` for this. Examples: `funkman` and `gamemaster`.
- `cog_load()` calls `install()` at every start, but `super().install()` returns True only the first time. Work
  that may have to wait for the user must check its own conditions, not that result.
- Database changes: `db/tables.sql`, `db/update_v<version>.sql` and `migrate(new_version, conn)`, driven by
  `__version__` of the plugin.
- `commands:` in a plugin's yaml renames commands and changes their roles; it is applied in the constructor, so
  apply it again (`change_commands`) if the configuration is reloaded there.
- Commit messages: `BUGFIX:`, `ENHANCEMENTS:` or `CHANGES:` on the first line, then a list with `- `.
- Changes of others arrive daily: fetch `development` before starting and again before pushing.
- Test against the real core (its `requirements.txt` in a venv, a temporary PostgreSQL), not only with the stubs
  of `tests/foothold_report_stubs`, and on the owner's bot when something runs at startup.
- `_init_db()` reaches the plugin's version by adding 1 to the minor number, so a stored version with a lower major
  (`0.1` against `1.0`) never ends and the bot hangs at startup. Never raise the major of `__version__`. Special K
  does not want the core changed for this: not every version has an update file, so it cannot skip numbers.
- Test installs and updates against an empty database AND one that holds each version the plugin has ever had
  (`git log -- plugins/<name>/version.py`).
- The console's config page (`services/webservice/configgen.py`, `scopes.py`, `settings_scope.html`,
  `_scope_fields.html`) is ONE default editor for every plugin, service and extension yaml. Special K welcomes
  improvements to it, but they must not break the others: make them opt-in from the schema, and prove it by
  rendering the page of every other yaml with the old and the new code and comparing the HTML. A page of its own
  is possible with a `webui.py` in the plugin; in `foothold` that is already Leka's config manager.
- Tell Special K to review changes of shared code, and test them quickly before opening the pull request.
