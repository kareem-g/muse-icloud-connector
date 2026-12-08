# Vendored server source

The Go source in this directory is the `icloud-mcp` server, version
1.11.0 (upstream commit `c6aa7b8`), vendored into this repo so the
connector is fully self-contained. Installing this connector never
downloads anything from another repository: the server builds from the
source right here, with its dependencies vendored in `vendor/`.

- Original project: `icloud-mcp` by Thomas Crouzet, MIT licensed.
  See `LICENSE` and `THIRD_PARTY_NOTICES.md` in this directory.
- Test files and test data were removed; only the code needed to build
  and run the server is kept.
- The macOS helper app source is not included. Reminders, iCloud Drive
  and Photos need a Mac and the signed helper, and this connector does
  not set those up.

Build it with `../build.sh` (needs Go 1.26 or later). No network is
needed for the build: dependencies are vendored.
