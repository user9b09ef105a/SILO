# SILO 1.51.3-alpha

- Restores the exact main banner from 1.51.1, without additional image processing.
- Adopts the supplied SILO artwork as the master brand (`assets/brand/silo-brand-master.png`). The home and Desk logo use its square emblem crop; the default social card includes the complete emblem and wordmark. Both favicon assets use the same emblem.
- Retains the optional alternate banner for compatibility with existing user selections; it is not the default.
- Retains the navigation, mobile menu, Out of the Box and browser-title changes from 1.51.2. No changes to the publishing or recovery engines. Custom artwork settings remain authoritative. If necessary, reset the website logo, homepage art and social card to their defaults in Desk.

Stop Desk, back up data, apply the source update, run the full integration test and rebuild Desk before publishing. See START_HERE.md.
