"""Run inside FlashVSR/runtime. No weights or GPU needed."""

import torch
import numpy as np
from worker import Restore
from wan import flash_attention


class Identity:
    def run(self, rgb, tick):
        assert len(rgb) >= 25 and len(rgb) % 8 == 1
        assert rgb.shape[1] % 128 == rgb.shape[2] % 128 == 0
        tick(1)
        # Like Tiny Long, the final four inputs supply lookahead only.
        return rgb[:-4]


def check():
    torch.set_num_threads(4)
    torch.manual_seed(47)
    q, k, v = [torch.randn(1, s, 256) for s in (1024, 1536, 1536)]
    mask = torch.rand(1, 2, 8, 12) > 0.6
    mask[:, :, :, 0] = True
    result = flash_attention(q, k, v, 2, mask)
    q, k, v = [x.reshape(1, -1, 2, 128).transpose(1, 2) for x in (q, k, v)]
    ref = (q @ k.transpose(-1, -2) / (128**0.5)).masked_fill(
        ~mask.repeat_interleave(128, -1).repeat_interleave(128, -2), -torch.inf
    ).softmax(-1) @ v
    torch.testing.assert_close(
        ref.transpose(1, 2).reshape_as(result), result, rtol=1e-5, atol=3e-6
    )
    print("SDPA reference passed")
    pipeline = Restore.__new__(Restore)
    pipeline.model = Identity()
    rng = np.random.default_rng(2707)
    for n, h, w in [
        (1, 100, 76),
        (12, 40, 40),
        (21, 90, 160),
        (22, 128, 128),
        (29, 64, 60),
        (30, 128, 127),
        (42, 54, 54),
        (50, 99, 57),
        (51, 99, 57),
        (120, 24, 48),
        (3, 200, 1568),
        (3, 1400, 90),
        (1, 782, 1290),
    ]:
        frames = rng.integers(0, 256, size=(n, h, w, 3), dtype=np.uint8)
        out = list(
            pipeline.stream(
                iter(frames),
                n,
                dict(size=0, strength=75),
                lambda *x: None,
                lambda: False,
            )
        )
        even = w % 2 == 0 and h % 2 == 0
        assert len(out) == n
        if even:
            np.testing.assert_array_equal(np.array(out), frames)
        print("OK", n, h, w)


if __name__ == "__main__":
    check()
