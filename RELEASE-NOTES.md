# LUZ Civic Terminal 0.8.15

- Protected saves now support the Nivalis Nights update of 11 December 2026 (Steam build 27285797) on Windows x64 with BepInEx 6.0.0-be.788.
- Applying a profile no longer fails with "Unsupported recovery generation" when the Unofficial Patch has a manager-revision recovery record in its config folder. LUZ now reads only save-recovery generations; a generation written in an unknown schema is shown as a warning instead of stopping Apply, while a damaged save-recovery journal is still reported and blocks Apply. The Maintenance save-recovery restore list now skips such newer-schema records, naming them, instead of failing.
