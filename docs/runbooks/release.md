# Runbook: Release a version of Boma

Owner: Collins Kiplimo · Last tested: not yet (written 2026-12-20)
Lifecycle: living (MUST be re-tested after any change to the system it describes)

This runbook turns the current state of Boma into a numbered version with a Git tag, so a test result can be traced to the exact code that produced it. A release is a tag on `main`. Nothing is deployed or published as a package.

## When to use this

When `develop` holds changes that Thornbench or another agent test will rely on. The first release, `v0.1.0`, is made when v1 meets the success metrics in `docs/brief.md`.

## Before you start

- Access required: push access to the GitHub repository; the Ubuntu laptop with the Docker lab running (`docs/runbooks/first-time-setup.md`).
- Information required: the new version number, from the table below.
- A `main` branch MUST exist on GitHub. `develop` is the default branch, where work happens; `main` holds only released code.

| What changed since the last release | Change the number like this |
|---|---|
| Fixes only | 0.1.0 to 0.1.1 |
| A new feature, or any change to the log's events, the action hash, the snapshot format or a service's interface | 0.1.1 to 0.2.0 |
| The log format and interfaces are stable and other projects depend on them | 0.x to 1.0.0 |

The first release keeps the number already in the code, 0.1.0.

## Steps

The examples use `0.1.0`. Replace it with your version.

1. Start a release branch from `develop`: `git switch develop`, `git pull`, then `git switch -c chore/release-0.1.0`. Expected result: `git status` shows the new branch and no uncommitted changes.
2. Set the version in `pyproject.toml` and in `src/boma/__init__.py`. Expected result: `grep -n '0.1.0' pyproject.toml src/boma/__init__.py` shows one line from each file.
3. In `CHANGELOG.md`, rename "Unreleased" to `0.1.0 (YYYY-MM-DD)` with today's date, and add an empty "Unreleased" heading above it. Expected result: the new version is the second heading.
4. Check the Docker lab: `bin/boma up`, then `bin/boma verify`. Expected result: every probe line and every check prints PASS. CI can't do this step, so don't skip it.
5. Commit and push: `git add pyproject.toml src/boma/__init__.py CHANGELOG.md`, then `git commit -m "chore: release 0.1.0"`, then `git push -u origin chore/release-0.1.0`. Expected result: the branch appears on GitHub.
6. Open a pull request and set its base to `main` (GitHub suggests `develop`, the default branch). Wait for the CI jobs `test` and `secret-scan` to pass, then merge it with a merge commit, not a squash, so `develop` and `main` keep a shared history. Expected result: both checks are green and the pull request is merged.
7. Tag the merged commit: `git switch main`, `git pull`, then `git tag -a v0.1.0 -m "Boma 0.1.0"`. Expected result: `git show v0.1.0 --stat` shows the release commit.
8. Push only that tag: `git push origin v0.1.0`. Expected result: the tag appears on GitHub.
9. Bring the release back into `develop`: `git switch develop`, `git merge main`, `git push`. Expected result: `develop` has the new changelog heading.

## How to confirm it worked

`git ls-remote --tags origin` lists `v0.1.0`, and the version is the same in the tag, `pyproject.toml`, `src/boma/__init__.py` and the newest numbered heading in `CHANGELOG.md`.

## If it did not work

- `bin/boma verify` fails: don't release. Fix the cause in its own change, then start again from step 1.
- CI fails on the pull request: fix it on the release branch. Don't tag until it passes.
- The tag is on the wrong commit and is not pushed: `git tag -d v0.1.0`, then repeat step 7.
- The tag is already pushed: don't move or delete it, because results may refer to it. Release the next fix version instead.
