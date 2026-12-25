"""Multi-scale luminance detail with soft noise threshold and bounded overshoot."""

import cv2
import numpy as np


def finish(frame, level):
    if not level:
        return frame
    amount = min(1.0, max(0.0, float(level) / 100))
    unit = 257 if frame.dtype == np.uint16 else 1
    y = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / unit
    mid = cv2.GaussianBlur(y, (5, 5), 0.95)
    low = cv2.GaussianBlur(mid, (11, 11), 2.65)
    high = y - mid
    band = mid - low
    detail = np.abs(high) + 0.6 * np.abs(band)
    gate = np.clip((detail - 0.5) / 3.3, 0, 1)
    correction = amount * gate * (1.65 * high + 0.54 * band)
    # Protect flat areas, shadows and very bright highlights.
    reach = np.clip(np.minimum(y, 255 - y) / 22.0, 0, 1)
    kernel = np.ones((3, 3), np.uint8)
    cap = amount * 16
    correction = (
        np.clip(
            correction,
            np.maximum(-cap, cv2.erode(y, kernel) - y - 4),
            np.minimum(cap, cv2.dilate(y, kernel) - y + 4),
        )
        * reach
    )
    return cv2.add(
        frame,
        cv2.cvtColor(correction * unit, cv2.COLOR_GRAY2BGR),
        dtype=cv2.CV_16U if unit == 257 else cv2.CV_8U,
    )


def protect(source, prediction):
    """Keep source color and geometry when restoration changes expression or text."""
    h, w = prediction.shape[:2]
    if source.shape[:2] != (h, w):
        source = cv2.resize(
            source,
            (w, h),
            interpolation=cv2.INTER_LANCZOS4 if w > source.shape[1] else cv2.INTER_AREA,
        )
    base = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY).astype(np.float32)
    model = cv2.cvtColor(prediction, cv2.COLOR_BGR2GRAY).astype(np.float32)
    diff = model - base
    drift = cv2.GaussianBlur(diff, (11, 11), 2.0)
    # Suppress strong mismatches over a neighborhood, including the contour itself.
    conflict = cv2.GaussianBlur(np.abs(diff), (7, 7), 1.4)
    trust = 1 / (1 + (conflict / 12.0) ** 2)
    # Transfer high frequencies, constrain model-induced changes in local brightness.
    detail = (diff - 0.88 * drift) * trust
    np.clip(detail, -10, 10, out=detail)
    return cv2.add(source, cv2.cvtColor(detail, cv2.COLOR_GRAY2BGR), dtype=cv2.CV_8U)
