# RhythmScape Studio

## 1.1.196 Commercial Beta

- Detect missing single-property driver inputs on active Sequencer strips before preview and export. Identify the strip and variable in English and Swahili and respect explicit fallback values.

## 1.1.195 Commercial Beta

- Track image strip transforms and crops in new frame caches, plus blend and color settings for image, movie and meta strips. Preserve older cache formats. Test a changed final image in a 600-frame sequence.

## 1.1.194 Commercial Beta

- Check visible still and image sequence contents when reusing new frame caches. Track playback direction and preserve older records. Offline sources still require cached frames for the affected range.

## 1.1.193 Commercial Beta

- Decode required Sequencer stills and image sequence files with Blender before rendering. Report the affected file and timeline frame in English or Swahili. Skip cached frames and reuse successful checks within each scan.

## 1.1.192 Commercial Beta

- Check active single-image Sequencer strips before preview and movie preflight for export. Explain missing or empty images in English and Swahili. Skip muted, out-of-range and fully cached stills.
## 1.1.191 Commercial Beta

- Check Sequencer driver variable bindings and NLA control curves in new frame caches. Test influence keyframes, generator coefficients, playback, reopening and legacy markers. Changes to values behind driver targets still require New cache.

## 1.1.190 Commercial Beta

- New caches check strip transform and crop curve modifiers, driver expressions and NLA clip timing. Older cache formats remain readable. Driver targets and animated NLA influence still need manual cache renewal after edits.

## 1.1.189 Commercial Beta

- New frame caches track movie and meta strip transform and crop keyframes, interpolation, handles and curve muting. Accept older cache records. Driver dependencies, modifiers and NLA timing still require a fresh cache after edits.

## 1.1.188 Commercial Beta

- Check static movie and meta strip transforms, flips and crops in new frame caches. Preserve older cache formats and exclude animated fields from playhead comparisons.

## 1.1.187 Commercial Beta

- Read hard-linked movie content once per recovery check when file identity is available. Verify relative project relocation, nested strip muting and replacement detection.

## 1.1.186 Commercial Beta

- Reject footage lost during cache verification and check the opened file identity. Test relinking identical and changed movies.

## 1.1.185 Commercial Beta

- Check active Sequencer movie content in new frame caches. Reject same-duration replacements, malformed records and conflicting concurrent records. Keep legacy caches usable and allow assembly from complete frames when footage is offline.

## 1.1.184 Commercial Beta

- Resume missing frames for numbered copies without replacing occupied outputs. Check new caches against packed audio, resolution, frame count and strip timing. Test a late competing output and retry.

## 1.1.183 Commercial Beta

- Assemble a numbered MP4 from completed frames when the original name is occupied or shared. Preserve the original project paths. Test abrupt encoder and Blender exits, abandoned files and retry after restart.

## 1.1.182 Commercial Beta

- Explain disk exhaustion during MP4 verification in English and Swahili. Exercise recovery in a separate Blender process after an abrupt render exit and project relocation, then verify all 30 frames and audio.

## 1.1.181 Commercial Beta

- Detect replacement PNGs during validation and quarantine. Restore them only if the frame name is free. Verify recovery after saving and reopening a cancelled project with packed audio.

## 1.1.180 Commercial Beta

- Smooth six-frame Hope wrist turns without moving lyric cuts. Detect blocked PNG paths before moving incomplete frames on resume. Report the blocking item in English or Swahili.

## 1.1.179 Commercial Beta

- Blend contrasting hand poses throughout short Hope cues. Test eight-frame lifts between Unity bounce and clap and from Unity clap to Rain with synthetic vocals.

## 1.1.178 Commercial Beta

- Carry blended Unity refrain hand poses into and out of Hope when energy changes near the cut. Apply vocal clearance to partial claps. Test 311 portrait samples with synthetic vocal animation.

## 1.1.177 Commercial Beta

- Smooth Unity refrain hand changes across the energy threshold. Blend short Hope lifts with the surrounding bounce. Check 191 portrait samples including a quiet clap and an eight-frame Hope cue.

## 1.1.176 Commercial Beta

- Blend short Hope cues between sway and clap poses in both directions. Match quiet Unity refrains to clap timing. Check 421 consecutive portrait samples including four clap beats.

## 1.1.175 Commercial Beta

- Blend wrist rotation and hand positions between Unity verse claps and Hope. Check portrait framing, lift and both clap beats around a 16-frame Hope cue.

## 1.1.174 Commercial Beta

- Ease the hands into and out of Hope without an unintended clap. Test Rain to Hope and back in portrait with articulated fingers, checking wrist rotation, cuff clearance and camera bounds.

## 1.1.173 Commercial Beta

