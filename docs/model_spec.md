# Snowboard Runtime Model Baseline

本文件固定產品 runtime model / engine 的 identity、授權與階段 gate。它不保存模型、wheel、native binary、raw audio 或受控結果；實體檔案位於 Git 外，Core 只提交可審查的 provenance / checksum lock。

## 1. 狀態與權威輸入

| 項目 | 固定值 |
| :--- | :--- |
| Audio baseline 狀態 | `FINAL REFERENCE LOCKED — CORE M4A GATE 3 ACCEPTED` |
| Audio delivery ID | `POC-audio-DEL-2026-001-R1` |
| Accepted Audio completion | branch `audio` / tag `audio_m4` / `5694ead4ba6be928fdb4dbdf6da7155b214d72bd` |
| Corrected Gate 2B delivery | `ca51bce9b4e205d9c9faf004d41c27169f108a3f` |
| P9.1 / combined execution | `8be3bc095b504b8eab1dfeb21b94173728b9656f` |
| Failure / recovery execution | `26f33a3c371eee61df46924432839d0fa9ee3bf8` |
| Core HAL execution | `6c7fc8ce94c7218e4948b77c2fe79ef6e6cc3dcf` |
| Core intake / approval | `RESP-AUDIO-M4-GATE2B-001` / `be19b70b1dd91674e7ff981eb9d6b2dca9741f54` |

`audio_m4`本身只固定POC reference，不能單獨證明Core Tester PASS；Core M4a已另外以product candidate
`6c3ba95455dc5c2a152aa230b8ae5915887fe6a9`完成inheritance / delta、target acceptance及Designer final
confirmation而Accepted。

## 2. M4a production baseline

### 2.1 VAD / endpoint

| 欄位 | 固定值 |
| :--- | :--- |
| Candidate | `vad-silero-onnx-6.2.1` |
| Source | Silero VAD commit `7e30209a3e901f9842f81b225f3e93d8199902b1` |
| Model | `silero_vad.onnx`, 2,327,524 bytes |
| Model source | `https://raw.githubusercontent.com/snakers4/silero-vad/7e30209a3e901f9842f81b225f3e93d8199902b1/src/silero_vad/data/silero_vad.onnx` |
| Model SHA-256 | `1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174c65279d8788e3` |
| Runtime | isolated CPython 3.13 aarch64 venv; `onnxruntime==1.29.0`, `numpy==2.5.2`, `flatbuffers==25.12.19`, `packaging==26.3`, `protobuf==7.36.0` |
| ONNX provider / threads | `CPUExecutionProvider`; intra-op 1, inter-op 1 |
| Input | 16,000 Hz, mono, S16_LE, 320 samples / 640 bytes / 20 ms; adapter converts to float32 windows but does not resample |
| Window / context | 512 samples / 64 official context samples |
| Endpoint profile | positive `0.5`; negative `0.35`; startup mask 160 ms; minimum speech 250 ms; end silence 500 ms; pre/post padding 500/600 ms |
| License | MIT; complete upstream notice required in distribution |

Runtime wheel filenames, sizes and SHA-256 values must be copied exactly from Accepted Audio path `poc_audio/manifests/m2_vad_silero_fallback.json` into the Core product lock. A missing or extra wheel, version mismatch, system-site resolution, model mismatch or non-CPU provider is a startup failure before audio capture.

### 2.2 ASR

