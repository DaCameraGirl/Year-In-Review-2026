import sys
def patch(path, reps):
    raw = open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    s = raw.replace('\r\n', '\n')
    for a, b in reps:
        assert s.count(a) == 1, (path, a[:70], s.count(a))
        s = s.replace(a, b)
    if crlf: s = s.replace('\n', '\r\n')
    open(path, 'w', encoding='utf-8', newline='').write(s)

patch('app.js', [
# 1. template
('''const els = {};
let audioContext;''', '''projectTemplates.push({
  id: "musicvideo",
  label: "Music video",
  meta: "beat-cut + original song",
  projectTitle: "Music video bay",
  previewTitle: "Cut on the beat",
  brief: "Cut my clips into a 40 second music video: an original upbeat song, cuts that land on the beat, a second video layer, a live waveform, a cinematic grade and a title card ending.",
  vibe: "Music video",
  bpm: 124,
  key: "A minor",
  length: "45 sec",
  renderSettings: { quality: "balanced", fps: 30, duration: 42, includeBeat: true, burnCaptions: true, brandSlate: true, mode: "music-video" },
  platforms: ["TikTok", "Reels", "Shorts"],
  assets: [
    { name: "clip_a.mp4", type: "video", size: "drop a clip", color: "#0fb9b1" },
    { name: "clip_b.mp4", type: "video", size: "drop a clip", color: "#5ce0d7" },
    { name: "clip_c.mp4", type: "video", size: "drop a clip", color: "#ff4f8b" }
  ],
  channels: [
    { name: "Kick", color: "#0fb9b1", steps: [1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0] },
    { name: "Snare", color: "#ff4f8b", steps: [0,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0] },
    { name: "Hat", color: "#f8c945", steps: [0,0,1,0,0,0,1,0,0,0,1,0,0,0,1,1] },
    { name: "Bass", color: "#78df86", steps: [0,0,1,1,0,0,1,0,0,0,1,1,0,0,1,0] },
    { name: "Vox", color: "#5ce0d7", steps: [0,0,1,0,0,0,0,1,0,0,1,0,0,1,0,0] }
  ],
  hooks: [
    "The edit drops when the beat drops.",
    "Your clips, an original song, one render.",
    "Every cut lands on the beat."
  ],
  captions: [
    { time: "00:12", text: "Cut on the beat" },
    { time: "00:19", text: "Every layer moves" },
    { time: "00:27", text: "Original score" },
    { time: "00:31", text: "Rendered in VibeCut" }
  ]
});

const isMusicVideo = () => state.renderSettings?.mode === "music-video" && Boolean(window.VibeCutMV);

const els = {};
let audioContext;'''),
# 2. applyTemplate
('''  state.activeHook = 0;
  state.clips = buildTemplateClips(template);''', '''  state.activeHook = 0;
  if (template.channels) state.channels = clone(template.channels);
  state.clips = template.renderSettings.mode === "music-video" && window.VibeCutMV
    ? window.VibeCutMV.timelineClips(state)
    : buildTemplateClips(template);'''),
# 3. timeline overlay track
('''    ["Video", "cuts", state.clips.video],
    ["Voice", "dialog", state.clips.voice],''', '''    ["Video", "cuts", state.clips.video],
    ...(state.clips.overlay ? [["Video 2", "layer", state.clips.overlay]] : []),
    ["Voice", "dialog", state.clips.voice],'''),
# 4. addFiles refresh
('''  renderAssets();
  previewAsset(0);
  showToast(`${files.length} asset${files.length > 1 ? "s" : ""} added`);''', '''  if (isMusicVideo()) {
    state.assets = state.assets.filter((asset) => asset.url || asset.size !== "drop a clip");
    state.clips = window.VibeCutMV.timelineClips(state);
    renderTimeline();
  }
  renderAssets();
  previewAsset(0);
  showToast(`${files.length} asset${files.length > 1 ? "s" : ""} added`);'''),
# 5. render branch
('''async function renderLocalWebm() {
  const settings = state.renderSettings || {};''', '''async function renderLocalWebm() {
  const settings = state.renderSettings || {};
  if (isMusicVideo()) {
    const size = getRenderSize("9:16", settings.quality || "balanced");
    return window.VibeCutMV.render(state, {
      width: size.width,
      height: size.height,
      fps: clamp(Number(settings.fps) || 30, 12, 60),
      swing: Number(els.swingSlider?.value || 18),
      sidechain: Number(els.sidechainSlider?.value || 55),
      monitor: els.previewMedia,
      onStatus: (message) => showToast(message)
    });
  }'''),
# 6. settings sync
('''  els.brandSlateToggle.checked = settings.brandSlate !== false;
}''', '''  els.brandSlateToggle.checked = settings.brandSlate !== false;
  if (els.musicVideoToggle) els.musicVideoToggle.checked = settings.mode === "music-video";
}'''),
('''    brandSlate: els.brandSlateToggle.checked
  };
}''', '''    brandSlate: els.brandSlateToggle.checked,
    mode: els.musicVideoToggle?.checked ? "music-video" : "standard"
  };
}'''),
('''    "brandSlateToggle",''', '''    "brandSlateToggle",
    "musicVideoToggle",'''),
('''    els.brandSlateToggle
  ].forEach((input) => {''', '''    els.brandSlateToggle,
    els.musicVideoToggle
  ].forEach((input) => {'''),
('''    <div><span>Audio</span><strong>${settings.includeBeat !== false ? "generated beat" : "silent"}</strong></div>''',
 '''    <div><span>Audio</span><strong>${settings.mode === "music-video" ? "original song" : settings.includeBeat !== false ? "generated beat" : "silent"}</strong></div>
    <div><span>Cut</span><strong>${settings.mode === "music-video" ? "music video, on the beat" : "single clip"}</strong></div>'''),
])
patch('index.html', [
('''                  <option>Podcast clip</option>
                </select>''', '''                  <option>Podcast clip</option>
                  <option>Music video</option>
                </select>'''),
('''<label><input id="brandSlateToggle" type="checkbox" checked> Brand slate</label>''', '''<label><input id="brandSlateToggle" type="checkbox" checked> Brand slate</label>
                    <label><input id="musicVideoToggle" type="checkbox"> Music video cut</label>'''),
('''    <script src="app.js"></script>''', '''    <script src="music-video.js"></script>
    <script src="app.js"></script>'''),
])
patch('styles.css', [
('''.preview-media video,
.preview-media img {
  object-fit: cover;
}''', '''.preview-media video,
.preview-media img {
  object-fit: cover;
}

.preview-media .mv-monitor {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: 3;
}'''),
])
print("patched")
