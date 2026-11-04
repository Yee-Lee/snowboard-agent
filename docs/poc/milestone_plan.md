# Display POC milestone plan

> Current task: **M7 partial / early return — ready for Core**
> Incoming authority: `docs/pm_handoff/REQUEST-DISPLAY-POC-M7-PARTIAL-RETURN-002.md` (replaces the remaining work in `REQUEST-DISPLAY-POC-M7-UX-DISCOVERY-001`)
> Restored branch/worktree baseline: `display_p4` / `aecf75f45b7117cbc20010f4eb88e45e0cefa14e`
> Reserved return ID: `DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001`

## Active milestone — M7 partial return

Core has accepted M6 and entered M7 Design. The replacement request stops unfinished M7D1–M7D6 discovery
after a concise partial return under the reserved ID. Existing source is `744a4adbacf02db661bfa6917d987f8c1def8b01`
(including `4353fbc49a54494f05122a65cb6e05c5fe229f73`). [Partial delivery](../pm_handoff/DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001.md)
identifies artifacts, decision status, evidence limits, Core contract questions and remaining Core M7 work.
No new experiment, visual candidate or original ten-item package is planned.

| Original stage | Status on transfer |
| --- | --- |
| M7D1 discovery design | **Incomplete**; nine-scene first pass and review tooling exist. |
| M7D2–M7D6 full discovery stages | **Uncompleted**; partial return does not complete them. |

Next action: Core M7 Designer reads the Display partial return by its `display` branch commit and path, then
resolves the listed product and contract choices in Core's own M7 flow. The Display team does not resume the
original ten-item POC package without a new request.

## Superseded plan — original M7 UX discovery

The following checklist is retained as the historical state at transfer. Its unchecked steps are no longer
Display-team next actions under the replacement request.

Core has delivered one autonomous discovery request. It is non-blocking input to later M7 Design and may run
before M6 acceptance; it does not open Core M7 implementation or acceptance.

- [x] Restore an independent `display` worktree from the accepted `display_p4` baseline.
- [x] Place the Core request in the active `docs/pm_handoff/` inbox.
- [ ] Select and compare the smallest useful set of screen, transition, animation and rendering directions.
- [ ] Measure the retained candidates on Raspberry Pi 5 and the physical SSD1351 under representative product
      load, including frame/SPI cost, CPU, memory, assets, cancellation, fallback and cleanup.
- [ ] Record physical-panel readability, flicker, perceived smoothness, product value and OLED-protection
      observations separately from automatic measurements.
- [ ] Produce one coherent `DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001` package satisfying all ten return items
      in the request, with unsupported or inconclusive decisions stated honestly.

The Display team owns experiment sequencing and may return a restrained/static recommendation when evidence
does not justify animation. Core retains architecture and product-decision authority.

### M7 execution stages

USER confirmed the formal stage IDs as **M7D1–M7D6**, abbreviated **D1–D6** within the M7 context.
These IDs are distinct from the historical M3 D1–D5 findings below.

| Stage | Task | Status | Output |
|---|---|---|---|
| M7D1 | Discovery design | IN PROGRESS | [Decision scope](m7_discovery_design.md); tool-oriented static and restrained-transition candidates |
| M7D2 | Test plan | NOT STARTED | Scenarios, methods, automatic measurements and human OLED observations |
| M7D3 | Offline prototype | NOT STARTED | Candidate screens, transitions, rendering paths and necessary assets |
| M7D4 | Workstation and Pi/OLED verification | NOT STARTED | Same-bytes checks, metrics, failure behavior and physical-panel observations |
| M7D5 | Recommendation and Core mapping | NOT STARTED | Selected direction, tradeoffs, requirements/ownership mapping and limitations |
| M7D6 | Core delivery | NOT STARTED | One complete package under the reserved return ID |

