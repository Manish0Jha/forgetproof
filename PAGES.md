# Preview and publish the site

The frontend is plain HTML, CSS, SVG and JavaScript. All assets are local. The interactive purchase example uses a small deterministic browser model. The research links point to this repository.

## Local preview

Open `docs/index.html` directly or use this command from the repository root.

```bash
python3 -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open http://127.0.0.1:8080/ and stop with Ctrl+C. Check the page at 375 px and 1280 px, try the examples with the keyboard and inspect the study links. The native Rattle viewer has its own [walkthrough](applications/forgetproof/DEMO.md).

## GitHub Pages

The owner controls publication. A private repository may still expose a published Pages site to the internet. Keep Pages disabled until publication is intentional.

1. Review the release scope, repository history, research qualifications, licensing and [build instructions](BUILD.md). Confirm the Python walkthrough on a fresh clone.
2. When ready for public release, the repository owner can change repository visibility and open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, select **main** and **/docs**, then **Save**.
4. Wait for the GitHub deployment and follow the published link. The expected address is https://manish0jha.github.io/forgetproof/ if the owner and repository name stay unchanged. Check the mobile layout, experiment and external links at that address.

No custom workflow or external build service is required. Relative asset URLs support a project subdirectory. The `.nojekyll` file keeps the static assets intact. Use the repository's Pages settings to unpublish if needed.
