# Release checklist

- Confirm the release version in `pyproject.toml`. The GitHub release tag should match it with a `v` prefix.
- Run `hatch run test:unit`, `hatch build --clean`, and `python -m twine check --strict dist/*` on the release commit. Run the README example and confirm the sandbox is deleted.
- Before the first release, the PyPI account owner adds a [pending GitHub Actions publisher](https://pypi.org/manage/account/publishing/) with these values.

  | Field | Value |
  | --- | --- |
  | PyPI project name | `bead-haystack` |
  | Owner | `kodeine` |
  | Repository name | `bead-haystack` |
  | Workflow name | `release.yml` |
  | Environment name | `pypi` |

- Once the trusted publisher is configured, publish the GitHub release from the default branch. For version 0.1.0, run `gh release create v0.1.0 --repo kodeine/bead-haystack --target main --generate-notes`. The release workflow builds and uploads the distributions to PyPI using GitHub OIDC.
- Install the published release in a fresh environment and run the README example.
- Verify public access to the [PyPI project](https://pypi.org/project/bead-haystack/), [source repository](https://github.com/kodeine/bead-haystack), and [issue tracker](https://github.com/kodeine/bead-haystack/issues). Use these links when submitting the installation and usage page to the [Haystack integrations directory](https://github.com/deepset-ai/haystack-integrations/blob/main/draft-integration.md).