Next action: complete M7D1 screen and behavior decisions, then derive M7D2 from the retained candidates and
their unresolved risks. USER selected a tool-oriented interface; other design choices remain proposals.
Design hierarchy is USER-confirmed **Style → Theme → Scene**. Initial candidates are STYLE-01 (text-only
StatusBar) and STYLE-02 (icon + text StatusBar), using THM-baseline (Core baseline) and draft cards for
SCN-02 / SCN-06 / SCN-08. Next design artifact: static sketches of those combinations, including Tool/Speak.
The first eight static sketches are now available in `docs/poc/m7_sketches/`; they are documentation-only
workstation drafts, with no physical-panel or integration claim. Next: review sketches and content-update
behavior before expanding the remaining scenes.
USER requested a reserved typewriter text effect: design supports instant/typewriter strategies with instant
as the default; Theme parameters and Scene eligibility are recorded in M7D1. Implementation, Core mapping
and same-bytes workstation/Pi verification remain outstanding.
USER reviewed the first sketch sheet without requested changes and named THM-baseline **baseline**.
Both Style candidates remain; next action is to extend the remaining six scenes using this theme.
The remaining six scenes now have draft cards and 14 static sketches (Perception includes empty/text).
All nine scenarios have initial static coverage. Next: USER review of the second sheet, then resolve
auxiliary information, protection and motion candidates, experiment selection and Core mappings to finish M7D1.
USER chose a small hourglass animation beside the SCN-05 StatusBar label「思考中」. Theme variables reserve
its asset and cycle; animation detail and implementation remain pending. The current three-dot sketch is superseded
for this design choice and has not yet been redrawn. Continue discussing details before generating more sketches.
USER selected hourglass option B: flip-only loop, without falling-sand animation. Cycle/flip timing remain pending.
USER finalized theme ID **THM-baseline** and ANI IDs that uniquely identify semantic animation items across
themes. **ANI-001** means thinking hourglass in every theme; THM-baseline describes its flip-only treatment.
Theme-specific appearance/motion changes retain that ID and are recorded descriptively before extracting parameters.

**Current discussion checkpoint (2026-10-09):** prior records/sketches were committed and pushed as 4353fbc.
USER resumed discussion and requested a first pass through all scenes and shared decisions, deferring hourglass
detail. See the opening checkpoint and overview in `m7_discovery_design.md`. M7D1 remains IN PROGRESS;
the current task is direction-level discussion, not new animation previews or Pi/OLED validation.
First-pass SCN-01 decision: USER wants a simple boot animation eventually; start with a static logo.
ANI-002 identifies the boot-logo item; its baseline graphic is undecided, and Blank remains the fallback.
First-pass SCN-02 decision: USER confirmed「待命」in StatusBar, empty Main and blanking after inactivity;
timeout, recovery trigger and ownership mapping remain pending. Continue with SCN-03 wake behavior.
First-pass SCN-03 decision: USER confirmed「準備中」with empty Main and no animation for this round.
Static icon choice remains open; ordinary wake from IDLE is blank already. Other backing-content paths
must retain baseline behavior or return a focused finding. Continue with SCN-04 perception.
USER confirmed StatusBar icon meanings for the first pass: hollow circle (IDLE), simple rays (WAKE),
receive signal (PERCEPTION), hourglass (THINK), execution arrow (ACTION), warning triangle (ERROR).
Only THINK animates this round. Shapes remain theme-specific design work; text-only drafts stay as comparison
baselines. Continue discussing SCN-04 Main content rather than detailed icon drawing.
USER updated SCN-03:「準備中」also needs a processing indication, and confirmed a slowly breathing rays icon
with stable text and empty Main. ANI-003 identifies preparation rays across themes; baseline uses brightness
breathing. This supersedes the earlier static WAKE decision. Appearance/timing and implementation remain deferred;
continue the first pass with SCN-04, whose Main proposal has not yet been confirmed.
USER accepted SCN-04 label「感知中」as a proposed Core wording change. Core arch §2.6 permits parallel
perception modules per turn. Multi-source icon-group layout is under discussion; authoritative module-set
availability and a possible minimal contract delta remain unresolved. Main behavior is still a proposal.
USER accepted the SCN-04 source-icon group direction: microphone → message → camera, compacted on the left
for the current turn's enabled sources, then「感知中」. Icon sizes remain draft parameters; data availability
is still unresolved. Next first-pass topic is SCN-05 Main content, without further hourglass detail.
USER confirmed SCN-05 Main retains current valid Perception text while thinking, or stays empty when no
text is available; suppressed content remains suppressed. Hourglass details stay deferred. Continue with SCN-06.
During SCN-06 discussion, USER chose distinct Main text colors for valid input and Speak reply, rejected
redundant content labels and left/right alignment differences, and retained a single current-content surface.
THM-baseline reserves COLOR-INPUT-FG and COLOR-REPLY-FG; actual values and content-role mapping remain pending.
Existing PNGs have not been recolored; this is a design decision, not implemented Core support.
USER confirmed SCN-06 StatusBar: tool actions use a wrench +「執行中」; Speak uses a speaker +「回應中」,
with static icons for the first pass. This supersedes the execution-arrow draft. Both remain ACTION;
tool wording and authoritative action-type projection require Core mapping/adoption. Existing PNGs are unchanged.
Continue the first pass with SCN-07 accepted interrupt feedback.
USER confirmed SCN-07: after accepted interruption, Main shows「已中止」and stops the previous text effect;
clear Main when truly back in IDLE. StatusBar continues following authoritative state. Continue with SCN-08.
USER confirmed SCN-08: warning triangle +「錯誤」in StatusBar, sanitized category/summary in a separate
Main error color, static without flashing, cleared after recovery to IDLE. Continue with SCN-09 shutdown.
USER confirmed SCN-09: show the same simple logo as boot, then Blank; a later short animation must not delay
shutdown. ANI-004 identifies the shutdown-logo item, sharing graphic design with boot ANI-002 but retaining
its own lifecycle. Logo design/previews remain pending. The first pass has covered all nine scenarios;
next discuss shared volume/connection/capability presentation and close remaining explicit questions before D2.
USER requested a reusable theme-review tool as the common future review entrypoint, including animation,
then commit/push and stop for the day. `poc_display/review/` holds shared synthetic scenes, THM-baseline and
authoring/run instructions; `poc_display/tools/m7_review.py` supports offline browser export, mock playback
and existing SSD1351 HAL playback. Host checks: 11 passed, plus mock/interactive runs. Theme colors/logo/timing
are provisional. Pi connection is now verified; the first same-bytes OLED pass and terminal controls succeeded.
USER reported confusing interrupt status and insufficient visible reply-color distinction; the prototype fixes
use stop +「中止中」and white-input/pale-green-reply. The final same-bytes rerun is recorded in the review summary.
Code remains uncommitted pending final verification and explicit approval of the full commit proposal.
M7D1 remains IN PROGRESS; this scoped review tool does not advance the full D2–D4 gates.
Final tool checks completed: 12 host tests passed; revised 14/14 physical review, final black and owner
release passed on the same transferred bytes. See `poc_display/evidence/m7/M7-REVIEW-SUMMARY-2026-10-09.md`.
USER requested Pi poweroff after evidence retrieval; request accepted and SSH unavailable. No further hardware
work today. Remaining action is explicit approval of the displayed commit proposal, then commit/push.

