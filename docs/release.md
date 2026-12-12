# Release checklist

Current candidate: **0.1.0a3**, an alpha, not a stable semantic optimizer.

1. Merge changes after CI, regression corpus, strict type/lint checks and
   distribution validation succeed. The Release readiness workflow builds a
   universal wheel and sdist and installs both in isolated virtual environments.
2. Confirm ownership/availability of the distribution name `promptir` on PyPI
   and TestPyPI. Search results or a missing project page do not reserve a name.
3. In each registry, configure a pending Trusted Publisher (or add one to the
   existing project if you own it): owner `edujbarrios`, repository
   `promptir`, workflow `release.yml`, environment `testpypi` or `pypi`
   respectively. Set up GitHub environment protection and restrict deployment
   to main; require reviewer approval where supported.
4. On GitHub Actions, manually run Release readiness from main, target
   `testpypi`, exact version `0.1.0a3`. Verify upload and install in a clean venv
   using `pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ promptir==0.1.0a3`.
   Prefer downloading the exact candidate wheel from TestPyPI and installing
   dependencies from PyPI separately to avoid mixed-index ambiguity.
5. After reviewing the tested candidate, manually dispatch target `pypi`
   with the exact version. Never overwrite an existing version. Verify the
   published artifact and install `pip install promptir==0.1.0a3`.
6. Tag the exact released commit and record limitations in the release notes.

No upload happens on push or pull request. Only explicit manual dispatch from
main can publish, after validation. Trusted Publishing uses short-lived OIDC
credentials; do not commit registry API tokens.

References:
- https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/
- https://docs.pypi.org/trusted-publishers/using-a-publisher/