| 欄位 | 固定值 |
| :--- | :--- |
| Candidate | `asr-whispercpp-base-q8_0-1.9.2-m2b` |
| Engine | whisper.cpp `1.9.2`, commit `306c88f4d1286aec1bf96e544632897886af5501` |
| Source archive SHA-256 | `988945d81af6abcf52d5e8034f516c74ffc61057c32c3a4b84f3451c2c7e5e47` |
| Product worker baseline SHA-256 | `64ca4ce45899a39afe467e6249a440e3807e18d8e09ff4c3267242d81d2b1b2b`; Core rebuild may change this hash only when the same pinned source/options are recorded as a product delta |
| Model | `ggml-base-q8_0.bin`, 81,768,585 bytes |
| Model SHA-256 | `c577b9a86e7e048a0b7eada054f4dd79a56bbfa911fbdacf900ac5b567cbb7d9` |
| Model repository | `ggerganov/whisper.cpp@5359861c739e955e79d9a303bcbc70fb988958b1` |
| Model source | `https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base-q8_0.bin` |
| Input | bounded 16,000 Hz mono S16_LE utterance from §2.1; no ASR-layer resample |
| Runtime profile | 4 threads; language `zh`; greedy best-of-1; temperature 0; timestamps / translate / internal VAD / previous-text context all disabled |
| Initial prompt SHA-256 | `e3b2606c90009ce609aa23183c2229619619cf1173dc17d2ecd2308bfe4fe8ef` |
| License | whisper.cpp, pinned model repository and upstream Whisper: MIT; preserve all three notices; optional GPL/media-codec components are excluded |

The prompt text is product configuration material but must not appear in runtime logs or acceptance result payloads. The worker returns UTF-8 text to the owning adapter; evidence stores only sanitized outcome fields and transcript hash unless a controlled manual card explicitly requires content review.

### 2.3 TTS

| 欄位 | 固定值 |
| :--- | :--- |
| Candidate | `tts-sherpa-matcha-zh-en-1.13.5` |
| Engine | `sherpa-onnx==1.13.5`, source commit `3dc7c569f31ca2cd4a20ed6f7db780327e6714c5` |
| Source SHA-256 | `821a848857d9cb80985841d2197435a3a63f5bc40f7855cd6d958781ed2c31bd` |
| Runtime | isolated CPython 3.13 aarch64 venv containing `sherpa-onnx==1.13.5`, `sherpa-onnx-core==1.13.5` and `numpy==2.5.2` plus allowed bootstrap tooling |
| Wrapper wheel SHA-256 | `f5a6cc5ac96043670faa0f5c0e56310315a4600cf7b764fee014e7dd75fda00f` |
| Native-core wheel SHA-256 | `4cd751063a378a49f0c72eba5ba959fe375397f5baf93a53f3db64097d00e2aa` |
| NumPy wheel SHA-256 | `0aadf13b60048d501e05fa699efaf7734e2494f3498a4c2a5521d822640324f3` |
| Acoustic archive | `matcha-icefall-zh-en.tar.bz2`, 79,033,838 bytes, SHA-256 `271b804af570400d3bcdcb53bf6e53cc9f75180ee763b9f13eb5eaf2b0d086ef` |
| Acoustic source | `https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/matcha-icefall-zh-en.tar.bz2`; lineage cross-check `ModelScope dengcunqin/matcha_tts_zh_en_20251010@f05803ec98df733d5775dfb0c40a919ae699cfb6` |
| Acoustic model | `model-steps-3.onnx`, SHA-256 `524286bf6cf11be74329ae1c682ac69e34d6860c2ea9fd1290319d561540b16a` |
| Vocoder | `vocos-16khz-univ.onnx`, 53,882,848 bytes, SHA-256 `b599142a1fb8ff03de3e84ac35ff537c619e56f4267a6fe894851a42844acf9e` |
| Vocoder source | `https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/vocos-16khz-univ.onnx` |
| Voice / profile | `matcha-zh-en-default-sid-0`; `sid=0`, speed `1.0`, provider `cpu`, 2 threads, max one sentence |
| Output | native API float samples converted exactly once to 16,000 Hz mono S16_LE; emitted chunks are multiples of one sample and AudioOutput performs the separately accepted 16 kHz mono S16_LE → 48 kHz stereo S32_LE HAL adaptation |
| License | sherpa runtime and pinned Matcha repository: Apache-2.0 |

The acoustic archive includes lexicon, tokens, rule FSTs and `espeak-ng-data`. Before product shipment the notice package must cover runtime, acoustic model, Vocos and all embedded third-party components, retaining Apache-2.0 text, attribution and applicable modification notices.

## 3. Isolation and dependency lock