## Completed baseline — Core M3 Display HAL P0–P4

> 更新日期：2026-08-12
> 目前狀態：**P1–P4 completed；Core Team 已以 `DELIVERY-005-poc_display-m3-v0.3-ack` 接受為 M3 design input，Core M3 development 已解鎖**

本文件以 Core Team 對 contract v0.2 的 D1–D5 review gate 為準，也是本專案判斷 Display POC 進度與下一步的唯一清單。

## 開發與分支策略 (Branch Workflow)

- **以 OLED (SSD1351) 為優先主線**：使用 `dev_display_m{x}` 分支推進 P1~P4。不等待 LCD，取得 P4 ACK 後即可解鎖 Core M3。
- **LCD (ST7789) 為備案**：需要時從 OLED Accepted SHA 建立 `dev_display_lcd_m1`。LCD 須獨立 config/pin map；修改共用 HAL 需附 OLED regression 結果。
- **認證以 SHA 為準**：分支名稱僅為工作線，最終交付仍認完整的 40-character SHA。

## 三個狀態的定義

1. **工作準備完成**：contract、實作、測試工具、硬體 runbook 與 evidence template 已可供下一輪實機執行。
2. **Core M3 development unblocked**：D1–D5 evidence 完整，Core Team re-review 後明確 ACK：`Accepted as M3 design input`。
3. **Core M3 integration accepted**：Core Team 完成自己的抽取、整合與 Core Tester 驗收；這是解鎖之後的工作，不是 POC unblock gate。

---

## Milestone P0 — Work Preparation

**狀態：本輪完成**

