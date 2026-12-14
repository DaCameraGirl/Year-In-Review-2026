import re
p='music-video.js'; s=open(p,encoding='utf-8').read()
def rep(a,b):
    global s
    assert s.count(a)==1, a[:80]
    s=s.replace(a,b)

# A: audio scope replaces the live AnalyserNode setup (the realtime path builds its own graph later)
i0=s.index("    const ac = new (window.AudioContext || window.webkitAudioContext)();\n    const dest")
i1=s.index("    const stopped = new Promise((res) => recorder.addEventListener(\"stop\", res, { once: true }));\n")+len("    const stopped = new Promise((res) => recorder.addEventListener(\"stop\", res, { once: true }));\n")
s=s[:i0]+'''    // the waveform reads the song buffer at the frame's own time, so it lines up exactly however fast frames are drawn
    const bins = new Uint8Array(128);
    const wave = new Uint8Array(256);
    const readAudio = songScope(song, bins, wave);
'''+s[i1:]

# B
rep('''      analyser.getByteFrequencyData(bins);
      analyser.getByteTimeDomainData(wave);''','''      readAudio(t);''')

# C: drive with pace, the two export paths
i0=s.index("    const drive = (t) => {")
end_marker='    return new Blob(chunks, { type: mime.split(";")[0] });\n  }\n'
i1=s.index(end_marker)+len(end_marker)
s=s[:i0]+r'''    const drive = (t, pace = 1) => {
      cuts.forEach((c) => {
        if (!c.ready && t >= c.prep) {
          c.ready = true; c.el.pause(); c.el.playbackRate = (c.rate || 1) * pace;
          try { c.el.currentTime = c.inPoint; } catch (e) { /* not seekable yet */ }
        }
        if (!c.started && t >= c.t - 0.02 * pace) { c.started = true; c.el.playbackRate = (c.rate || 1) * pace; c.el.play().catch(() => {}); }
        if (c.started && !c.done && t >= c.end) { c.done = true; if (!cuts.some((o) => o !== c && o.el === c.el && t >= o.t && t < o.end)) c.el.pause(); }
      });
    };
    const prepare = async (pace) => {
      drive(0, pace);
      await Promise.all(cuts.filter((c) => c.ready).map((c) => waitFor(c.el, "seeked").catch(() => {})));
    };

    // Frame-accurate export: every drawn frame goes to a WebCodecs encoder stamped with its song time,
    // and the song is encoded straight from its buffer. Nothing depends on the encoder keeping up in
    // real time, so a busy machine cannot drop the tail or shift the picture against the music.
    const encodeFrames = async () => {
      const bitrate = opts.bitrate || 9000000;
      const cfg = (codec) => ({ codec, width: W, height: H, bitrate, framerate: fps });
      let vcodec = opts.codec === "vp8" ? "vp8" : "vp09.00.10.08";
      if (vcodec !== "vp8" && !(await VideoEncoder.isConfigSupported(cfg(vcodec)).catch(() => ({}))).supported) vcodec = "vp8";
      let failure = null;
      const video = [], audio = [];
      let opusHead = null;
      const keep = (list, chunk) => { const d = new Uint8Array(chunk.byteLength); chunk.copyTo(d); list.push({ ts: chunk.timestamp, key: chunk.type === "key", d }); };
      const venc = new VideoEncoder({ output: (chunk) => keep(video, chunk), error: (e) => { failure = e; } });
      venc.configure(cfg(vcodec));
      const aenc = new AudioEncoder({
        output: (chunk, meta) => {
          const desc = meta?.decoderConfig?.description;
          if (desc && !opusHead) opusHead = new Uint8Array(ArrayBuffer.isView(desc) ? desc.buffer.slice(desc.byteOffset, desc.byteOffset + desc.byteLength) : desc);
          keep(audio, chunk);
        },
        error: (e) => { failure = e; }
      });
      aenc.configure({ codec: "opus", sampleRate: 48000, numberOfChannels: 2, bitrate: 192000 });
      const oc = new OfflineAudioContext(2, Math.ceil(T.duration * 48000), 48000);
      const feed = oc.createBufferSource();
      feed.buffer = song; feed.connect(oc.destination); feed.start();
      const pcm = await oc.startRendering();
      for (let i = 0; i < pcm.length; i += 4800) {
        const n = Math.min(4800, pcm.length - i);
        const data = new Float32Array(n * 2);
        data.set(pcm.getChannelData(0).subarray(i, i + n), 0);
        data.set(pcm.getChannelData(1).subarray(i, i + n), n);
        const ad = new AudioData({ format: "f32-planar", sampleRate: 48000, numberOfFrames: n, numberOfChannels: 2, timestamp: Math.round((i / 48000) * 1e6), data });
        aenc.encode(ad);
        ad.close();
      }

      // the clips play at a slower pace so each frame has time to draw
      const pace = opts.pace || 0.5;
      await prepare(pace);
      const total = Math.ceil(T.duration * fps);
      let last = -1, lastKey = -Infinity, skipped = 0;
      const start = performance.now() + 100;
      await new Promise((resolve, reject) => {
        const tick = () => {
          if (failure) { reject(failure); return; }
          const t = Math.max(0, ((performance.now() - start) / 1000) * pace);
          drive(t + 0.04 * pace, pace);
          const i = Math.min(total - 1, Math.floor(t * fps));
          if (i > last && venc.encodeQueueSize < 24) {
            skipped += i - last - 1;
            last = i;
            const ft = i / fps;
            drawFrame(ft);
            const frame = new VideoFrame(canvas, { timestamp: Math.round(ft * 1e6), duration: Math.round(1e6 / fps) });
            const key = i - lastKey >= fps * 2;
            if (key) lastKey = i;
            venc.encode(frame, { keyFrame: key });
            frame.close();
            opts.onProgress?.(ft / T.duration);
          }
          if (last >= total - 1) { resolve(); return; }
          requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
      opts.onStatus?.("Finishing the encode");
      await venc.flush();
      await aenc.flush();
      venc.close(); aenc.close();
      if (failure) throw failure;
      if (!opusHead || new TextDecoder().decode(opusHead.slice(0, 8)) !== "OpusHead") {
        opusHead = new Uint8Array(19);
        opusHead.set(new TextEncoder().encode("OpusHead"));
        const dv = new DataView(opusHead.buffer);
        dv.setUint8(8, 1); dv.setUint8(9, 2); dv.setUint16(10, 312, true); dv.setUint32(12, 48000, true);
      }
      const stats = { codec: vcodec, frames: video.length, skipped, total };
      render.lastStats = stats;
      return webmMux({ width: W, height: H, vcodec: vcodec === "vp8" ? "V_VP8" : "V_VP9", video, audio, opusHead, durationMs: T.duration * 1000 });
    };

    // fallback where WebCodecs is missing: record the canvas and the song in real time
    const recordRealtime = async () => {
      const ac = new (window.AudioContext || window.webkitAudioContext)();
      const dest = ac.createMediaStreamDestination();
      const player = ac.createBufferSource();
      player.buffer = song;
      player.connect(dest);
      if (opts.listen) player.connect(ac.destination);
      const stream = canvas.captureStream(fps);
      stream.addTrack(dest.stream.getAudioTracks()[0]);
      const mime = ["video/webm;codecs=vp8,opus", "video/webm;codecs=vp9,opus", "video/webm"].find((m) => MediaRecorder.isTypeSupported(m));
      const recorder = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: opts.bitrate || 9000000, audioBitsPerSecond: 192000 });
      const chunks = [];
      recorder.addEventListener("dataavailable", (e) => e.data.size && chunks.push(e.data));
      const stopped = new Promise((res) => recorder.addEventListener("stop", res, { once: true }));
      await prepare(1);
      recorder.start(250);
      await ac.resume();
      const t0 = ac.currentTime + 0.1;
      player.start(t0);
      await new Promise((resolve) => {
        const tick = () => {
          const t = Math.max(0, ac.currentTime - t0);
          drive(t + 0.04);
          drawFrame(Math.min(t, T.duration - 0.001));
          opts.onProgress?.(t / T.duration);
          if (t >= T.duration) { resolve(); return; }
          requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
      // stopping drops frames still queued in the encoder, so wait until its output stops growing
      opts.onStatus?.("Finishing the encode");
      const bytes = () => chunks.reduce((n, c) => n + c.size, 0);
      for (let quiet = 0, seen = bytes(), waited = 0; quiet < 4 && waited < 60000; waited += 250) {
        await new Promise((r) => setTimeout(r, 250));
        const now = bytes();
        quiet = now === seen ? quiet + 1 : 0;
        seen = now;
      }
      recorder.stop();
      await stopped;
      await ac.close();
      return new Blob(chunks, { type: mime.split(";")[0] });
    };

    opts.onStatus?.("Rendering");
    const webcodecs = !opts.realtime && ["VideoEncoder", "AudioEncoder", "VideoFrame", "AudioData"].every((k) => k in window);
    try {
      return webcodecs ? await encodeFrames() : await recordRealtime();
    } finally {
      pools.flat().forEach(({ v }) => { v.pause(); v.removeAttribute("src"); v.load(); });
      if (opts.monitor && canvas.parentNode) canvas.remove();
    }
  }
'''+s[i1:]

