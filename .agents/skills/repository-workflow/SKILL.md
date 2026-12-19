---
name: repository-workflow
description: Use for development, fixes, reviews and handoffs across the mdmarinato projects to follow their English documentation, verification and pull request conventions.
---

# Repository workflow

- Write code, comments, filenames, documentation, release notes, commits and pull requests in clear English. Preserve source identifiers, file formats, public APIs and third-party attribution.
- Inspect the current branch, local edits, open PRs, contribution guide and CI before changing files. Continue an existing PR for the same work when possible. Keep one focused branch and PR per related group of improvements, based on main.
- Follow the existing layout. Keep useful source, tests, examples, release artifacts and concise guides. Remove duplication in the area being changed. Keep caches, private inputs, logs and generated test reports out of Git. Preserve release history, tags, checksums and unrelated user files.
- Reproduce bugs, identify the cause and check a regression that would have failed before the fix. For optimizations, compare equivalent workloads. Resolve conflicts by checking the intent and behavior of both sides. Prefer simple logic and reuse proven implementations.
- Run the relevant project checks, review the diff and run git diff --cached --check. State exactly what passed, failed or remains untested. Distinguish software validation from hardware evidence.
- Record each verified advance as a focused commit on the PR branch. Push the branch and open a new PR for a new group of changes. Update that PR as the work progresses. Keep a concise English handoff with the goal, decisions, commands, results, remaining limits and next reproducible step. Include the PR link in the response. If access is unavailable, preserve commits locally and identify the blocker. Never merge, publish a release or deploy without authorization.