- Blend Heartbreak and Hope with Love and Journey on stage. Prevent underlying clap rotation at full gesture strength. Test 401 half-frame samples including a six-frame Love cue.

## 1.1.172 Commercial Beta

- Sustain repeated Love and Journey gestures across section labels. Blend brief cues with reduced reach and arc hands forward between poses. Check repeated Love and a six-frame Journey with Rigify.

## 1.1.171 Commercial Beta

- Blend on-stage Love and Journey poses directly over 14 frames when each section lasts at least 14 frames. Keep Journey hands farther forward. Test off-beat changes in both directions with articulated fingers.

## 1.1.170 Commercial Beta

- Keep sustained Love and Journey hand gestures through automatic phrase changes. Separate the thumbs in Love. Check hand and torso intersections and wrist drift in the Trail outfit.

## 1.1.169 Commercial Beta

- Ease wrist rotation once from the target pose during Wave and Shuffle changes. Check both directions, including articulated fingers and cuff clearance during the return to Wave.

## 1.1.168 Commercial Beta

- Ease arm movement over a beat on either side of Wave and Shuffle changes. Test palm rotation and mesh clearance at variable tempo.

## 1.1.167 Commercial Beta

- Raise and tilt the palm during waves. Move shuffle hands forward and sample the lead on each shuffle frame. Check Trail cuff clearance at half frames with Rigify on and off.

## 1.1.166 Commercial Beta

- Shorten Trail sleeves while keeping the trim width and cuff motion. Test palm, thumb and finger clearance from both cuff planes with Rigify at maximum wind and dynamics.

## 1.1.165 Commercial Beta

- Anchor Trail sleeves at the shoulder and elbow, bend the upper fabric and taper cuff movement. Check both sleeves during rapid cuts with dynamics enabled and disabled.

## 1.1.164 Commercial Beta

- Hold lead garment and hair deformation through Journey cuts and reset spring velocity on the next frame. Check left shoe and Gala fabric in landscape and portrait.

## 1.1.163 Commercial Beta

- Hold lead bone, toe and Gala knee clearance keys through Journey camera cuts. Check trailing shoe lift and landing on both reverse segments and subframe movement across dance transitions.

## 1.1.162 Commercial Beta

- Blend Journey lookout and rear-foot settling by pause duration. Check left shoe stability and head and hand movement across three- and four-step stops.

## 1.1.161 Commercial Beta

- Use a smaller single glance on short Journey stops. Check evaluated head, hand and planted shoe displacement during one-step and three-step stops.

## 1.1.160 Commercial Beta

- Reduce rushed steps, trailing foot snaps and oversized lookout gestures on short Journey shots. Check the walk schedule from 15 through 54 frames.

## 1.1.159 Commercial Beta

- Keep short vocal endings from cutting early to a nearby beat. Respect rapid changes into and out of Journey after an instrumental opening.

## 1.1.158 Commercial Beta

- Preserve a half-second or longer opening before a Journey lyric and keep the first vocal camera cut after an instrumental opening on the lyric cue when at least 31 frames remain.

## 1.1.157 Commercial Beta

- Keep portrait Journey breaks in one continuous camera move. Preserve the return angle when the break crosses the previous shot split threshold.

## 1.1.156 Commercial Beta

- Center solo performers during portrait Journey breaks and widen camera moves gradually beyond three seconds. Test the 90/91-frame boundary and alternate outfits.

## 1.1.155 Commercial Beta

- Keep the lead and companion together in a slower portrait shot during short instrumental breaks beside Journey scenes. Check evaluated positions and framing across both cuts.

## 1.1.154 Commercial Beta

- Align Journey exits and returns with instrumental breaks so short pauses survive camera hold filtering. Test bilingual refrain timing against mouth and travel tracks.

## 1.1.153 Commercial Beta

- Prefer the latest recognized theme after explicit English and Swahili time shifts within a lyric line. Preserve line timing, beat alignment and manual location cuts.

## 1.1.152 Commercial Beta

- Warn in English and Swahili when a saved preview changes before using folder or copy shortcuts. Retain offline path copying and recheck on each click.

## 1.1.151 Commercial Beta

- Give bilingual reconnect guidance when a preview drive drops during publication or final verification. Test transition failures against a previously rendered preview.

## 1.1.150 Commercial Beta

- Stop preview retries when temporary storage disappears. Preserve cancellation during cleanup failures and provide English and Swahili storage guidance.

## 1.1.149 Commercial Beta

- Check setup report destinations before diagnostics and clean up incomplete reports after write errors. Added bilingual guidance for missing drives, permissions and disk space.

## 1.1.148 Commercial Beta

- Save local English or Swahili JSON setup reports without media paths, raw driver strings or exception details. Existing report files are preserved.

## 1.1.147 Commercial Beta

