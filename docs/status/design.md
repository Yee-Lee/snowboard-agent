# Current design status

- Updated: 2026-12-08
- Owner: Designer
- Scope: **Beta-ext Voice R1**（BETA Accepted 基礎上的可選音色增量；Deploy 由另一條線討論）
- State: **Beta-ext Voice R1 Accepted（B+C，2026-12-07）**。已接收 [Verify PASS §5.5](../test_spec/test_spec_BETA.md#55-bc-verify--pass2026-12-07)：工作站與 Pi 受影響自動測試各 99 passed、B+C 主輪完成、缺件 exit 2 與同一候選原聲復原出聲／exit 0。既有原聲仍為預設，R1 明確選用。
- USER 選定：B 清晰度 EQ＋C 降音量，固定 R1 EQ 與既有播放音量 35% 的分工見 [BETA §6.1.3](../milestones/BETA.md#613-合成與中斷邊界)。保留回音感及 R1 已知品質限制，不宣稱去混響。Deploy 由另一條線處理。
- 收尾：Pi 候選 `~/voice-r1-core-dev-20261207.jg8YoceR/bc1`，原始結果在 `verification/`；App 與臨時 MQTT fixture 已停止；USER 已指示本輪完成提交後關閉 Pi。產品 current 與 Deploy 設定不在本次變更範圍。
- BETA 基礎：維持 **BETA Accepted**；[BETA §5.3](../milestones/BETA.md#53-evidence-indexbeta-accepted--2026-12-06) 與 [正式 BETA 結果](../test_spec/test_spec_BETA.md#41-beta-verify--pass2026-12-06) 不變。以下 Boot／Shutdown 與 M7 內容僅為已完成基礎定位。

## Deploy 分線設計

- 狀態（2026-12-08）：設計複審已 `Resolved`，測試規格已覆蓋已確認的設計。 [複審結論](../reviews/history/IR_review_DEPLOY_I.md#reviewer-複審結論2026-12-08) · [Deploy Test Spec](../test_spec/test_spec_DEPLOY.md)
- 設計入口：[Deploy — Management service](../implement/deploy_management.md)。涵蓋 systemd 常駐管理、獨立開機 start、OLED 時鐘／錯誤、兩次 retry／5 秒間隔、command 與硬體交接。
- 本線已交 Developer。 [現行交接](current.md#deploy-分線)

## Boot v2.0 與 Shutdown v2.0 交付定位（給 Tester 與 Developer）

| 動畫 | 正式離線素材路徑（已寫入 repo） | 幀數／區段與時間 | 關鍵規格與接線重點 |
| :--- | :--- | :--- | :--- |
| **Boot v2.0**（`v2b_slim`） | `src/sbd/core/display/assets/animations/m7/boot/frame_00.png`..`frame_77.png` 與 [motion.txt](../../src/sbd/core/display/assets/animations/m7/boot/motion.txt) | **78 幀**：Intro `0..29`（30×95 ms = `2850 ms`）＋無縫 Loop `30..77`（48×110 ms = `5280 ms`／輪；首輪 `8130 ms`） | `CORE` display ready 後以 `app.lifecycle.boot` 非阻塞啟動（`hold_until_ready=True`）；`frame_00..17` 3D 流星穿越 → `frame_18..29` Snowboard 3D 飛出收平落地 → `frame_30..77` 水平滑行／Tail Manual／360° Kickflip／煞車噴雪無縫循環（`frame_77 → frame_30`）；單調時鐘選幀略過過期幀；Observer 建妥待命 Normal model 後 `stop_boot()` 立即收斂並單次 atomic flush 切待命（絕不延後 App ready／按鈕 `arm()`）；失敗／取消必在 `finally` 釋放 owner；任一待播幀缺件切 `fullscreen.blank`（`hold_until_ready=True` 下維持 Blank 至就緒或取消）；`NullDisplay`／降級不忙等。 |
| **Shutdown v2.0** | `src/sbd/core/display/assets/animations/m7/shutdown/frame_00.png`..`frame_27.png` 與 [motion.txt](../../src/sbd/core/display/assets/animations/m7/shutdown/motion.txt) | **28 幀**：`0..24` 各 95 ms、`25..26` 各 110 ms、`27` 205 ms 純黑 `#000000`（總長 `2800 ms`，仍在 3.0 s 上限內） | `app.lifecycle.shutdown` bounded best effort：`frame_00..05` 纖薄 3D 雪板左側滑入 → `frame_06..12` Ollie 落入板袋 → `frame_13..17` 闔袋拉鍊閃光與拉繩繃直 → `frame_18..24` 向左拖離 → `frame_25..27` 淡出至純黑；不為播完延後 reverse-stop，任何取消／缺件／結束回 `fullscreen.blank`。 |

- **Developer 實作與測試對齊點**（不新增 template、不改 Arbiter API、不引入跨 owner preemption）：
  1. `src/sbd/core/display/renderer.py`：更新 `M7_FULLSCREEN_ANIMATION_COUNTS` 為 `{"boot": 78, "shutdown": 28}`（與資產實際幀數一致）。
  2. `src/sbd/core/display/lifecycle.py`：依兩份 `motion.txt` 更新 `BOOT_FRAME_DURATIONS_MS`（78 幀）、`BOOT_LOOP_START_INDEX = 30` 與 `SHUTDOWN_FRAME_DURATIONS_MS`（28 幀）；取代原第 12／13 幀 title 閃動，改為 Intro（`0..29`）後進入單調時鐘無縫 Loop（`30..77`，取模選幀略過過期幀），並補齊缺件維持 Blank（`hold_until_ready=True`）與 `NullDisplay`／降級不忙等行為。
  3. `tests/milestones/test_m7_display_ux.py`：對齊資產幀數（78／28）、`fullscreen.animation` 合法／越界索引、Boot Intro→Loop 接縫、提早／延後就緒即時切待命、失敗／取消／缺件 Blank 與 Shutdown 28 幀收尾回歸。
- **保留範圍**：既有 BETA 打字機修訂、ALSA 溢位修正、啟動量測與其他已完成 BETA 結果維持不變；纜車偶發卡幀暫忽略；Deploy 留待 BETA 後另議；GIF 預覽僅置於 `~/utm/{boot_v2_preview,shutdown_v2_preview}/`，不進 Git 或 runtime 素材。[Developer feedback](development.md#給-designer-的-feedback開頭動畫修訂)
- **交 Tester 更新邊界**：只針對 `test_spec_BETA.md` 中直接受影響的 `BETA-T-003`（不延後就緒時間／三事件順序不變）與 `BETA-T-004`（OLED 開機 3D 流星→Snowboard 飛出→無縫水平雪山循環→自然切入待命、關機左側滑入 Ollie 收袋拖走至全黑，及失敗／取消／缺件邊界回歸）補齊判定條件；不重開已 Accepted M7 證據，也不擴張無關矩陣。
- MQTT: 使用 Pi 本機 broker 與專案測試 peer，驗證一次派發、離線對話及重連後通知。[MQTT 驗收邊界](../milestones/BETA.md#41-mqtt-本機驗收邊界)
- Startup readiness: 延用準備期間的 YOLO 暖機，先量測再依整體等待決定是否調整。[BETA 啟動量測](../milestones/BETA.md#12-固定化要求)

## M7 Display UX 驗收與設計判定

- State: **M7 Accepted**。Designer 已接收修正版驗收結果，涵蓋過期回合中斷修正、Pi 5 同內容自動測試、SSD1351 整合及 USER 視覺判讀。USER 選定的 **WAKE Gondola `v2.0`（12 幀 / 996 ms）** 與 **12 px Regular / 16 px 行高 / 最多 6 行** 對話排版已在實機確認。[正式 Verify 結果](../test_spec/test_spec_M7.md#42-修正版-verify--pass)

## 已有輸入

- [M7 §9](../milestones/M7.md) 要求正式 StatusBar／Main／Fullscreen、圖示與動畫、OLED 保護、離線資產及實體面板驗證；Progress 等排除項維持原範圍。
- Display POC 的 partial return 已提交於 `978d268fe0f068b4fcb674ded1776d5d305f881b`，文件為 Display repo `docs/pm_handoff/DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001.md`；原 M7 內容來源為 `4353fbc` 與 `744a4ad`。交付定位九類場景與 22 張靜態草圖、離線 theme review 工具、14 個合成 review 畫面，以及 Pi／SSD1351 首輪播放紀錄。
- POC 記錄的 USER 方向包括工具型介面、圖示加文字、思考沙漏翻轉、喚醒圖示呼吸、輸入與回覆區分顏色、待機後 blank、簡單開關機標誌。這些是 M7 設計輸入；具體視覺值、觸發、來源與失敗路徑仍須在 Core 權威中固定。
- POC 已停止原 discovery：M7D1 未完成，M7D2–M7D6 未執行。partial return 是現有成果交接，不是原十項完整包，也不是 Core runtime 整合或 M7 產品驗收；M7 不以完成該委外流程為前置 gate。

## Partial return 採用判定

| 範圍 | Core 判定與理由 |
| :--- | :--- |
| 九類場景、USER 在 POC 確認的工具型方向與畫面語意 | **納入 M7 設計輸入**。用來逐項檢查狀態辨識、當前內容、錯誤、打斷與開關機；九類場景不是九個新的 SM state。現行 `display_spec.md` 的 State/Main/Fullscreen、隱私與失敗行為仍是權威，POC 的 `STYLE-01`／`STYLE-02` 皆尚未選為正式 profile。 |
| 靜態草圖、暫定 logo／白與淡綠配色、動畫節奏、逐字揭露 | **保留為比較材料**。第二批草圖沒有完成 USER 視覺判讀，部分圖仍是已被取代的方案；暫定色值、logo、週期與 typewriter 沒有正式採用。只在解決可讀性或內容辨識風險時保留必要效果。 |
| Theme review runner、合成場景與測試 | **可作離線設計 review 工具**。其程式與素材不直接移入 Core production；production 必須按現行 Renderer／Arbiter ownership、合法內容與失敗路徑另行設計。 |
| Pi／OLED review 結果 | **接收為有限觀察**。42 次 `show()` 為 65.887–66.002 ms，並有原型畫面播放與 cleanup 紀錄；這不是代表性 Audio／LLM 負載、Core 整合、最終人眼可讀性／閃爍判定或 OLED 壽命證據。 |
| PERCEPTION 來源圖示、Tool／Speak／interrupt StatusBar、內容角色色彩、IDLE blank、動畫 | **條件式設計項**。先確認可靠資料來源、合法投影與 owner／取消／fallback；若現行 `status.state {state}`、`main.text {text}` 或 fullscreen 規則無法表達，修訂相應 Core 契約後才納入正式 profile，不以 prototype 行為推定已支援。 |

## 交 Tester 的設計邊界

1. 產品行為讀 [`display_spec.md` §7](../display_spec.md#7-m7-選定的-display-ux)；M3–M6 的舊 baseline 保留作已 Accepted 行為，不拿舊 `main.text`／`接收中`／`回應中` 覆蓋 M7 選定狀態。
2. Display hint schema 與 owner 接線讀 [`ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)；Presenter 必須使用具 freshness 的權威資料，不以 raw Event Bus 或 SM 私有欄位猜測。
3. 優先驗證實際會傷害產品的風險：錯誤或過期內容曝光、interrupt／ERROR／Fullscreen 後逐字 task 或動畫殘留、idle blank 喚回、shutdown 不全黑，以及實機小圖和更新閃爍。未選的 D01–D11 比較稿與 SI-02 舊動態圖示不進 M7 產品測項。

M6 完成時的設計狀態保存在 [`archive/M6/design.md`](archive/M6/design.md)。
