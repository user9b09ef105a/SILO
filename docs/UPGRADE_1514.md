# SILO 1.51.4-alpha — Square master artwork

- `assets/brand/silo-brand-master.webp` is the exact supplied file (the original upload was named PNG but encoded as WebP). `silo-brand-master.png` preserves the same decoded RGB pixels at 1536 × 1536.
- Home and Desk thumbnails and favicons are derived from the emblem without redesigning it. The social card includes the whole square artwork.
- The previous main banner remains byte-for-byte unchanged. The default home banner displays the complete new square artwork in a left-side overlay; custom banners are untouched.
- On public pages, single-click Home navigates normally (mouse clicks have a short double-click detection delay). Double-click Home or press Shift+Enter to open the full-size artwork. The mobile menu and homepage artwork offer a direct preview link. Escape, the close control and the backdrop dismiss the native dialog; the original image is also available as a direct link.
- Public browser tab text is SILO9. The site name, repository path and Desk title remain SILO, /SILO/ and SILO Desk. Social metadata is independent of the tab title.
- Existing custom logos and banners remain authoritative; reset them in Desk if you want the new defaults. No publishing/recovery logic was changed.

Back up, apply the source update, run the full integration test, rebuild Desk and inspect the desktop and mobile layouts before publication.
