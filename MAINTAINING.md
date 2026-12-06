# Publishing LanShare

Build and verify Windows with the project packaging script, Android with the existing signing identity, and iOS with the private macOS build workflow. Keep the iOS IPA unsigned.

Run the publisher with the three verified files and release notes:

```console
python tools/publish.py --windows <installer.exe> --android <arm64.apk> --ios <unsigned.ipa> --ios-relink <relink.zip> --notes <release-notes.md>
```

The publisher creates a draft, verifies uploaded sizes and GitHub's SHA-256 digests, then promotes the release to latest. Run with `--check` to generate a manifest locally or `--draft` to leave a verified draft for review.

Each platform keeps its own version number. Include the current verified artifact for each unchanged platform when publishing a new bundle. For a mobile-only update, add a unique tag such as `--tag android-0.2.2`. Windows, Android and iOS will each compare their own version against the latest release's `updates.json`.

The repository's verification workflow checks the manifest when a release goes live. Keep signing credentials and application source in their private workspaces.
