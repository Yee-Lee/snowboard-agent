# Current design status

- Updated: 2026-11-30
- Owner: Designer
- Scope: BETA Developer 工作包準備
- State: BETA Test Spec 已完成六個設計情境。MQTT 指令的預設 port 已統一，啟動量測已要求在共同時間軸上核對暖機完成、Vision READY 與 App 開放按鈕輸入。Developer 接手估點與工作包準備。[BETA Test Spec](../test_spec/test_spec_BETA.md#2-pi-驗收) · [現行交接](current.md)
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
