# Contributing

Useful contributions include clearer skill instructions, corrections to platform guidance, fictional examples, and evaluations that check how a skill responds to a realistic request.

## Propose a change

1. Check the [open issues](https://github.com/llzeronedll/social-media-and-sales-skills/issues) for related work. For a new skill or a change that affects several workflows, open an issue describing the task and intended outcome.
2. Fork the repository, create a branch from `dev`, and keep the change focused on one problem.
3. Open a pull request against `dev`. Name the affected skill, explain what changed and why, describe how you checked it, and link the related issue when there is one.

## Check your change

- Use [AGENTS.md](AGENTS.md) to place the change in the skill that owns the requested deliverable.
- For a behavior change, try a realistic prompt and describe what you observed. When an evaluation would catch a regression, add or update an `evals/evals.json` case with a prompt, expected output, and specific assertions. See the [social media management evaluation](skills/social-media-management/evals/evals.json) for the format.
- For a documentation change, check that links resolve and that any updated platform guidance has a public source.
- Use fictional examples and replace private account details, customer information, credentials, and internal links before sharing material in an issue or pull request.

GitHub Actions checks skill names, links to repository files and Markdown headings, and evaluation JSON. Run the same check from the repository root in a Python 3.10 or newer virtual environment.

```sh
python -m pip install -r scripts/requirements.txt
python scripts/check_skills.py
```
