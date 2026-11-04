# DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001 — partial / early return

- Date: 2026-11-04
- From: Display POC team; to: Core Designer
- Status: **PARTIAL RETURN — discovery stopped; Core M7 Design owns continuation**
- Authority: [partial-return request](REQUEST-DISPLAY-POC-M7-PARTIAL-RETURN-002.md), which replaces the remaining work in the [original discovery request](REQUEST-DISPLAY-POC-M7-UX-DISCOVERY-001.md).
- Exact Display source commit used: `744a4adbacf02db661bfa6917d987f8c1def8b01` (`origin/display`, fast-forwarded locally); its parent `4353fbc49a54494f05122a65cb6e05c5fe229f73` contains the earlier design checkpoint. No later M7 source commit was used. The new request and this response are documentation-only additions, not changes to the reviewed prototype bytes.

This is the existing M7 work and its limits, not the original ten-item discovery package or M7 product acceptance. Accepted M3/P4 at `display_p4` remains intact. Core has already read the two source commits; the locators below identify their useful parts without copying the full record.

## Existing artifacts and disposition

| Locator in Display repo | Use in Core M7 |
| --- | --- |
| [M7D1 design and nine scene cards](../poc/m7_discovery_design.md) | Decision history and proposals for SCN-01–SCN-09; **M7D1 remains incomplete**. |
| [Static sketches and comparison sheets](../poc/m7_sketches/README.md) | 22 native 128×128 draft PNGs, two comparison sheets, STYLE-01 text only versus STYLE-02 icon + text. Review input only; not product assets or panel proof. |
| [Review runner and instructions](../../poc_display/review/README.md), [synthetic scenes](../../poc_display/review/scenes.json), [theme](../../poc_display/review/themes/THM-baseline.json), [tests](../../poc_display/tests/test_m7_review.py) | Reusable **offline design review** entrypoint, fixture structure and behavioral checks. [Runner source](../../poc_display/tools/m7_review.py) and procedural icons/effects are POC prototype code; Core may reuse ideas, but production ownership, arbitrary-text rendering and integration remain to be designed and verified. |
| [Sanitized Pi/OLED review summary](../../poc_display/evidence/m7/M7-REVIEW-SUMMARY-2026-10-09.md) | Results, versions, transfer record and neutral raw custody locator `M7-REVIEW-20261009-A`. Large captures and private raw logs remain outside Git. |

## Decision status at stop point

`USER-confirmed` below means a Display discovery direction, **not** adopted Core product authority. Core's current `display_spec.md` and M7 process govern adoption.

| Area | Last valid state | Open or superseded detail |
| --- | --- | --- |
| Structure | USER confirmed tool-oriented direction, nine scenario categories and Style → Theme → Scene. First sketch sheet received no requested changes; theme named `THM-baseline`. | STYLE-01 and STYLE-02 are both candidates; second sheet and final style/theme were not accepted. |
| SCN-01 boot / SCN-09 shutdown | USER favored a simple shared logo, with short animation as a later option; shutdown ends in black. | Logo graphic, timing and lifecycle ownership open; current Core Blank fallback remains authoritative. |
| SCN-02 IDLE | USER chose StatusBar「待命」, empty Main, then blank after inactivity. | Blank delay, owner and recovery trigger open; no lifetime or burn-in result. |
| SCN-03 WAKE | USER chose「準備中」with stable text and slowly breathing rays; ordinary wake from IDLE has empty Main. | Brightness, period and non-IDLE backing-content behavior open. Earlier static-WAKE direction superseded. |
| SCN-04 PERCEPTION | USER accepted「感知中」and compact active-source icons in microphone → message → camera order. | Current Core label is「接收中」; live per-turn active-source data and Main proposal remain unconfirmed. Old three-line/static icon sketches are superseded drafts. |
| SCN-05 THINK | USER chose「思考中」with flip-only hourglass and retention of valid current Perception text, or empty Main. | Cycle/appearance open. Earlier spinning idea and three-dot PNG are superseded. |
| SCN-06 ACTION | USER chose Tool wrench +「執行中」versus Speak speaker +「回應中」, safe Tool name versus actual Speak content, and distinct input/reply Main colors without extra labels. | Values, projection source and typewriter behavior open. Earlier single execution-arrow sketch is superseded. Typewriter is reserved, with instant display the default proposal. |
| SCN-07 interrupt | USER chose「已中止」after accepted interrupt, cancellation of prior text effect, and clearing on actual IDLE. | USER found「回應中」+「已中止」confusing on OLED. Stop icon +「中止中」is a **POC revision**, not a USER-confirmed or Core-adopted state projection. Authoritative SM state remains unchanged. |
| SCN-08 ERROR | USER chose static warning triangle +「錯誤」and sanitized Main category/summary in separate error color; clear at actual IDLE. | Final OLED readability and product fit still open. |
| Auxiliary information | Volume, connection and capability need a display policy. A StatusBar auxiliary position is a POC proposal. | Priority, width, valid sources and update timing open. Runtime volume control and OSD were not adopted. |

