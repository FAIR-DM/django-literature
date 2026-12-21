# Contributing

How the package is developed: setting up to work on it, the standards every change follows, the
decisions behind its design, and what is planned next.

Everyone taking part in the project, in issues, pull requests and discussions, follows the
[FAIR-DM code of conduct](https://github.com/FAIR-DM/.github/blob/main/CODE_OF_CONDUCT.md).
Report a problem to [developers@fairdm.org](mailto:developers@fairdm.org).

```{toctree}
:caption: Getting started
:maxdepth: 1

development-environment
tests-and-checks
```

```{toctree}
:caption: Standards
:maxdepth: 1

standards/testing
standards/code-documentation
standards/django
standards/documentation
```

```{toctree}
:caption: Design
:maxdepth: 1

/adr/index
/ROADMAP
```

```{toctree}
:caption: Translating
:maxdepth: 1

translations
```

## Record a change in the changelog

Record every change that a user or a developer would notice as a file in `changelog.d/`, not as a line in `CHANGELOG.md`. Run `uvx scriv create` to make the file, then write one entry under the category it asks for (Added, Changed, Deprecated, Removed, Fixed or Security). The release collects the files into `CHANGELOG.md`.
