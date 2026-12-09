# Deploy Management service Test Spec

- Owner：Tester
- 更新：2026-12-09
- 狀態：Deploy Verify PASS。最終候選的結果見 §5。
- 設計依據：[Deploy Management service](../implement/deploy_management.md) · [IR_review_DEPLOY_I 複審結論](../reviews/history/IR_review_DEPLOY_I.md#reviewer-複審結論2026-12-08)

## 1. 測試範圍與環境

優先驗證會影響日常使用與故障復原的行為。風險包括多開 App、接回硬體時仍有舊程序、一次按鍵觸發兩次動作、
錯誤未停住，以及 App 故障連帶使管理入口失效。已 Accepted 的 BETA 與 Voice R1 只補驗 Deploy 直接影響的路徑。

| 環境 | 執行範圍 |
| :--- | :--- |
| Linux 工作站 | `DEPLOY-T-001`–`004` 及 `008` 的自動測項。使用實際 Unix socket、CLI、App 子程序與 mock OLED／GPIO。 |
| Raspberry Pi 5 | 正式 Verify，依 USER 指示在 Pi 一併執行原規劃的 VM systemd 測試。以待提交內容重新執行適用自動測試，執行 `DEPLOY-T-005`–`008`。以正式 profile 測真實 App／硬體，以隔離的測試安裝重現程序故障。 |

工作站測試使用暫存 socket、設定與日誌。替身 App 經測試入口啟動，可控制 ready pipe、退出碼、signal 回應及另開
session 的子程序。cleanup fixture 只操作這次測試產生的程序。正式入口的 cgroup 清理只在指定 VM 或 Pi 的專用 unit 測試。
替身提供已進入指定時點的訊號，測試以該訊號和 CLI 狀態同步。重試和長期限邊界用可控單調時鐘測，真實 signal 與 wait
須使用 OS 子程序。需要加速的期限只由測試 fixture 或測試設定注入，保留本版產品固定的兩次重試與 5 秒等待。

每個 CLI 呼叫外層限 8 秒。用替身跑的單一工作站情境外層限 45 秒，精確邊界以可控時鐘推進。VM／Pi 開機至 App
ready 的觀察上限為 300 秒，單次服務停止的外層觀察上限為 170 秒。這些是測試執行上限，產品期限依設計。
清理或觀察無法完成時，保留故障位置後停止該情境，依測試設備流程清理該次 units／fixture。

## 2. 工作站自動測試

### DEPLOY-T-001 啟動、ready 與命令競爭

設計對應 [§4](../implement/deploy_management.md#4-管理狀態與競爭處理)、[§5.1](../implement/deploy_management.md#51-啟動與-ready) 與 [§7](../implement/deploy_management.md#7-本機-command-介面)。

1. 從 `IDLE` 同時送 CLI `start` 與 mock 按鈕的完整長按。替身 App 在寫 `READY` 前等待測試釋放。先查 `status`，再送第二個 `start`，最後釋放 ready pipe。
2. 讓 App 正常退出並查 `status`。用同一測試入口再從 `IDLE` 啟動一次。

**PASS**：只產生一個 App，management 的 OLED 更新與按鈕／顯示 HAL 在 spawn 前已釋放。CLI `start` 在 ready 前即有回應，回 `ACCEPTED` 或因長按先受理而回 `ALREADY_ACTIVE`。第二次 `start` 回 `ALREADY_ACTIVE` 且維持同一 App。`status` 在 ready 前為 `STARTING`，收到 ready 後才為 `RUNNING`。正常退出且清理完成後為 `IDLE`，可接受下一次啟動。

### DEPLOY-T-002 重試額度、時間與錯誤鎖定

設計對應 [§4](../implement/deploy_management.md#4-管理狀態與競爭處理) 與 [§5.4](../implement/deploy_management.md#54-retry-演算法)。

1. 使首次啟動失敗，保留一個另開 session 的替身後代，直到 cleanup fixture 觀察到已退出。把單調時鐘推進到清理完成後未滿 5 秒，再推到 5 秒並處理到期工作。
2. 第一次重試先回 ready，再經一段單調時間後異常退出。用同樣的 5 秒邊界啟動第二次重試，讓它失敗。
3. 在 `ERROR` 查 `status`，送 `start`、`restart` 及 mock 完整長按，推進超過下一次重試本應發生的時間。
4. 用獨立啟動輪次重現第一次失敗，在 `RETRY_WAIT` 送 `stop`，再推過原定重試時間。

**PASS**：清理完成前與其後未滿 5 秒均無新 spawn，到期後各只啟動一次。第一次重試達到 ready 後仍只剩一次重試，總共三次嘗試。耗盡後維持 `ERROR` 並保留最後失敗原因，CLI 啟動操作回 `APP_FAILED_LOCKED`，長按與時間推進皆不產生 App。在 `RETRY_WAIT` 停止則取消計時並回 `IDLE`。

### DEPLOY-T-003 退出分類、停止逾時與後代回收

設計對應 [§4](../implement/deploy_management.md#4-管理狀態與競爭處理) 與 [§5.1–5.3](../implement/deploy_management.md#51-啟動與-ready)。每列使用獨立啟動輪次。

| 操作 | PASS |
| :--- | :--- |
| `STARTING` 尚未寫 ready，且替身已建立 `start_new_session=True` 的後代時下 `stop`。讓 App 主程序因 `SIGTERM` 退出。 | App 主程序與後代清理完才接回管理硬體，回 `IDLE`，不進 `ERROR` 或重試。 |
| 讓未 ready 的替身先關 pipe，並在 1 秒及剩餘啟動期限內回 exit 2。另一次讓替身不寫 ready、持續存活且忽略 TERM，推進到 180 秒的 ready 期限。 | EOF 先到仍保留 `APP_EXIT_NONZERO`／exit 2。未 ready 逾時保留 `APP_READY_TIMEOUT`，10 秒 grace 到期後強制終止並完成清理，才開始計算 5 秒重試。 |
| 讓未 ready 的替身關閉 pipe 並持續存活，等待 EOF 的退出狀態觀察期限到期。 | 管理層以 `APP_READY_CHANNEL_FAILED` 分類並停止該 App。收取退出狀態與清理後才重試，保留原啟動錯誤原因。 |
| App ready 後忽略 `SIGTERM`。下 `stop`，讓工作站以可控時鐘分別觀察 120 秒前與到期時的行為。 | 期限前管理層維持停止中、硬體未接回。到期才送 `SIGKILL`，收取主程序退出並清理後代後進 `ERROR`，原因為 `APP_STOP_TIMEOUT`，沒有重試。 |
| 使已 ready 的 App exit 0，但留下仍存活、另開 session 的後代。 | 回收後才接回管理硬體並進 `ERROR`，原因為 `APP_CLEANUP_FAILED`。 |
| App 正常就緒後下 `restart`，讓替身在收到 TERM 後暫停退出，停在 `STOPPING` 時再下 `stop`，然後允許 App 正常退出。 | 重複 stop 回 `ALREADY_STOPPING`，原停止期限不變且不再送 TERM。清理完成後回 `IDLE`，沒有待執行的 restart。 |

另開 session 的測例中，另起一個不屬於測試 App 的控制程序，其在 App 清理完成後仍能回應。保留程序退出結果、
穩定錯誤碼與清理／硬體接回的先後即可。

### DEPLOY-T-004 App 設定故障隔離

設計對應 [§8](../implement/deploy_management.md#8-安裝設定與-ssh-操作)。

1. 準備語法合法的 App YAML，保留有效的 mock OLED／GPIO／按鈕設定。用 `litert_lm`，指定有效的 `runtime_python`，再將 `cognition.llm.model_path` 指向不存在的檔案。從暫存目錄啟動 management，透過 launcher 執行 App 並確認 App loader 回報模型路徑錯誤。
2. 另一次將管理使用的按鈕 pin 定義改成無效值，再啟動 management。

**PASS**：模型路徑損壞時，management 可顯示時鐘並回 `IDLE`／`status`；App 失敗按產品規則重試，耗盡後可查到最後的錯誤，management 自身保持可用。無效的管理用設定則使 management 明確啟動失敗，不回報 ready。

## 3. systemd 與實機整合

### DEPLOY-T-008 單鍵關閉 Pi

設計對應 [§6.1](../implement/deploy_management.md#61-時鐘待命時關閉-pi)。直接風險是誤關機、
取消後意外啟動 App，以及使用者確認後仍無法關機。

- 工作站用 mock GPIO 與替身關機指令驗證。單次短按換錶面，兩次快速短按保留原錶面且只進確認畫面。短按取消、逾時及
  跨越逾時才放開，均不送關機請求且不啟動 App。重新進入確認畫面後完成長按，才送一次
  請求。請求期間工程指令不得啟動 App。模擬關機請求失敗時，確認 OLED 提示且可重試。
- Pi 使用正式服務帳號、按鈕及 OLED。先確認原短按換錶面與一般長按起停 App，再從時鐘
  進入關機確認，先取消一次，再從時鐘重做並確認。觀察 OLED 及 Pi 完成正常關機，
  重新開機確認原本的開機流程可用。操作關機期間請勿拔電。

### DEPLOY-T-005 真實開機、服務停止與故障清理

設計對應 [§3](../implement/deploy_management.md#3-程序與-systemd-配置) 與 [§5.3](../implement/deploy_management.md#53-殘留-workers)。

1. 依 Deploy 安裝說明安裝管理 unit、開機 unit 與 CLI，啟用兩個 units。在 VM 使用替身 App，觀察真實開機後的本次開機 journal、boot unit 與 `sbdctl status`。Pi 正式 profile 也做一次從實際開機到可用。
2. 在專用測試 unit 內，用不隨 App 主程序退出的替身後代重現異常。先讓 App 退出，觀察 management 的回收結果。另起一輪，只向 management 的 MainPID 送 `SIGKILL`，例如 `sudo systemctl kill --kill-whom=main --signal=SIGKILL snowboard-management.service`。重新連線，查 `sbdctl status`、本次開機的 boot unit journal 及原 App／後代的存活狀態。
3. 管理服務恢復後用 CLI 再啟動 App。讓替身正在收斂顯式 `stop` 時執行 `systemctl stop snowboard-management.service`，觀察本次停止沿用原期限且不重啟。確認收斂後，從隔離的 SSH session 以有效測試設定直接啟動正式 management entry，驗證它拒絕在其他 cgroup 啟動。測試期間保持獨立的觀察連線。

**PASS**：開機後 boot unit 在管理入口 ready 之後只啟動 App 一次。故障後舊 App 與另開 session 的後代皆退出，收回已退出孤兒不會誤判而使 management 崩潰。只殺 management 時 systemd 清完整組再啟動管理服務，回 `IDLE`，同次開機不重送 App start。人工停止後 service 為 inactive，沒有殘留 App 或自動重啟。正式入口在其他 cgroup 啟動時非零退出，既有 SSH session 持續可用。

### DEPLOY-T-006 SSH 工程帳號與私有安裝

設計對應 [§7](../implement/deploy_management.md#7-本機-command-介面) 與 [§8](../implement/deploy_management.md#8-安裝設定與-ssh-操作)。

1. 使用部署指定的服務帳號及一個不同的工程群組成員，維持安裝目錄的私有權限。由工程帳號直接執行獨立的 `sbdctl status` 及從待命 `sbdctl start`。退出該 SSH 連線，再連線查 `status`。
2. 由有權限的操作者停止 management unit，確認 `sbdctl status` 明確回服務不可達。以服務帳號執行已安裝的 `run.sh`，讀取 App log，再正常停止人工 App。啟動 management unit 並用工程帳號再次啟動 App。

**PASS**：工程帳號在私有 App 目錄無法存取的前提下仍可使用 `sbdctl`，SSH 退出後 App 仍為 `RUNNING`。服務停止時 CLI exit 4。人工 App 與管理服務恢復後的 App 都能正常啟停並寫入其 log，原 App 設定與 log 權限維持私有。VM 採替身與隔離安裝目錄先驗操作模型，Pi 用實際 `run.sh` 與 App log 完成驗證。

### DEPLOY-T-007 Pi OLED／按鈕與正常使用

設計對應 [§2](../implement/deploy_management.md#2-已確認的產品契約) 與 [§6](../implement/deploy_management.md#6-oled-與按鈕交接)。

1. 以正式 App profile 對應 `DEPLOY-T-005` 的正常開機，確認 App ready 時可用。用現有對話按鈕完成一次會出聲的對話，再長按使 App 正常退出，持續觀察 OLED 與 `status`。
2. 在時鐘待命觀察一次跨分鐘更新。做一次短按後查狀態，再完整長按啟動 App。另以讓手勢跨越資源交接的操作驗證 release：在 App 運作時按住按鈕並用 CLI 停 App，等時鐘出現後再放開，之後才施作下一次完整長按。
3. 使用可還原的測試設定，令有效的管理設定搭配一個無效的 App-only 模型路徑。在 `IDLE` 啟動 App，等待錯誤停留後檢查 OLED，長按及 CLI start 嘗試一次。保留現場判讀後，復原正常設定並依設計 §8 的工程操作恢復服務。

**PASS**：App ready 後能正常對話出聲。退出時舊音訊停止，OLED 回時鐘，時間更新及位移可讀、無裁切或明顯閃爍。待命短按和交接後的單獨 release 不會啟動 App，下一次完整長按可以啟動且不會被 App 當成停止。同次交接沒有重複啟動，App 能使用原 OLED 與按鈕。重試耗盡後螢幕保留簡短 App 錯誤與處理提示，沒有原始例外、私有路徑、對話或憑證，長按和 CLI start 都無法解除。按工程流程復原後可以正常啟動。

## 4. 結果判定與 Developer 交付

Developer 需提供 §2 的可重複執行測試入口、VM／Pi 安裝與復原步驟，以及會產生上述情境的替身 App。
適用的 launcher 與按鈕回歸沿用現有測試，至少包括 [launcher](../../tests/test_app_launcher.py) 與
[GPIO 按鈕來源](../../tests/test_m3_button_source.py) 直接受影響的案例。實作完成後以其實際 pytest 路徑和安裝方式填入執行紀錄。

正式結果以 Test ID 記 `PASS`、`FAIL` 或 `INCOMPLETE`，只保留判定所需的狀態、穩定錯誤碼、次數、必要時間、
人工判讀與原始日誌位置。工作站或 VM 的結果只能支援開發收斂。待提交的相同內容須在 Pi 完成所有適用測試，
任一必要場景未執行或未通過均不可宣告 Deploy Verify PASS。

## 5. Deploy Verify — PASS，2026-12-09

基礎為 `f2fec8a`，加本次 Deploy 變更。工作站及 Raspberry Pi 5 各 **58 passed**。兩端以
`PYTHONPATH=src <python> -m pytest -o addopts= --timeout=60 -q tests/test_deploy.py tests/test_app_launcher.py tests/test_app_install.py tests/test_m3_button_source.py tests/test_config.py`
執行。Pi 以服務安裝的 Python 及既有測試依賴執行。

Pi 證據根目錄為 `~/deploy-dev-20261208.6SUYcvc4`，本輪 Verify 日誌在 `verify.YZTHZl/`。

| Test ID | 結果 | 證據 |
| :--- | :--- | :--- |
| `DEPLOY-T-001`–`004` | PASS | `verify.YZTHZl/pytest.log` 涵蓋命令競爭、硬體交接、重試、停止及設定故障隔離。 |
| `DEPLOY-T-005` | PASS | `startup.journal` 記錄實體開機只送一次 start 並達 `RUNNING`。`systemd-verify.log` 記錄後代清理、管理程序異常後回 `IDLE`、服務停止收斂及 cgroup 外入口拒絕。 |
| `DEPLOY-T-006` | PASS | `systemd-verify.log` 記錄獨立工程帳號可啟動 App，但無法讀取私有設定。跨 SSH 後的狀態及人工啟停證據分別見既有 `engineering-reconnected.json` 與 `native-manual-result.txt`。 |
| `DEPLOY-T-007` | PASS | USER 確認按鈕啟停、實體對話出聲、回時鐘、跨硬體交接的手勢隔離及錯誤畫面。見 `held-button-release-monitor.log`、`app-exit-color-idle.json` 與 `real-model-{error,locked}.json`。 |
| `DEPLOY-T-008` | PASS | `verify.YZTHZl/pytest.log` 驗證連按、取消、10 秒逾時、關機畫面及失敗復原。USER 確認新版 OLED、取消、正常關機與重開。 |
