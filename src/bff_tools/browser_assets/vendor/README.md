# Offline browser assets

The installed package contains these files. Creating or reading a report
does not require Node, a CDN or a web server.

- [Tabulator 6.5.0](https://github.com/olifolkerd/tabulator) (MIT):
  unmodified JS and CSS from the `tabulator-tables` distribution.
- [wa-sqlite](https://github.com/rhashimoto/wa-sqlite): SQLite and its
  WebAssembly binary for the read-only worker.
- [Lucide](https://lucide.dev): only icons referenced by the HTML and JS.

To refresh SQLite, the icons, their license notices and the lighthouse
mark, run `npm ci` and `npm run build` in `tools/browser`. The versions are
pinned there. Rebuild when adding an icon to the template or script.
