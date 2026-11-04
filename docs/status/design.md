# Current design status

- Updated: 2026-11-04
- Owner: Designer
- Scope: M7 Display UX 完整化
- State: **Design in progress**。M6 已 Accepted，M7 設計入口已開；正式 `display_spec.md` 修訂、M7 實作設計與 Tester 的 M7 test spec 尚未完成。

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

## 當前設計工作

1. 以現行 [`display_spec.md`](../display_spec.md) 與 Display ownership 契約核對 POC 草稿，只保留有可說明產品價值、實作路徑與失敗風險的內容；不複製 POC 的 D1–D6 行政階段。
2. 先解決 StatusBar 狹窄空間內的 state／volume／connection／capability 優先順序、內容角色的權威來源、PERCEPTION 多來源圖示資料、interrupt 投影，以及 IDLE blank 的喚回與 ownership。缺少可靠來源時不顯示推測資訊。
3. 對保留的動態明定觸發、取消、時間上限與 fallback；只針對可讀性、閃爍、資源成本與 cleanup 的實際風險安排 Pi／OLED 觀察。普通畫面與動畫的 production 路徑須落在既有 `DisplayHint → RenderModel → Renderer → DisplayArbiter → DisplayDevice`。
4. 修訂正式 Display 規格、實作設計與 M7 工作包後交 Tester 編寫直接對應風險的 Test Spec，再進 Developer 與 Pi Verify。

M6 完成時的設計狀態保存在 [`archive/M6/design.md`](archive/M6/design.md)。