- Reject inconsistent EEVEE measurements before summarizing or saving. Check actual frame samples and include resolution, cache and missing GPU caveats in reports.

## 1.1.146 Commercial Beta

- Rotate profile order across repeated EEVEE rounds and summarize scene build and frame times separately. Preserve raw measurements and report first runs alongside medians.

## 1.1.145 Commercial Beta

- Compare Custom, Light and Automatic in isolated EEVEE runs and save successful measurements to a new JSON report with the installer hash.

## 1.1.144 Commercial Beta

- Show the effective Automatic profile in English and Swahili. Add EEVEE profile benchmarks with scene build timing, actual sample settings, spectator count and separate frame timings.

## 1.1.143 Commercial Beta

- Set Blender threads and timeout per verification suite, report durations and keep the previous installer on invalid limits. Defaults remain automatic threading and 300 seconds.

## 1.1.142 Commercial Beta

- Keep pending direct renders newest first within each scene and session. A new export preserves earlier entries. Numbered copies avoid every pending destination.

## 1.1.141 Commercial Beta

- Match recovery confirmations and status messages to incomplete or retryable exports in both languages. Include recovery panel checks in every full installer verification.

## 1.1.140 Commercial Beta

- Distinguish incomplete direct renders from retryable checks. Hide unusable verification and numbered-copy actions, keep the private file and show English or Swahili guidance.

## 1.1.139 Commercial Beta

- Check MP4 container completeness before decoding direct, retry and assembled renders. Keep unfinished output private, preserve cached frames and give recovery instructions in English and Swahili.

## 1.1.138 Commercial Beta

- Reject truncated MP4 boxes before preview decoding or native duration checks. Test normal and fast-start one-frame files, one-byte truncation and bilingual timeout errors.

## 1.1.137 Commercial Beta

- Allow for 44.1 kHz AAC padding and native metadata rounding during preview validation. Localize decode, timeout and incomplete-frame messages in Swahili. Test delayed audio and excessive tails with both validators.

## 1.1.136 Commercial Beta

- Reject preview audio that continues beyond the picture by more than a video frame plus one 48 kHz AAC block. Explain the error in English and Swahili. Test packed audio alignment and decoded padding near the final return.

## 1.1.135 Commercial Beta

- Show intro frames and concert start in English and Swahili when a transition preview overlaps the opening. Verify repeated instrumental ranges with an MP4 intro and tighten audio alignment checks to two samples at 48 kHz.

## 1.1.134 Commercial Beta

- Identify switches and returns with the selected range number in English and Swahili. Check decoded preview frames and audio on both sides of repeated instrumental returns after lyric trimming.

## 1.1.133 Commercial Beta

- Use section timing for location switches in new Story plans with instrumental breaks. Include exactly 45 trailing frames. Preserve camera timing, manual overrides and saved plans.

## 1.1.132 Commercial Beta

- Preserve Rhubarb A and X closures and silent gaps between vowels, even for a single frame. Use the same decimal timestamp rounding as LRC for consistent trims.

## 1.1.131 Commercial Beta

- Keep lips closed through LRC b, m, p and word gaps even beside rounded vowels. Check eight voices across TRAIL, GALA and SPORT with a silent interval.

## 1.1.130 Commercial Beta

- Build wardrobe motion from the rest mesh so moving sleeves and fabric never replay a facial pose.
- Preserve the lip contour and close the teeth, tongue and interior bands at full jaw closure. Test Mira with Rigify, group vocals, hair motion and camera rays to mouth surfaces.

## 1.1.129 Commercial Beta

- Lower high claps near active mouth cues and increase portrait vocal headroom. Check 540 mouth sight lines during animated claps for Finn, Lumi and Classic.

## 1.1.128 Commercial Beta

- Use jaw and lip activity within each portrait Story shot to select singer framing. Preserve wider silent shots and test alternate lead presets.

## 1.1.127 Commercial Beta

- Center portrait Story vocal close-ups on the lead with a 40 mm lens. Test singer framing and return walks in GALA, SPORT and TRAIL outfits.

## 1.1.126 Commercial Beta

- Widen landscape and square Journey framing and track the lookout arrival. Check fractional entry and exit holds and mesh framing in three aspect ratios.

## 1.1.125 Commercial Beta

- Hold Journey positions across subframes until the performance cut. Check articulated sole contact throughout the return walk.

## 1.1.124 Commercial Beta

- Replace long Journey trail resets with camera-facing backsteps. Extend camera coverage to 690 frames and check planted feet in SAVANNA, STAG and CRATER.

## 1.1.123 Commercial Beta

- Connect paired Journey shots within the eight-step trail. Check baked wildlife foot contact across two walking cycles in STAG and CRATER.

## 1.1.122 Commercial Beta

