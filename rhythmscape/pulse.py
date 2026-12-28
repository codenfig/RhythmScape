"""Offline onset, tempo and intensity tracking. All returned cue positions use 30 fps."""
import math
import os
import shutil
import subprocess
import numpy as np


_FFMPEG_FALLBACKS = (
    "/usr/local/bin/ffmpeg", "/opt/homebrew/bin/ffmpeg", "/opt/local/bin/ffmpeg"
)


class FFmpegPermissionError(ValueError):
    """Keep the unavailable-tool contract for Blender-native preview checks."""


def ffmpeg():
    """Respect Blender's PATH first, then check common package manager paths."""
    denied = None
    for candidate in (shutil.which("ffmpeg"), *_FFMPEG_FALLBACKS):
        if not candidate or not os.path.isfile(candidate):
            continue
        if os.access(candidate, os.X_OK):
            return candidate
        denied = denied or candidate
    if denied:
        raise FFmpegPermissionError(f"FFmpeg is not executable: {denied}")
    raise ValueError("FFmpeg not found. Ensure Blender can access its executable.")


def analyse(path, override=0):
    if override and not 60 <= override <= 200:
        raise ValueError("Use 60–200 BPM or 0 for automatic")
    exe = ffmpeg()
    result = subprocess.run([exe, "-v", "error", "-nostdin", "-i", path,
                             "-map", "0:a:0", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                            capture_output=True)
    if result.returncode:
        raise ValueError("Cannot decode the audio. Try MP3 or WAV.")
    audio = np.frombuffer(result.stdout, dtype="<f4")
    end = math.ceil(len(audio)*30/8000)
    # AAC decoders can include a padded final packet; respect container duration.
    probe = os.path.join(os.path.dirname(exe), "ffprobe.exe" if os.name=="nt" else "ffprobe")
    if os.access(probe, os.X_OK):
        meta = subprocess.run([probe,"-v","error","-select_streams","a:0",
            "-show_entries","stream=duration","-of","csv=p=0",path],capture_output=True)
        try:
            duration = float(meta.stdout)
            if 0 < len(audio)/8000-duration < .04:
                end = math.ceil(duration*30)
        except ValueError:
            pass
    if end < 300:
        raise ValueError("Select at least ten seconds of audio.")
    windows = np.lib.stride_tricks.sliding_window_view(audio, 256)[::80]
    flux, power, bass = [], [], []
    last = np.zeros(129)
    for i in range(0, len(windows), 2048):
        w = windows[i:i+2048]
        spectrum = np.log1p(abs(np.fft.rfft(w*np.hanning(256))))
        change = np.maximum(0, np.diff(spectrum, axis=0, prepend=last[None]))
        flux.extend(change.sum(axis=1)+3*change[:,1:7].sum(axis=1))
        power.extend(np.sqrt(np.mean(w*w, axis=1)))
        bass.extend(spectrum[:,1:7].mean(axis=1))
        last = spectrum[-1]
    env = np.maximum(0, flux-np.convolve(flux, np.ones(31)/31, 'same'))
    if env.max() < 1e-6:
        raise ValueError("No usable musical attacks detected.")
    env = np.minimum(env/max(1e-8,np.percentile(env,99),env.max()*.1), 2)
    pulse = np.convolve(env, np.hanning(9), 'same')
    # Estimate the local period in overlapping windows. Prefer a stable tactus
    # when the signal has equally strong half-time and double-time peaks.
    periods = []
    for center in range(0,len(env),200):
        y = pulse[max(0,center-400):center+400]
        y = y-y.mean()
        if override:
            periods.append(6000/override)
            continue
        def score(k):
            correlation = sum(np.dot(y[:-d],y[d:])*weight for d,weight in
                              ((k,1),(2*k,.45),(3*k,.25)))
            return correlation*math.exp(-.45*math.log(k/52)**2)
        periods.append(max(range(30,101),key=score) if y.std()>.001 else 50)
    periods = np.array(periods,dtype=float)
    periods = np.median(np.lib.stride_tricks.sliding_window_view(
        np.pad(periods,1,mode='edge'),3),axis=1)
    def period(i):
        return periods[min(len(periods)-1,max(0,round(i/200)))]
    # Walk both ways from a strong onset, pulling predictions toward nearby hits.
    # An isolated pickup or loud fill can be half a beat away from the
    # recurring pulse. Rank local peaks by support at nearby beat positions.
    peaks = np.flatnonzero((pulse[1:-1] > pulse[:-2]) &
                           (pulse[1:-1] >= pulse[2:])) + 1
    peaks = np.union1d(peaks, [np.argmax(pulse)])
    lags = periods[np.minimum(np.rint(peaks/200).astype(int), len(periods)-1)]
    # Bound each vote so one unusually loud transient cannot dominate.
    cap = max(np.percentile(pulse[peaks], 75), pulse.max()*.1)
    votes = np.minimum(pulse/cap, 1)
    nearby = np.lib.stride_tricks.sliding_window_view(np.pad(votes, 3), 7).max(axis=1)
    scores = votes[peaks].copy()
    for step in (-4, -3, -2, -1, 1, 2, 3, 4):
        pos = np.rint(peaks + step*lags).astype(int)
        valid = (pos >= 0) & (pos < len(pulse))
        scores[valid] += nearby[pos[valid]] / math.sqrt(abs(step))
    anchor = int(peaks[np.argmax(scores)])
    def walk(direction):
        pos = float(anchor)
        while True:
            lag = period(pos)
            target = pos+direction*lag
            if not 0 <= target < len(env):
                break
            width = int(lag*(.08 if override else .17))
            lo = max(0,int(target)-width)
            idx = np.arange(lo,min(len(env),int(target)+width+1))
            weights = pulse[idx]*np.exp(-((idx-target)/max(width,1))**2)
            hit = int(idx[np.argmax(weights)])
            pos = target if override or weights.max()<.08 else target*.2+hit*.8
            yield int(round(pos))
    ticks = list(reversed(list(walk(-1))))+[anchor]+list(walk(1))
    if ticks[0]>.91*period(0) and power[0]>.01:
        ticks.insert(0,0)
    grid = [1+round((i+1)*.3) for i in ticks]
    def smooth(x, size):
        y = np.convolve(x,np.ones(size)/size,'same')
        return np.minimum(1,y/max(np.percentile(y,94),1e-7))
    volume = smooth(power,42)
    low = smooth(bass,36)
    drive = smooth(env,65)
    energy = np.clip((.46*volume+.32*low+.22*drive)**1.45,0,1)
    frames = np.arange(end+1)
    def resample(data):
        return np.interp((frames-1)/.3-1,np.arange(len(data)),data).tolist()
    accents = np.array([max(pulse[max(0,i-5):i+6]) for i in ticks])
    accents = np.clip(accents/max(np.percentile(accents,92),1e-6),0,1)
    return end,float(6000/np.median(periods)),grid,resample(energy),resample(low),accents.tolist()
