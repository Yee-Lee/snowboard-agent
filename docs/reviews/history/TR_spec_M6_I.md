---
requestor: "Designer"
owner: "Tester"
status: "Resolved"
severity: "Blocking"
target: "docs/test_spec/test_spec_M6.md"
---

# TR_spec_M6_I — M6 Look Test Spec 覆蓋核對

日期：2026-11-01。Designer 依 [M6 §1–§2、§5](../../milestones/M6.md)、
[model_spec.md §7](../../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31) 與
[ch_m5_tool §4](../../implement/ch_m5_tool.md#4-look-投影與原問題接續) 核對
`test_spec_M6.md`。Test ID 切分、§1.2 排除邊界與 §2 參數表可保留；**本單所有項目（B 與 A）
都附可直接套用的修正，Tester 一次修完即可，不需再回 Designer 取得設計輸入。**

## 0. 本輪已固定的設計輸入（Tester 直接引用，不再待決）

| # | 決定 | 寫入位置 |
| :--- | :--- | :--- |
| D-a | 產品配置維持 `perception.look.required=false`。Vision startup 失敗（載入、類別表核對、warm-up 或 30 秒逾時）→ `capability_of("look") is False`，App 以其餘能力 READY；之後不因 Look 觸發重新載入。 | model_spec.md §7 Model loading |
| D-b | 取消／timeout／中斷確認回收子程序後，adapter 立即在背景重建並做同一單次 warm-up（不取 Camera、不產生 facts）；下一次 Look 若重建未完成則等待，等待計入 5 秒 Look timeout，逾時走既定重試語音；重建失敗走既有 `ComponentSystemFault`／recovery。 | model_spec.md §7 Shutdown |
| D-c | Look 輪除 constrained schema 外，semantic validator 對 `source="look"` 也只接受 `speak`；`end`／`look`／`tool` 走既有 invalid semantic 路徑（R2 或 E1），不自動重試。 | M6 §2.2.1 |

已核對的現行程式事實（供撰寫斷言，不需 Tester 重查）：

- Optional worker start 失敗 → capability false：[`ResourceManager`](../../../src/sbd/core/resource_manager/manager.py#L263-L269)。
  listen 輪 schema 的 intent enum 為 profile 靜態值（[`m5_profile.py`](../../../src/sbd/cognition/litert_lm/m5_profile.py#L21)），
  不隨 capability 改變；capability false 時由 validator 拒絕 `look`（[`semantic.py`](../../../src/sbd/cognition/semantic.py#L119-L120)）。
- Look capture／inference error、timeout 的重試語音由 [`StateManager._m5_look_failure_response`](../../../src/sbd/core/state_manager/manager.py#L986-L1000)
  產生，不呼叫 Reasoner；`outcome="R1"` 只存在於 Reasoner 的投影失敗路徑。
- `intent="look"` 帶非空 `text` 在 validator 屬 invalid（`not spoken` 條件），不是「丟棄 text」。
- POC 私有資料：`tests/fixtures/m6_yolo/visual_truth.json`（人工標記）、
  `runs/pi-20261031/m6-12-predict-26s.json`（Pi YOLO26s 逐張輸出）、`warmup-private.json`。

## 1. Blocking findings

### B1 — Vision startup 失敗判定與 D-a 矛盾（V4-01 步驟 2、V1-01 步驟 1）

- **實際**：V4-01 寫「`vision.start()` 拋錯使 Resource Manager startup 失敗，不進入 READY」；
  V1-01 把「class ID 超出 0..79／與 `model.names` 不一致」列為逐張影像 `AdapterError`。
- **影響**：照文實作會讓 Vision 失敗拖垮整個 App，或類別表錯誤延到每次 Look 才發現。
- **修正**：
  - V4-01 步驟 2 最後一項改為：
    > 以可控 backend 分別注入：(a) 權重載入失敗、(b) 類別表與 `model.names` 不一致、
    > (c) warm-up 超過 startup timeout（測試以 config 將該 kind 的 startup timeout 縮短，
    > 不改產品值）。三者皆判定：`backend.perception.look.vision` 未 READY、
    > `capability_of("look") is False`、App 仍完成 READY 且 `listen`／`speak` 可用；之後即使
    > 模型輸出 `intent="look"` 也被 validator 拒絕，`camera.capture()` 與 Vision 載入呼叫次數為 0。
  - V1-01 步驟 1 刪除「超出 `0..79` 或與模型 `names` 不一致的 class ID」子項。
- **最低驗收**：上述 (a)(b)(c) 與判定出現在 V4-01；V1-01 不再含 class ID 子項。
- **已改**：`M6-V4-01` 步驟 2、`M6-V1-01` 步驟 1（並同步更新 §1.1、§2、§3 摘要）。

### B2 — 取消後重建政策未測，lazy reload 會假綠燈（V4-01 步驟 3、V4-02 步驟 3）

- **實際**：只寫「之後可重新啟動或再次執行 `describe()`」及「中斷後可正常完成新一輪」。
- **影響**：在下一個 Look 才同步重載＋warm-up 的實作也會 PASS。
- **修正**：
  - V4-01 步驟 3 追加（可控 child，例：測試用 stub child 可阻塞或忽略 TERM，沿用產品
    adapter 的程序管理）：
    > 回收完成後，不需新的 `describe()` 即開始重建；重建期間 warm-up 次數恰為 1、
    > `camera.capture()` 次數 0、無 `PerceptionResult`。重建未完成時呼叫 `Look.perceive`
    > 會等待，若超過 5.0s 則發布 `status="timeout"` 並播重試語音；重建失敗 → 發布
    > `ComponentSystemFault`，不回 `status="ok"`。重建完成後的 `describe()` 不再 warm-up。
  - V4-02 步驟 3 改為：
    > 在 YOLO 推論中按鈕中斷；確認無遲到回答、舊 child 已回收（無殘留程序）。記錄
    > 「回收完成 → 重建 READY」wall-clock（private log 時間點）。於重建 READY 後重新提問觸發
    > Look，判定正常完成且 `capture+describe+facts <= 5.0s`、回答符合本次 facts。
- **最低驗收**：兩測項包含上述斷言與量測項。
- **已改**：`M6-V4-01` 步驟 3、`M6-V4-02` 步驟 3（並同步更新 §2、§3）。

### B3 — 失敗分流歸屬錯誤（V3-01 步驟 3）

- **實際**：「Reasoner … 固定輸出 `speak(...)`（`outcome="R1"`）」。
- **影響**：照現文必然失敗，或迫使改動已驗收的 M5 失敗路徑。
- **修正**：判定改為：
  > (a)(b)(c) 三種情況：Reasoner 呼叫次數、`llm.measure`／`llm.generate` 呼叫次數皆增加 0；
  > SM 發出 `speak("這次無法取得影像，請再試一次。")`、`post_action_route="KEEP_NEXT"`、
  > `next_perceptions=("listen",)`；(c) 另確認 `vision.abort()` 被呼叫 1 次。
  刪除 `outcome="R1"`。「不送舊 facts」由「LLM 呼叫增加 0」直接證明，不另設斷言。
- **最低驗收**：步驟 3 為上述文字。
- **已改**：`M6-V3-01` 步驟 3。

### B4 — 真模型與真相機判定不確定（V1-02 步驟 3、V1-03 步驟 3）

- **實際**：V1-02「合理的 `count` 與 `positions`」；V1-03 場景 B「與實景 A 不同」。
- **影響**：錯類別、錯數量或推論雜訊造成的任意差異都會 PASS。
- **修正**：
  - V1-02 前置與判定改為：
    > 從 `tests/fixtures/m6_yolo/` 選 1 張 Pi 實拍照片，條件：`m6-12-predict-26s.json` 中入選框
    > confidence 與 0.50／0.75 皆差 ≥0.05、框中心 x 與 1/3、2/3 皆差 ≥0.05，且與
    > `visual_truth.json` 一致。測試前在 private 記錄該照片的預期 facts 字串；工作站與 Pi
    > 的 `VisionResult.text` 皆須**完全等於**預期字串。公開只記 boolean。
  - V1-03 前置與判定改為：
    > 單色素面背景、只放 1 個目標物件（例：杯子）。場景 A 置於畫面左側、場景 B 移至右側，
    > 預期分別為該物件條目 `positions="畫面左側1個"` 與 `"畫面右側1個"`。PASS：兩次結果中目標
    > 物件條目的 `name`／`count`／`positions` 等於預期，B 不含 `畫面左側`。其他偶發條目不影響判定，
    > 但若目標物件被擠出前三框則該次無效重做。
- **最低驗收**：兩測項有事前固定的預期值與完全符合判定。
- **已改**：`M6-V1-02` 前置條件與步驟 3、`M6-V1-03` 前置條件與步驟 1–3。

### B5 — 「回答跟著本次影像改變」未覆蓋（M6 §2.4、§5.2、§5.4 V1）

- **實際**：V1-03 只驗 facts；V2-02 場景 1 只有單一場景。
- **影響**：Gemma 在同一 Conversation 沿用前輪觀察回答（M6 主要風險）不會被發現。
- **修正**：V2-02 場景 1 改為：
  > 同一 Session 連續兩次語音 Look，佈置同 V1-03 的 A→B。兩次都問「杯子在哪裡？」。
  > PASS：第一次回答說畫面左側；第二次回答說畫面右側、不說左側；兩次都先播「我看一下。」、
  > 不需新語音即回答、播畢回 `listen`。另以 1 個杯子＋1 本書的場景問「前面有什麼？」，
  > 回答的物件名稱與數量符合該次 facts。
- **最低驗收**：V2-02 判定含 A→B 連續回答。
- **已改**：`M6-V2-02` 步驟 1（場景 1）。

### B6 — 次要信心措辭情境無法確定執行（V2-02 場景 2）

- **實際**：「以實景或受控真實推論觸發」，未說如何確保出現 `certainty="不確定"`，也未定未觸發時的判定。
- **修正**：
  > 前置：operator 以 V1-03 相同路徑對候選實景（例：部分遮擋或遠距物件）取像，確認 facts 含
  > `certainty="不確定"` 條目後，不移動場景即語音提問。Private 記錄該 Look 的 facts；若該次
  > facts 不含 `不確定`，記為無效並重做，不得判 PASS。PASS：回答提到該物件時帶「可能」或
  > 同等不確定語氣，不以確定句陳述。全部 V2／V3 實機輪次中，凡 facts 含 `不確定` 的回答都適用此判定。
- **最低驗收**：前置確認、無效重做規則與判定寫入步驟。
- **已改**：`M6-V2-02` 步驟 2（場景 2）。

### B7 — Pi 錯誤注入方式未定義（V3-02 步驟 2）

- **實際**：「受控設定／fault hook 觸發一次 capture/describe error 或 5 秒 timeout」。
- **影響**：Developer 不知道要做什麼；改產品 config 或在 `src/` 加 hook 就不是驗待提交產品 bytes。
- **修正**：
  > 使用 `tests/` 下的 test-only 啟動入口：以產品 composition 與產品 config 啟動，只把真實 Vision
  > adapter 包一層，於第 2 次 `describe()` 拋 `AdapterError` 一次；`src/` 與產品 config 不新增
  > fault 開關。步驟：先完成 1 次成功語音 Look，再提問觸發第 2 次。PASS：播「我看一下。」後
  > 播「這次無法取得影像，請再試一次。」，不播上一輪物件，回 `listen`；再提問第 3 次 Look 正常回答。
  > Pi 只做此一種注入；timeout 由 V4-01（Pi 上執行）覆蓋，真 child 中斷由 V4-02 步驟 3 覆蓋。
- **最低驗收**：V3-02 步驟 2 為上述內容。
- **已改**：`M6-V3-02` 步驟 2。

### B8 — V2-01 Turn 1 斷言與現行 validator 矛盾（V2-01 步驟 3）

- **實際**：「模型回 `intent="look"`（即使帶非空 `text` 亦被丟棄，不發 `SAFE_TEXT`）」。
- **證據**：[`validate_tool_semantic`](../../../src/sbd/cognition/semantic.py#L119-L120) 對帶 `text` 的
  `look` 判 invalid → R2，不是丟棄 text。
- **影響**：照文會迫使 Developer 改動 M5 已驗收行為。此情境非 M6 delta。
- **修正**：Turn 1 改為「模型回 `intent="look"`、`text=""`」，刪除括號內容。
- **最低驗收**：V2-01 不再含「丟棄非空 text」。
- **已改**：`M6-V2-01` 步驟 3。

### B9 — D-c 的受影響回歸未列（V2-01 步驟 2）

- **實際**：只驗 schema enum，未驗 validator，也未列需更新的既有測試。
- **影響**：現行 [`tests/test_m5t_payload.py`](../../../tests/test_m5t_payload.py#L24) 斷言
  `envelope("end")` 在 `look` 來源合法；不列出會讓新舊測試互相矛盾。
- **修正**：V2-01 步驟 2 追加：
  > Look 輪模型若仍輸出 `end`／`look`／`tool`，validator 判 invalid，走既有 R2（terminal 可證且
  > Engine 可用）或 E1，不派發、不重試。受影響回歸：`tests/test_m5t_payload.py` 中
  > `(envelope("end"), "look")` 由合法改為不合法案例。
- **最低驗收**：步驟 2 含 validator 斷言與受影響回歸清單。
- **已改**：`M6-V2-01` 步驟 2（並同步更新 §2、§3）。

## 2. Advisory（同樣請一次套用）

- **A1** V3-01 步驟 2：最多三個實體時 512 上限實務上不觸發；保留「縮小 limit 的 formatter 單元
  測試」，刪除 `ToolInputTooLarge`／R1 那句（M5 已驗收路徑）。
  - **已改**：`M6-V3-01` 步驟 2。
- **A2** V2-02 步驟 4 改為「正常情境的 Look 輪無 R2／E1；各輪 admission 數值只記 private」。
  首輪 `runtime_prefill_tokens <= 128` 只適用新 Conversation 首個 listen，Look 輪不適用。
  - **已改**：`M6-V2-02` 步驟 4。
- **A3** V4-02 步驟 2 刪除「無未受控記憶體洩漏」；保留量測記錄，判定為「無 OOM kill、
  `get_throttled` 無導致失敗的節流、正常輪次無 timeout」。
  - **已改**：`M6-V4-02` 步驟 2。
- **A4** V1-01 步驟 4 改為直接測區域判定 helper：`center_x` 取 `math.nextafter(1/3, 0)`→左、
  `1/3`→中、`math.nextafter(2/3, 0)`→中、`2/3`→右；跨區組合沿用原文。避免 `0.333`／`0.666`
  的浮點語意不清。
  - **已改**：`M6-V1-01` 步驟 4。
- **A5** V4-01 步驟 1：「`model_path`／`runtime_python`」改為「真實 YOLO driver 缺必要路徑即
  config validation 或 startup 拒絕」（欄位名由 Developer 決定）；並註明 `perception.timeout_seconds.look`
  現行預設 3.0，產品配置須為 5.0。
  - **已改**：`M6-V4-01` 步驟 1。
- **A6** 修正 V3-01 步驟 2 的 `` ` Look` `` 筆誤；修訂完成後 spec Status 改為
  `TEST SPEC READY`，§5 維持 PENDING。
  - **已改**：`M6-V3-01` 步驟 2、文首 Status（`TEST SPEC READY`）與 §5（`PENDING`）。

## 3. 回覆方式

Tester 依上列修正一次改完 `test_spec_M6.md`，在本單每個 B／A 下加一行「已改：Test ID／步驟」並把
status 改為 `Revised`。Designer 只核對 B1–B9 是否落實與直接影響的 Test ID，不新增項目；通過後
改 `Resolved`、移至 `history/`，並開啟 Developer entry。

## 4. Designer 複核結論（2026-11-01）

逐項核對 [`test_spec_M6.md`](../../test_spec/test_spec_M6.md)：B1–B9 與 A1–A6 均已完整落實至對應
Test ID（`M6-V1-01`–`M6-V4-02`）及 §1–§3 摘要，與 [M6 §1–§2、§5](../../milestones/M6.md)、
[model_spec.md §7](../../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31) 及現行
`ResourceManager`／`StateManager`／`validate_tool_semantic` 契約一致，無新引入矛盾或額外門檻。
本單結案（`Resolved`）並移入 `history/`，開啟 M6 Developer entry。