- Share walking and camera routes across consecutive Journey cues. Recognize selected Swahili commands and preserve following affirmative actions.

## 1.1.121 Commercial Beta

- Distinguish stop and continue cues for selected activities. Keep adjacent identical refrain events while spacing camera cuts.

## 1.1.120 Commercial Beta

- Recognize eleven Swahili locative forms and short English negations with pronouns in Story mode. Test repeated mixed-language refrain timestamps independently from camera beats.

## 1.1.119 Commercial Beta

- Ignore directly negated English and Swahili Story keywords. Test mixed-language timed location changes and manual overrides while preserving lyric timing.

## 1.1.118 Commercial Beta

- Display the first missing frame and elapsed time before a new write, including single-frame recovery. Wrap long sidebar progress messages.

## 1.1.117 Commercial Beta

- Weight recent frame times more heavily when scenes change. Show elapsed time for an overdue final frame in English and Swahili.

## 1.1.116 Commercial Beta

- Estimate remaining render time from recent new frames. Label initial estimates and overdue frames in English and Swahili. Reset timing on resume.

## 1.1.115 Commercial Beta

- Give bilingual setup and generation guidance for overlong paths, inaccessible folders and circular symbolic links. Reject trailing separators and embedded nulls before path normalization.

## 1.1.114 Commercial Beta

- Check setup and export share MP4 destination checks. Identify directories, invalid extensions and occupied names including dangling symbolic links in English and Swahili.

## 1.1.113 Commercial Beta

- Show the resolved MP4 selection in setup and warn in English and Swahili when the active master destination differs. Test unsaved paths and relocated Blender projects.

## 1.1.112 Commercial Beta

- Check setup tests the selected MP4 folder and reports free GiB with dependency results. Explain missing folders, read-only drives, permissions and quota failures in English and Swahili.

## 1.1.111 Commercial Beta

- Check hard link support before rendering direct exports or previews. Give English and Swahili guidance on choosing a local destination.

## 1.1.110 Commercial Beta

- Check preview identity from before decoding through publication. Reject swapped drafts and test partial render cleanup and preservation of prior drafts after cancellation.

## 1.1.109 Commercial Beta

- Warn in English and Swahili when copying or opening missing, empty or inaccessible preview paths. Preserve clipboard access and test cancelled folder launches for moved MP4s.

## 1.1.108 Commercial Beta

- Distinguish missing verification data, denied access and unavailable drives in English and Swahili. Flag unstamped exports in the sidebar. Cover same-size edits and truncation.

## 1.1.107 Commercial Beta

- Retain verified publication metadata for direct, recovered and assembled MP4s. Warn in English and Swahili about missing or replaced output when using shortcuts. Preserve access to the historical path.

## 1.1.106 Commercial Beta

- Keep a separate last verified MP4 path for direct renders, numbered recoveries and assembled exports. Add bilingual folder and copy controls and reset both preview and export shortcuts on project load.

## 1.1.105 Commercial Beta

- Add Copy preview path in English and Swahili. Suggest it when the OS folder launcher fails. Leave the clipboard unchanged until the user chooses Copy.

## 1.1.104 Commercial Beta

- Retain the last successful preview shortcut after failed renders. Check the folder on click, distinguish missing files and folders in both languages and clear the shortcut on project load.

## 1.1.103 Commercial Beta

- Put the preview path above warnings and add a shortcut to the last successful preview folder. Avoid repeating a timed-out source check during opening recovery while retrying on the next independent preview.

## 1.1.102 Commercial Beta

- Show full paths in timeout warnings and skip repeated probes for the same timed-out path within a check. Test English and Swahili preview results with two same-named sources and one duplicate strip.

## 1.1.101 Commercial Beta

- Report slow FFmpeg movie probes in English and Swahili. Preserve Blender playback on timeout. Test nested movie overlays, mute controls and clip boundaries.

## 1.1.100 Commercial Beta

- Block intro fallback when other active movie footage is unavailable. Test damaged and missing openings, bilingual overlay diagnostics and decoded audio alignment against a deterministic 48 kHz test signal.

## 1.1.99 Commercial Beta

- Allow the nearest-switch preview to omit unavailable opening footage with a warning. Keep the target end, recheck remaining media and preserve strict full export checks.

## 1.1.98 Commercial Beta

- Show the nearest switch and inclusive preview boundaries in both languages. Use the same frame calculation for rendering and the panel. Resolve equal distances to the earlier location change.

## 1.1.97 Commercial Beta

- Preview the closest actual location change or return before keeping an edit. Share manual and Story selection with final assembly and clean up the temporary scene on success or failure.

## 1.1.96 Commercial Beta

- Navigate matching Story location starts in either direction. Follow the master playhead in a four-row range list and mark the active interval in English and Swahili.

