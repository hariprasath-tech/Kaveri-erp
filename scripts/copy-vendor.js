/**
 * Copies vendor files from node_modules into static/vendor/
 * Ensuring 100% self-hosted runtime with ZERO external CDN calls.
 */
const fs = require('fs');
const path = require('path');

const vendorDir = path.join(__dirname, '..', 'static', 'vendor');

if (!fs.existsSync(vendorDir)) {
  fs.mkdirSync(vendorDir, { recursive: true });
}

const vendorFiles = [
  {
    from: path.join(__dirname, '..', 'node_modules', 'htmx.org', 'dist', 'htmx.min.js'),
    to: path.join(vendorDir, 'htmx.min.js'),
  },
  {
    from: path.join(__dirname, '..', 'node_modules', 'alpinejs', 'dist', 'cdn.min.js'),
    to: path.join(vendorDir, 'alpine.min.js'),
  },
];

let copied = 0;
for (const file of vendorFiles) {
  if (fs.existsSync(file.from)) {
    fs.copyFileSync(file.from, file.to);
    console.log(`Copied ${path.basename(file.from)} -> static/vendor/${path.basename(file.to)}`);
    copied++;
  } else {
    console.warn(`Source not found: ${file.from}. Run npm install first.`);
  }
}

console.log(`Vendor setup complete: ${copied}/${vendorFiles.length} files copied.`);
