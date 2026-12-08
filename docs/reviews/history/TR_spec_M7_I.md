---
requestor: Reviewer
owner: Tester
status: Resolved
---

# TR_spec_M7_I — M7 實機視覺驗收刺激不足

## 範圍與價值判斷

審查 `docs/test_spec/test_spec_M7.md` 的 `M7-T05`，對照 `docs/display_spec.md` §7.2、§7.5 與 `docs/milestones/M7.md` §9.4。實機判讀 12×12 小圖與深色背景能力停用辨識，是已核准的產品風險。現有步驟不足以展示所有宣稱判讀的畫面，可能讓未看見的狀態取得 `PASS`；補齊少量實機展示即可消除此假綠燈風險，不需重跑完整對話流程或增加簽核。

## F1 — Blocking：`HV-01/02` 缺少實機展示條件

- **依據**：`display_spec.md` §7.2 固定 `SI-01..SI-10` 與黑、深綠、深黃背景的能力啟用／停用樣式；§7.5 與 `M7.md` §9.4 要求在 Pi／SSD1351 上真人判讀小圖及深色停用能力。
- **位置與可重現證據**：`test_spec_M7.md` `M7-T05` 步驟 2 的實機流程列出 `LISTEN／LOOK／THINK` 等活動，沒有 `READ`；同節 `HV-01` 卻要求判讀全部 `SI-01..SI-10`。`HV-02` 要求在三種背景判讀三個能力圖示的啟用與停用狀態，但步驟沒有安排實機展示這些組合。`M7-T01` 的 portable 色票檢查不能替代 OLED 真人辨識。
- **預期／實際與影響**：預期測試者看過每個要求的實體畫面才記錄 `HV-01/02 PASS`；現行步驟可在未展示 `SI-04` 或某些能力狀態時仍填 `PASS`，留下小圖難辨與深色停用對比不足的假綠燈。
- **首選修正**：在 `M7-T05` 步驟 2 加入 `READ`／`SI-04`，並加入簡短的 OLED 展示段：透過真實 `Oled128Renderer → DisplayArbiter → SSD1351`，在黑、深綠、深黃背景各顯示工具／語音／視覺全啟用與全停用畫面。可用兩組 startup snapshot 或測試專用固定 hint 展示；不得在同一產品 session 中把 startup capability 當成動態健康狀態。把展示條件明寫在 `HV-01/02` 的 PASS 判定旁。
- **可直接採用的修訂文字**：`實機流程另展示 READ（SI-04）；真人判讀前，以真實 Renderer／Arbiter／SPI 在黑、深綠、深黃三種 StatusBar 背景各展示三個能力圖示全啟用及全停用畫面。只有測試者實際看過 SI-01..SI-10 與上述六個能力畫面，才可記錄 HV-01／HV-02 PASS。`
- **最低驗收**：修訂後的步驟能讓測試者在 OLED 上看見 `SI-04` 與上述六個能力畫面；`HV-01/02` 的 PASS 條件明確依賴這些實際判讀。無需為此增加第二次完整流程或新行政證據。
- **Disposition**：Resolved。`test_spec_M7.md` `M7-T05` 已補 `READ／SI-04`、六個實機能力畫面與 `HV-01/02 PASS` 的實際判讀前提；符合本 finding 的最低驗收。

## Tester 回覆

- **F1 修訂完成**（見 [`docs/test_spec/test_spec_M7.md` `M7-T05`](../test_spec/test_spec_M7.md#L137-L142)）：
  1. 在 `M7-T05` 步驟 2 的實機閉環補入 `READ`（`SI-04`），確保 `SI-01..SI-10` 十個左側圖示皆於實體 OLED 展示。
  2. 在真人判讀前新增簡短實機能力展示段：透過真實 `Oled128Renderer → DisplayArbiter → SSD1351` SPI（使用兩組 startup snapshot 或測試專用固定 `status.activity` hint，不在單一產品 session 內將 startup capability 當成動態健康狀態變動），於黑、深綠（`#14563E`）、深黃（`#8B671F`）三種 StatusBar 背景各展示工具／語音／視覺全啟用與全停用共六個畫面，不重跑第二次完整對話流程、不新增行政證據。
  3. 於 `HV-01`／`HV-02` PASS 判定條件旁明訂：只有測試者於實體 OLED 實際看過全部 `SI-01..SI-10` 與上述六個能力畫面，才可記錄 `HV-01`／`HV-02` `PASS`。

## Next owner

Developer 依 M7 Test Spec 接續實作；Designer 依既有權責更新 `docs/status/current.md` 路由。
