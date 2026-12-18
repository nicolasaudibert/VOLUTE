# Changelog

Notable changes to VOLUTE. Versions are those reported by **Help › About** and
by the macOS application bundle; `volute/__init__.py` holds the number everything
else reads.

## 0.9.7 — 2026-12-17

### Changed

- The GPU memory a propagation uses no longer grows with the length of the
  video. SAM2 kept about 0.8 MB per frame and per object on the GPU, which
  stopped long propagations; VOLUTE now leaves there only the few frames the
  tracker reads, and moves the others to the RAM, then to temporary files once
  the RAM runs low. The masks are the same. **Use the disk when RAM runs low**,
  in **Settings › Performance and tools** (`performance.spill_to_disk`), turns
  the temporary files off.
- The masks take at least 8 times less RAM — 2 MB per frame and object in Full
  HD until now. They are packed without loss, at a cost well under a millisecond
  per mask. **Compress the masks in RAM**, in the same settings
  (`performance.compress_masks`), turns this off.
- Importing a SAM2 state no longer loads its tracked frames on the GPU.

### Fixed

- **Frames kept in memory** (`performance.image_cache_size`) had no effect: 32
  frames were kept whatever the setting.
- An object removed from the list was still tracked by SAM2. It slowed
  propagations down and took as much memory as the others; worse, an object
  added after removing the last one of the list takes its number, and inherited
  its prompts on the other frames, which **gave wrong masks**. Masks obtained
  that way should be checked.
- Undoing the removal of an object did not bring back its tracked points, nor
  which of its masks had been imported or corrected.

## 0.9.6 — 2026-12-10

### Added

