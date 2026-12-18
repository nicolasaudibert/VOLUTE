"""
Tracking Memory
Keeps what SAM2 remembers of the tracked frames from filling the GPU.

SAM2 stores its memory features and mask scores for every frame it tracks, and
leaves them on the GPU: about 0.8 MB per frame and per object, 20 GB for 4000
frames and six objects. Tracking a frame only reads those of the few frames
before it. The others serve when the person corrects a frame or propagates
again from it, so they are moved rather than dropped: to the RAM and, once it
runs low, to temporary files. SAM2 brings back by itself the ones it reads.
"""

import ctypes
import mmap
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import weakref

import numpy as np
import torch

# The large tensors of a frame's output. The object pointer and the object
# score, 1 KB together, stay on the GPU, where SAM2 expects to find them
MOVED_KEYS = ("maskmem_features", "pred_masks")

GIB = 1024 ** 3
# Left free for the system, the other applications and VOLUTE's own masks
RAM_RESERVE = 4 * GIB
RAM_RESERVE_SHARE = 0.15
DISK_RESERVE = 5 * GIB
# Size of one temporary file
CHUNK_SIZE = 512 * 1024 ** 2
PAGE = 4096


def ram_status():
    """Return (available, total) RAM in bytes, or None when unknown"""
    try:
        if sys.platform.startswith("win"):
            class MemoryStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in (
                        "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile",
                        "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual",
                        "ullAvailExtendedVirtual")]
            status = MemoryStatus(dwLength=ctypes.sizeof(MemoryStatus))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            # ullAvailPageFile is what Windows still accepts to allocate, RAM
            # and page file together: allocations fail once it is used up
            return min(status.ullAvailPhys, status.ullAvailPageFile), status.ullTotalPhys
        if sys.platform == "darwin":
            out = subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True,
                                 timeout=5).stdout
            page = int(re.search(r"page size of (\d+)", out).group(1))
            pages = sum(int(re.search(rf"Pages {name}:\s+(\d+)", out).group(1))
                        for name in ("free", "inactive"))
            return pages * page, os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        with open("/proc/meminfo") as f:
            info = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in f}
        return info["MemAvailable"], info["MemTotal"]
    except Exception:
        return None


def _temp_dir():
    """Directory of the temporary files. /tmp is held in RAM on several Linux
    distributions, /var/tmp is not."""
    if sys.platform.startswith("linux") and os.access("/var/tmp", os.W_OK):
        return "/var/tmp"
    return tempfile.gettempdir()