## 1.1.95 Commercial Beta

- Preview the second concert’s total frames, seconds and first four inclusive ranges. Merge contiguous matching shots and share manual timing checks with the edit operator. Preserve the original theme summary API.

## 1.1.94 Commercial Beta

- Show usable themes, matching shot counts and the first matching master frame in English and Swahili. Share timing validation between preview and assembly. Keep Manual available if a theme disappears.

## 1.1.93 Commercial Beta

- Add a Story theme selector to Change location. Automatically return to the original concert on other shots. Keep manual timing as the default and validate frame keys before merging overrides. Add bilingual location diagnostics.

## 1.1.92 Commercial Beta

- Round repeated word times after combining the full offset. Stabilize half-frame ties across lip-sync and Story. Test a shifted lyric action and a beat-aligned change between two Blender environments.

## 1.1.91 Commercial Beta

- Apply signed LRC millisecond offsets to Story and mouth cues before trimming. Clip negative frames safely and report reversed word times and malformed offsets with line numbers in English and Swahili.

## 1.1.90 Commercial Beta

- Replay enhanced LRC word offsets at each repeated line timestamp. Respect explicit phrase endings in Story. Test delayed words, repeated mouth movements and intro trims inside a word.

## 1.1.89 Commercial Beta

- Align duplicate LRC frames across Story and mouth animation. Explain in English and Swahili when no active lyrics or mouth cues remain in the clip. Test overlapping Story segments and exact trim boundaries.

## 1.1.88 Commercial Beta

- Validate Whisper output before Story planning and report unreadable files, empty results and invalid segments in English and Swahili. Honor the explicit end of the final lyric beyond eight seconds. Preserve the existing fallback for untimed endings.

## 1.1.87 Commercial Beta

- Compare symbolic links when reserving scene and recovery destinations. Skip invalid Whisper candidates and explain launch failures in English and Swahili.

## 1.1.86 Commercial Beta

- Skip directories and non-executable FFmpeg fallbacks. Preserve PATH priority and executable symlinks. Report denied permissions in English and Swahili while retaining native checks for packed previews.

## 1.1.85 Commercial Beta

- Distinguish FFmpeg setup failures in English and Swahili. Explain publication permission errors and test retry retention after permission denial and numbering exhaustion.

## 1.1.84 Commercial Beta

- Recheck numbered recovery reservations after verification. Retry late file collisions without overwriting competing files or repeating verification.

## 1.1.83 Commercial Beta

- Offer numbered recovery when the original MP4 exists. Skip scene and retained output reservations. Test cross-folder recovery and dismissal.

## 1.1.82 Commercial Beta

- Protect pending MP4 retries when changing cache identity. Test bilingual folder warnings and original-folder recovery after Save As with a competing destination.

## 1.1.81 Commercial Beta

- Track resolved destinations across Save As, hide stale progress and show previous frame or recovery folders. Test Save Copy and reopened cache isolation.

## 1.1.80 Commercial Beta

- Preserve local relative destinations for numbered copies, location edits and PNG sequences. Verify relocated cache resumes and decoded location previews.

## 1.1.79 Commercial Beta

- Preserve Blender-relative master outputs across direct renders. Guard unsaved relative destinations in English and Swahili. Test preview and MP4 publication after moving a project.

## 1.1.78 Commercial Beta

- Resolve Blender-relative destinations for previews, exports, location edits and duplicate checks. Verify independent PNG caches after reopening.

## 1.1.77 Commercial Beta

- Warn about shared scene outputs and offer a separate numbered MP4 and frame cache. Skip occupied filenames and preserve original settings.

## 1.1.76 Commercial Beta

- Bind resume progress and direct export callbacks to the rendering scene. Clear stale status on a fresh cache or retry. Test scene copies, switches and failed retries.

## 1.1.75 Commercial Beta

- Count only identified missing frames during resume. Test scattered gaps, cached and duplicate callbacks, simulated cancellation, retained PNGs and decoded MP4 order.

## 1.1.74 Commercial Beta

- Reuse PNG checks within a resume attempt when file metadata matches. Test actual missing-frame rendering, retention and decoded MP4 order.

## 1.1.73 Commercial Beta

- Resume checks cached endings first. Skip source decoding for complete strips and limit standard intro checks to the last uncached frame.

## 1.1.72 Commercial Beta

- Count decoded frames for standard 30 fps Opening flight intros through the requested range. Test a playable beginning with a truncated ending, cache recovery and FFmpeg fallback.

## 1.1.71 Commercial Beta

- Probe the opening video frame with FFmpeg. Test offline and truncated intros against real PNG caches with missing, truncated and damaged frames.

## 1.1.70 Commercial Beta

- Check external movie availability before direct export, preview and resumable rendering. Respect active ranges and cached frames. Report the path and recovery steps in English and Swahili.