- [x] DSP-01：active native 目錄具備 vendor source/header，Makefile 使用 `dev_config_runtime.c`；待 P3 以 Pi clean build 留證。
- [x] DSP-02：C header 與 driver 統一 `display_open(const DisplayConfig *)`，runtime config 不被忽略。
- [x] DSP-03：初始化失敗會釋放已取得資源，vendor 版本與授權已有記錄。
- [x] DSP-04：HAL 對齊 `start/stop/clear/write_pixels/show/size`；只有 `show` flush。
- [x] DSP-05：公開介面不再採用舊 async `present()` 模型；局部 present 不是公開契約。
- [x] DSP-09（M3 範圍）：`--display-config` 位於 `conftest.py`，mock 與 Pi marker 已備妥。
- [x] v0.3 authoritative async lifecycle contract、strict config、mock/null fallback 與 host-side checks 已備妥。
- [x] Raspberry Pi preflight、capability packet、diagnostics 與 evidence template 已備妥。
- [x] 實機測試方法採用同一 clean SHA、前後 owner 檢查、明確 PID cleanup、raw/sanitized evidence 分離。

**P0 不代表解鎖**：目前尚未執行實機連線驗證、尚未凍結 immutable delivery SHA，也尚未取得 Core ACK。

---

## Milestone P0.5 — D1-D5 Contract Remediation (v0.3)

**目的：解決 Core Team 針對 v0.2 提出的 Blocking Issues，以便順利凍結版本。**

**狀態：已放行；硬體證據與 Core ACK 分別由 P2–P4 收斂。**
完成條件 (Coding & Config)：

- [x] **D1 (Python HAL)**：修正 Protocol，`start/stop` 改為 `async`，`clear/write_pixels/show/size` 為同步。不自建 UI 狀態機。
- [x] **D2 (C ABI)**：定義明確的 C struct (config)、錯誤碼 (error enum) 與 Python 例外映射。`clear/write` 只改 back-buffer，`show` 才 flush。
- [x] **D3 (Hardware Gate)**：接線以 SSD1351 OLED 為唯一基準，修正 BCM 腳位設定，清理 config 確保能以 config hash 追溯。
- [x] **D4 (Performance Claim)**：移除無根據的 `60 fps` 與 `<20ms` 效能承諾，等待實機測試真實 P50/P95。
- [x] **D5 (Delivery Fix)**：修正 Makefile 依賴以確保 Clean Build；tracked delivery 以完整 Git SHA 作整包識別，只有無法上傳的外部內容另記 checksum／custody。

P0.5 交付原則 (依據 DELIVERY-004 規定)：
- [x] **維持 Draft 狀態**：v0.3 保持 Draft，**不由 POC 自行標記為 Accepted**。
- [x] **提供 finding disposition 表**：D1–D5 已附 code/test 定位與剩餘 Pi evidence。

**P4 exit gate**：D1–D5 disposition 全部成為 `Resolved`，且 Core Team 發出 `Accepted as M3 design input`；兩者不屬於 P0.5 前置條件。

---

## Milestone P1 — Immutable Candidate Freeze

**目的：建立實機測試唯一可追溯的候選版本。**

完成條件：

- [x] Host test suite 全部通過並記錄結果：2026-08-12 全套 display tests 為 26 passed、8 skipped；Python compile、service/mock、C11 header 與 stub-linked native ABI smoke 均 PASS。
- [x] 原始 host gate 已由獨立 process reviewer `APPROVE`；review baseline 為 `3120c08c2b15b19c2b2b16a35577e456ad394937`。
- [x] Owner 於 2026-08-12 直接 `APPROVE` 照片 gate → operator attestation 小幅變更，並明確免除第二次獨立 review；不將此決策誤記為 reviewer 結論。
- [x] Candidate `b1f4c3e9b6487cabe9cbc164046c4b43199a8f27` 曾凍結並完成 P2，但 P3 證明其 `.so` 有 unresolved `lgpio` symbol，因此不得作最終 P3 target。
- [x] Owner 於 2026-08-12 直接 `APPROVE` native link-order 與 runtime-symbol gate 修正，並指示只在 stage exit 請求 review。
- [x] Linker-fix candidate `7c3d355b3850d01ebd967186f1ee578a97108aa3` 在 Pi build/`ldd -r` PASS，但 P3 發現其 fixture config 使用錯誤的官方 DC/RST mapping，且 runtime 重複 claim SPI CE0；不得作最終 P3 target。
- [x] Co-I2S/DC-RST/CE ownership 修正後 replacement candidate 為包含本紀錄的 freeze commit；交接時回報其 full SHA。
- [x] 整個 tracked repository snapshot 以 candidate full Git SHA 作為單一提交包，不要求逐檔 checksum。

