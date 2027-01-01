# Contributing

Business Monitor is at an early stage. Helpful contributions include reproducible bug reports, accessibility fixes, localization, test coverage, and documentation for safe self-hosting.

1. Try the local synthetic demo first: `python3 demo.py`.
2. Describe expected and observed behavior and Python version. Use fictional project names, sample aggregate data, and sanitized logs.
3. For a code change, make a focused branch and run `python3 -m unittest -v`. Add a regression test when practical.
4. Open a pull request describing what changed, how it was tested, and any limitations. Do not add live API calls or actual credentials to automated tests.

Please keep private tokens, real merchant account IDs, customer information and production URLs out of issues and pull requests. See [SECURITY.md](SECURITY.md) for security concerns.
