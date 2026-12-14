// Run with Node 22+ and sharp 0.35 when replacing one of these originals.
// Commit the WebP variants so the Python-only Pages build needs no image tools.
const sharp = require('sharp');
const fs = require('node:fs');
const path = require('node:path');

const assets = path.resolve(__dirname, '../output/group-meeting/assets');
const preview = path.join(assets, 'preview');
const photos = [
  ['brief-metro.png', 550, 990, 87],
  ['brief-airport.png', 550, 990, 87],
  ['handover-concept.png', 960, 1600, 100],
  ['campus-exchange.jpg', 880, 1600, 82],
  ['campus-sensing.jpg', 552, 992, 83],
  ['campus-field-robot.jpg', 552, 992, 83],
  ['navigation-demo.jpg', 550, 990, 88],
];

async function generate() {
  fs.mkdirSync(preview, { recursive: true });
  for (const [name, small, large, quality] of photos) {
    for (const [i, width] of [small, large].entries()) {
      const output = path.join(preview, path.parse(name).name + '-' + (i + 1) + 'x.webp');
      await sharp(path.join(assets, name)).autoOrient().resize({ width, withoutEnlargement: true })
        .webp({ quality, lossless: quality === 100, effort: 5, smartSubsample: true }).toFile(output);
    }
  }
  for (const name of fs.readdirSync(assets).filter(n => /^navigation-.*-demo-.*\.gif$/.test(n))) {
    const source = sharp(path.join(assets, name), { animated: true });
    const input = await source.metadata();
    const output = path.join(preview, path.parse(name).name + '-loop.webp');
    await source.webp({ quality: 60, effort: 5, loop: input.loop, delay: input.delay }).toFile(output);
    const result = await sharp(output, { animated: true }).metadata();
    // WebP may coalesce identical frames at the beginning and end of a loop.
    const duration = m => m.delay.reduce((sum, ms) => sum + ms, 0);
    if (duration(input) !== duration(result) || input.loop !== result.loop ||
        input.width !== result.width || input.pageHeight !== result.pageHeight) {
      throw Error('Unexpected animation dimensions or timing: ' + name);
    }
  }
}
generate().catch(error => { console.error(error); process.exitCode = 1; });