P2/P3 必須 checkout 同一 candidate SHA。只有無法納入 Git 提交包的 Pi artifact、local config 或 raw evidence，才在產生時另記 checksum 與保管位置；不阻擋 P1 freeze。

---

## Milestone P2 — Fixture Lock and Read-only Preflight

**目的：先確認硬體、接線與執行環境，再進行會驅動 OLED 的測試。**

完成條件：

- [x] Operator 確認 SSD1351 模組、revision（無標示可記 `unmarked`）、fixture 與接線均符合選定設定；不要求照片。
- [x] 接線符合已選定 fixture/vendor pinout，且 runtime config 全部來自 local config。
- [x] Co-I2S fixture 為 DC=BCM24/Board18、RST=BCM25/Board22；logical GPIO 解析為 `gpiochip0`；更新後 actual config hash 為 `973229d06ae7c2734e96ce350365e61d64e2074b47166497a09976e38246d679`。
- [x] 歷史 candidate `b1f4c3e9b6487cabe9cbc164046c4b43199a8f27` 曾 clean detached checkout。
- [x] 歷史 candidate read-only preflight PASS：SPI node、GPIO、依賴、權限、既有 owner/process 均無衝突。
- [x] Pi clean detached checkout 為 co-I2S candidate SHA `5c2b6ba532a2661d5db79e27736e79890931515f`。
- [x] 新 P1 SHA read-only preflight PASS：2026-08-12T14:56:33Z；SPI/GPIO present，owner none，Pi worktree clean。

2026-08-12T14:26:24Z 已在 `b1f4c3e9b6487cabe9cbc164046c4b43199a8f27` 完成 preflight PASS；`7c3d355b3850d01ebd967186f1ee578a97108aa3` 也曾 preflight PASS，但兩者不符合最終 co-I2S/CE ownership 修正，新的 candidate 必須重跑。Raw evidence：`poc_display/evidence/m3/20260812T142620Z-pretest/`、`20260812T144113Z-pretest/`（gitignored custody）。

---

## Milestone P3 — Raspberry Pi Capability and Evidence Run

**目的：在實體 SSD1351 上完成 D2–D4 所需證據。**
2026-08-12 首次 packet 在 `b1f4c3e9b6487cabe9cbc164046c4b43199a8f27` clean build 後載入 `.so` 失敗：`undefined symbol: lgGpiochipClose`。原因是 `-llgpio` 位於 objects 前被 linker `--as-needed` 丟棄；raw evidence：Pi `poc_display/evidence/m3/20260812T142812Z-ssd1351/`。SPI/GPIO owner cleanup PASS。
2026-08-12 第二次 packet 在 `7c3d355b3850d01ebd967186f1ee578a97108aa3` 的 Pi build/`ldd -r` PASS 後，`display_open` 回 `DISPLAY_E_GPIO (-9)`。診斷確認 CE0=BCM8 已由 kernel `spi0 CS0` 擁有，且 actual config 錯用官方 DC=25/RST=27；owner 已確認 co-I2S 為 DC=24/RST=25。修正後 native 只 claim DC/RST，SPI CE 由 device handle 管理。



完成條件：

- [x] target Pi 登入使用者在 exact clean candidate SHA 執行 clean build；`ldd -r` 無 undefined symbol；`.so` SHA-256 為 `2dd44a17abd57a195674ddcf12717bbb2759580e81bbf194723507232ad50493`。
- [x] Lifecycle/negative-path PASS：start/present/stop、reopen 3/3、repeated stop、wrong buffer length、missing SPI device。
- [x] 每次 frame intent 僅一次 native `present`；black/white/red/green/blue/gradient 均 presented。
- [x] Owner 確認顏色、gradient、orientation 與 flicker 均 PASS。
- [x] Performance evidence：10 warm-ups、100 samples、P50 65.8713625 ms、P95 65.879723 ms、max 65.897834 ms；RGB565 MSB-first、128×128、config hash 已記錄。
- [x] Requested SPI speed 4 MHz；effective speed unavailable，未推論為 measured throughput。
- [x] 測試後 SPI/GPIO owner none、Pi worktree clean；capability packet PASS。

