"""
Mask Store
Holds the masks of every object and frame, packed without loss.

A mask takes one byte per pixel as an array, 2 MB in Full HD, which for a long
video with several objects exceeds the RAM of most machines. It is held instead
as one bit per pixel of the rectangle enclosing the object, and rebuilt when
read. Both take well under a millisecond in Full HD.
"""

from collections.abc import MutableMapping

import numpy as np


class PackedMask:
    """A 2D boolean mask, as the bits of the rectangle enclosing its pixels"""

    __slots__ = ('shape', 'window', 'bits')

    def __init__(self, mask):
        self.shape = mask.shape
        self.window = None
        self.bits = None
        rows = np.flatnonzero(mask.any(axis=1))
        if rows.size:
            top, bottom = int(rows[0]), int(rows[-1]) + 1
            cols = np.flatnonzero(mask[top:bottom].any(axis=0))
            left, right = int(cols[0]), int(cols[-1]) + 1
            self.window = (slice(top, bottom), slice(left, right))
            self.bits = np.packbits(mask[self.window])

    def unpack(self):
        mask = np.zeros(self.shape, dtype=bool)
        if self.window is not None:
            view = mask[self.window]
            view[:] = np.unpackbits(self.bits, count=view.size).reshape(view.shape)
        return mask


class FrameMasks(MutableMapping):
    """The masks of one object, {frame_idx: mask}.

    A mask read from here may be rebuilt for the occasion: one changed in place
    has to be stored again for the change to be kept.
    """

    def __init__(self, masks=(), compress=True):
        self.compress = compress
        self._masks = {}
        self.update(masks)

    def __setitem__(self, frame_idx, mask):
        # Anything but a plain boolean mask is kept as it is
        if (self.compress and isinstance(mask, np.ndarray)
                and mask.ndim == 2 and mask.dtype == bool):
            mask = PackedMask(mask)
        self._masks[frame_idx] = mask

    def __getitem__(self, frame_idx):
        mask = self._masks[frame_idx]
        return mask.unpack() if isinstance(mask, PackedMask) else mask

    def __delitem__(self, frame_idx):
        del self._masks[frame_idx]

    def __iter__(self):
        return iter(self._masks)

    def __len__(self):
        return len(self._masks)

    # The inherited versions of these two rebuild masks for nothing
    def __contains__(self, frame_idx):
        return frame_idx in self._masks

    def clear(self):
        self._masks.clear()


class ObjectMasks(dict):
    """The masks of every object, {obj_id: {frame_idx: mask}}. Any dictionary of
    masks assigned to an object becomes a FrameMasks."""

    def __init__(self, compress=True):
        super().__init__()
        self.compress = compress

    def __setitem__(self, obj_id, masks):
        if not isinstance(masks, FrameMasks):
            masks = FrameMasks(masks, self.compress)
        super().__setitem__(obj_id, masks)