Core uses three non-overlapping runtime closures:

1. Core controller / Audio HAL environment;
2. VAD environment from §2.1;
3. TTS environment from §2.3.

whisper.cpp is a separately checksum-verified CPU-only native child. Candidate Python/native packages must not be added to `[project.dependencies]` or imported by Core controller modules. Product locks are committed as machine-readable manifests under `requirements/m4a/`; wheel, model, archive and binary payloads remain outside Git. Installation and preflight use only caller-supplied, checksum-matching inputs with network disabled.

Gate 3 canonical command shapes：

```bash
python3 scripts/m4a_audio_product.py build-whisper \
  --lock-root requirements/m4a --source-archive <controlled-source> \
  --build-root <new-staging-dir> --output <new-binary>

python3 scripts/m4a_audio_product.py install \
  --lock-root requirements/m4a --input-root <controlled-inputs> \
  --install-root <new-product-root> --python /usr/bin/python3.13

python3 scripts/m4a_audio_product.py preflight \
  --lock-root requirements/m4a --install-root <product-root> \
  --core-repo <checkout> --core-sha <40-hex-candidate> --config <local-config>
```

`build-whisper`只接受tracked CPU-only CMake option set並記錄product binary SHA-256；`install`先在same-filesystem staging建立隔離VAD/TTS venv、安全展開artifact、驗全部identity後才atomic rename；`preflight`是read-only。三個subcommand都預設network-disabled / no-index，拒絕既存output與未列input，且stdout只輸出sanitized JSON。

The product lock must reject:

- unresolved branch/tag identity or a path selected without a checksum;
- extra/missing wheels, unexpected installed distributions or system-site packages;
- wrong interpreter, architecture, engine/model/voice/profile or optional accelerator;
- artifact directories containing symlink/path traversal or an unpacked component whose checksum differs;
- runtime downloader, network endpoint, credential or fallback to another model.

## 4. Accepted evidence and Core delta

| Area | POC evidence | Core Gate 3 action |
| :--- | :--- | :--- |
| Candidate comparison / license | Accepted completion `5694ead...` and corrected delivery `ca51bce...` | Inherit identity and decision; do not rerun candidate comparison |
| P1 / P4 format | reusable validators / fixed PCM vectors | Rerun through Core ASR/TTS adapters and M3 HAL on product SHA |
| P2 / P3 / P6 quality | Accepted controlled review | Run only bounded semantic/voice smoke to prove the adapter did not change baseline |
| P5 playback | reference sequence only | Rerun real Speak → AudioOutput completion on product SHA |
| P7 / P8 resource | Accepted isolated metrics | Measure Core-owned process tree and latency |
| P9 | P9.1 20/20, 3,339.688 MiB peak under 3,584 MiB | Rerun real M4a + Accepted LLM composition when M4b input is available |
| P10 | 12/12 failure terminals and recoveries | Rerun success/error/timeout/cancel/force-abort/recovery against Core RM/SM |
| P11 | Accepted provenance and closures | Verify product locks, clean install and complete notice inventory |
| P12 | Accepted offline execution | Rerun complete Core product session in disabled network namespace |

Every Core result row must record the Audio delivery ID, Accepted Audio completion SHA, manifest/evidence locator and checksum, product implementation SHA, inheritance reason, delta Test ID/result and acceptance run ID where applicable.

## 5. Accepted risk and change control

The USER owns the remaining unnamed Matcha Chinese/English training-data and voice-lineage risk. This is not a technical Gate 3 blocker. Completing redistribution notices remains mandatory before shipment.

Any change to an engine/model/vocoder/voice checksum, VAD endpoint profile, ASR prompt/decoder, runtime package version, native build option or TTS generation profile is a baseline change. It requires a change request, updated provenance and affected POC/Core delta evidence; it cannot be hidden as a packaging or config-only edit.

LLM, Vision and wake-word baselines remain pending their own gates and are not fixed by this Audio section.

## 6. M4b LLM POC winner baseline

### 6.1 Authority and status

