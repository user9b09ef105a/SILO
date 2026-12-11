# SILO 1.54.1 — Utility and Collaboration Refinement

Incremental maintenance update from 1.54.0. No repository reset or new runtime volume. Calendar retains Gregorian, Solar Hijri and civil Lunar Hijri navigation, selected-day dates and prayer times. No holiday/occasion regions, lists, annotations or weekend highlighting. Dedicated date converter removed, including the shortcut, editor controls and default configuration. Ordinary calendar date navigation remains. Collaboration proposal Category retains Engineering, Executive & consulting, Security, Research & development, Product and Other. Strategy is removed only from this category; Cognition Lab and content taxonomy are unchanged.

The legacy public settings reader and client runtime discard removed keys and the old category choice, including when a legacy state is restored. The guarded installer physically updates the current `_data/public_access.json` only if it matches the supplied 1.54.0 baseline; if customized, stop and merge the three targeted removals without replacing unrelated settings. The old holiday engine file is explicitly deleted. Past Git revisions remain historical. No historical rewriting or remote deletion.

## Implementation

See package `UPGRADE_START_HERE.md`. Stop services, back up, use a clean feature branch, apply guarded installer, Check and Test, review changes including the deleted file, PR, Quality Gate, merge, rebuild and VerifyProduction. No changes to private evidence or authored content. New demo kit is compatible with 1.54.1; do not use old 1.54.0 demo kit for production imports.

## فارسی

در نسخه ۱.۵۴.۱ تعطیلات و مناسبت‌ها، نشان‌گذاری تعطیلات و ابزار مستقل تبدیل تاریخ حذف شده‌اند. تقویم‌های میلادی، شمسی و قمری محاسباتی و اوقات شرعی باقی می‌مانند. گزینه راهبرد فقط از دسته‌بندی فرم همکاری حذف شده و سایر قابلیت‌ها حفظ شده‌اند. ارتقا روی شاخه جداگانه انجام می‌شود و نیازی به حذف مخزن یا تغییر سوابق خصوصی نیست.
