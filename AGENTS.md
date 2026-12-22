# Circuit2DSP

Apply the [repository workflow](.agents/skills/repository-workflow/SKILL.md) for development and handoffs. Follow the [contribution guide](.github/CONTRIBUTING.md) and [build guide](docs/build.md).

Keep input recognition, pin connectivity, simulation, compiled Vult and hardware measurements separate. Preserve source evidence. Exercise an ambiguous or broken control whenever recognition changes. Never claim physical equivalence from simulation alone.

## Cross-agent operating contract
- Inspect branch, working tree, main, open PRs, recent commits, and applicable project skills before work. Preserve user changes.
- Keep public docs, commits, and PRs in English. Preserve the distinctions between recognition, connectivity, simulation, compiled Vult, generated C++, and physical measurements. Simulation does not prove physical equivalence.
- Use focused branches and commits. Review the full diff and run required checks before PR/merge. Never bypass checks, force-push shared branches, or merge while required checks are pending or failing.
- Do not publish/delete releases or change license/copyright metadata without explicit authorization and evidence. Keep credentials and unintended generated files out of Git.
- Report branch, SHA, changed files, exact checks/results, and remaining limitations.