The runner's white input / pale-green reply, Snowboard text logo, preview periods and optional Speak typewriter are comparison values. They are not selected product colors, assets, pacing or acceptance criteria.

## Evidence and limits

The [review summary](../../poc_display/evidence/m7/M7-REVIEW-SUMMARY-2026-10-09.md) records 12 workstation behavioral/mock checks passed, Python/document checks passed, mock playback of 14/14 fixtures, first physical OLED pass of 14/14 fixtures, terminal-control exercise, and revised same-bytes OLED pass of 14/14 fixtures with 42 successful shows, final black intent/show, stop and owner checks passed. The target was Raspberry Pi 5 Model B Rev 1.1, aarch64, with the retained physical 128×128 SSD1351 OLED; Pi Python 3.13.5, Pillow 11.1.0 and kernel `6.12.47+rpt-rpi-2712`. Workstation sketch/review details and repeat commands are at the artifact locators above.

In the revised pass, synchronous HAL `show()` wall time across 42 calls was **65.887–66.002 ms** with a 2-second scene dwell and 10 fps ceiling. This includes panel command/native/SPI call costs; effective SPI rate and optical latency were not measured. The USER's first-pass observations were confusing interrupt wording and weak reply-color distinction. Revised frames were presented successfully, but final human readability, flicker, smoothness and theme-color acceptance were not recorded. The runner's Pi playback is **not** Core Presenter/Arbiter integration or representative product-load verification. No CPU, memory, frame budget, asset budget, OLED lifetime or burn-in result can be inferred.

## Focused Core contract questions

These are adoption questions, not architecture changes made by this return. Keep the product path `DisplayHint → RenderModel → Renderer → DisplayArbiter → DisplayDevice`, with Presenter, StatusBar and bounded lifecycle fullscreen clients as owners; preserve synchronous arbiter calls, atomic presentation, Normal backing state, stable fullscreen owner, `finally` release and non-blocking Display failure.

| Proposed UX need | Current Core contract | Smallest unresolved question for M7 Design |
| --- | --- | --- |
| Multi-source PERCEPTION icons and「感知中」 | `display_spec.md` §§3.3/4.1: `status.state {state}` projects「接收中」from `StateChanged.new`; Ch 8 has a `state` slot, while Perception results update Main. | Which validated per-turn active `listen/read/look` set can StatusBar observe, and should Core adopt the alternate label and icon projection without inventing a state? |
| Tool versus Speak StatusBar; accepted interrupt feedback | `display_spec.md` §§3.3/4.1: ACTION projects「回應中」; Tool/Speak and interrupt only replace Main. Ch 8 `status.state` contains only the six state values. | What authoritative action phase/kind and accepted-interrupt signal may project alternate label/icon while SM remains ACTION, and when does that projection end? |
| Input versus reply Main colors | Ch 8 `main.text` carries only `text`; `display_spec.md` §2.1 has one general foreground plus error color. | Which validated content-role field should Presenter pass so Renderer chooses input/reply color without guessing from text, while preserving privacy/freshness and one Main value? |
| WAKE/THINK/text effects and boot/shutdown motion | `display_spec.md` §4.3 bounds fullscreen animation and Blank fallback; Ch 8 uses synchronous Arbiter and stable fullscreen owner. No normal-state animation/task contract is selected. | Which owner schedules/cancels each retained effect on newer state/content, interrupt, failure and shutdown; which effects merit an explicit bounded template or client? |
| IDLE delayed blank and recovery | `display_spec.md` SCN-STATE keeps IDLE in Normal; `fullscreen.blank` is a fullscreen owner for lifecycle. Ch 8 rejects competing fullscreen owners and restores latest backing Normal on release. | How does an idle-protection owner blank after a chosen delay and release on a valid wake/update without blocking boot/shutdown or showing stale content? |
| Auxiliary volume/connection/capability | Ch 8 lists `volume`, `connection`, `capability` slots; volume is startup-static in the current product, capability is a startup snapshot. `display_spec.md` has no adopted compact visual policy. | Which available value and priority fit the 20 px StatusBar without obscuring state, and when is omission safer than an ambiguous icon? |

## Core continuation

- **M7 Design:** select the useful STYLE/Theme/scene directions, resolve the contract questions and visual/auxiliary priority above, set offline asset/license and OLED protection policies, then revise `display_spec.md` and implementation design. Keep excluded Progress, OSD, touch, LED, preemption, raw model output and history excluded unless Core separately decides otherwise.
- **Test Spec:** define focused checks for text legibility and freshness, source/role projection, cancellation/timeout/Blank fallback, physical flicker and cleanup, and resource cost under representative load. Separate automatic facts from human panel judgment.
- **Developer:** implement only adopted behavior through Core's owners, Renderer and Arbiter; treat the review runner as a reference tool, not production code by default.
- **Verify:** run applicable workstation and same-bytes Pi/OLED checks under representative product load, record panel judgment and measured resource/SPI costs, and verify ownership/failure cleanup before product acceptance.

The original POC plan stops here: **M7D1 incomplete; M7D2–M7D6 uncompleted** as full discovery stages. This partial delivery does not add a POC gate or sign-off, and Core need not wait for the original ten-item package.
