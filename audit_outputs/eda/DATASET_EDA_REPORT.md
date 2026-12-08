# TreeGuard AI Apple Leaf Dataset EDA Report

## 1. Dataset overview

The inspected dataset is located at `C:\Users\nayan\TreeguardAi\dataset`. It contains three class folders, with no additional nested directories or explicit train, validation, or test folders.

| Folder label | Images | Share |
|---|---:|---:|
| Healthy | 2,523 | 27.774% |
| Alternaria | 2,523 | 27.774% |
| Apple-Mosaic | 4,038 | 44.452% |
| **Total** | **9,084** | **100%** |

All 9,084 files opened successfully. They are JPEG, RGB, and 256 × 256 pixels. No non-image files, transparency, or unreadable images were found. These counts describe folder labels; they do not establish that labels are scientifically correct.

### Methodology

- Images were enumerated recursively under the dataset folder and opened read-only using Pillow in the existing `.venv312` environment. No images were modified, resized, or saved.
- Class percentages use the total of 9,084 readable images.
- Per-image RGB channel means were calculated from RGB pixel values on a 0–255 scale. Reported RGB means and between-image standard deviations summarize each image equally; the Green p05/median/p95 values are percentiles of per-image mean Green intensity.
- Brightness was calculated as mean luminance per image using `0.2126R + 0.7152G + 0.0722B`. Contrast is the within-image standard deviation of that luminance.
- The dark/bright pixel flags use luminance below 5 or above 250, respectively. A per-image mean below 40 or above 215 and more than 10% of pixels past those dark/bright cutoffs are simple review thresholds, not validated exposure criteria.
- Sharpness was estimated as the variance of a four-neighbour grayscale Laplacian over interior pixels. Lower values can indicate blur, but the result is also affected by texture, lesions, compression, and other high-frequency detail.
- Exact duplicates were checked by SHA-256 over each image file’s bytes. This detects byte-identical copies, not near-duplicates.
- The representative grid contains nine images per class, selected reproducibly with seed `20261202`.

## 2. Class distribution

Apple-Mosaic has about **1.60 times** as many images as either other class. This is a moderate imbalance: it may bias a model toward the largest class, so use stratified splits and report per-class measures as well as overall accuracy. Consider class weighting if model evaluation shows a need.

## 3. Colour analysis

Statistics below are calculated from each image’s mean pixel values; **between-image SD** describes variation among those per-image means. Values are on a 0–255 scale.

| Folder label | Mean RGB | Between-image SD (R, G, B) | Green mean: p05 / median / p95 |
|---|---|---|---|
| Healthy | (125.2, 163.4, 87.6) | (19.7, 14.0, 23.5) | 141.9 / 161.6 / 186.0 |
| Alternaria | (124.9, 155.3, 105.0) | (19.7, 18.8, 23.6) | 125.7 / 155.4 / 186.4 |
| Apple-Mosaic | (119.7, 143.9, 104.7) | (22.4, 23.5, 20.3) | 101.5 / 146.4 / 180.1 |

Healthy images have the highest average green intensity; Apple-Mosaic has the lowest. The green distributions overlap, however, and the measurements include backgrounds and lighting. Colour statistics may describe dataset differences but **cannot diagnose disease** and could let a model learn capture conditions rather than leaf features.

## 4. Brightness and contrast

Brightness is mean luminance per image; contrast is the within-image luminance standard deviation. Entries show the mean across images ± SD across images.

| Folder label | Brightness | Contrast |
|---|---:|---:|
| Healthy | 149.78 ± 14.40 | 54.28 ± 7.64 |
| Alternaria | 145.17 ± 18.24 | 49.27 ± 9.10 |
| Apple-Mosaic | 135.90 ± 22.53 | 56.33 ± 7.72 |

