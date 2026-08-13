// Bundles index.html + src/*.js into public/index.html, the single file the
// server hands to browsers. Keeping the sources separate during development and
// concatenating them here means the client is one request with no build tooling.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const root = __dirname;
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

const scriptRe = /<script src="(src\/[^"]+)"><\/script>\s*/g;
const files = [];
let m;
while ((m = scriptRe.exec(html)) !== null) files.push(m[1]);
if (!files.length) throw new Error('no <script src="src/..."> tags found in index.html');

const bundle = files
  .map((f) => `\n/* ===== ${f} ===== */\n` + fs.readFileSync(path.join(root, f), 'utf8'))
  .join('\n');

const outDir = path.join(root, 'public');
const srcAssets = path.join(root, 'assets');
const webpDir = path.join(root, 'build', 'webp');
const dstAssets = path.join(outDir, 'assets');

// ---------------------------------------------------------------------------
// Assets. assets/ is the master tree and stays PNG; tools/convert_webp.py
// mirrors it into build/webp/ as WebP. Whichever of the two we ship, the
// client is told the extension rather than guessing, so a clean checkout that
// has never run the converter still works -- it just ships the PNGs.
//
// Every image also gets a content hash in the URL. That is what lets the
// server mark them `immutable`: the browser may then keep them forever without
// even revalidating, and a re-rendered building changes only its own hash
// instead of invalidating the other five hundred files.
// ---------------------------------------------------------------------------
function walk(dir, base) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    const rel = base ? base + '/' + name : name;
    if (fs.statSync(full).isDirectory()) out.push(...walk(full, rel));
    else out.push(rel);
  }
  return out;
}

const useWebp = walk(webpDir).some((r) => r.endsWith('.webp'));
const assetExt = useWebp ? '.webp' : '.png';

const versions = {};
const expected = new Set();
let copied = 0;
let shipped = 0;

for (const rel of walk(srcAssets)) {
  // A PNG ships as its WebP twin when we have one; anything else (the three
  // manifests) ships as it is.
  let from = path.join(srcAssets, rel);
  let outRel = rel;
  if (rel.endsWith('.png')) {
    if (!useWebp) { /* keep the PNG */ }
    else {
      const twin = path.join(webpDir, rel.slice(0, -4) + '.webp');
      if (!fs.existsSync(twin)) {
        console.warn(`  ! ${rel} hat kein WebP — "npm run assets:webp" erneut laufen lassen`);
        continue;
      }
      from = twin;
      outRel = rel.slice(0, -4) + '.webp';
    }
  }

  const buf = fs.readFileSync(from);
  const to = path.join(dstAssets, outRel);
  expected.add(outRel);
  shipped += buf.length;

  if (outRel.endsWith('.json')) {
    // Manifests stay revalidated rather than immutable: they describe what the
    // hashed files are, so they have to be the one thing that can go stale.
  } else {
    versions['assets/' + outRel] = crypto.createHash('sha1').update(buf).digest('hex').slice(0, 10);
  }

  // Rewriting 583 unchanged files on every build is pure wear; compare first.
  let same = false;
  try { same = fs.readFileSync(to).equals(buf); } catch (e) { same = false; }
  if (!same) {
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.writeFileSync(to, buf);
    copied++;
  }
}

// Anything left over from an earlier build -- the PNGs after switching to
// WebP, a building that was deleted -- would otherwise be served forever.
let removed = 0;
for (const rel of walk(dstAssets)) {
  if (!expected.has(rel)) { fs.unlinkSync(path.join(dstAssets, rel)); removed++; }
}

// ---------------------------------------------------------------------------
const assetConfig = `<script>window.ASSETS=${JSON.stringify({ ext: assetExt, v: versions })};</script>`;

// The replacement must be a function: as a string, `$&`, `$'` and `` $` `` are
// substitution patterns, and any of those appearing in the game source (an icon
// of '$', say) would silently corrupt the bundle.
const out = html
  .replace(scriptRe, '')
  .replace('</body>', () => `${assetConfig}\n<script>\n${bundle}\n</script>\n</body>`);

fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, 'index.html'), out, 'utf8');

console.log(`built public/index.html  (${(out.length / 1024).toFixed(1)} KB, ${files.length} modules inlined)`);
if (expected.size) {
  console.log(`  + ${expected.size} Dateien in public/assets/ als ${assetExt}`
    + ` (${(shipped / 1e6).toFixed(1)} MB, ${copied} neu geschrieben, ${removed} entfernt)`);
  if (!useWebp) console.log('  ! noch PNG — "npm run assets:webp" spart rund 60%');
} else {
  console.log('  ! keine Gebaeude-Sprites — "npm run render" erzeugt sie');
}