| Item | Fixed value |
| :--- | :--- |
| Status | `POC FINAL WINNER ACCEPTED — CORE M4B GATE 3 PENDING` |
| Core ACK | `DELIVERY-LLM-POC-M4B-GATE2B-FINAL-WINNER-ACK-001` |
| POC execution SHA | `0c75536e6ee99b502c59438989ca852194648946` |
| POC closure content | `5ffdd9eaa3beb9ca09ff6a63839e02248c9a78ae` |
| POC publication locator | `485bb2a7c07d86a09899f09358c744edd733f875` |
| Winner manifest | `POC-llm-DEL-2026-001-R3` |
| Formal evidence | `G2B-PI-COMBINED-006`; sanitized SHA-256 `f5f5b3acd15e32bb0208da9f838cec4415469c28c12a45b25f8c2f5f55ad33fa` |

This fixes the POC reference input; it is not Core product Gate 3 PASS. Product implementation,
machine-readable Core locks and exact-SHA acceptance evidence remain Core-owned.

### 6.2 Runtime and model identity

| Field | Fixed value |
| :--- | :--- |
| Candidate / pairing | `CAND-LRT-G4E2B-MOBILE-R1` / `litert-lm-v0.16.0-pi-g2b-r5` |
| Platform | Raspberry Pi 5 4 GB / Debian 13 aarch64 / CPU / 4 threads |
| Base Python ABI | target-owned `/usr/bin/python3.13`；CPython `3.13.5`；SOABI `cpython-313-aarch64-linux-gnu`；MULTIARCH `aarch64-linux-gnu`；stdlib `/usr/lib/python3.13`；exact per-run ABI attestation仍是replacement design必備項目 |
| Runtime | LiteRT-LM API `0.16.0`; source tag commit `924e79c91542761242244e4f1651851f822e4cbb` |
| Runtime wheel | `litert_lm_api-0.16.0-py3-none-manylinux_2_27_aarch64.whl`; SHA-256 `5eb8c9faa5727730239591f8c912261ec7705512d5f30ec674586bc0005f2b00` |
| Native library SHA-256 | `9b3a319b4878c3fafeea16db06eea7b2f023619e5f97037eb20b8e38662875e4` |
| Model source | `litert-community/gemma-4-E2B-it-litert-lm@6b78abd019e61a1ca4cbe3b212d2c9ce8ff38a94` |
| Model file | `gemma-4-E2B-it.litertlm`; 2,588,147,712 bytes |
| Model SHA-256 | `181938105e0eefd105961417e8da75903eacda102c4fce9ce90f50b97139a63c` |
| Quantization | artifact-embedded mobile 2/4/8-bit mixture |
| Runtime / model license | Apache-2.0 in exact upstream/runtime metadata; preserve license text, source attribution and notices |
| POC runtime product-config reference SHA-256 | `c4557b018733ce8a2f4aa46b375cc7dafb31fbd8c363271deb1156c651e5171e` |
| General prompt / response schema SHA-256 | `aca834bb448f88dfb403c74c427b5462922ccf23f4f26c1944c47d5731522de6` / `4be45ee60f603d7349ff5fb29b667d6e59970dd0be3ce9176c03e923e0a6fca2` |
| Selected Pi protocol schema SHA-256 | `e1af3bc5f83f1456d393d30acd9bcf9b9a8a7f91cbdcbe7aa0136a17c275301e` |
| POC protocol provenance | `snowboard.llm/1`；舊Core `snowboard.llm/2`已退役；replacement design使用已完成focused review與ticket-disposal coverage的`snowboard.llm/3` |

Model, wheel, native library, prompt/output and credential remain outside Git. Core acquisition and
startup must authenticate the exact source revision, filename, size and checksum with network and
runtime download disabled. Target-owned CPython/stdlib是platform ABI dependency，不屬LiteRT-LM tracked
payload manifest；replacement install、preflight與acceptance仍須對新設計的exact ABI attestation一致。
Extra/missing artifact、version/hash/ABI mismatch、third-party system-site fallback、alternate model或endpoint
都是Engine construction前的startup failure。

