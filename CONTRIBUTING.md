# Contributing to crimes.gtfs.zone

<!-- project-files:start -->
This Project welcomes contributions, suggestions, and feedback. All
contributions, suggestions, and feedback you submitted are accepted under the
[Project's license](./LICENSE.txt). You represent that if you do not own
copyright in the code that you have the authority to submit it under the
[Project's license](./LICENSE.txt). All feedback, suggestions, or contributions
are not confidential.

## Becoming a maintainer

Maintainers review and merge pull requests and decide on the direction of the
Project, as described in the [Governance document](./GOVERNANCE.md). Anyone
who contributes regularly through pull requests and shares the goal of simple,
reliable tools for transit operators can ask to become one, by opening an
issue or by writing to a maintainer listed in
[MAINTAINERS.md](./MAINTAINERS.md). The current maintainers decide by
consensus, and the new maintainer adds their name to MAINTAINERS.md in a pull
request.

Based on [GitHub's Minimum Viable Governance (MVG)](https://github.com/github/MVG).
Licensed under the [CC-BY 4.0 License](https://creativecommons.org/licenses/by/4.0/).
<!-- project-files:end -->

## Commit Message Guidelines

This project uses [Conventional Commits](https://www.conventionalcommits.org/) to automate versioning and changelog generation.

### Using Commitizen

Instead of `git commit`, use:

```bash
pnpm commit -- -s
```

This will prompt you to fill out the commit message following the conventional format. `git commit -s` also works, as long as the message is valid.

`cz` is the Python [Commitizen](https://commitizen-tools.github.io/commitizen/), not the npm package. Install it with:

```bash
pipx install commitizen
```

### Commit Message Format

Each commit message consists of a **type**, an optional **scope**, and a **subject**:

```
<type>(<scope>): <subject>
```

#### Types

- `feat`: A new feature (triggers minor version bump)
- `fix`: A bug fix (triggers patch version bump)
- `docs`: Documentation only changes
- `style`: Changes that don't affect the meaning of the code (white-space, formatting, etc)
- `refactor`: A code change that neither fixes a bug nor adds a feature
- `perf`: A performance improvement
- `test`: Adding missing tests or correcting existing tests
- `build`: Changes that affect the build system or external dependencies
- `ci`: Changes to CI configuration files and scripts
- `chore`: Other changes that don't modify src or test files
- `revert`: Reverts a previous commit

#### Breaking Changes

Add `BREAKING CHANGE:` in the commit body or add `!` after the type/scope to trigger a major version bump (minor while the version is `0.x`):

```bash
feat!: remove support for old API
```

### Examples

```bash
feat(crimes): convict feeds with unreadable route colours
fix(supersonic): ignore hops under 2 km
docs: update installation instructions
refactor: share the trip sequence between crimes
```

### Sign-off

Every commit is signed off (`git commit -s`), certifying the [Developer Certificate of Origin](https://developercertificate.org/) as in other OpenRail Association projects. To sign off commits already on a branch, run `git rebase --signoff main`.

## Versioning

Releases are made with [release-please](https://github.com/googleapis/release-please). On every push to `main` it opens or updates a release PR that bumps the version in `pyproject.toml`, `uv.lock`, `package.json` and `.release-please-manifest.json` from the Conventional Commits since the last release, and adds them to `CHANGELOG.md`. While the version is `0.x`, a breaking change bumps the minor version.

Merging the release PR tags the release (`v0.14.0`) and creates the GitHub release.

Pushing a version tag triggers `.github/workflows/build.yml`, which builds both images, pushes them to `ghcr.io/gtfs-zone/gtfs-zone-crimes` (the Dagster code location) and `ghcr.io/gtfs-zone/gtfs-zone-crimes-web` (the site), and records their digests in [gtfs-zone-infra](https://github.com/gtfs-zone/gtfs-zone-infra). ArgoCD then rolls them out to <https://crimes.gtfs.zone>.

## Development Workflow

1. Create a feature branch from `main`
2. Make your changes
3. Commit using `pnpm commit -- -s` (this ensures proper commit format and the [sign-off](#sign-off))
4. Push your branch and create a pull request
5. After merge to `main`, merge the release PR when ready to release

CI installs the Python, uv, node and pnpm versions in `.mise.toml`. Run `mise install` ([mise](https://mise.jdx.dev/)) to get the same ones.

## Adding a crime

1. A module in `src/gtfs_zone_crimes/crimes/` with a `CRIME = Crime(...)`: a slug, a scope (what it is judged on) and a judge returning a `Verdict`, or `None` when the feed cannot be judged.
2. Its entry in `CRIMES` in `src/gtfs_zone_crimes/registry.py`; the site lists crimes in this order, most notable first, so place it by notability.
3. Its write-up in `content/crimes/<slug>.md`: frontmatter `title` and `tagline` (and optionally `featured`, a feed id shown as Exhibit A), then the case against it, the law, and how to get pardoned.
4. Tests in `tests/` that convict and acquit it, starting from the clean fixture.

A new release judges every zip again, so a changed rule takes effect on the next run after the release. When a change could acquit feeds that did not change, bump the crime's `revision`: acquittals across a revision are dropped instead of pardoned, and the old revision's pardons are cleared.

## Git Hooks

Hooks are defined in `.pre-commit-config.yaml` and run by [prek](https://github.com/j178/prek). Install them once per clone:

```bash
uv tool install prek
prek install
```

- **pre-commit**: Runs the repo's checks
- **commit-msg**: Validates commit message format using commitizen

If your commit message doesn't follow the conventional format, the commit will be rejected with a helpful error message.