Using simple review thresholds, no image had mean luminance below 40 or above 215. No image had more than 10% of pixels below luminance 5. More than 10% of pixels exceeded 250 in **0 Healthy, 10 Alternaria, and 234 Apple-Mosaic** images. Those near-white pixels may be highlights or background as well as exposure issues, so this is a manual-review signal—not an automatic rejection.

## 5. Image quality

I used the variance of a four-neighbour grayscale Laplacian as a sharpness proxy. Lower values can indicate blur, but the result is also affected by leaf texture, lesions, compression, and other high-frequency detail.

| Folder label | Mean sharpness proxy | Median |
|---|---:|---:|
| Healthy | 315.1 | 296.3 |
| Alternaria | 324.5 | 288.7 |
| Apple-Mosaic | 584.8 | 598.6 |

The Apple-Mosaic score is higher, which may reflect visible mottling and edge detail rather than better focus. The lowest 5% per class are **candidates for visual review**, not confirmed blurry images. Examples include `Healthy\lpu_rdp_h1031.jpeg`, `Alternaria\lpu_rdp_alt1149.jpeg`, and `Apple-Mosaic\lpu_rdp_m675.jpeg`.

In the deterministic sample grid, most leaves are recognizable. Some samples show edge/background striping or distortion, and `Healthy\lpu_rdp_h977.jpeg` has a notably cyan-green colour cast. These are review candidates, not confirmed corrupt files.

## 6. Visual comparisons

The representative grid uses nine images per class, selected reproducibly with seed `20261202`. Visible samples generally show green leaves in the Healthy folder, brown/orange spotting in Alternaria, and yellow-green mottling in Apple-Mosaic. The backgrounds and lighting vary. These observations describe appearance only; they do not verify disease labels.

## 7. Duplicate analysis

SHA-256 found one exact duplicate group, within Apple-Mosaic:

- `lpu_rdp_m3831-aVDd5x.jpeg`
- `lpu_rdp_m3831.jpeg`
- Shared SHA-256: `1ee2d5139159b97f85197b6fa488231fa7738eb2b53d80b88b8e3dfb6b086df4`

No other exact duplicate groups or cross-class exact duplicates were found. Hash matching does not detect visually similar images. If identical copies fall into separate train and test splits, evaluation can be artificially inflated. Decide how to handle the duplicate before splitting, and ensure the copies cannot cross splits.

## 8. Key findings

- All expected folder labels are present, with the supplied counts confirmed.
- The images are consistent in file format, dimensions, and mode; there are no corrupt or unreadable files.
- Apple-Mosaic has the largest class and a lower average green intensity, but class colour distributions overlap and may reflect background or lighting.
- Bright-pixel and sharpness outliers are review flags only; no automatic exclusions are justified by these metrics.
- One exact duplicate pair exists, and no existing train/validation/test split was found.

## 9. Limitations

Folder names were treated as labels, not ground truth. No disease labels were independently verified. Pixel-level colour and sharpness measures are affected by backgrounds, illumination, capture equipment, compression, and leaf texture. Exact hashes detect byte-identical duplicates only; they do not identify near-duplicates or images from the same plant.

## 10. Recommendations

1. Review the exact duplicate pair and the identified visual/metric outliers before splitting; do not remove them automatically.
2. Create stratified, group-aware splits after duplicate handling. If plant or source-image identifiers are available, keep related images together across splits.
3. Validate a sample of labels using a reliable source before training.
4. Evaluate with per-class precision/recall, macro-F1 or balanced accuracy, and a confusion matrix—not accuracy alone.
5. Apply consistent model-input preprocessing only in a later approved preparation step, and check that the model is not relying on background or lighting shortcuts.

## 11. Plots

- [Class distribution](class_distribution.png)
- [Colour distributions](color_distributions.png)
- [Brightness, contrast, and sharpness](brightness_contrast_sharpness.png)
- [Deterministic representative image grid](representative_image_grid.png)

## 12. Database verification

The original database SHA-256 was verified before and after the EDA. Both values were:

`C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`

The hash remained unchanged.
