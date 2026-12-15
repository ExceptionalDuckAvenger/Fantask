# Komprimering af thumbnails

Konverterer thumbnails fra JPG til WebP med billedbiblioteket [sharp](https://sharp.pixelplumbing.com/). Originalerne ændres ikke.

## Brug

Kør fra roden af repoet:

```bash
npm install --prefix process/fantask-data/komprimering
node process/fantask-data/komprimering/komprimer.mjs
```

Som standard læses `process/fantask-data/images/thumbs/` og skrives til `process/fantask-data/images/thumbs-webp/` med kvalitet 75. Mapper og kvalitet kan angives: `node process/fantask-data/komprimering/komprimer.mjs <ind> <ud> <kvalitet>`.

## Valg af kvalitet

Kvalitet 70, 75 og 80 blev testet på 300 tilfældige billeder. 70 sparede næsten intet ekstra, og 80 gav ca. 18 % større filer. En sammenligning side om side, forstørret 2x, viste ingen synlig forskel ved 75.

## Resultat

| | JPG | WebP (kvalitet 75) |
| --- | --- | --- |
| Antal billeder | 34.443 | 34.443 |
| Samlet størrelse | 644 MB | 325 MB |
| Gennemsnit pr. billede | 19,1 KB | 9,7 KB |

Kørslen tog under to minutter og gav ingen fejl.

`node_modules/` og billedmapperne skal ikke committes.