## 1.1.69 Commercial Beta

- Enable explicit retention on generated masters and expose Keep scene when unused in English and Swahili. Test rebuilding edits from restored inactive masters without source audio.

## 1.1.68 Commercial Beta

- Retain inactive location edits across save and reload. Check packed master audio and beat map before assembling synchronized locations. Verify cues and decoded preview after source WAV removal.

## 1.1.67 Commercial Beta

- Use the active concert’s action cues in new location edits. Test navigation, intro offsets, custom notes and return boundaries.

## 1.1.66 Commercial Beta

- Navigate backward through actions and scene cuts. Verify decoded AAC onset and picture timing on a cut and return in master and preview.

## 1.1.65 Commercial Beta

- Preview up to 30 frames before the playhead and compare decoded scene transition timing with the master in regression tests.

## 1.1.64 Commercial Beta

- Jump to the next master action marker or active scene start before previewing. Skip muted scenes and camera markers.

## 1.1.63 Commercial Beta

- Exclude truncated PNG writes from progress. Show English and Swahili disk guidance after interrupted or incomplete renders.

## 1.1.62 Commercial Beta

- Check free space for extracted audio before PNG preflight and assembly. Estimate remaining PNG storage from this run and explain disk or quota failures in English and Swahili.

## 1.1.61 Commercial Beta

- Test PNG sequence assembly with the packed soundtrack, decoded MP4 duration and safe file publication before resumable rendering. Preserve cache and settings on setup failure.

## 1.1.60 Commercial Beta

- Verify FFmpeg setup with a local H.264/AAC encode and decode. Explain missing encoders, timeouts and decode failures in English and Swahili. Test cancellation of the recovery confirmation with a simulated dialog.

## 1.1.59 Commercial Beta

- Dismiss stale MP4 recovery entries for the active master with English and Swahili confirmation. Preserve files and other recovery entries even when the drive is offline.

## 1.1.58 Commercial Beta

- Keep same-session MP4 recovery available during temporary file access failures. Show English and Swahili reconnect guidance. Continue rejecting confirmed file changes and occupied destinations.

## 1.1.57 Commercial Beta

- Recover retained MP4s after publication collisions with a numbered destination. Restrict retry to the original master and clear invalid records on retry. Test scene switching, file reload and preservation of existing outputs.

## 1.1.56 Commercial Beta

- Recheck an unchanged retained MP4 from the original master in the same session without another render. Use fresh verification files, preserve existing outputs and show the original destination in the bilingual recovery panel.

## 1.1.55 Commercial Beta

- Stop stalled interactive MP4 verification after 120 seconds without video or audio progress. Restore controls and report the unchanged unverified render path on failure in English or Swahili.

## 1.1.54 Commercial Beta

- Keep competing operations disabled through direct MP4 verification. Explain busy states in English and Swahili and preserve export status, output path and cache identity during blocked previews.

## 1.1.53 Commercial Beta

- Report preview frame progress and render ETA in the console. Separate preview callbacks from master export IDs. Exercise a driven 60-frame preview and check handler cleanup after simulated cancellation.

## 1.1.52 Commercial Beta

- Evaluate driven, modified and NLA strip transforms on a temporary preview scene. Check a six-frame grouped cut against full-size output and verify source animation preservation.

## 1.1.51 Commercial Beta

- Scale active-action position and movie zoom keyframes on a temporary preview action. Compare six decoded frames with a full render and check source keys, handles and cleanup after success or cancellation.

## 1.1.50 Commercial Beta

- Scale temporary concert render dimensions with the preview. Preserve static offsets on grouped movies, scenes and parent groups. Compare decoded shot boundaries to a full-size reference at the cut.

## 1.1.49 Commercial Beta

- Scale grouped movies and isolate grouped concerts during preview. Share trim and mute handling with audio validation. Inspect temporary render settings and decode the grouped cut in tests.

## 1.1.48 Commercial Beta

- Validate preview audio through active sound inside trimmed meta strips. Respect channel and strip mutes at each level. Test the decoded preview tone and exclusive cut boundaries.

## 1.1.47 Commercial Beta

- Prevent resume and assembly from restoring a muted channel or dropping nested sound strips. Add English and Swahili guidance and decode a direct export to verify the active tone.

## 1.1.46 Commercial Beta

- Skip muted audio curves, drivers, NLA tracks and strips during resume checks while retaining current-value checks. Compare preview audio to direct export at matching times.

## 1.1.45 Commercial Beta

- Detect animated soundtrack edits at neutral playhead values before resuming or assembling. Check master volume and test direct MP4 volume automation with decoded audio.

## 1.1.44 Commercial Beta