The `c4557...` file locks the POC runtime/token/sampling/deadline/offline profile. Its POC absolute
`runtime_path/model_path` and `test_profile` are provenance-only and are never deployment inputs.
Core deployment只取LLMConfig明確paths。Gate2B narrow marker harness與R1 generic
speak/tool/rest renderer都是歷史surface；replacement產品text/end、session lifecycle與profile
依下節及新設計，不能將原prompt/response digest冒稱產品身份。

### 6.3 M4B replacement product profile

Status：**DESIGNER CORRECTED TO BYTE-FOR-BYTE POC CONSTRAINED-JSON `J` / TESTER REMAPPING OPEN / NOT PRODUCT ACCEPTED**。現行authority見
[M4B replacement design](implement/ch_m4b_llm_production.md)；profile ID為
`core-m4b-cognition-001`，明示採用§6.2 winner identity、V2D2 exact 66-token prompt、
`temperature=0.0`、`top_p=1.0`、4 threads、128 output reserve、1024 context、無fake prewarm及
`snowboard.llm/3`。Model output使用POC交付的LiteRT-LM `ResponseFormat.json` constrained-JSON
`text/end` path；本profile不使用regex/GBNF response constraint。Product response-schema必須是
M4B design §4.1的exact 352-byte POC artifact，locator與SHA-256均由profile/lock/READY綁定；
`text/end`關係由Python fail-closed validation負責，不以未驗證的native conditional schema取代。
這次Designer採用不回溯改寫POC身份或使POC result變成product PASS。

Target先以不能進正常composition的`measurement` stage取得單一Product Session vertical-slice資料，
再依design固定公式產生兩個memory byte thresholds與`release` stage digest。只有review、Tester coverage、
threshold freeze及exact-SHA驗證完成的release profile可成為產品candidate。不得用原POC config SHA、
已退役Core profile名稱或legacy 8/48/768數值冒充產品設定身份。

### 6.4 Historical defect and superseded Core resource proposal

Attempt006 P9/P10B仍FAIL：combined slope5.900893 MiB/session、late-minus-early131.578MiB；
USER以KNOWN_RUNTIME_DEFECT / ENGINE-SESSION RESIDENT RETENTION選定winner。
原4/64 r14結果、formula/vector與waiver保留，不能把新門檻套回舊結果。

本節舊Core resource proposal不再是active M4B acceptance。replacement design依current
`status/design.md`重新建立單一Product Session多輪、context replacement、Conversation open與既有
WAKE `準備中` Display projection的preparation峰值，以及Audio+LLM節點時間紀錄；Conversation open
不得與active ASR/listen重疊，也不可把舊20-separate-session實驗當成新gate。

## 7. M6 Look — YOLO26s design selection (2026-10-31)

Status: **Design POC complete; product Test Spec / implementation / Verify pending**。
本節固定下一階段實作的選型與部署輸入，不表示真相機產品流程已驗收。

