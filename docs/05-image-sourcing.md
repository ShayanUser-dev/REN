# Image research and sourcing status

## Verified constraint

The requested visual-research sources could not be reached from this build environment. DNS probes to `images.unsplash.com`, `images.pexels.com`, and `upload.wikimedia.org` all failed; GitHub, registry, and public site hosts also failed. It was therefore impossible to inspect a source page, confirm an individual photographer, read a specific license record, download an original file, or verify that a photograph matches one of the ten requested categories. **No third-party photograph is bundled and no unverified license claim is made.**

Google Images is a discovery surface, not a reuse license. Copying arbitrary result URLs would violate the brief and is intentionally avoided.

## What is bundled instead

`static/editorial/` contains first-party, original SVG **editorial artworks** generated for this project. They are abstract studies of hair tone, line, and texture—not photographs, not actual SHIVA inventory, and not representations of Iranian hair origins. Each is optimized vector artwork, has a unique filename, and is labelled in the UI as editorial artwork. The registry is `assets/IMAGE_SOURCES.md`.

Real listing galleries contain only seller-uploaded raster files. If a listing has no photographs, a distinct placeholder states “No seller photographs supplied”. Editorial artwork is never inserted into a listing gallery as if it were a product photo.

## Launch procurement checklist (requires web access and legal review)

For each required visual category, acquire a high-resolution photograph from a provider whose **specific asset-level** terms can be retained:

1. Long natural black hair
2. Natural brown hair
3. Blonde human hair
4. Dark brown hair
5. Curly hair
6. Straight hair
7. Wavy hair
8. Hair texture close-up
9. Professional hair-extension photography
10. Premium beauty editorial photography

For each asset, record: provider URL, asset ID, photographer/creator, exact license name and URL, license date, permitted commercial use, whether attribution is required, model/property release status, modifications, local optimized filename, and a checksum. Prefer a commercial license that covers global digital marketing use. Do not rely on a Google Images thumbnail. Replace the corresponding SVG reference only after the record is complete; keep the editorial/listing labels and descriptive alt text.

Suggested lawful discovery sources, subject to their current terms, are Unsplash, Pexels, Pixabay, Adobe Stock, Shutterstock, Getty Images, and directly licensed photographers. Their terms must be checked at acquisition time; this document does not assert what those terms currently say.

## Optimization pipeline

- Seller uploads are resized in the browser to a maximum edge of 1600 px and recompressed before transmission.
- The server accepts only JPEG, PNG, and WebP signatures, limits file count/size, regenerates filenames, and serves them with `nosniff`.
- Editorial SVGs are small, self-contained, local, and do not use remote fonts or scripts.
- All public images use descriptive `alt`, lazy loading where appropriate, and explicit width/height to reduce layout shift.

## Known gap

The brief asks for professional stock photography with commercial licensing. That specific deliverable is **not complete** under network isolation. The website is functional and visually complete using original artwork, but professional photography and its legal records must be procured before a public luxury-brand launch.
