## What changes

<!-- Describe the issue and the change in one or two sentences. -->

## How it was checked

<!-- The test that fails without the change, and anything verified by hand. -->

- [ ] The five checks of [CONTRIBUTING.md](../CONTRIBUTING.md#before-you-push) pass:
      `ruff check .`, `ruff format --check .`, `mypy src`, `vulture` and
      `pytest -q --cov`
- [ ] `CHANGELOG.md` updated if users will notice the change