- Check original soundtrack settings before resuming and assembling. Provide English and Swahili guidance on edits. Decode portrait intro framing and pulse timing through both export paths.

## 1.1.43 Commercial Beta

- Add optional full-frame intro fitting with English and Swahili controls. Keep centered fill by default. Test square preview framing and pulse alignment at the first generated concert frame.

## 1.1.42 Commercial Beta

- Preserve intro framing in reduced previews by scaling movie transforms on the draft. Decode a 60-frame preview to check the edges, center, first concert frame and soundtrack signal across the cut.

## 1.1.41 Commercial Beta

- Share intro timing and vocal guide validation across Analyze and Build. Analyze reports post-intro Story sections and concert start. Warn about quiet post-intro mouth cues in English and Swahili.
## 1.1.40 Commercial Beta

- Share LRC timestamp validation between Story and lip sync. Report malformed numeric tags by line and invalid Rhubarb JSON entries by number in English and Swahili.
## 1.1.39 Commercial Beta

- Center vocal analysis on video frames and normalize accepted guide lengths. Added intro timing tests and EEVEE synthetic vocal samples [65](smoke39/check-65.png) and [86](smoke39/check-86.png).
## 1.1.38 Commercial Beta

- Select singer turns around active mouth cues. Preserve non-singer timing and skip turns when no gap fits. Added portrait vocal facing, mouth key and group stagger checks.
## 1.1.37 Commercial Beta

- Added version-specific EEVEE checks and graphics context reporting. Linux Blender 4.3.2 diagnostic frames [65](smoke37/check-65.png) and [86](smoke37/check-86.png) show the lead turning and facing forward.
## 1.1.36 Commercial Beta

- Added isolated ZIP regression runner and optional build.py --verify gate. Require a successful exit and completion marker per Blender process. Added rollback tests for missing completion and failed workers.
## 1.1.35 Commercial Beta

- Verify file identity and metadata across direct and resumable MP4 publication. Detect changed renders and missing or replaced destinations. Report surviving recovery paths and preserve cached frames.
## 1.1.34 Commercial Beta

- Verify numbered preview identity, size and modification time before and after cleanup. Retry one immediate disappearance and reject replacements without deleting them. Added shared-folder stress tests.
## 1.1.33 Commercial Beta

- Follow the walker to the lookout and widen Journey and vocal shots in portrait Story videos. Added full lead and companion projection tests.
## 1.1.32 Commercial Beta

- Widen three supporting portrait shots and raise the Pink hoodie aim. Add evaluated geometry and head sightline checks for six shots.
## 1.1.31 Commercial Beta

- Widen four portrait Performance shots while retaining dolly travel. Added evaluated lead mesh framing tests for two scenic templates.
## 1.1.30 Commercial Beta

- Check build-time packed audio, intro length and beat grid before combining new concerts. Keep legacy concerts usable. Localize mismatch errors and show the installed version in the sidebar.

## 1.1.29 Commercial Beta

- When external FFmpeg is unavailable, check required preview audio using Blender sound strip metadata. Reject missing streams and early cutoffs. Explain the limited check in English and Swahili.

## 1.1.28 Commercial Beta

- Verify decoded preview audio duration in the same FFmpeg pass as frame counting. Respect exclusive strip ends, playhead offsets and muted strips. Report early cutoff in English and Swahili.

## 1.1.27 Commercial Beta

- Retry once when Blender reports success without a nonempty preview. Request a single render thread on private copies and log the attempt and frame range. Localize preview success, cancellation and exhausted retry messages.

## 1.1.26 Commercial Beta

- Spread dance turns across long songs by selecting energetic beats within separate time windows. Preserve staggered landings, minimum spacing and quiet sections. Added a 72-second synthetic choreography test.

## 1.1.25 Commercial Beta

- Extended weight transfers from six to ten frames on each side of spins. Added shoe acceleration regression checks around takeoff and landing. No change to turn duration.

## 1.1.24 Commercial Beta

- Dancers now transfer weight and turn around a supporting shoe. Added a world-space pivot regression and [five rendered poses](spins.jpg).

## 1.1.23 Commercial Beta

- Key Shuffle weight transfers at beat midpoints and account for odd frame intervals. Test both shoes on eight dancers over changing tempos.
## 1.1.22 Commercial Beta

- Widen the percussion stance, reposition drums and update strike height. [Side view comparison](stance.jpg) shows the original above and updated below at frames 1, 4, 6 and 9.
## 1.1.21 Commercial Beta

- Count decoded audio samples using one FFmpeg framecrc record per second during direct and resumable MP4 verification. Probe capability and retain the original raw audio fallback. Add a 5,400-frame regression fixture.
## 1.1.20 Commercial Beta