- A debug session writes its console output to `volute_debug.log`, so that it
  can be read when VOLUTE was started without a terminal: in
  `~/Library/Logs/VOLUTE/` on macOS, `%LOCALAPPDATA%\VOLUTE\Logs\` on
  Windows, `~/.local/state/volute/` on Linux. **Help › Open Debug Log Folder**
  shows it; the previous session's log is kept beside it.

### Fixed

- A propagation stopped by an error — typically a lack of memory on a long
  video — reported success. It now gives a warning stating the frame it
  stopped at and the error, and can be resumed from there.

## 0.9.5 — 2026-10-25

### Added

- An object annotated on several frames is propagated from each of them:
  between two consecutive annotated frames, each mask is propagated over its
  half by default, rather than the first mask alone over the whole video, which
  let a confusion with a similar object run on past the frames annotated later.
  A dialog asks for this junction — at the midpoint, forward only from the
  first mask, or backward only from the second — with **Advanced Settings…**
  to set it segment by segment; **Don't ask again** keeps the choice, which
  **Settings › Performance and tools** shows and can make ask again.
- An interrupted propagation can be resumed: the next **Propagate masks
  through video** offers to resume where it stopped, which gives the same
  masks as an uninterrupted run, or to start over; it states how many frames
  were already processed and how many remain — pass by pass when objects
  annotated on different frames need several. Resuming is the default
  unless points, boxes, masks or objects changed in between, which the dialog
  then says.
- Frame navigation for the selected objects: **◀ Annotated frame** /
  **Annotated frame ▶** in the **Objects** (or **Points**) tab step between
  frames carrying points or a box; in the **Prediction** tab, **◀ Previous** /
  **Next ▶** step between predicted or imported results, junction points of
  the last propagation, or both, as **Navigate between** says. Project files
  keep the frames predicted and the propagation layout (format 1.2; older
  files still load).
- **File › Export › Export Video with Masks…** (Ctrl/⌘ + Shift + V; with
  tracked points, in point tracking mode) makes a video of the frames as the image export draws them,
  with ffmpeg. The dialog starts from the video the frames were extracted
  from — its frame rate, container, codec, bit rate and audio track, taken
  from the time of the first frame — which VOLUTE now records beside the
  frames at extraction (`volute_source.json`) and in the project file; any of
  it can be changed, and without an original video the frame rate is set by
  hand. MP4, MOV or MKV, in H.264, H.265 or Apple ProRes. The audio can come
  from another file instead, placed at the start, in the middle, at the end
  or at a given offset, and looped when shorter; the dialog states what is
  cut off or left silent. Its format is chosen automatically for the
  container — copied when possible — or among AAC, MP3, Opus, ALAC, FLAC and
  PCM, with a bit rate and an optional resampling. The audio chosen is
  remembered with the project.
- In SAM2++ point tracking, a point placed on several frames is propagated
  from each of them too, with the same junction choice and the same
  resumption; a point added to an already-tracked frame now counts as
  annotated.

### Changed

- Objects annotated on the same frames are propagated in one pass rather
  than one pass each: SAM2 computed every object at each pass anyway, so a
  propagation of several objects is up to as many times faster.
- A propagation starting from an annotated frame first clears SAM2's
  propagated memories around it, so that the mask set there outweighs what
  the tracker followed before.
- The backward pass no longer resets SAM2 and registers again every stored
  mask, propagated ones included, as a conditioning frame: on a long video this
  cost time and memory, and with several objects it left SAM2 holding only the
  last one, which a later propagation then skipped without a word.

### Fixed

- Loading a project in SAM2++ point tracking mode ended with an error, after
  the points were restored but before the lists were updated: the imported
  points list, which this mode does not show, was refreshed all the same.
- In SAM2++ point tracking, the message closing a propagation counted the
  positions tracked as masks generated.
- In **Extract Frames from Video…**, the highlighted button was the first
  **Browse…** rather than **Extract**, so that Return opened a file dialog
  instead of starting the extraction.

## 0.9.4 — 2026-10-23

### Added

- One-command installation on Linux, Ubuntu 22.04 and 24.04 first: a line
  pasted into a terminal installs VOLUTE into a folder of its own (`~/VOLUTE`),
  without administrator rights, as on macOS, with `curl` or, where it is
  missing, `wget`. VOLUTE then appears in the applications menu, from which it
  can be pinned to the dock; the uninstall removes the folder and that entry,
  `~/.local/share/applications/volute.desktop`. PyQt5 comes from conda-forge,
  whose Qt brings the X11 libraries the PyPI wheel needs from the system, so
  that nothing has to be installed with `sudo`; before creating the launchers,
  the installer opens a window for an instant, so that a library still
  missing shows there rather than when VOLUTE first starts. Its first line names
  the distribution. `install_launchers_Unix_MacOS.sh` takes `--python`, which
  makes the launchers run that interpreter without activating its environment.
- The progress animation keeps the proportions of its file, which a
  rectangular animation needs: it was drawn in a 96-pixel square. Its height,
  120 pixels by default, can be set from 20 % to 240 % of that, and the
  animation turned off, in **Settings › Interface**
  (`ui.progress_animation_size` and `ui.progress_animation_show`); the progress
  dialogs widen to fit it.

### Changed

- A new application icon, more contrasted, which carries the name VOLUTE
  itself: in the window, the Dock or the taskbar, the macOS application and
  the Windows shortcut, and in **Help › About**. The progress animation is
  drawn after it.
- GIMP is found on Linux when installed as a Flatpak from Flathub, run
  through `flatpak run`, or as a Snap, whose private `/tmp` the files
  exchanged with it now avoid. A GIMP older than 3.0, such as the apt package
  of Ubuntu 22.04 and 24.04, is passed over: VOLUTE's scripts need GIMP 3.
- An object starts from its box: **Define box** is selected at the top of the
  **Objects** tab when an object is created with **Add object**, at startup and
  when an image folder is loaded, for Object 1. Once a box is drawn, the mode
  switches to **Add points** by itself; drawing the box again takes
  **Define box** once more. Undoing an object's creation brings back the mode
  selected before it. Selecting an existing object, importing a project, object
  names or GIMP masks leave the mode as it is. SAM2++ point tracking, which has
  no such buttons, is unchanged. The tooltip of **Define box** says so.

### Fixed

- The installer reads the compute capability of an NVIDIA GPU and, for one
  older than Turing (below 7.5: Maxwell, Pascal, Volta, such as a Quadro P4000
  or a GeForce GTX 10), installs the CUDA 12.6 build of PyTorch, which still
  supports it, rather than the CUDA 12.8 build, which does not: SAM2 could not
  start there ("no kernel image is available for execution on the device").
  A GPU older than Maxwell gets the CPU build. Windows and Linux alike.
- On those GPUs, which have no bfloat16 arithmetic, SAM2 computes in float32
  instead of mixed bfloat16 precision.
- When a model cannot be loaded, the error message names the cause, such as a
  missing checkpoint or a CUDA error, which is also written to the terminal; it
  said only "Failed to initialize SAM2 backend".
- **Batch Processing** exports images with the tracked points in SAM2++
  point tracking mode, as **File › Export** does, into
  `images_with_tracked_points`; its box reads **Export images with tracked
  points**. It read **Export masked images** and exported nothing, point
  tracking computing no mask. The background opacity, which only masked images
  have, is unavailable in that mode.
- **Batch Processing** greys out, unchecked, **Export centroids**, **Export
  mask coordinates**, **Export hull coordinates** and **Export contour
  coordinates** in SAM2++ point tracking mode, where they had no mask to
  export; a tooltip says which mode they require.
- **Export tracked points**, the one export of the trajectories, is checked
  by default in **Batch Processing** in SAM2++ point tracking mode.
- The log line of each **Batch Processing** item counts the tracked
  positions in SAM2++ point tracking mode, `total_tracked_points`, instead of
  `total_masks`, always 0 there.

### Documentation

- The README's logo is the new icon above the spelled-out acronym, set in
  Akshar; the documentation site's header shows the icon beside the acronym,
  in a header made taller for it on wide screens, and its favicon is the new
  icon. The repository's social preview banner shows the new icon too.

## 0.9.3 — 2026-10-14

### Added

- One-command installation on macOS and Windows: a line pasted into the
  Terminal or PowerShell installs Miniforge, a Python environment, the PyTorch
  build the hardware calls for (Apple Silicon, Intel Mac, NVIDIA GPU by the
  CUDA version its driver supports, or CPU), SAM2-Plus, the models chosen,
  ffmpeg and VOLUTE into a folder of its own, applies the SAM2 post-processing
  patch and creates the launcher. Nothing outside the folder is changed but
  the launcher. Run again, it updates VOLUTE, keeping the settings, adds
  models, and replaces PyTorch when the hardware calls for another build, after
  an NVIDIA driver update for instance; an interrupted installation resumes
  where it stopped. Run from a PowerShell opened as administrator, it leaves
  the folder readable without elevation, so that the Desktop shortcut opens
  VOLUTE. Its closing message says that ffmpeg is included and that GIMP, for
  retouching masks by hand, is to be installed separately. Among the models,
  MedSAM2 is offered, unselected: its four checkpoints and the config they
  need, so that it no longer has to be set up by hand; `a` selects every
  model. The question is skipped when every model is already there. It uses
  conda-forge alone, ignoring the channels a `~/.condarc` left by Anaconda or
  Miniconda would add. pip's cache stays in the installation folder, deleted once the
  installation succeeds: nothing is left in the user profile, and a cache
  entry written by an earlier run as administrator, which a later run without
  elevation could not read, no longer stops the installation. The error
  messages of pip and conda are copied into `install.log`, without pip's
  warnings about programs not on `PATH`. Nothing is left in
  `~/.conda/environments.txt`: conda no longer lists the environment there,
  and the line the Miniforge installer writes for its own folder, whatever
  the setting says, is taken out again. On Windows, Miniforge is
  installed with `/NoRegistry=1`: no "Miniforge3" entry is left among the
  installed applications, whose uninstall command failed once the folder was
  deleted.

### Fixed

- Ctrl + click puts a negative point again whatever widget has the keyboard
  focus. The key was read from the last key press the image area received, so
  with the focus on a button or a tab, as it is after clicking **Add points**,
  Ctrl went unseen and the click put a positive point; this showed on
  Windows. The modifier keys held during the click itself are now read, for
  the box and the reference points too, which ignore Ctrl + click.
- The messages about points outside an object's box no longer say that a
  negative point contradicts the box: a negative point there agrees with it,
  marking an area to leave out where the mask spills over the box. The
  confirmation asked for a point placed outside the box now says so, and the
  message shown when a box is drawn leaving points outside says that only the
  positive ones contradict it, the negative ones possibly no longer being needed.
- The model chooser no longer offers models that are not installed as if they
  were: their entries are greyed out, marked "not installed", with a tooltip
  saying how to add them by running the installation command again. Choosing one used to stop VOLUTE with an error; and with the list
  turned off at startup, a missing default model stopped it at every launch.
  The list now opens instead.
- The SAM2 post-processing patch now applies on an NVIDIA machine where SAM2
  was installed without compiling its CUDA extension. It checked only that CUDA
  was available, and exited, leaving masks without the hole-filling step.
- On a Mac without the Xcode Command Line Tools, `VOLUTE.app` now gets the same
  compiled launcher as elsewhere, from a universal binary (Apple Silicon and
  Intel) shipped with its source in `macos_launcher/`. It fell back to a script
  launcher, with which macOS refuses access to an installation under
  `~/Documents`, `~/Desktop` or `~/Downloads`, and `/usr/bin/cc`, a stub there,
  opened a dialog offering to install the tools; it is no longer called.
- The Windows launchers now work by double-click. They ran whichever `python`
  was on `PATH`, which outside an activated conda environment is not the one
  VOLUTE is installed in, or not a Python at all. `install_launchers_windows.bat`
  now finds the environment's interpreter — given as argument, active, on
  `PATH`, or a `sam2_plus` environment of Miniforge, Miniconda or Anaconda —
  checks that it imports SAM2, PyTorch and PyQt5, and writes it into each
  launcher along with the environment's directories on `PATH`. A launcher keeps
  its window open when the application stops on an error, and a **VOLUTE**
  shortcut is added to the Desktop. The script itself can be double-clicked:
  it no longer depends on being started from the root of the installation.
- A checkpoint given by absolute path inside the SAM2-Plus repository, such
  as `--checkpoint /…/SAM2-Plus/checkpoints/sam2.1_hiera_large.pt`, now loads.
  Any path containing `SAM2-Plus` was taken for a SAM2++ checkpoint, and the
  model failed to initialize. The family chosen at startup or with `--model` is
  now passed down to the backend; without `--model`, it is inferred from the
  checkpoint's file name and immediate parent folder only.
- The frame-extraction dialog writes durations and frame rates with the
  interface language's decimal separator: a comma in French, where it showed
  `2.22 s`. Its fields take a point or a comma in either language, and show
  the language's separator; a comma typed in English was read as a thousands
  separator, `1,5` giving 15.
- French interface: « Mode débogage » and « Supprimer des points », which read
  « Mode déboggage » and « Supprimer points ».
- French interface: every label now has a space before its colon, as most
  already did; « Nom de l'objet: » and « Opacité de l'arrière-plan: », among
  others, did not.
- **Batch Processing** speaks the interface language: its progress lines and
  its log — steps, per-frame progress, item results, errors and warnings —
  were in English whatever the language. The statistics after each item keep
  their technical names.
- **Settings** shows its lists in the interface language: « Oui » and « Non »,
  the two paces of the progress animation, and format names such as
  **Excel (XLSX)**, instead of the raw `yes`, `file` or `excel` of the
  configuration file, which are still the values written.
- **Re-propagate from this frame…** opens its span dialog again, and removing a
  set of imported points works: both stopped on an error, two names they use
  never having been imported.
- **Re-propagate from this frame…** now passes a correction on. SAM2 filed a
  correction made on an already-tracked frame apart from the frames it
  conditions on, so the re-propagation returned that frame's former mask, and
  the frames after it hardly changed. In mask mode, a corrected frame now
  becomes a conditioning frame, as in SAM2's own interactive training
  configurations.
- **Batch Processing** works again with **All combinations** selected for the
  reference points, the default: every item stopped on "'NoneType' object has
  no attribute 'get'", the options never reaching the processing. With that
  setting, **Include inter-object distances** and **Export point/mask
  analysis** were ignored as well.
- The first tab of **Batch Processing** reads "Items & Options", not
  "Items_Options": Qt took the "&" for a shortcut marker.
- **Batch Processing** exports the convex hull coordinates when **Export hull
  coordinates** is checked. The export followed **Export closest mask points**
  instead, so the hull box did nothing, and the closest-points box produced a
  hull file as well.
- **Batch Processing** exports the tracked points in SAM2++ point tracking
  mode when **Export tracked points** is checked, a box of the processing
  options, unchecked by default and available only in that mode: the
  trajectories were computed, then never written. Each item's reference frame
  is also seeded as in interactive mode, from each object's first positive
  point, instead of going through the mask-mode prompt.
- **Batch Processing** speaks of points in SAM2++ point tracking mode: its
  propagation box reads **Propagate points**, and its log "Propagating tracked
  points…", where both spoke of masks. In mask mode, **Export tracked points**,
  then unavailable, says in a tooltip which mode it requires.

### Documentation

- Installation guides for Windows and macOS, in English and French, written for
  people who have never used a command line: `docs/install-windows.md` and
  `docs/install-macos.md`, with their `.fr.md` translations.
- A FAQ, in English and French: `docs/faq.md` and `docs/faq.fr.md`.
- A documentation site, in English and French, at
  https://nicolasaudibert.github.io/VOLUTE/: the installation guides and the
  FAQ, under a home page of their own. `build_docs.py` builds it from `docs/`
  with Zensical, and a GitHub Actions workflow publishes it whenever `main`
  changes it.
- A tutorial, in English and French, in `docs/tutorial/`: starting VOLUTE,
  extracting and browsing the frames of a video, outlining an object with a box
  then points, a second object outlined with a box alone, correcting masks on
  that frame, with more points or by hand in GIMP, following the objects
  through the video and correcting the tracking where it goes wrong, the
  display settings and reference points, the exports, saving and resuming a
  project and batch processing, point tracking with SAM2++, and the settings
  and keyboard shortcuts.
  It is illustrated with screenshots, and works on a short excerpt of the
  Nancy real-time MRI corpus (Isaieva et al., 2021, CC0); footnotes explain its
  anatomical terms to readers outside speech science.
  `tutorial/make_excerpt.py` builds the excerpt from the original data, and
  `tutorial/capture_screenshots.py` drives VOLUTE to take the screenshots again.
- The FAQ points to the matching steps of the tutorial as well as to the
  reference documentation on GitHub, each link saying which of the two it leads
  to. On the site, links leading outside it open in a new tab.
- `INSTALL.md`:
  - the CUDA 12.1 command could not succeed, PyTorch 2.7.0 being built for
    CUDA 11.8, 12.6 and 12.8 only; the commands now cover those three, CPU only
    on Windows and Linux, Apple Silicon without the nightly index, and Intel
    Macs, which PyPI no longer serves, through conda-forge;
  - `robocopy` replaces `rsync` on Windows;
  - references to MedSAM2 symlink scripts that do not exist, to a misnamed
    launcher script and to an `en.tsv` file are gone;
  - the command-line options list `--task`, and the model chooser that opens
    when no model is given;
  - the configuration section points to the settings dialog instead of a stale
    copy of the file.

## 0.9.2 — 2026-10-02

### Added

- **File › Extract Frames from Video…** turns a video file into the folder of
  numbered frames the application loads, through ffmpeg, then offers to load
  it. Options: JPEG (default, quality 1–100) or PNG, every frame or a number of
  frames per second, and an optional time range. Frames are named after the
  video, numbered from 0 and zero-padded to at least five digits — more when
  the frame count calls for it — so they sort in playback order in every tool.
- A destination folder that already holds images is refused rather than mixed
  with the new frames. A cancelled or failed extraction leaves no frame behind,
  nor the destination folder when the extraction created it.
- `ffmpeg.executable_path` overrides where ffmpeg is looked for; it defaults to
  none, and discovery searches `PATH`, then the usual Homebrew, MacPorts, conda
  and system locations that an application started from the Finder does not
  see on its `PATH`.

### Fixed

- Saving the settings lost the GIMP and ffmpeg executable paths: a setting
  whose whole section was missing from `volute_config.yaml` was not written,
  so the path applied for the session and was gone at the next start. Such a
  section is now added to the file, and the shipped file carries both,
  documented.
- A setting missing from an existing section of `volute_config.yaml` was
  written after the heading of the next section, where it read as belonging
  to it. It now goes at the end of its own section; the keys already misplaced
  that way in the shipped file are back in their sections.

### Documentation

- `INSTALL.md` explains how to install ffmpeg, and what to check when the
  application does not find it.

## 0.9.1 — 2026-10-02

### Fixed

- The GIMP round-trip now finds GIMP without a hardcoded path. The executable
  override defaulted to the GUI binary inside `GIMP.app`, with two consequences.
  That binary brings up GTK even under `-i`, so it aborted with *"Can't create a
  GtkStyleContext without a display connection"* when started with no usable
  display — as happens before GIMP has been run once since a system update. And
  being an absolute macOS path, it was invalid everywhere else, where an invalid
  override is reported as not detected rather than falling back to `PATH`: the
  round-trip was therefore unavailable on Linux and Windows out of the box.

  The override now defaults to none, and discovery falls back from `PATH` to the
  macOS bundle, through the unversioned symlinks there that keep pointing at the
  right binary across a GIMP update. `gimp-console` is preferred at every step:
  it carries no GUI, opens no window, and cannot fail for want of a display.

### Documentation

- The requirements said GIMP 2.10 or later, where the generated batch script
  calls the GIMP 3 API throughout and nothing from the 2.x procedural database.
  GIMP 3.0 or later is required.
- The configuration reference describes how the executable is actually found,
  and notes that a shell alias cannot help: the application looks the name up
  itself, where aliases do not exist.

## 0.9 — 2026-10-01

First public release.

A PyQt5 application for interactive and batch video segmentation and point
tracking over SAM2, MedSAM2 and SAM2++: objects defined by points, boxes or
imported masks, bidirectional propagation, a correction and re-propagation
workflow, a GIMP round-trip for external mask editing, reference points and
imported point trajectories, batch processing, undo/redo, and exports to masked
images, coordinates, centroids, convex hulls and outer contours.
