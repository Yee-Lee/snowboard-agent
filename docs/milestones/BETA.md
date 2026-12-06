# BETA 規劃 ── 已納入能力的產品收斂 Gate

## 定位

`BETA` 是 M7 Accepted 後的**已納入能力產品成熟度 Gate**，而非功能 milestone。
它對當時產品實際納入的能力做必要整合、穩定性與診斷收斂。

> **BETA ≠ M7**：M7 Accepted 代表 Display UX 功能通過，BETA Accepted 代表已納入能力的產品化收斂通過。兩者分開記錄，M7 通過不推定 BETA 通過。
>
> **BETA ≠ GA / Production Release**：Beta 是收斂 gate，不等同正式發行；systemd image、OTA 與 release packaging 另案規劃。

---

## 1. 範圍（BETA Scope）

BETA 覆蓋當時已納入的能力；測試依具體產品失敗風險選擇，在相同待提交內容上完成：

### 1.1 納入能力

| 來源 | 驗收能力 |
| :--- | :--- |
| M4 (= ALPHA 基礎) | Button、Listen / ASR、Reasoner / LLM、Speak / TTS、M4c Session Display、離線 session |
| M5.tool + M5 | 真實模型能力選擇、固定派發回饋、MQTT 發送與外部訊息 read 流程 |
| M6 | Camera / YOLO / 結果整理與 Look 接續回答 |
| M7 | 正式 Display UX、StatusBar、Main、Fullscreen、icons、動畫、OLED 保護 |

