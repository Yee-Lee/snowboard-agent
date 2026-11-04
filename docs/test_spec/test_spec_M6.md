# M6 Look Test Specification (V1–V4)

- **Milestone**: M6 — Vision／Look（Camera + YOLO26s 產品路徑）
- **Status**: **TEST SPEC READY**
- **Owner**: Tester
- **Authority Inputs**:
  - [`docs/milestones/M6.md` §1–§2、§5](../milestones/M6.md)
  - [`docs/model_spec.md` §7](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31)
  - [`docs/implement/ch_m5_tool.md` §4](../implement/ch_m5_tool.md#4-look-投影與原問題接續)
  - [`docs/status/design.md`](../status/design.md)

---

## 1. 範圍與測試原則

### 1.1 驗證目標
本規格將 M6 §5.2／§5.4 已定設計映射為可執行的 V1–V4 測項，覆蓋：
1. **V1**：真相機取像（JPEG `1640×1232` quality `90`）、真實 `YOLO26s` CPU 推論與確定性 `facts` 整理接入 `Look` worker，且結果隨本次拍攝場景改變。
2. **V2**：`listen` 選 `look` → 播放「我看一下。」 → `look-only` 自動接續（無需新語音） → 同一 Conversation 依 M6 專屬 instruction、當輪 `intent=["speak"]` schema 與 validator 有據回答（含場景變化連動、數量、逐區位置、次要信心「可能」措辭與未知屬性誠實回答） → 回 `listen`。
3. **V3**：成功空偵測（`observations: []`）、部分省略（`>3` 實體框或 limit 上限）、可翻譯 capture／inference error 與 timeout（5s）、以及 Look context replacement 各守住語意邊界，失敗時不呼叫 Reasoner／LLM。
4. **V4**：Pi 4 GB 同機載入 `PiCamera`＋`YOLO26s`＋`Gemma 4 E2B`＋`Audio (Whisper/Silero/Matcha/ALSA)` 的資源共存、startup 單次固定黑圖 warm-up（READY `<= 30s`；optional startup 失敗時關閉 `look` 能力而 App 正常 READY）、Look 推論（`<= 5s`）與完整回答等待預算（目標 `<= 15s`），以及取消／timeout／中斷／stop 的隔離子程序回收（`TERM 2s → KILL 1s`）、立即背景重建與重用。

### 1.2 排除與精簡邊界
- **不做無風險重複**：不建立 80 類全矩陣、不跑 20-session 長時間 soak、不測 Wake IPC、不測 `read`／`look` 同輪交錯、不將獨立 VLM POC（M6 §3）列為 M6 主線 gate。
- **無執行期 Digest 檢查**：application startup 與所有測項均不計算或驗證程式碼、權重、圖片、prompt、schema 或 evidence 的 SHA-256 digest。工作站與 Pi 同步一致性僅在部署／送驗傳輸邊界由 operator 獨立確認一次。
- **隱私與公開證據邊界**：實拍照片、模型權重與完整語音內容僅留於 Git 忽略的 private 診斷目錄；公開驗收紀錄只保存 boolean、count、stable code 與必要 wall-clock／memory 量測值。

---

## 2. 測試環境與固定契約參數

| 項目 | 固定規格 |
| :--- | :--- |
| **Target 硬體／OS** | Raspberry Pi 5 4 GB、Debian 13 `aarch64`、CPython `3.13.5`、CPU 4 threads |
| **YOLO 模型與執行環境** | `yolo26s.pt`（COCO 80 類 `0..79` 全開）；隔離 Vision Python 環境：`ultralytics==8.4.192`、`torch==2.15.0+cpu`、`torchvision==0.29.2+cpu`、`numpy==2.5.4`、`opencv-python==5.0.0.93`、`pillow==13.0.0`（無 CUDA、無執行期網路下載） |
| **Camera 配置與輸入邊界** | `core.camera`: `driver="picamera2"`, `format="JPEG"`, `width=1640`, `height=1232`, `quality=90`；adapter 輸入檢查：非空 JPEG `<= 8 MiB`（`8,388,608` bytes）、解碼後單邊 `<= 4096` px 且總像素 `<= 8,000,000` |
| **YOLO 推論與選框政策** | `imgsz=640`, `rect=True`, `conf=0.5`, `iou=0.7`, `max_det=100`, `device="cpu"`, `threads=4`；排除 `<0.50`，先依 `(-confidence, class_id, normalized_xyxy)` 取最多 **3 個實體框**，再依 `(class_id, certainty)` 分組彙總 |
| **信心分級與相對位置** | `>= 0.75` → `certainty="較明確"`；`0.50 <= conf < 0.75` → `certainty="不確定"`；框中心 `center_x < 1/3` 輸出 `左邊`、`1/3 <= center_x < 2/3` 輸出 `中間`、`>= 2/3` 輸出 `右邊` |
| **Look Wrapper、Schema 與 Validator** | 外層：`{"source":"look","status":"ok","facts":"<compact JSON str <=512 NFC chars>","instruction":"<M6 _LOOK_INSTRUCTION>"}`；Look 輪（`source="look"`）constrained JSON schema 限制 `intent` enum 為 `["speak"]`，且 semantic validator 對 `source="look"` 只接受 `speak`；`listen` 輪維持 `["speak","end","tool","look"]` |
| **Startup Warm-up、Timeout 與背景重建** | 產品配置維持 `perception.look.required=false`；Vision startup 載入權重、核對類別表並對記憶體內 `640×640` 黑色 RGB `uint8` 影像執行單次 prediction 後才發 READY（timeout `30.0s`）；Look `capture + describe + facts` timeout `5.0s`；Look 開始至回答語音開始播放目標 `<= 15.0s`；子程序終止 `TERM 2.0s → KILL 1.0s`，確認回收後立即在背景重建並做同一單次 warm-up |

---

## 3. V1–V4 測項總覽與價值／風險對照

| Test ID | 對應交付標準 | 要排除的產品失敗風險 | 執行地點 | 驗證方式 |
| :--- | :--- | :--- | :--- | :--- |
| **M6-V1-01** | V1 影像邊界與確定性 `facts` 整理 | 非法影像未攔截、選框先分組才取三項導致超過三個實體、座標區域或排序算錯、洩漏 raw box／float confidence | 工作站 + Pi | 自動單元／契約測試 |
| **M6-V1-02** | V1 真實 `YOLO26s` 靜態照片推論與類別映射 | 模型輸出與中英類別表對不上、真實 `YOLO26s` 透過產品 adapter 無法產出與預期完全一致的 `VisionResult.text` | 工作站 + Pi | 自動整合測試（含單張已知照片） |
| **M6-V1-03** | V1 Pi 真相機本次取像與場景變化連動 | `PiCamera` JPEG 尺寸／格式與 Vision adapter 不相容，或沿用前次快取導致場景改變後 `facts` 不變 | Pi | 硬體整合＋實景變化驗證 |
| **M6-V2-01** | V2 Look 投影、M6 instruction、當輪 `speak` schema 與 validator | Look 輪未套用 M6 instruction、未限制當輪 `intent=["speak"]` 與 validator `source="look"`、或 `look-only` 輪誤等待新語音／遺失 Conversation generation | 工作站 + Pi | 自動單元／整合測試 |
| **M6-V2-02** | V2 Pi 端到端語音提問 → Look → 原問題有據回答 → `listen` | 真實 Gemma 在原 Conversation 沿用前輪觀察回答、把合計數量說成單一位置，或以確定語氣陳述不確定辨識 | Pi | 實機端到端語音＋人工語意判讀 |
| **M6-V3-01** | V3 空偵測、省略註記與錯誤／timeout／replacement 分流 | 空偵測回傳空字串變成 error、超過 3 框或 limit 上限時截斷壞 JSON、或 capture／inference error 時誤呼叫 Reasoner／LLM | 工作站 + Pi | 自動單元／整合測試 |
| **M6-V3-02** | V3 Pi 空偵測實景與受控錯誤語音回饋 | 鏡頭無支援物件時 Gemma 誤說「沒有任何東西」或選 `end` 結束對話；實機 Look 失敗時未播既定重試語音或沿用前輪觀察 | Pi | 實機端到端＋受控錯誤注入 |
| **M6-V4-01** | V4 Vision 單次 warm-up、optional startup 失敗、子程序取消／立即重建與未確認停止升級 | Vision startup 失敗拖垮 App 或延後到首輪 Look、取消後未立即背景重建（lazy reload 假綠燈）、發布遲到結果，或子程序卡死時偽裝成正常空偵測 | 工作站 + Pi | 自動整合測試 |
| **M6-V4-02** | V4 Pi 全系統共存、等待時間預算與中斷後背景重建重用 | Camera＋YOLO＋Gemma＋Audio 同機 OOM／超時（READY `>30s`、Look `>5s`、回答開始 `>15s`），或中斷／stop 後殘留孤兒程序、重建後無法在 5s 內完成 Look | Pi | 實機全系統量測＋中斷重用驗證 |

---

## 4. 詳細測試規格

### 4.1 V1 — 真相機本次取像、真 YOLO 推論與 class／框整理接入 Look worker

#### `M6-V1-01`：影像輸入邊界與確定性 `facts` 整理契約
- **風險**：損毀／超大影像造成 worker OOM 或異常崩潰；選框與分組順序錯誤（先分組才取 3 項、同分排序不穩定）；畫面左／中／右切分錯誤；或外洩檔名、raw box、float confidence。
- **前置條件**：產品 Vision 輸入驗證器與 deterministic facts formatter。
- **步驟與判定條件（PASS Criteria）**：
  1. **非法影像拒絕**：依序輸入空 `b""`、非 JPEG 隨機 bytes、`> 8 MiB`（例如 `8 * 1024 * 1024 + 1` bytes）Payload、單邊 `> 4096` px（如 `4097×100`）與總像素 `> 8,000,000`（如 `3200×2600`）的 JPEG；全部必須拋出 `AdapterError`（由 `Look` 轉為 `PerceptionResult(kind="look", status="error", text=None)`），不進入推論或產出 `facts`。
  2. **門檻與前三實體框選取**：輸入固定偵測向量 `[conf=0.90, 0.80, 0.75, 0.50, 0.499]`：
     - `< 0.50`（`0.499`）被排除；
     - 合格框超過 3 個時，先依 `(-confidence, class_id, tuple(normalized_xyxy))` 取前 **3 個實體框**（即 `0.90, 0.80, 0.75`），`observations` 內所有項目 `count` 總和 `== 3`，且 JSON 頂層包含 `"note":"僅列出部分辨識結果"`。
  3. **信心分級與同分確定性排序**：
     - `conf=0.75` 映射為 `certainty="較明確"`，`conf=0.749` 與 `conf=0.50` 映射為 `certainty="不確定"`；
     - 同一 `class_id` 若同時有 `>=0.75` 與 `0.50..<0.75` 的入選框，分為兩個不同 `(class_id, certainty)` 條目；
     - 相同 confidence 時，嚴格依 `(class_id, tuple(normalized_xyxy))` 升序排列，重複執行輸出字串 100% 相同。
  4. **左／中／右區域計算**：直接測區域判定 helper，`center_x = (x1 + x2) / 2` 取：
     - `math.nextafter(1/3, 0)` → `"左邊"`；
     - `1/3` → `"中間"`；
     - `math.nextafter(2/3, 0)` → `"中間"`；
     - `2/3` → `"右邊"`；
     - 同組多框跨區域時輸出 `"左邊1個、中間1個"`，公開 facts 不含技術詞「畫面」。
  5. **公開欄位衛生**：輸出的 `facts` 字串可被 `json.loads` 解析，為緊湊格式（無多餘空白），`1 <= len(normalize_text(facts)) <= 512`，且不包含 raw box 座標、浮點數 confidence、檔名或未支援屬性。

#### `M6-V1-02`：真實 `YOLO26s` 單張已知照片推論與 80 類映射驗證
- **風險**：產品 Vision adapter 與隔離子程序無法載入真實 `yolo26s.pt`、80 類中英映射表與權重內建 `model.names` 不一致、或 `imgsz=640, rect=True` 前後處理失真。
- **前置條件**：本機 `yolo26s.pt`；從 `tests/fixtures/m6_yolo/` 選 1 張 Pi 實拍照片，條件：`m6-12-predict-26s.json` 中入選框 confidence 與 `0.50`／`0.75` 皆差 `>= 0.05`、框中心 `x` 與 `1/3`、`2/3` 皆差 `>= 0.05`，且與 `visual_truth.json` 一致。測試前在 private 記錄該照片的預期 `facts` 字串。
- **步驟與判定條件（PASS Criteria）**：
  1. 核對產品 80 類中英對照表：涵蓋 ID `0..79` 共 80 類，英文名稱與 `yolo26s.pt` 內建 `model.names` 完全一致，且指定寬名稱（如 `teddy bear` → `"絨毛玩偶"`、`potted plant` → `"植物"`）符合設計。
  2. 啟動真實 YOLO Vision adapter，將選定靜態照片 bytes 傳入 `await vision.describe(image_bytes)`。
  3. 工作站與 Pi 的 `VisionResult.text` 皆須**完全等於**預期字串。公開只記 boolean。

#### `M6-V1-03`：Pi 真相機 `PiCamera` 取像與實景變化連動（Pi Only）
- **風險**：`PiCamera` 在 `1640×1232` JPEG quality `90` 下取像失敗、尺寸不符、或 `Look` worker 快取舊圖導致觀察結果不隨眼前場景更新。
- **前置條件**：Raspberry Pi 連接實體 CSI 相機，配置 `core.camera` 為 `driver="picamera2", format="JPEG", width=1640, height=1232, quality=90`，接入真實 YOLO Vision adapter 與 `Look` worker。佈置：單色素面背景、只放 1 個目標物件（例：杯子）。
- **步驟與判定條件（PASS Criteria）**：
  1. **場景 A（置於取景左側）**：將該目標物件置於取景左側，觸發 `Look.perceive(...)`，預期該物件條目 `positions="左邊1個"`。
  2. **場景 B（移至取景右側）**：同一個 runtime 內，將該目標物件移至取景右側，再次觸發 `Look.perceive(...)`，預期該物件條目 `positions="右邊1個"`。
  3. **連動判定（PASS）**：確認 `camera.capture()` 產出合法 `1640×1232` JPEG bytes，`Look` 發布 `PerceptionResult(kind="look", status="ok")`；兩次結果中目標物件條目的 `name`／`count`／`positions` 等於預期，且場景 B 不含 `左邊`。其他偶發條目不影響判定，但若目標物件被擠出前三框則該次無效重做。

---

### 4.2 V2 — 原問題自動接續，Gemma 有據回答並回 listen

#### `M6-V2-01`：Look 四欄投影、M6 專屬 Instruction、當輪 `speak` Schema／Validator 與自動接續路由
- **風險**：`ToolProjector` 仍沿用 M5 舊 instruction；Look 輪未限制 JSON schema `intent=["speak"]` 或 validator 未拒絕非 `speak` 意圖導致空偵測誤選 `end`／`look`／`tool`；或 Look 完成後錯誤等待新語音／開啟新 Conversation。
- **前置條件**：`ToolProjector`、`Reasoner`、`StateManager`、`validate_tool_semantic` 與 `WorkerSession`（v4 protocol）。
- **步驟與判定條件（PASS Criteria）**：
  1. **Wrapper 與 Instruction 驗證**：`ToolProjector.project` 對 `PerceptionResult("look", "ok", facts, ...)` 產出緊湊四欄 JSON `{"source":"look","status":"ok","facts":...,"instruction":...}`，其中 `instruction` 精確等於 M6 §2.2.1 定義字串，且 `is_m5_look_wrapper()` 僅對該 M6 wrapper 回傳 `True`。
  2. **當輪 Constrained Schema 切換與 Semantic Validator 限制**：
     - 當輸入為 `listen` 輪時，LiteRT-LM child 送入 `ResponseFormat.json` 的 schema `properties.intent.enum` 為 `["speak", "end", "tool", "look"]`；
     - 當輸入為 `look` 輪（`is_m5_look_wrapper(text)` 為 `True`）時，當輪 schema `properties.intent.enum` 被限制為 `["speak"]`；下一輪回到 `listen` 時恢復四種意圖；
     - Look 輪模型若仍輸出 `end`／`look`／`tool`，validator 判 invalid，走既有 R2（terminal 可證且 Engine 可用）或 E1，不派發、不重試。受影響回歸：`tests/test_m5t_payload.py` 中 `(envelope("end"), "look")` 由合法改為不合法案例。
  3. **無新語音自動接續狀態機**：
     - Turn 1（`listen`）：模型回 `intent="look"`、`text=""` → Reasoner 產出 `speak("我看一下。") + KEEP_NEXT + next_perceptions=("look",)`；
     - Turn 2（`look-only`）：Speak 完成後 SM 直接啟動 `Look.perceive`，不啟動 `Listen`；`Look` 回傳 `facts` 後，Reasoner 在**同一 `session_id` 與 `conversation_generation`** 下完成 `MEASURE → GENERATE`，產出 `speak(<回答>) + KEEP_NEXT + next_perceptions=("listen",)`，完成後回到 `listen`。

#### `M6-V2-02`：Pi 真相機＋YOLO26s＋Gemma＋Audio 端到端語音問答與人工語意判讀（Pi Only）
- **風險**：真實 Gemma 在實機語音對話中沿用前輪觀察回答、忘記原問題、把散落各區的數量報成同一位置，或對 `certainty="不確定"` 使用過度確定語氣。
- **前置條件**：Pi 啟動完整產品配置（`alsa` + `whispercpp` + `sherpa_matcha` + `litert_lm` `core-m5-tool-001` + `picamera2` + 真實 `YOLO26s` Vision worker）。
- **步驟與判定條件（PASS Criteria）**：
  1. **場景 1 — A→B 場景改變連續回答與多物件問答**：
     - 同一 Session 連續兩次語音 Look，佈置同 `M6-V1-03` 的 A→B。兩次都問「杯子在哪裡？」。**PASS**：第一次回答左邊；第二次回答右邊、不說左邊；回答不使用 facts 已移除的技術詞「畫面」。兩次都先播「我看一下。」、不需新語音即回答、播畢回 `listen`。
     - 另以 1 個杯子＋1 本書的場景問「前面有什麼？」，回答的物件名稱與數量符合該次 `facts`（回答 `<= 30` spoken chars，不把散開的物件說成全部在同一側，也不把左右說成使用者左右手）。
  2. **場景 2 — 次要信心層級（`certainty="不確定"`）措辭**：
     - **前置**：operator 以 `M6-V1-03` 相同路徑對候選實景（例：部分遮擋或遠距物件）取像，確認 `facts` 含 `certainty="不確定"` 條目後，不移動場景即語音提問。Private 記錄該 Look 的 `facts`；若該次 `facts` 不含 `不確定`，記為無效並重做，不得判 PASS。
     - **PASS**：回答以任一自然方式表達不確定，不以確定句陳述；不限定使用「可能」。全部 V2 實機輪次中，凡 `facts` 含 `不確定` 的回答都適用此判定。
  3. **Token Admission 檢查**：正常情境的 Look 輪無 R2／E1；各輪 admission 數值只記 private（首輪 `runtime_prefill_tokens <= 128` 只適用新 Conversation 首個 `listen`，Look 輪不適用）。

---

### 4.3 V3 — 空偵測、低信心與失敗各守住語意

#### `M6-V3-01`：空偵測、上限裁減與錯誤／Timeout／Replacement 決定性分流
- **風險**：空偵測被當成錯誤、多物件字串超過上限被硬截斷成非法 JSON、或相機／推論失敗時誤呼叫 Reasoner／LLM。
- **前置條件**：formatter、`Look` worker、`Reasoner` 與 `StateManager`。
- **步驟與判定條件（PASS Criteria）**：
  1. **空偵測語意**：當無任何偵測框或所有框 `confidence < 0.50` 時，formatter 產出精確字串 `{"observations":[],"note":"本次沒有辨識到支援的物件"}`，`Look` 發布 `status="ok"`，交由原 Conversation LLM 回答。
  2. **上限裁減不截斷**：以縮小 `limit` 的 formatter 單元測試驗證，當候選條目序列化會超過 `limit` 時，formatter 必須以減少 `observations` 條目數並附加 `"note":"僅列出部分辨識結果"` 的方式保持合法 JSON 且 `len(NFC) <= limit`；絕不產生半截 JSON。
  3. **Capture／Inference Error 與 Timeout 分流**：
     - 先完成一次成功 Look（確認已有前輪觀察歷史）；
     - 下一輪 Look 分別模擬：(a) `camera.capture()` 拋出 `AdapterError`，(b) `vision.describe()` 拋出 `AdapterError`，(c) `vision.describe()` 超過 `5.0s` 觸發 `TimeoutError`（`Look` 呼叫 `vision.abort()` 並發布 `status="timeout"`）；
     - **判定**：(a)(b)(c) 三種情況：Reasoner 呼叫次數、`llm.measure`／`llm.generate` 呼叫次數皆增加 `0`；SM 發出 `speak("這次無法取得影像，請再試一次。")`、`post_action_route="KEEP_NEXT"`、`next_perceptions=("listen",)`；(c) 另確認 `vision.abort()` 被呼叫 `1` 次。
  4. **Look Context Replacement 邊界**：
     - 當 Look 輪在 `llm.measure` 後判定 `current_kv_tokens + rendered_incremental_tokens + 128 > 1024` 時，Reasoner 不呼叫 `llm.generate`，回傳 `speak("這次無法接續原問題，請再說一次。") + REPLACE_NEXT + ("listen",)`（`outcome="R2"`），由 SM 執行安全 Conversation replacement 後回 `listen`，不將該次 `facts` 帶入新 Conversation。

#### `M6-V3-02`：Pi 實機空偵測與受控失敗回饋驗證（Pi Only）
- **風險**：實機空偵測時 Gemma 回答「前面沒有任何東西」（違反「沒有辨識到不等於不存在」）或誤選 `end` 關閉 Session；實機推論失敗後未正確播報重試語音或誤播上一輪物件。
- **前置條件**：Pi 完整產品環境。
- **步驟與判定條件（PASS Criteria）**：
  1. **實機空偵測**：遮擋鏡頭或對準無 COCO 80 類支援物件的純背景，語音提問「幫我看前面有什麼？」：
     - 系統播放「我看一下。」 → 真相機取像＋YOLO26s 推論得到 `observations: []` → 原 Conversation Gemma 以 `intent="speak"` 回答「這次沒有辨識到支援的物件」（不得說「沒有任何東西」或斷言無物件，且不得結束 Session） → 自動回到 `listen`。
  2. **實機受控錯誤注入**：
     - 使用 `tests/` 下的 test-only 啟動入口：以產品 composition 與產品 config 啟動，只把真實 Vision adapter 包一層，於第 2 次 `describe()` 拋 `AdapterError` 一次；`src/` 與產品 config 不新增 fault 開關。
     - **步驟**：先完成 1 次成功語音 Look，再提問觸發第 2 次。
     - **PASS**：播「我看一下。」後播「這次無法取得影像，請再試一次。」，不播上一輪物件，回 `listen`；再提問第 3 次 Look 正常回答。（Pi 只做此一種注入；timeout 由 `M6-V4-01` 在 Pi 上執行覆蓋，真 child 中斷由 `M6-V4-02` 步驟 3 覆蓋。）

---

### 4.4 V4 — Pi 資源、中斷與實際反應時間可收斂

#### `M6-V4-01`：Vision Startup Warm-up、Optional 失敗降級、Timeout 配置與隔離子程序取消／立即重建／Fault 升級
- **風險**：首次 Look 因 lazy initialization 超過 5 秒 timeout；Vision startup 失敗拖垮整個 App 或延後到首輪 Look；取消／timeout 後未立即背景重建（在下一個 Look 才同步重載造成 lazy reload 假綠燈）或發布過期結果；子程序無法殺死時未觸發系統 recovery。
- **前置條件**：Vision adapter／worker、Resource Manager 與 config validator。
- **步驟與判定條件（PASS Criteria）**：
  1. **Config 與 Timeout 契約**：
     - 驗證產品配置：`resource.startup_timeout_seconds.by_kind["backend.perception.look.vision"] == 30.0`、`perception.timeout_seconds.look == 5.0`（現行程式預設為 `3.0`，產品配置須為 `5.0`）、`core.camera` 為 `JPEG 1640×1232 quality=90`；
     - 真實 YOLO driver 缺必要路徑即在 config validation 或 startup 拒絕（欄位名由 Developer 決定）。
  2. **Startup 單次固定黑圖 Warm-up 與 Optional 失敗降級**：
     - `vision.start()` 啟動隔離子程序、載入 `yolo26s.pt`、核對類別表，並以記憶體內 `640×640` 黑色 RGB `uint8` 影像執行 **1 次** `imgsz=640, device="cpu", threads=4` 預熱推論後才完成 READY；
     - 預熱期間 `camera.capture()` 呼叫次數為 `0`，不發布任何 `PerceptionResult`；後續多次 `vision.describe()` 不再重跑預熱；
     - 以可控 backend 分別注入：(a) 權重載入失敗、(b) 類別表與 `model.names` 不一致、(c) warm-up 超過 startup timeout（測試以 config 將該 kind 的 startup timeout 縮短，不改產品值）。三者皆判定：`backend.perception.look.vision` 未 READY、`capability_of("look") is False`、App 仍完成 READY 且 `listen`／`speak` 可用；之後即使模型輸出 `intent="look"` 也被 validator 拒絕，`camera.capture()` 與 Vision 載入呼叫次數為 `0`。
  3. **隔離子程序取消／Timeout／Stop 回收（`TERM 2s → KILL 1s`）與立即背景重建**：
     - 在 `describe()` 推論進行中觸發 `abort()`（或 `Look.perceive` 5 秒 timeout／`stop()`）：父程序在 `SIGTERM`（最多等 2.0s）及必要時 `SIGKILL`（最多等 1.0s）內完成子程序回收（`poll() is not None`），取消後不發布過期的 `PerceptionResult("look", "ok", ...)`；
     - 以可控 child（例：測試用 stub child 可阻塞或忽略 TERM，沿用產品 adapter 的程序管理）驗證：回收完成後，不需新的 `describe()` 即開始重建；重建期間 warm-up 次數恰為 `1`、`camera.capture()` 次數 `0`、無 `PerceptionResult`。重建未完成時呼叫 `Look.perceive` 會等待，若超過 `5.0s` 則發布 `status="timeout"` 並播重試語音；重建失敗 → 發布 `ComponentSystemFault`，不回 `status="ok"`。重建完成後的 `describe()` 不再 warm-up。
  4. **未確認停止（Unproven Cleanup）升級**：
     - 模擬子程序在 `TERM`＋`KILL` 後仍未退出（unproven state）：adapter／worker 必須向上拋出故障並由 `Look`／RM 發布 `ComponentSystemFault`（`BackendDisposition.UNPROVEN`／`REBUILD_REQUIRED`）進入 ERROR／recovery，**絕不**回傳正常空偵測或靜默忽略。

#### `M6-V4-02`：Pi 全系統資源共存、反應時間預算與實機中斷後重建重用（Pi Only）
- **風險**：Pi 5 4 GB 同時載入 Camera、YOLO26s、Gemma 4 E2B、Whisper、Silero 與 Matcha 時發生 OOM／節流；實際等待時間超出 `30s / 5s / 15s` 預算；或按鈕中斷／stop 後留下孤兒程序、背景重建失敗。
- **前置條件**：Raspberry Pi 5 4 GB 完整產品配置上機執行。
- **步驟與判定條件（PASS Criteria）**：
  1. **Startup 與單次 Warm-up 量測**：
     - 冷啟動完整 App 至全系統 READY，記錄 `backend.perception.look.vision` startup 耗時：必須 `<= 30.0s`（含模型載入與單次 `640×640` 黑圖 warm-up），且不計入後續使用者的 Look 等待時間。
  2. **Look 推論與端到端語音等待預算（首輪與後續輪）**：
     - 在全系統（Camera + YOLO26s + Gemma + Audio）同機常駐下，連續執行至少 2 次完整語音 Look 問答（涵蓋首張真實拍攝與後續拍攝）；
     - **時間判定**：
       - 每次從「我看一下。」播畢、`Look.perceive` 開始，到 `PerceptionResult(kind="look", status="ok")` 產出（`capture + describe + facts`）的 wall-clock 時間必須 **`<= 5.0s`**（且首次真實拍照因已完成 startup warm-up，落在穩態範圍內，不發生冷啟動超時）；
       - 每次從 `Look.perceive` 開始，到原 Conversation 回答的 TTS 首音訊開始播放（speech playback start）的端到端 wall-clock 等待時間必須 **`<= 15.0s`**。
     - **資源與熱狀態判定**：
       - 記錄 startup 後、Look 推論期間與回答完成後的 `/proc/meminfo` `MemAvailable`、各受管程序 RSS、CPU 溫度與 `vcgencmd get_throttled`；
       - 判定：無 OOM kill、`get_throttled` 無導致失敗的節流、正常輪次無 timeout。
  3. **實機中斷、背景重建與 Stop 驗證**：
     - 在 YOLO 推論中按鈕中斷；確認無遲到回答、舊 child 已回收（無殘留程序）。記錄「回收完成 → 重建 READY」wall-clock（private log 時間點）。於重建 READY 後重新提問觸發 Look，判定正常完成且 `capture+describe+facts <= 5.0s`、回答符合本次 `facts`；
     - 最後執行正常 App `stop()`，確認 Camera、Vision 子程序、LLM 與 Audio 資源全部乾淨釋放。

---

## 5. 驗收執行與證據紀錄（Verify Gate）

- **目前狀態**：`PASS — candidate 0f5185415019105c77bd9d876ed1b525ee7761a7`
- **Verify 執行守則**：
  1. Candidate protected content digest 為 `b96641a3fde89590ae2034c48fb6bd80cd31d3957be93ed6e7912e3124c0e2f8`，Pi checkout 為 `~/m6-dev-20261101/repo`。本輪正式執行直接受自然 positions／prompt 影響的 V1／V2；USER 已接受 Developer 對未受影響 error／lifecycle 路徑的既有 Pi 結果，不重跑其人工流程。
  2. 每次測試命令皆須設定明確 timeout，並保存關鍵輸出與人工語意判讀結論。
  3. 通過後於本節更新執行時間、Pi checkout／candidate 識別、各 Test ID（`M6-V1-01` 至 `M6-V4-02`）之 PASS/FAIL 結果、關鍵時間／記憶體量測摘要與 private evidence 路徑，再回報 Designer 更新 `docs/status/current.md`。

### 5.1 正式 Verify 結果

- **Run ID**：`m6-formal-verify-20261104-01`
- **Target**：`snowboard`，Raspberry Pi 5 4 GB，`aarch64`，CPython `3.13.5`
- **Candidate**：`0f5185415019105c77bd9d876ed1b525ee7761a7`
- **Protected content digest**：`b96641a3fde89590ae2034c48fb6bd80cd31d3957be93ed6e7912e3124c0e2f8`
- **Byte reconciliation**：正式執行前對 candidate 變更的 26 個 `src/`、`tests/`、`scripts/` 與 dependency 檔執行 checksum dry-run，Pi checkout 無差異。
- **Fresh command**：`timeout 300s env PYTHONPATH=src:../test-deps ~/snowboard-app/current/.venv/bin/python -m pytest -q tests/test_m6_v1.py tests/test_m6_v2.py -o addopts=`
- **Result**：`14 passed in 0.63s`，exit `0`；2026-11-04 21:13:28–21:13:30 +08:00。
- **Formal evidence**：Pi private `~/m6-dev-20261101/verification/m6-formal-verify-20261104-01/run-meta.txt`、`logs/v1-v2.log`。

| Test ID | Disposition | Evidence／判定 |
| :--- | :--- | :--- |
| `M6-V1-01` | PASS | Fresh V1/V2 run；輸入邊界、前三實體、信心與自然位置 facts 契約通過。 |
| `M6-V1-02` | PASS | Same-byte `affected-regression.log` 與 private `vision-real-private.log`；真實 YOLO26s adapter／類別映射已通過。 |
| `M6-V1-03` | PASS | USER 已完成真相機實景判讀；private `private-capture-20261102-02/` 與 `private-capture-20261103-ball2-product-03/` 可定位本次照片與 facts。 |
| `M6-V2-01` | PASS | Fresh V1/V2 run；Look projection、專屬 instruction、schema／validator 與自動接續通過。 |
| `M6-V2-02` | PASS | USER 確認球體四輪回答正確；private `private-trace-20261103-ball2-product-03/` 顯示回答依當次 facts，使用「右邊」且未使用「畫面」。 |
| `M6-V3-01` | PASS | Same-byte `affected-regression.log`；空偵測、裁減與錯誤分流自動測試通過。 |
| `M6-V3-02` | PASS（既有結果接受） | USER 已接受先前空場景與單次受控錯誤／第三次恢復結果；private `product-second-error-private.log`。依本輪範圍不重跑。 |
| `M6-V4-01` | PASS | Same-byte `affected-regression.log` 與 private `vision-rebuild-private.log`；warm-up、取消與背景重建通過。 |
| `M6-V4-02` | PASS（既有結果接受） | 三次正常 Look 約 `0.66–0.71s`，回答首音訊約 `4.77–6.08s`，MemAvailable 約 `2.13 GB` 以上，`get_throttled=0x0`；USER 已接受按鈕中斷後無遲到回答且第三次恢復。Private `product-trace-private.log`、`product-button-interrupt-private.log`。依本輪範圍不重跑。 |

**Tester disposition：PASS。** Candidate 的自然位置／grounded prompt 直接影響面已在相同 Pi bytes 以 fresh run 通過；其餘未受本次文字修正影響的 error／lifecycle／resource 路徑沿用 USER 已接受的同 bytes Pi 證據。無 Fail、Blocked、Skip 或 XFail。Next owner：Designer 更新 `docs/status/current.md`，將 M6 標記為 Verify PASS／Accepted。
