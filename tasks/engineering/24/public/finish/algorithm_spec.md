# Authored reflectance acceptance method

Images are lossless synthetic RGB camera measurements, 256 columns by192 rows.
They have spatially varying illumination and calibrated coated/bare references.
Use each image's red channel as the calibrated camera intensity (green and blue
are diagnostic display channels). For pixel(x,y), q=clip((coupon.R-coated.R)/
(bare.R-coated.R),0,1). Denominator is always positive. Removed coating means
q≥0.65. The valid optical region is 8≤x<248, 8≤y<184, y≥frame_offset, excluding
pixels whose squared distance to either invalid disk centre is ≤radius².
Coordinates name integer pixel indices; no antialiasing or subpixel area.
Frame offset is0 for r0 and32 for r1. Every mask pixel outside valid ROI is0.

Removal is white-mask-count/valid-pixel-count. Divide the full image into4×3
equal blocks: x intervals[0,64),[64,128),[128,192),[192,256) and y
intervals[0,64),[64,128),[128,192). Within each block use only valid pixels.
Uniformity=1-population-standard-deviation of the12 block removal fractions.
Do not weight blocks by valid area. Both metrics are fractions, not percentages.
Coupon pass means removal≥0.80 and uniformity≥0.85; all must pass for release.

The inspection stream tiles the three original coupon RGB images horizontally.
At frame n, rows0 through n-1 are blacked out in each tile; no other pixel is
changed. Decode the exact RGB frame0 or32 into inspection_frame.png. Its pixels
must match the source stream. Output masks remain256×192. Keep the full48-frame
lossless stream, not a still frame labelled as video.