# helpers before render()
rep("  async function render(st, opts = {}) {", r'''  // What an AnalyserNode (fftSize 256, smoothing 0.72) would report at time t, read from the song buffer.
  function songScope(song, bins, wave) {
    const N = 256, sr = song.sampleRate;
    const L = song.getChannelData(0), R = song.numberOfChannels > 1 ? song.getChannelData(1) : L;
    const win = Float32Array.from({ length: N }, (_, i) => 0.42 - 0.5 * Math.cos((2 * Math.PI * i) / N) + 0.08 * Math.cos((4 * Math.PI * i) / N));
    const cosT = Float32Array.from({ length: N }, (_, j) => Math.cos((2 * Math.PI * j) / N));
    const sinT = Float32Array.from({ length: N }, (_, j) => Math.sin((2 * Math.PI * j) / N));
    const x = new Float32Array(N), smooth = new Float32Array(N / 2);
    return (t) => {
      const end = Math.min(L.length, Math.max(N, Math.round(t * sr)));
      for (let i = 0; i < N; i += 1) {
        const v = (L[end - N + i] + R[end - N + i]) / 2;
        wave[i] = Math.max(0, Math.min(255, Math.round(128 + v * 128)));
        x[i] = v * win[i];
      }
      for (let k = 0; k < N / 2; k += 1) {
        let re = 0, im = 0;
        for (let i = 0; i < N; i += 1) { const j = (k * i) % N; re += x[i] * cosT[j]; im -= x[i] * sinT[j]; }
        smooth[k] = 0.72 * smooth[k] + 0.28 * (Math.hypot(re, im) / N);
        bins[k] = Math.max(0, Math.min(255, Math.floor((255 / 70) * (20 * Math.log10(smooth[k] || 1e-12) + 100))));
      }
    };
  }

  // A small WebM writer for the WebCodecs export: one VP8 or VP9 track and one Opus track.
  function webmMux({ width, height, vcodec, video, audio, opusHead, durationMs }) {
    const cat = (parts) => {
      const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
      parts.reduce((o, p) => { out.set(p, o); return o + p.length; }, 0);
      return out;
    };
    const bytesOf = (n) => { const b = []; do { b.unshift(n % 256); n = Math.floor(n / 256); } while (n > 0); return Uint8Array.from(b); };
    const size = (n) => {
      let len = 1;
      while (n >= 2 ** (7 * len) - 1) len += 1;
      const b = new Uint8Array(len);
      for (let i = len - 1, v = n; i >= 0; i -= 1) { b[i] = v % 256; v = Math.floor(v / 256); }
      b[0] |= 1 << (8 - len);
      return b;
    };
    const el = (id, body) => { const data = body instanceof Uint8Array ? body : cat(body); return cat([bytesOf(id), size(data.length), data]); };
    const u = (id, n) => el(id, bytesOf(n));
    const str = (id, s) => el(id, new TextEncoder().encode(s));
    const f64 = (id, n) => { const b = new Uint8Array(8); new DataView(b.buffer).setFloat64(0, n); return el(id, b); };
    const preskip = new DataView(opusHead.buffer, opusHead.byteOffset).getUint16(10, true);
    const head = el(0x1A45DFA3, [u(0x4286, 1), u(0x42F7, 1), u(0x42F2, 4), u(0x42F3, 8), str(0x4282, "webm"), u(0x4287, 4), u(0x4285, 2)]);
    const info = el(0x1549A966, [u(0x2AD7B1, 1000000), str(0x4D80, "VibeCut Studio"), str(0x5741, "VibeCut Studio"), f64(0x4489, durationMs)]);
    const tracks = el(0x1654AE6B, [
      el(0xAE, [u(0xD7, 1), u(0x73C5, 1), u(0x83, 1), str(0x86, vcodec), el(0xE0, [u(0xB0, width), u(0xBA, height)])]),
      el(0xAE, [u(0xD7, 2), u(0x73C5, 2), u(0x83, 2), str(0x86, "A_OPUS"), el(0x63A2, opusHead),
        u(0x56AA, Math.round((preskip / 48000) * 1e9)), u(0x56BB, 80000000), el(0xE1, [f64(0xB5, 48000), u(0x9F, 2)])])
    ]);
    const blocks = [...video.map((c) => ({ ...c, track: 1 })), ...audio.map((c) => ({ ...c, track: 2, key: true }))]
      .sort((a, b) => a.ts - b.ts || a.track - b.track);
    const clusters = [];
    let cur = null;
    blocks.forEach((b) => {
      const ms = Math.round(b.ts / 1000);
      if (!cur || (b.track === 1 && b.key) || ms - cur.ms > 30000) { cur = { ms, parts: [u(0xE7, ms)] }; clusters.push(cur); }
      const hdr = new Uint8Array(4);
      hdr[0] = 0x80 | b.track;
      new DataView(hdr.buffer).setInt16(1, ms - cur.ms);
      hdr[3] = b.key ? 0x80 : 0;
      cur.parts.push(el(0xA3, cat([hdr, b.d])));
    });
    const segment = el(0x18538067, [info, tracks, ...clusters.map((c) => el(0x1F43B675, c.parts))]);
    return new Blob([head, segment], { type: "video/webm" });
  }

  async function render(st, opts = {}) {''')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('patched')