class DiskStore:
    """Tensors held in memory-mapped temporary files.

    The system writes their pages to the disk and takes back the RAM when it
    needs it. The place of a tensor no longer referenced is used again, and the
    files disappear with the last tensor using them, or with the process even
    if it crashes: they have no name left on Unix, and Windows deletes them
    when they are closed.
    """

    def __init__(self):
        self._free = {}     # slot size -> [(mapping, offset)]
        self._chunk = None  # mapping being filled
        self._used = 0      # bytes taken in it
        self.allocated = 0  # bytes of all the files

    def _new_chunk(self, size):
        directory = _temp_dir()
        if shutil.disk_usage(directory).free < size + DISK_RESERVE:
            raise OSError(f"not enough free space in {directory}")
        with tempfile.TemporaryFile(dir=directory) as f:
            # Writing to a mapping the disk has no room for kills the process:
            # the space is taken here, where running out raises an error
            block = bytes(1024 ** 2)
            for _ in range(size // len(block)):
                f.write(block)
            f.flush()
            self._chunk = mmap.mmap(f.fileno(), size)
        self._used = 0
        self.allocated += size

    def store(self, tensor):
        """Return a copy of a tensor whose data lives in a temporary file.
        Raises OSError when there is no room for it."""
        raw = tensor.detach().cpu().contiguous().flatten().view(torch.uint8).numpy()
        slot = -(-raw.nbytes // PAGE) * PAGE
        free = self._free.setdefault(slot, [])
        if free:
            place = free.pop()
        else:
            if self._chunk is None or self._used + slot > len(self._chunk):
                self._new_chunk(max(CHUNK_SIZE, -(-slot // 1024 ** 2) * 1024 ** 2))
            place = (self._chunk, self._used)
            self._used += slot
        array = np.frombuffer(place[0], dtype=np.uint8, count=raw.nbytes, offset=place[1])
        array[:] = raw
        # The tensor keeps the array alive, and the array its place
        weakref.finalize(array, free.append, place).atexit = False
        return torch.from_numpy(array).view(tensor.dtype).view(tensor.shape)


class TrackingMemory:
    """Moves the outputs of tracked frames off the GPU, for one inference state"""

    def __init__(self, use_disk=True, debug_mode=False):
        self.use_disk = use_disk
        self.debug_mode = debug_mode
        self._disk = DiskStore()
        self._checked_at = None
        self._ram_low = False
        self._reported = set()

    def _report(self, message):
        """Print a message once"""
        if message not in self._reported:
            self._reported.add(message)
            print(message)

    def _is_ram_low(self):
        """Whether the RAM left is under the reserve, checked once a second"""
        now = time.monotonic()
        if self._checked_at is None or now - self._checked_at > 1:
            self._checked_at = now
            status = ram_status()
            self._ram_low = status is not None and status[0] < max(
                RAM_RESERVE, RAM_RESERVE_SHARE * status[1])
        return self._ram_low

    def _move(self, tensor):
        if self.use_disk and self._is_ram_low():
            try:
                moved = self._disk.store(tensor)
                moved.on_disk = True
                self._report(f"RAM running low: tracking memory goes on in {_temp_dir()}")
                return moved
            except OSError as e:
                self._report(f"Tracking memory cannot go to the disk, kept in RAM: {e}")
        return tensor.cpu()

    def offload(self, output):
        """Move the large tensors of one frame's output off the GPU"""
        for key in MOVED_KEYS:
            tensor = output.get(key)
            if tensor is not None and not getattr(tensor, "on_disk", False):
                output[key] = self._move(tensor)

    def offload_all(self, state, keep=()):
        """Offload every tracked frame still on the GPU, except those in keep.

        A state restored from a file holds one copy per frame of the positional
        encoding SAM2 shares between all frames: the shared one replaces them.
        """
        shared = state.get("constants", {}).get("maskmem_pos_enc")
        for obj_output in state.get("output_dict_per_obj", {}).values():
            for frame_idx, output in obj_output["non_cond_frame_outputs"].items():
                pos_enc = output.get("maskmem_pos_enc")
                if shared and pos_enc and (pos_enc[0].untyped_storage().data_ptr()
                                           != shared[0].untyped_storage().data_ptr()):
                    output["maskmem_pos_enc"] = [
                        x.expand(p.size(0), -1, -1, -1) for x, p in zip(shared, pos_enc)]
                if frame_idx not in keep and any(
                        output.get(key) is not None and output[key].device.type != "cpu"
                        for key in MOVED_KEYS):
                    self.offload(output)

    def follow(self, results, state, reach, reverse):
        """Pass on the results of a propagation, offloading each frame once the
        tracker, which reads `reach` frames back at most, has gone past it"""
        count = 0
        try:
            for result in results:
                frame_idx = result[0]
                if count == 0:
                    self.offload_all(state, range(frame_idx - reach, frame_idx + reach + 1))
                behind = frame_idx + (reach if reverse else -reach)
                for obj_output in state["output_dict_per_obj"].values():
                    output = obj_output["non_cond_frame_outputs"].get(behind)
                    if output is not None:
                        self.offload(output)
                if count % 500 == 0:
                    self._log_usage(frame_idx)
                count += 1
                yield result
        finally:
            if count:
                self._log_usage(frame_idx)

    def _log_usage(self, frame_idx):
        """Print the memory in use at a frame, in a debug session"""
        if not self.debug_mode:
            return
        parts = []
        if torch.cuda.is_available():
            parts.append(f"GPU {torch.cuda.memory_allocated() / GIB:.2f} GiB "
                         f"(peak {torch.cuda.max_memory_allocated() / GIB:.2f})")
        status = ram_status()
        if status is not None:
            parts.append(f"RAM available {status[0] / GIB:.1f} of {status[1] / GIB:.1f} GiB")
        parts.append(f"tracking memory on disk {self._disk.allocated / GIB:.1f} GiB")
        print(f"Memory at frame {frame_idx}: " + ", ".join(parts))
