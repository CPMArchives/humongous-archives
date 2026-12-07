# HUMONGOUS CP/M Software Archives

Static redesigned interface for the HUMONGOUS CP/M and TRS-80 archives.

Open `index.html` or visit https://cpmarchives.github.io/humongous-archives/.

The pages, embedded catalogs, light/dark themes and browser-side search are hosted here. Software, PDF documents, disk images and preserved third-party sites remain at their original archive destinations on ClassicCMP and other linked hosts.

Publish with GitHub Pages from the `main` branch, repository root. `.nojekyll` keeps the self-contained HTML files unchanged.

## Refresh global search

Run `python3 scripts/rebuild_search.py` after editing site pages, then commit `search.html`. The script scans every root HTML page except search itself, reads embedded catalogues, refreshes MIT-MC containers and member descriptions, and preserves existing supplemental non-MIT catalogue records. It needs only Python’s standard library.

Search is also rebuilt automatically by **Refresh site search** whenever HTML pages, the rebuild script, or its workflow change on `main`. The workflow commits `search.html` only when necessary and explicitly requests a GitHub Pages build afterward. You can also run it manually from the Actions tab. Automated commits do not start another refresh loop.