| 項目 | 選定設計 |
| :--- | :--- |
| Task / weights | COCO object detection；`yolo26s.pt`；官方來源 `https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26s.pt` |
| Target | Raspberry Pi 5 4 GB、Debian 13 aarch64、CPython 3.13.5、CPU、4 threads |
| Runtime | `ultralytics==8.4.192`、`torch==2.15.0+cpu`、`torchvision==0.29.2+cpu`；不安裝 CUDA runtime |
| Image dependencies | `numpy==2.5.4`、`opencv-python==5.0.0.93`、`pillow==13.0.0` |
| Camera fixture / input | 產品相機 JPEG、1640×1232、quality 90，沿用 Camera.capture() bytes；adapter 限 JPEG <=8 MiB、解碼後每邊 <=4096 且總像素 <=8 MP，失敗走 error。Ultralytics CPU FP32，`imgsz=640`、`rect=True`，保持比例並依 stride 32 letterbox；POC 可用不同尺寸靜態 JPEG，不能冒充產品相機已驗 |
| Class scope | 所選 weights 的 COCO 80 類，ID 0–79 全開；不做補訓。中英對照採本機 POC 的已判讀對照表作 Developer 輸入；`teddy bear` 對外用「絨毛玩偶」、`potted plant` 用「植物」等較寬名稱，不新增未輸出屬性 |
| Prediction / selection | CPU、`conf=0.5`、`iou=0.7`、`max_det=100`；依 backend 原本輸出，不另加跨類別物件合併。先排除 <0.5，confidence 降序取前三個實體框；同分依 class ID、normalized xyxy 排序 |
| Confidence tiers | >=0.75 為主要／facts `certainty=較明確`；0.5–<0.75 為次要／facts `certainty=不確定`；回答語氣反映該層級，不限定固定詞句 |
| Facts | 選框後依 class 與信心層級分組，count 為合計，positions 以 `左邊／中間／右邊` 列各相對位置數量；最多三個實體，非三個類別。非空 JSON 字串 <=512 normalized code points；省略時明示；不得說未列出物件不存在 |
| Model loading | 由隔離且常駐的 Vision worker 持有模型；startup 載入後，以記憶體內固定 `640×640` 黑色 RGB `uint8` 影像執行一次與產品相同 `imgsz=640`／CPU／4 threads 的 prediction。只有模型載入及 warm-up 均成功才發布 READY；失敗是 startup error，不得延後到第一個 Look 重試。預熱每個 worker lifetime 只做一次，不取用 Camera、不產生 facts，也不在每次 Look 重做。M6 維持現行 Resource Manager 的循序啟動及 required-resource READY barrier，不在本階段加入平行或背景 readiness；整體 startup 時間議題延至 BETA 依實機時間線重新決策。產品配置維持 `perception.look.required=false`：Vision startup 失敗（含載入、類別表核對、warm-up 或 30 秒逾時）時 Vision 不 READY、`look` 能力不提供給模型，App 依既有 optional 政策以其餘能力 READY；不在第一次 Look 重試載入 |
| Deadlines / wait budget | Vision startup READY 30秒；READY 後 Look capture＋describe＋facts timeout 5秒。正常完整 Look 到回答開始播放的設計目標15秒，由 V4 實機驗證；既有 LLM 故障 timeout 不因正常目標而隱式更改 |
| Shutdown | native 推論放在可終止的隔離子程序；取消／timeout 後須回收子程序，TERM 2秒、必要時 KILL 後等待1秒；未確認停止依既有 ERROR／recovery，不回成功空結果。確認回收後 adapter 立即在背景重建子程序並完成同一單次 warm-up，不取用 Camera、不產生 facts；下一次 Look 若重建未完成則等待，但等待計入該 Look 的 5 秒 timeout，逾時走既定重試語音。背景重建失敗依既有 ComponentSystemFault／recovery，不降格成空偵測 |
| License / installation | USER 目前為個人研究／實驗，以 Ultralytics AGPL-3.0 路徑評估；用途改變再確認。套件在準備階段明確安裝，runtime 用本機權重，不在 Look 輪自動下載 |

Pi 靜態推論、真實 Gemma Conversation 接續、Gemma＋TTS＋VAD＋ASR 載入共存及停止／
重啟探針已完成。原始資料與資源數字存 Git 忽略 fixture，不列入本文件。產品首次
真相機／音訊端到端接線與上述正常等待目標，仍須由 V1–V4 對待提交內容完成 Verify。
Look 專屬 instruction 與當輪 `speak` schema 依 [M6 §2.2.1](milestones/M6.md#221-yolo-能力取捨與-llm-輸入m6-設計提案)。

Pi 的隔離重啟比較確認：單次 warm-up 將 lazy initialization 移到 READY 前，之後第一張真實
相機照片已回到後續推論的穩態範圍；它增加一次性 startup CPU／等待並提早配置推論記憶體，
但不增加每個 Look 的工作，也不需要持續背景運算。現有共存探針仍未見 OOM 或節流。產品
V4 應分別觀察 startup READY 與 READY 後第一個 Look，不把預熱時間灌入使用者 Look latency。