- Show interactive direct MP4 verification progress and ETA from FFmpeg. Translate resumable status and recovery messages into Swahili. Test incomplete progress lines and failed Save As.
## 1.1.19 Commercial Beta

- Store the intended MP4 destination when saving during direct export. Keep manual output edits and restore the private path after a save attempt.
## 1.1.18 Commercial Beta

- Verify direct MP4 video and audio before publication. Track interactive render completion and cancellation, preserve competing files and retain verified output if publication fails.
## 1.1.17 Commercial Beta

- Verify decoded video frame count and audio length before publishing resumable MP4 exports. Preserve caches on failed verification. Add bilingual setup diagnostics and consistent Intel mode detection.
## 1.1.16 Commercial Beta

- Decode preview frames and require the expected audio stream before publishing. Check reported frame count in Blender when external FFmpeg is unavailable. Test corrupt and truncated drafts, missing audio, cancellation and the final frame.
## 1.1.15 Commercial Beta

- Rank beat anchors using adjacent pulses to reduce offbeat errors in automatic and manual tempo modes. Add WAV and MP3 timing tests, audio-driven drum checks and distinct errors for canceled, missing and empty preview outputs.
## 1.1.14 Commercial Beta

- Align alternating palm strikes to the animated drumhead and lower the backing below maximum deflection. Test five musicians across ten variable beat intervals and strengths.
## 1.1.13 Commercial Beta

- Turn palms inward and set beat spacing from palm thickness. Extend Gala knee clearance for rapid steps and test hand spacing and clothing at 180 BPM.
## 1.1.12 Commercial Beta

- Widen the Gala waistband and animate front panel clearance from knee travel. Check evaluated skirt and thigh surfaces over 180 Journey and Party frames per lead with Rigify enabled.
## 1.1.11 Commercial Beta

- Add optional fabric and trim colors for the lead, coordinated accessories, longer Trail sleeves and a flared Gala skirt. See [frame 18 wardrobe checks](wardrobe.jpg) for Trail, Gala and custom Sport.
## 1.1.10 Commercial Beta

- Reuse temporary concert scenes within a preview. Skip muted strips and strips outside the preview. Check scene counts and cleanup on cancellation and decode a rendered switch and return with FFmpeg.
## 1.1.9 Commercial Beta

- Add English and Swahili controls for a second concert and optional return cut. Keep the original master and use a separate render path and frame cache. See [location editing](LOCATIONS.md).
## 2026-12-23 • Multi-location companion for 1.1.8

- Add [location editing](LOCATIONS.md) for prepared concerts with Story theme mapping, manual cuts and independent recovery IDs. Run blender -b --factory-startup --python-exit-code 1 -P tests/locations.py. Companion distributed separately.
## 2026-12-23 • Installer validation (1.1.8)

- Check image digests and direct relative module imports before packaging. Compare archive bytes against source before retiring older installers. Run python tests/installer.py to exercise failure and replacement in isolation. Runtime unchanged.

 
## 1.1.8 Commercial Beta

- Add editable gaze, brow and smile channels to the articulated cast and preserve separate singing channels.
 
## 1.1.7 Commercial Beta

- Bake heel strike and toe-off for the Rigify lead on Journey shots. Test world-space ground contact over 120 frames and check the saved project.
 
## 1.1.6 Commercial Beta

- Optional Rigify raw-copy layout with finger, thumb and toe-cap channels. Original rig remains available.
 
## 1.1.5 Commercial Beta

- Add English and Swahili sidebar labels and three selectable lead outfits. Existing costumes remain the default.
 
## 1.1.4 Commercial Beta

- Add Custom, Automatic and Light render profiles. Cap background cast and samples on request without changing the chosen resolution.
- Display effective settings and include profile regression and hardware benchmark scripts.

## 1.1.3 Commercial Beta

- Show resumable render progress, remaining time and cancellation status.
- Inventory bundled images and block commercial packaging when documentation is missing or stale.
 
## 1.1.2 Commercial Beta

- Add Journey tracking shots, walking, lookout gestures and companion motion to AI Story. Hide other performers in adventure renders.

 
## 1.1.1 Commercial Beta • 2026-12-22

- Add FFmpeg encoder checks, optional ffprobe and Whisper discovery, and Intel Mac guidance.
- Add a two-second MP4 preview from the master playhead with separate draft scenes and output.
- Add portrait encode, cancellation, isolation and missing dependency tests.
## 1.1.0 Commercial Beta • 2026-12-22

- Verify PNG chunk checksums and dimensions before resuming or assembling cached frames.
- Encode the resumable export in a temporary directory. Publish the finished movie without replacing a file that appeared during encoding.
- Add a Blender integration test covering damaged cache recovery, failed encodes, retries, packed sound and output collisions.
- Commercial review is pending. See CHECKPOINT.md for acceptance checks and remaining work.
