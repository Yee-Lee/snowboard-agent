---
requestor: Reviewer
owner: Designer
status: Resolved
severity: Blocking
---

# IR_review_DEPLOY_I — Deploy Management service 設計審查

- Date: 2026-12-08
- Target: [`docs/implement/deploy_management.md`](../../implement/deploy_management.md)
- Reference authority: [`docs/arch.md` §5.4](../../arch.md#54-gpio-分流)、[`docs/implement/ch11_error_logging.md`](../../implement/ch11_error_logging.md)
- Disposition: `Resolved`（4 Blocking / 1 Advisory 全數收斂）
- Next owner: **Designer**（更新設計狀態與 `docs/status/current.md`，依流程推進至 Test Spec）

## Blocking findings

### B1. 終止逾時缺 App 主程序 `SIGKILL` 收斂鏈，且 `STARTING` 期間 `sbdctl stop` 與 `main.py` signal handler 安裝時序衝突

- **依據與位置**：`docs/implement/deploy_management.md` §4（`STOPPING` 狀態與文字）、§5.1、§5.2、§5.3；`src/sbd/main.py:116-140`；`src/sbd/adaptor/framed_child.py:185-194`；`src/sbd/cognition/litert_lm/adapter.py:143-153`。
- **可重現證據**：
  1. `src/sbd/main.py` 在 `await rm.start()` **完成之後**才呼叫 `loop.add_signal_handler(SIGINT/SIGTERM, ...)`；但 `rm.start()` 期間已依序啟動 `core.display`、`core.gpio` 與多個 `start_new_session=True` 的 child workers。因此整個數十秒的 `STARTING` 模型載入期間收到 `sbdctl stop` 的 `SIGTERM` 時，App 主程序會被預設處置立即終止（`-15`），不跑 `rm.stop_all()`，必然遺留已起 workers 在 cgroup。§5.2 同時把「尚未裝妥 handler 的顯式 SIGTERM 視為主動停止」與「正常退出仍需強制清理殘留程序視為 `APP_CLEANUP_FAILED` 進 ERROR」並列，未界定早停留下孤兒時應回 `IDLE` 還是鎖進 `ERROR`。
  2. §5.2 僅定義 `sbdctl stop` 給 App 120s 上限與「顯式停止逾時亦進 ERROR」，§5.3 則以「App 主程序退出後」為前提；文件未規定 **120s 停止逾時（或 §5.1 ready 逾時／無效訊息／EOF 仍存活）時，管理層如何對仍存活的 App 主程序升級 `SIGKILL` 並完成 `wait()`**。此外，§4 未明訂：`STOPPING`（含待執行 `restart` 意圖）再收 `sbdctl stop` 須取消待重啟意圖；以及 management 自身收到 `SIGTERM` 時若已在 `STOPPING` 須沿用現行停止 deadline（避免重算 120s 超過 `TimeoutStopSec=150s`）。
- **預期／實際與影響**：
  - 預期：任何回 `IDLE`／進 `RETRY_WAIT`／進 `ERROR` 並接回 OLED 之前，App 主程序與全部 workers 必須確認終止；`STARTING` 期間合法 `sbdctl stop` 可乾淨回 `IDLE`；`restart` 後再下 `stop` 不會繼續啟動。
  - 實際：卡死不退的 App 逾時後無強制終止契約，會與 management 競爭 OLED／GPIO；`STARTING` 期間停機易誤鎖 `ERROR`；`systemctl stop` 有超時被 systemd 硬殺風險。
- **首選修正**（直接補入 §4、§5.1–§5.3）：
  1. 定義統一終止收斂鏈：所有需終止存活 App 的路徑（`STOPPING` 120s 逾時；§5.1 ready 逾時／無效訊息／EOF 仍存活，建議給較短 grace 如 10s）皆執行 `SIGTERM` → 逾時對 App 主程序送 `SIGKILL` + 上限 5s `wait()` → 執行 §5.3 cgroup 殘留清理（5s TERM + 5s KILL）。主程序或殘留程序仍無法清除則走 §5.3 非零退出，絕不帶活體 App 接回硬體。
  2. 明訂早停規則：`STARTING` 尚未收到 `READY\n` 前受顯式 `SIGTERM` 終止時，由 §5.3 清完殘留 workers 即回 `IDLE`（不判 `APP_CLEANUP_FAILED`）；僅已 `RUNNING` 後正常 exit 0 卻殘留 workers 才判 `APP_CLEANUP_FAILED` 進 `ERROR`。（若另於 `run_app()` 啟動早期安裝可取消 `rm.start()` 的 `SIGTERM` handler 屬可接受補強，但管理層仍須維持上述收斂規則。）
  3. 明訂：`STOPPING` 收到重複 `sbdctl stop` 不重送 signal、取消任何待執行 `restart` 意圖並回冪等成功；management 自身收到 `SIGTERM` 時若已處於 `STOPPING` 沿用剩餘期限，使總收斂上限（`120 + 5 + 10 = 135s`）低於 `TimeoutStopSec=150s`。
- **最低驗收**：§4／§5 明訂上述路徑、時間預算與硬體接回前置條件；後續 Test Spec 覆蓋「忽略 SIGTERM 的替身 App 被 SIGKILL 清理後才進 `ERROR`」與「`STARTING` 期間 `sbdctl stop` 清理子程序後回 `IDLE`」。

### B2. Management 載入 App config 與既有 `load_config()`／`DisplayDriver` 耦合，且與「不計算 digest」契約矛盾

- **依據與位置**：`docs/implement/deploy_management.md` §6、§8；`AGENTS.md`（禁止新增自動 digest、且不得重開已 Accepted 階段）；`src/sbd/core/config/loader.py:226-276`；`src/sbd/core/config/validate.py:59-74, 265-311, 507-511`；`src/sbd/core/display/ssd1351/driver.py:127-135, 171-178`。
- **可重現證據**：
  1. §8 寫「management 從同一 App config 載入既有 GPIO／OLED／按鈕設定… 不計算任何內容 digest」。
  2. 現行 `load_config()` 會跑完整 `validate_config()`，驗證所有 App-only 子系統（LLM／ASR／TTS／Vision 模型與 runtime 路徑、ALSA、外部 MQTT 與 `.env` `SBD_MQTT_PASSWORD`），並於 `_validate_ssd1351()` 計算 `libdisplay.so` SHA-256。
  3. 已 Accepted 的 `DisplayDriver.start()` 自身在每次 `start()` 仍會執行 `_verify_artifact()` 計算 `libdisplay.so` SHA-256。
- **預期／實際與影響**：
  - 預期：App-only 設定或資產損壞只應使 App 啟動失敗並由 management 顯示 `ERROR`，不得導致 management 無法 `READY=1`；且 management 不得違反 `AGENTS.md` 新增自動 digest 或誤改已 Accepted 的 M3 `DisplayDriver`。
  - 實際：若直接呼叫 `load_config()`，任何 App-only 設定錯誤（如 LLM 模型路徑失效或 `.env` 缺 MQTT 密碼）都會讓 management 自身啟動失敗，連時鐘、`sbdctl status` 與錯誤畫面全部失效；且 §8 措辭與既有 `DisplayDriver.start()` 衝突，導致實作邊界不明。
- **首選修正**（直接修訂 §8）：
  1. 明確要求 management 使用專屬局部載入函式讀取 App YAML，**只解析與驗證** `core.display`、`core.gpio`、`input_sources.button`（相對路徑依 App YAML 目錄解析），**不**驗證 LLM／ASR／TTS／Audio／Camera／MQTT，也**不**載入 `.env`。
  2. 明寫 forward-only 邊界：管理層設定與局部載入器不新增任何內容 digest 檢查；已 Accepted 的 `DisplayDriver` 直接沿用不重開 M3 改寫。
- **最低驗收**：§8 載明局部設定載入邊界與 `DisplayDriver` 沿用規則；工作站測試可驗證「App YAML 的 LLM／ASR 路徑故意失效時，management 仍可正常啟動進時鐘，啟動 App 失敗後收斂至 `ERROR`」。

### B3. §5.3 cgroup 全體清殺缺專屬 service cgroup 防呆與 subreaper zombie 回收順序

- **依據與位置**：`docs/implement/deploy_management.md` §5.3、§9。
- **可重現證據**：
  1. §5.3 要求 management 列出本 unit cgroup 的所有其他程序並送 `SIGTERM` → `SIGKILL`，但 §9 同時要求在 Linux 工作站直接跑 management（不安裝 systemd 服務）。在非專屬 service cgroup（如開發機 `session-*.scope` 或 SSH 終端）掃描 `/proc/self/cgroup` 並清殺其餘 PID，會直接殺掉 `pytest`、SSH shell 與宿主桌面程序。
  2. §5.3 同時啟用 Linux `PR_SET_CHILD_SUBREAPER` 並以重讀 cgroup 成員為空作為清理完成判據。但 Linux cgroup v2 `cgroup.procs` 會持續列出已被 subreaper 接管、**尚未 `waitpid()` 回收的 zombie**；若清理迴圈未先回收 zombie 再重讀成員，已退出的孤兒 worker 會卡滿 10 秒並誤觸「無法清理」而使 management 非零崩潰。
- **預期／實際與影響**：
  - 預期：工作站測試安全隔離不碰外部程序；Pi 真實 cgroup 清理能立即識別已退出孤兒並收斂。
  - 實際：工作站測試或誤手動啟動會誤殺宿主 session（嚴重環境風險）；Pi 故障後殘留孤兒退出變 zombie 時會誤判清理失敗，引發管理層崩潰重啟回時鐘而非保留 `ERROR`。
- **首選修正**（直接補入 §5.3）：
  1. **專屬 cgroup fail-closed 防呆與測試接縫**：正式模式的 cgroup 掃描／清殺必須先確認自身位於設定的專屬管理 service cgroup（且由 systemd 啟動），否則拒絕執行廣域 cgroup 清殺並失敗退出；工作站測試透過注入的隔離 process-cleanup 接縫（僅追蹤該次啟動產生的後代，搭配 subreaper）驗證清理順序，真實 cgroup 清殺於 VM／Pi systemd 驗證。
  2. **reap-before-recheck 順序**：在 `await proc.wait()` 完成後，清理迴圈每次重讀 cgroup 成員前皆執行非阻塞 `waitpid(-1, WNOHANG)` 回收已退出的 subreaper 孤兒；App 執行期間若需回收已死孤兒，只得依明確非直接 child PID 回收，禁止無差別 `waitpid(-1)`。
- **最低驗收**：§5.3 補齊防呆與 zombie 回收順序；工作站測試能安全驗證 `start_new_session=True` 替身後代清理；VM／Pi 測試驗證孤兒退出後不誤觸管理層崩潰。

### B4. 服務帳號／工程群組權限模型與 `scripts/install_app.py`（`0700`/`0600`/`umask 077`）直接衝突

- **依據與位置**：`docs/implement/deploy_management.md` §3.1、§3.2、§7、§8；`scripts/install_app.py:84, 117-129`。
- **可重現證據**：
  1. `scripts/install_app.py` 固定以 `0o700` 建立 `<prefix>` 與 `<prefix>/logs`、以 `0o600` 建立 `<prefix>/config.local.yaml`，且產出的 `run.sh` 寫死 `umask 077`。
  2. §7 要求「socket 由服務帳號與安裝指定的工程群組持有，mode `0660`」、§8 要求「手動安裝與執行 `run.sh` 維持原流程」、「一般工程帳號需具 socket 群組權限」、「停服務後可人工啟動既有 `run.sh`、查 log 或更新」。
  3. 當服務帳號與 SSH 工程帳號分離時：(a) 工程帳號無法穿越 `0700` 的 `<prefix>`，無法執行放在 `<prefix>` 內的 `sbdctl`、跑 `run.sh` 或讀 `logs/application.log`；(b) 若以不同帳號（或 `sudo` root）執行 `run.sh`，其建立／輪替的 `logs/application.log` 會變更擁有權，導致恢復服務後 App 開 log 失敗；(c) §3.1 未設定 `Group=<engineering-group>`（非 root 服務帳號未隸屬該群組時無法 `chgrp` socket），§3.2 `snowboard-app-boot.service` 亦未設定非 root `User=`/`Group=`。
- **預期／實際與影響**：
  - 預期：不放寬既有 `install_app.py` 私有權限下，SSH 工程帳號可執行 `sbdctl`，且停服務手動執行 `run.sh`／查 log 後能正常恢復服務。
  - 實際：獨立服務帳號部署時，SSH `sbdctl`、手動 `run.sh`、查 log 與服務恢復皆會權限失敗。
- **首選修正**（直接補齊 §3.1、§3.2、§7、§8）：
  1. `snowboard-management.service` 與 `snowboard-app-boot.service` 皆明確設定 `User=<service-user>`、`Group=<engineering-group>`；management unit 搭配 `RuntimeDirectoryMode=0750` 與 `UMask=0007`（App 端仍由 `run.sh` 內既有 `umask 077` 維持私有）。
  2. `sbdctl` 安裝於工程群組可執行的獨立入口（僅需 Python stdlib 連 Unix socket，不依賴存取 `0700` 的 `<prefix>/.venv` 或 `config.local.yaml`）。
  3. §8 SSH 操作明訂：保留 `install_app.py` 既有 `0700`/`0600`/`umask 077`；服務帳號與 SSH 帳號不同時，停服務後手動執行 `run.sh` 與檢視 `logs/application.log` 必須以同一服務帳號執行（如 `sudo -u <service-user> <prefix>/run.sh`），避免破壞檔案擁有權（若 Pi 單機以同一非 root 帳號作為服務帳號，亦一併明註）。
- **最低驗收**：§3／§7／§8 的 unit 欄位、`sbdctl` 入口路徑與 SSH 操作在 `install_app.py` 現行權限下完全自洽，且 Pi Verify 覆蓋工程帳號 `sbdctl` 與停服務手動執行後恢復服務。

## Advisory findings

### A1. Ready pipe EOF 與 `proc.wait()` 競態導致啟動退出碼誤判（§5.1）

- **位置**：`docs/implement/deploy_management.md` §5.1。
- **說明**：App 啟動失敗（如 `exit 2`／`exit 3`）時，Linux 常在 `proc.wait()` 交付退出狀態前先關閉 pipe 寫端觸發 EOF。建議於 §5.1 明註：管理層收到未含 `READY\n` 的 pipe EOF 時先短暫等待（如 1 秒）確認子程序是否正在退出，若是則依實際退出碼歸類 `APP_EXIT_NONZERO`／`APP_SIGNALLED`，避免把一般啟動失敗誤報為 `APP_READY_CHANNEL_FAILED`。

## Designer 修訂回覆（2026-12-08）

- **B1**：§4、§5.2、§5.3 定義停止期限、App 主程序 `SIGTERM → SIGKILL → wait()`、後代清理及接回硬體的順序。正常早停清理後回 `IDLE`。重複 stop 取消待執行的 restart 或 retry，沿用剩餘期限。內層停止上限為 135 秒，外層為 150 秒。§3.1 採 `KillMode=mixed`，使正常 unit 停止時先由 management 停 App，管理層退出或超時時仍由 systemd 清理整組程序。 [設計 §3.1](../../implement/deploy_management.md#31-management-unit) · [設計 §5.2](../../implement/deploy_management.md#52-正常停止與失敗)
- **B2**：§8 的局部載入器只處理 OLED／GPIO／按鈕三段設定。App 自行載入 `.env` 並驗證模型與其他設定，App-only 錯誤不阻止 management 進待命。局部載入器不新增 digest，既有 SSD1351 driver 的驗證維持原行為。 [設計 §8](../../implement/deploy_management.md#8-安裝設定與-ssh-操作)
- **B3**：§5.3 將正式清理限制在 systemd 確認的專屬 cgroup，工作站注入只追蹤本次啟動後代的 fixture。等待 App 主程序完成後，先回收已退出後代，再重讀活程序。`cgroup.procs` 實際不列 zombie，回收與判定活成員是兩個獨立步驟。 [設計 §5.3](../../implement/deploy_management.md#53-殘留-workers) · [Linux cgroup v2](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html#processes)
- **B4**：兩個 unit 使用指定的服務帳號與工程群組。獨立安裝的 `sbdctl` 可透過 socket 操作，原 App 目錄與檔案保持私有。人工啟動和查閱私有 App log 使用服務帳號，維持檔案擁有權。 [設計 §7](../../implement/deploy_management.md#7-本機-command-介面) · [設計 §8](../../implement/deploy_management.md#8-安裝設定與-ssh-操作)
- **A1**：無 `READY` 的 EOF 最多等待 1 秒或剩餘啟動期限，取較短者。有退出狀態時以實際退出原因分類。 [設計 §5.1](../../implement/deploy_management.md#51-啟動與-ready)

## Reviewer 複審結論（2026-12-08）

- **B1 (`Resolved`)**：§3.1（`KillMode=mixed`）、§4、§5.2 已建立統一終止收斂鏈（`SIGTERM` → `SIGKILL` + 5s `wait()` → §5.3 cgroup 清理，內層上限 135s < `TimeoutStopSec=150s`），明確區分 `STARTING` 早停回 `IDLE` 與 `RUNNING` 殘留進 `APP_CLEANUP_FAILED`，並補齊重複 `stop` 取消 pending `restart`/`retry` 及沿用剩餘期限；§9 風險表亦已同步補齊驗收項。
- **B2 (`Resolved`)**：§8 已改採管理層專用局部載入器，只投影與驗證 `core.display`、`core.gpio`、`input_sources.button`，App-only 錯誤與 `.env` 留由 App 啟動處理，不拖垮 management；同時明確區分管理層不新增 digest 與沿用既有 Accepted SSD1351 `DisplayDriver`，§9 已納入對應驗證。
- **B3 (`Resolved`)**：§3.1 與 §5.3 已固定專屬 cgroup `/system.slice/snowboard-management.service` 與 fail-closed 驗證，工作站隔離採注入 cleanup fixture 不碰宿主 cgroup；主程序 `wait()` 後先 `waitpid(-1, WNOHANG)` 回收已退出後代再重讀 `cgroup.procs`，並以 pidfd 加專屬 cgroup 二次確認防 PID 重用，無 regression。
- **B4 (`Resolved`)**：§3.1、§3.2、§7、§8 已統一兩個 unit 的 `User=<service-user>`／`Group=<engineering-group>` 與 `RuntimeDirectoryMode=0750`／`UMask=0007`，`sbdctl` 改為獨立安裝於 `/usr/local/bin/sbdctl`（僅用系統 stdlib 連 socket），保留 `install_app.py` 私有權限並以 `sudo -u` 維護手動操作與 log 擁有權。
- **A1 (`Resolved`)**：§5.1 已補入無 `READY\n` EOF 最長等 `min(1s, 剩餘啟動期限)` 並優先採用實際退出狀態之規則，§9 同步覆蓋。

結案：全部 findings 已收斂，未引入新 Blocking regression。本單狀態更新為 `Resolved` 並移至 `docs/reviews/history/`；後續交回 **Designer** 更新設計文件狀態與 `docs/status/current.md`。
