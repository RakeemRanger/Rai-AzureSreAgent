# Tests

pytest tests for the pipeline scripts. They run on every build and a failure stops the bundle from being published.

## What is covered

| File | Covers |
| --- | --- |
| `unit/test_build_dependancies.py` | The build scripts import correctly. |
| `unit/test_release_resolve_deployment.py` | Token resolution into parameters and deployment context, rejection of unbound tokens, missing settings paths, and invalid tokens or `$config(...)` expressions. |

The Bicep is checked by compiling it during the build rather than by these tests.

## Run locally

Use Python 3.11:

```sh
python -m pip install -r test/requirements.txt
python -m pytest test
```

`requirements.txt` pins `pytest`, `pytest-cov` and `pydantic`.

## In the pipeline

`.pipelines/build/templates/BuildBundle.yml` runs `pytest test` and publishes the JUnit output as a test run named **Python tests**, even when tests fail, so results appear in the build's Tests tab. See [../.pipelines/README.md](../.pipelines/README.md).

## Adding tests

Put new tests under `unit/`. Add the script's folder to `sys.path` the way `test_build_dependancies.py` does, then import from `scripts.…`.