BETA 使用既有原聲作為 TTS 驗收基線。Voice R1 排在 [BETA Accepted 後的 Beta-ext](#61-beta-ext-voice-r1)。

### 1.2 固定化要求

* 穩定性：依 §4 的三個連續 Session 驗證中斷後可繼續使用，並記錄記憶體、溫度與失敗。
* 診斷：完整 log hygiene（不含 transcript / prompt / raw model output / credential / MQTT password / 完整 message / tool arguments）。
* Beta inventory：記錄已納入組件的版本、來源、授權與已知限制。必要內容核對由 operator
  在明確移轉或問題診斷邊界獨立執行，不作為 startup 或每個測項的 checksum 斷言。
* 啟動入口：BETA 提供安裝目錄內可直接執行的 `run.sh` 及啟停說明。沿用現有安裝器產生的
  `run.sh`，例如 `~/snowboard-app/run.sh`，由它以安裝目錄內的 Python 和產品設定啟動正式 App。
  正常使用只需在任意工作目錄執行該命令。OLED 顯示待機後可短按開始對話，長按或 `Ctrl+C`
  停止 App。說明須列出實際安裝位置與啟動失敗時可查看的錯誤或日誌位置。
  [既有啟動入口](../status/development.md#fixed-installed-operation--current-entry)
* Startup readiness：保留 Resource Manager 循序啟動。YOLO26s 在 App 準備期間完成單次黑圖
  暖機，成功後才發布 Vision READY；Vision 啟動失敗沿用既有 optional 降級行為。
  BETA 在 Pi 上啟動新的正式 App process，分別記錄該 process 啟動至可接受按鈕輸入、Vision
  子程序啟動至 READY，以及黑圖 `predict()` 呼叫前後的單調時鐘差。前兩段用來判斷對整體準備
  時間的影響，第三段單獨量出暖機耗時。若 YOLO 啟動對整體等待影響有限，維持現行流程；
  若實測顯示明顯增加使用者等待，再依耗時來源評估優化。若後續調整啟動流程，須確認首次 Look
  的等待、能力可用性及失敗時的資源清理；涉及 lifecycle 或 startup-static capability map 時，
  先完成對應架構修訂。

  M6 的 Pi 隔離探針已量到黑圖暖機約 `1.84 s`（兩次），產品 adapter 探針則量到 Vision
  啟動至 READY 為 `5.131 s`（含載入與暖機）。這兩個既有數字供 BETA 實機量測參考。
  [M6 隔離探針結論](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31) · [M6 產品 adapter 紀錄](../status/development.md#m6-look-developer-pi-result--2026-11-03)

---

## 2. 排除項目

以下項目**明確排除**：

* 任何 GA / production release 等同語義；BETA 不是正式發行
* systemd image 製作、OTA、release packaging（另案規劃）
* Voice Wake（喚醒詞偵測、wake daemon 與語音喚醒入口）列為選用功能，未來可另開階段導入。
* M4 ~ M7 範圍外的新功能或新能力
* 任何需要修改 `arch.md` 但尚未完成 AR_impl 的架構變更

---

## 3. Entry / Exit Gate

### 3.1 Entry（進入 BETA 的前提）

本節是 BETA 開發工作的進入條件。Tester 依 §4 準備 Test Spec。

| 條件 | 說明 |
| :--- | :--- |
| M7 Accepted | M7 功能已完成驗收，結果可定位 |
| Test spec 就緒 | Tester 依當時已納入能力與實際風險完成 `docs/test_spec/test_spec_BETA.md` |
| Developer 工作包 | Developer 已提供 BETA 估點與工作包，說明沿用的 M7 基礎與直接變更 |
| ALPHA Accepted | ALPHA Gate 已通過，確認 Voice-only 基線可重現 |

### 3.2 Exit（BETA Accepted 條件）

| 條件 | 說明 |
| :--- | :--- |
| 適用驗證通過 | 對新增整合與直接影響的 regression、硬體及人工情境，在 Pi 以相同待提交內容完成驗證；不得以 skip / xfail 掩蓋適用失敗 |
| Tester 驗收通過 | Tester 依 `test_spec_BETA.md` 對候選內容完成驗收 |
| 相同內容 | BETA Accepted 對應單一已驗證產品內容，不拼接不同候選的結論 |
| Inventory 完整 | 已納入組件的版本、來源、授權與已知限制已記錄 |
| 分開記錄 | `M7 Accepted` 與 `BETA Accepted` 各自獨立記錄，不得以前者推定後者 |

---

## 4. BETA 驗收情境

| 情境 | Pi 上要確認的結果 | Future Test ID |
| :--- | :--- | :--- |
| 從安裝入口啟動並完成第一輪對話 | 一次正常啟動及一次缺少設定檔。正常時從安裝目錄以外直接執行 `run.sh`，以安裝內的預設環境與設定到達待機。短按後用麥克風發起一般對話並聽到原聲回答。以指向不存在的設定檔驗一次清楚錯誤及非零退出。 | `BETA-T-001` |
| MQTT 派發及外部訊息 | 一次固定命令派發、一次 broker 下線期間的一般對話，以及重連後的一則待機通知。使用同一個 Pi loopback 測試 broker，配置及判定見 §4.1。 | `BETA-T-002` |
| YOLO 啟動與 Look | 沿用 `BETA-T-001` 的正常啟動，記錄 §1.2 的三段耗時各一次。完成一般語音對話後，在該 Session 另發起一次 Look，以一個已知場景驗證真實相機、辨識及有據的語音回答。 | `BETA-T-003` |
| OLED 顯示 | 沿用本輪操作，在 SSD1351 觀察開機到待機、一次可讀的對話畫面、中斷後舊畫面停止更新且未帶入下一個 Session、一次 60 秒待機黑屏後按鈕喚回，以及一次正常停止後全黑。 | `BETA-T-004` |
| 多 Session、中斷及重新啟動 | 在同一 App process 做三個按鈕 Session。第一個完成一般對話，第二個在回答出聲時中斷，第三個再完成一般對話。確認中斷後舊輸出停止，在序列前後各記一次可用記憶體與溫度，並記錄觀察到的失敗。正常停止 App 一次並用同一 `run.sh` 重啟，按鈕與音訊須可再次完成一輪對話。 | `BETA-T-005` |
| 日誌隱私 | 掃描同一輪正常產品日誌，涵蓋啟動、語音、MQTT 與 broker 下線。以該輪已使用的測試對話和通知文字核對，並檢查 §1.2 的敏感欄位。驗收結論只涵蓋本輪操作經過的路徑。 | `BETA-T-006` |

表中情境與次數是 BETA 的必測範圍；同一次操作可覆蓋多個項目。Tester 在 `test_spec_BETA.md`
指定操作、資料與判定方式。既有 M4–M7 驗收結果供基線參考；追加回歸只限 BETA 實際變更或修正
直接影響、並有明確產品風險的行為。第一輪啟動量測是決策依據，資源取樣是穩定性觀察。完整
M4–M7 矩陣、長時間壓測、重跑全部 OLED 視覺場景、跨硬體或模型組合均在本輪範圍外。

### 4.1 MQTT 本機驗收邊界

Pi 上以 `provider="local_test"` 連接同機 loopback 真實 MQTT broker，沿用 M5 的 `FX-M5M-BROKER`
和 `FX-M5M-PEER`。在本機測試設定對齊 topic prefix 與 device ID，由 `run.sh` 啟動正式 App，使用
正式 MQTT adapter 與 [Wire v1](../protocol.md#8-m5-mqtt-wire-v1)。對端由專案內測試 peer 提供，
以 `empty` 接收命令，以 `--notify` 發送一則測試通知。
[M5 fixtures](../test_spec/test_spec_M5_mqtt.md#3-fixture) · [Peer 腳本](../../scripts/m5mqtt_peer.py)

1. 在 broker 與 peer 就緒後，按鈕開啟 Session，說一次「啟用遠端連線」。沿用 M5 訂閱端的
   `LocalTestPeer.received_commands` 驗證收到一則合法 `enable_remote_connection` 命令。
   `empty` 不回送應用結果，裝置只播一次固定派發回饋「已送出。」。
2. 保持 App 運行，停止測試 broker 一次，完成一輪按鈕啟動的一般語音對話並聽到回答。
3. 重啟同一 broker。待 App 重連並回到 IDLE，由 peer 發送一則正常測試通知，例如「本地測試通知。」。
   確認 App 讀取該通知並播報一次，帶有既有「外部通知：」來源標示。

通過範圍是 Core 的 MQTT 派發、離線對話與重連後讀取。實際遠端裝置、命令執行結果、外部 broker
與服務整合留待有真實目標時另行驗證。TLS／認證、應用結果、多種異常 payload、重送、佇列與
活躍 Session 中的訊息競態沿用 M5 既有驗收。若 BETA 變更直接影響相應路徑，僅補對應產品風險的回歸。

---

## 5. 可重複驗收

### 5.1 自動化

Tester 依 §4 指定測試命令、人工操作及通過條件。在 Raspberry Pi 5 對相同待提交內容完成
適用的自動、整合、硬體及人工驗證。發現需要改變 §4 範圍的產品問題時，交由 Designer 判定。

### 5.2 交付檢查

* [x] 確認安裝內容含已在 Pi 驗證的 `run.sh` 與對應的啟停說明。
* [x] 依 App 啟動量測結果記錄是否維持現行啟動流程（Vision 佔約 8%，維持循序啟動與單次黑圖暖機）。
* [x] Beta inventory 記錄已納入組件的版本、來源、授權與已知限制。

### 5.3 Evidence Index（BETA Accepted — 2026-12-06）

| 項目 | 結果 / 版本 / 路徑 |
| :--- | :--- |
| Beta 已驗證內容定位 | Base `c9288703df2f6a48a227df10998924d39a8d0492` 上之 BETA 收斂交付（含 ALSA 溢位復原、輸入打字靠右、CORE Boot ownership、Boot v2.0 78 幀、Shutdown v2.0 28 幀）；與 Pi 5 `~/beta-display-align.jaJDGOvy`（基礎模組連結至 `~/beta-dev-c928870-fix1.eAxRpyyW/repo`）比對 0 bytes 差異 |
| 適用自動與整合驗證 | 工作站（CPython 3.12.3）與 Pi 5（CPython 3.13.5）受影響 BETA 16 模組套件各 **182 passed、1 deselected、0 failed**（`compileall` 與 `sh -n scripts/run-app.sh` 通過），Pi 日誌 `~/beta-display-align.jaJDGOvy/tester-verify-20261206.log`；原生 ALSA 溢位實測通過（`native-capture-overrun.log`） |
| 適用硬體與人工判讀 | **`BETA-T-001`–`BETA-T-006` 全數 PASS**，正式紀錄見 [test_spec_BETA.md §4.1](../test_spec/test_spec_BETA.md#41-beta-verify--pass2026-12-06)（獨立於 M7 Accepted）；App 啟動 `51.133 s`、Vision `4.164 s`、黑圖暖機 `2.239 s`（`ordered=True`）；USER 實機確認 Boot／Shutdown v2.0 與打字動效無問題，Look 場景差異經 USER 指示免重測；日誌隱私違規數 `0` |
| 三個連續 Session 的結果 | 同 App 完成三輪（含播音中斷無遲到播音）與正常停止／同入口重啟問答（`normal_exit_count=2`、`capture_overruns_recovered=3`、`capture_fatal_count=0`）；`MemAvailable` `2,542,800 → 1,934,656 kB`、CPU 溫度 `49.6 → 54.0 °C`（`~/beta-dev-c928870-fix1.eAxRpyyW/resources-{before,after}.log`） |
| Beta inventory 路徑 | [status/development.md#beta-inventory](../status/development.md#beta-inventory)（另包含本輪交付的 Boot v2.0 78 幀與 Shutdown v2.0 28 幀離線素材） |
| known limits | 既有「準備中」纜車偶發卡幀保留為觀察（USER 指示暫忽略）；51.133 s 啟動耗時中 Vision 以外等待尚未細分；Core／自有視覺素材持有人授權聲明待確認；Deploy 外部服務管理與 Beta-ext Voice R1 排於 BETA 後另行處理 |

---

## 6. 後置效果

* BETA Accepted 代表當時已納入能力的產品收斂完成。
* 正式 GA / 發行、systemd image、OTA 等後續行動，另開規劃，不以 BETA 通過直接授權。

### 6.1 Beta-ext Voice R1

Beta-ext 第一個工作包以 BETA Accepted 的 Core 為基礎，導入可選 TTS 音色。原聲仍為預設。
操作者在啟動設定中明確選用 R1，每次啟動只載入一套音色。換回原聲設定後重啟即可恢復原聲。
[Voice R1 交付](../outsource/pm_handoff/DELIVERY-VOICE-POC-R1-P5-001.md)

依模型變更契約記錄 R1 模型來源、生成設定與已知聽感限制。
[model_spec.md §5](../model_spec.md#5-accepted-risk-and-change-control)

依 `Design → Test Spec → Developer → Verify` 執行。在 Raspberry Pi 5 對待提交內容補驗直接受影響的情境。

1. 使用既有原聲設定完成一次正式對話並實際出聲，確認共用 TTS adapter 與 worker 改動後原聲仍可用。
2. 選用 R1 完成正式對話並實際出聲，再中斷一次回答，確認舊輸出停止且下一輪能出聲。
   記錄首聲等待與相關記憶體用量，若量測顯示影響整機就緒或其他功能的回應，再補驗受影響情境。
3. 選用 R1 時，缺少必要資產須得到可定位的啟動錯誤。換回原聲設定後，App 可正常重啟及出聲。

---