---

## Milestone P4 — Delivery Freeze and Core Re-review

**目的：封裝可審查、可重現的 v0.3 delivery。**

完成條件：

- [x] Sanitized summary、raw evidence custody/checksum、config hash 與完整 manifest 齊全。
- [x] D1–D5 disposition 全部標為 `Resolved`，且每一項可追到 code/test/evidence。
- [x] Independent stage-exit reviewer 審核 source `5c2b6ba532a2661d5db79e27736e79890931515f` 與 delivery `055517a905bd2c8f8531c05acfa658854e25491f` 後 `APPROVE`；沒有 blocking/high finding。

- [x] Delivery 使用 immutable source SHA `5c2b6ba532a2661d5db79e27736e79890931515f`；Core Team ACK 同時記錄 stage-exit commit `4ed5f64a2604fa3c388cfa60fb971bb508a4ee40`。
- [x] Core Team 檢查 D1–D5 與 regression，沒有新的 blocking/high finding。
- [x] Core Team 於 2026-08-12 以 `docs/pm_handoff/DELIVERY-005-poc_display-m3-v0.3-ack.md` 明確 ACK：`Accepted as M3 design input`。

**達成 P4 後，才算正式 unblocking Core M3 development。**

---

## Milestone C1 — Core M3 Integration Acceptance

**Owner：Core Team；在 P4 解鎖後進行。**

- [ ] 將 accepted POC SHA 中的 native/adapter 抽取到 Core owned path。
- [ ] DSP-06：實作 `DisplayRenderer.validate/render` 與六個 Baseline templates：`status.text`、`status.state`、`main.text`、`main.progress`、`fullscreen.text`、`fullscreen.blank`。
- [ ] DSP-07：bundle 固定字型，中文與長字串按 pixel width 換行或截斷。
- [ ] DSP-08：runtime render/HAL failure 由 arbiter latch disabled，不影響 session 或 exit code。
- [ ] DES-01：在 Ch 2a 固定 backend、HAL/native 映射、格式、rotation、驗證與 build 規則。
- [ ] DES-02：在 Ch 5 定義 device → renderer → arbiter → owners 資源圖、fallback 與 reverse stop。
- [ ] DES-03：在 Ch 8 補 injection、Baseline renderer factory、lifecycle owner 與 failure latch。
- [ ] DES-04：在 Ch 10 定義 strict display/SPI/GPIO schema 與 cross validation。
- [ ] DES-05：在 display spec 固定三區 layout、字型、換行/截斷、progress 與靜態開關機畫面。
- [ ] DES-06：在 M3 milestone 納入 selected profile、clean build、real-to-null、atomic flush、Baseline 與 Pi 驗收。
- [ ] DES-07：受影響 implement 章節完成 review gate。
- [ ] DES-08：維護 Core M3 gate、blocker、owner、下一動作與定案狀態。
- [ ] 整合 real/mock/null display、Renderer/Arbiter profiles/templates 與 Core tests。
- [ ] 在 Core target Pi 完成 Core Tester 驗收。

此 milestone 不需要先完成，才能宣布 POC 已解除 Core M3 development blocker。

如主要面板改為 ST7789、引入獨立 process/IPC、公開 async service、overlay/preemption/fullscreen queue 或新 Display role，必須先交 Architect review。上述能力以及 animation、video、touch、LED、OSD 均不屬 M3。

---

## Unblock 判定

| Gate | 本輪狀態 | 是否足以解鎖 Core M3 |
|---|---|---|
| P0 工作準備 | 完成 | 否 |
| P0.5 D1–D5 coding/config remediation | 已放行 | 否 |
| P1 immutable candidate | 完成：`5c2b6ba532a2661d5db79e27736e79890931515f` | 否 |
| P2 fixture/preflight | 完成：co-I2S candidate preflight PASS | 否 |
| P3 Pi capability/evidence | 完成：capability packet PASS、operator visual PASS | 否 |
| P4 Core re-review ACK | 完成：`DELIVERY-005-poc_display-m3-v0.3-ack`，Accepted as M3 design input | **是** |
| C1 Core integration acceptance | 解鎖後由 Core 執行 | 非 unblock 前置條件 |
