# Deploy — Management service 設計

- 更新：2026-12-08
- Owner：Designer
- 狀態：設計複審已結案，Test Spec 已制定。 [複審結論](../reviews/history/IR_review_DEPLOY_I.md#reviewer-複審結論2026-12-08) · [Deploy Test Spec](../test_spec/test_spec_DEPLOY.md)
- 需求來源：USER 本輪 Deploy 討論。與 Beta-ext Voice R1 分線，不改其設計、驗收或交付。

## 1. 價值、風險與範圍

讓 Pi 不依賴 SSH 終端即可啟動、停止與恢復 App；SSH 保留為 engineering 入口。
直接處理的產品風險為：重複啟動占用硬體、異常後殘留 worker、管理層與 App 同時寫 OLED／
占用按鈕、停止長按被當成重新啟動、無限 restart，以及錯誤被時鐘掩蓋。

本工作包包含常駐 management service、本機 `sbdctl`、開機啟動服務、OLED 時鐘／App 錯誤、
硬體交接、App retry 與時鐘待命時以單鍵安全關閉 Pi OS。排除外部服務／MQTT 部署、OTA、OS image、實體電源控制、
Web UI、遠端控制協定與額外 debug mode。程式／模型更新先由 SSH 人工處理。

沿用 [arch §5.4](../arch.md#54-gpio-分流) 的 external launcher 邊界：App 不執行 self-restart；
既有 App State Manager／Resource Manager 的 shutdown、內部 recovery 與 fatal exit 不搬入管理層。
本文件的狀態均為管理程序狀態，不是新的 App SM state。

## 2. 已確認的產品契約

1. management 由 systemd 開機啟動，常駐；每次啟動都從時鐘待命開始。
2. 另一個開機服務等 management ready，送一次 `sbdctl start`。management 崩潰重啟不重送。
3. 時鐘代表目前沒有 App 錯誤、可接受啟動；時鐘待命時長按或 command 可啟動 App。
4. management 建立 `run.sh` 子程序；App 運作期間讓出 OLED／GPIO 等 App 所需資源。
5. App 正常退出並完成清理後回時鐘。一般非零退出或 signal 終止依 §5 分類，顯式早停與清理失敗也依該節判定。
6. 每次明確啟動提供兩次重試，含首次最多三次嘗試；每次清理完成後等 5 秒再重試。
   運作期間不因 ready 或穩定時間補回次數。
7. 額度耗盡後停留 App 錯誤畫面，不再自動重試、不回時鐘；長按及一般 start 不得解除。
   等 Pi 重啟或 SSH 工程介入。
8. management 崩潰時，由 systemd 一併清理 App 與子程序，再重啟 management 至時鐘待命。
   不跨 management 重啟保存 App 錯誤／額度；此行為依 USER 明確指定。
9. 按鈕重新交給任一接收者後，先確認放開，下一次完整長按才有效。
10. 不新增 debug mode；SSH 可使用 systemctl、journalctl、既有 App log 與手動啟動工具。

## 3. 程序與 systemd 配置

```text
systemd
├─ snowboard-management.service
│  └─ management（main PID）
│     └─ run.sh → App（launcher exec，保留可等待的直接 child）
│        └─ Audio／LLM 等 workers
└─ snowboard-app-boot.service（oneshot，只送 start，不持有 App）
```

### 3.1 Management unit

設計使用 system-level `snowboard-management.service`：

| 欄位 | 設計值／責任 |
| :--- | :--- |
| `Type=notify`、`NotifyAccess=main` | 只有 management 發出 `READY=1`；App 不繼承 `NOTIFY_SOCKET` |
| `ExecStart` | 安裝 venv 的 Python 執行 management entry，使用絕對 config 路徑及 `<prefix>/src` 作為 Core import 路徑 |
| `Restart=on-failure`、`RestartSec=5s` | 異常重啟 management；人工 stop 不重啟 |
| `StartLimitIntervalSec=0` | management 不設 App 式 retry limit；持續失敗仍間隔 5 秒並記 journal |
| `Slice=system.slice`、`Delegate=no` | 專用 cgroup 固定為 `/system.slice/snowboard-management.service`，App 與 workers 留在該 cgroup |
| `KillMode=mixed`、`SendSIGKILL=yes` | unit 停止時由 management 先收 `SIGTERM` 並依 §5 停 App。management 已退出或外層期限耗盡時，由 systemd 對整個 unit cgroup 清理殘留程序 |
| `TimeoutStartSec=30s` | 管理層初始化上限，不包含 App 模型載入 |
| `TimeoutStopSec=150s` | 外層最終清理上限，包含管理層收斂；與 §5 的內層期限保留餘裕 |
| `RuntimeDirectory=snowboard`、`RuntimeDirectoryMode=0750`、`UMask=0007` | systemd 建立 `/run/snowboard`，讓工程群組可進入並連線。服務停止後清除，App 仍採 `run.sh` 的 `umask 077` |
| `User=<service-user>`、`Group=<engineering-group>` | 固定非 root 服務帳號，指定工作目錄及實際需要的 GPIO／SPI／audio 裝置權限 |

送出 READY 前，須確認 §5.3 的專屬 cgroup、完成 management config 載入及 OLED／按鈕初始化、
畫出初始時鐘，並使 command socket 與事件處理 loop 可用。初始化失敗以非零退出。硬體接回失敗亦視為
management failure，不假裝顯示了時鐘；詳細原因由 journal 取得。

systemd 的 ready ordering、oneshot 及 cgroup 清理行為依
[systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html) 與
[systemd.kill](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html)。
交付須在目標 Pi 的實際 systemd 版本檢查 unit 相容性。

### 3.2 開機 start unit

`snowboard-app-boot.service` 採 `Type=oneshot`、`RemainAfterExit=yes`、`Restart=no`，
`Wants=` 與 `After=snowboard-management.service`，兩個 unit 均由 `multi-user.target` 帶起。
boot unit 使用同一組 `User=<service-user>`、`Group=<engineering-group>`。`ExecStart` 只執行
`/usr/local/bin/sbdctl start`。command 本身不會隱式啟動 management。

不得使用 `PartOf=`、`BindsTo=`、management 的 `ExecStartPost=` 或其他會在 management
重啟時重送 start 的連動。oneshot 送出成功即保持 active，不因 App 正常退出或管理層重啟而重跑。
若首次開機時管理層未 ready／start 失敗，boot unit 留下失敗紀錄，不自行補送；management
之後恢復時鐘後可由長按或 SSH 啟動。每次 OS 開機重新執行一次，人工重跑 boot unit 屬工程操作。

## 4. 管理狀態與競爭處理

所有 command、GPIO 操作、child exit 與 timer 進入單一序列化狀態處理器。等待程序或硬體 IO
不得阻塞 command loop；轉換時先記錄狀態，再排程操作，禁止第二個並行 spawn。

| 狀態 | OLED owner／內容 | 可接受行為與轉換 |
| :--- | :--- | :--- |
| `IDLE` | management／時鐘 | start 或新長按 → `STARTING`；stop 無動作 |
| `STARTING` | 釋放前 management，釋放後 App／既有 Boot | ready → `RUNNING`；退出 → §5；stop → `STOPPING` |
| `RUNNING` | App／既有產品畫面 | 正常退出 → 清理 → `IDLE`；異常退出 → §5；stop → `STOPPING` |
| `STOPPING` | App 直到程序清理完 | 按 §5 判定正常停止、啟動失敗或停止失敗。完成清理後才進 `IDLE`、`RETRY_WAIT` 或 `ERROR`，或執行仍有效的 restart |
| `RETRY_WAIT` | management／重新啟動中 n/2 | 清理後 5 秒 → `STARTING`；stop 取消 timer → `IDLE` |
| `ERROR` | management／App 錯誤 | start／restart／長按拒絕；stop 不清除錯誤；status 可用 |
| `POWERING_OFF` | management／關機中 | status 可用；啟停指令回 `BUSY`。關機請求失敗則回 `IDLE` |

`STARTING`／`RUNNING` 的 start 回報 `ALREADY_ACTIVE`，不重置額度；`STOPPING`／
`RETRY_WAIT` 的 start 回報 `BUSY`。restart 只在正常停止與清理完成後啟動新一輪。
`STOPPING` 再收到 `stop` 時，取消待執行的 restart 或 retry 並回 `ALREADY_STOPPING`。
重複 stop 沿用既有停止期限與清理結果。
STARTING／STOPPING／RETRY_WAIT 收到 restart 回 BUSY；ERROR 回 APP_FAILED_LOCKED。
IDLE 的 restart 等同 start。

management 收到自身 SIGTERM／SIGINT 時，關閉新操作 admission 並取消 retry／restart。
若已在 `STOPPING`，沿用當下階段的剩餘時間。App 收斂後，釋放管理硬體並直接退出。
尚未產生 App 的啟動工作一併取消。若 spawn 已開始，先取回 child handle，再走 §5 終止流程。

## 5. App spawn、ready、退出與清理

### 5.1 啟動與 ready

使用 `asyncio.create_subprocess_exec()` 執行安裝的 `run.sh --config <固定路徑>`，
不用 shell 拼接命令、不接受 command 指定可執行檔或任意參數。沿用既有 launcher 的 exec 行為。
management 不初始化 Audio／Camera／LLM，也不建立 App 的 State Manager／Resource Manager。

啟動先停止／await management 的 OLED 更新 task、關閉 display HAL、解除按鈕註冊並關閉 GPIO
HAL，確認完成才 spawn。spawn 失敗也算一次失敗嘗試；不殘留半開硬體 owner。

程序建立不等於 App ready。新增僅限管理啟動使用的 `--ready-fd` launcher 參數與繼承 pipe FD；
`run_app()` 可選 ready callback 在現有 resource startup 完成、shutdown signal handler 裝妥的
ready 點呼叫一次，寫入固定 `READY\n` 後關閉 FD。不解析 App log，不用 sleep 推定 ready。
無 callback 的既有手動入口行為不變；FD 不轉交 workers，且每次 attempt 各用自己的 pipe。
ready 通知失敗時 App 記 operational warning 並繼續，管理層依自己的退出／逾時判斷收斂。

啟動期限預設 180 秒，從 spawn 開始以 monotonic clock 計算。ready 與 exit 同時交付時先處理 exit。
收到未含 `READY\n` 的 EOF 時，先讀取既有 App wait 結果，若尚未交付則最多等 1 秒或剩餘啟動期限，取較短者。
期間若收到退出狀態，以實際 exit code 或 signal 分類。若 App 仍活著，EOF 或無效訊息記為
`APP_READY_CHANNEL_FAILED`，啟動逾時記為 `APP_READY_TIMEOUT`。若 EOF 正在等待退出結果且啟動期限先到，
以 `APP_READY_TIMEOUT` 分類。這些啟動失敗使用 §5.2 的 10 秒停止期限，清理後才走 retry。
若 management 已先接受使用者的 stop，忽略後續的 ready／EOF 與啟動期限事件。

### 5.2 正常停止與失敗

共用同一個 App 終止流程：

1. 對仍存活的 App 主程序送一次 `SIGTERM`。操作者 stop／restart 或管理服務退出給 120 秒，
   ready channel 失敗或啟動逾時給 10 秒。若 App 已退出，直接收取退出結果。
2. 期限到而 App 仍存活時，對主程序送 `SIGKILL`，最多再等 5 秒完成 `wait()`。
   若主程序仍無法終止或收取退出狀態，由 management 非零退出，交 systemd 清理整組程序。
3. App 主程序的 `wait()` 完成後，清理 §5.3 的殘留 workers。只有整組清理完成才可接回硬體、
   畫時鐘或錯誤、開始 retry 計時或 spawn 下一個 App。顯式停止最長為 `120 + 5 + 10 = 135` 秒，
   為 unit 的 `TimeoutStopSec=150s` 保留餘裕。重複 stop 或 unit stop 不重啟計時。

App ready 後以既有 `ShutdownRequested` 處理 SIGTERM，App 自身的長按依既有行為 exit 0。
`STARTING` 尚未收到 ready 時，若因已接受的顯式 `stop` 送出的 SIGTERM 而退出，清完 workers 即回
`IDLE`。早停尚未安裝 handler，清除這次 SIGTERM 留下的 workers 是正常收斂。若主程序本身需升級
`SIGKILL`，顯式 stop／restart 仍為 `APP_STOP_TIMEOUT`，清理後進 `ERROR`。

exit 0 且清理完成時回 `IDLE`，若仍有有效的 restart 意圖則啟動新一輪。已進 `RUNNING` 的 App
即使 exit 0，若仍有活 workers 需要額外送 signal 清理，則為 `APP_CLEANUP_FAILED`，清理後進 `ERROR`。
其他異常退出依實際 code／signal 記錄。
未收到顯式 stop／restart 時，啟動失敗或異常退出清理後走 §5.4。顯式停止期間的異常退出進 `ERROR`，
取消 restart 且不重試。啟動失敗觸發的 `SIGTERM`／`SIGKILL` 只用來收斂，保留原本的啟動失敗原因。
若在該清理期間收到 stop，取消 retry，清理後顯示原啟動錯誤。

### 5.3 殘留 workers

現有 framed child／LLM adapter 會 `start_new_session=True`，因此只 kill App process group
不足以清理全部後代。所有 App workers 必須留在 management 的 service cgroup，不另建 service、
scope 或 daemon。management 設 Linux child-subreaper，接管 App 退出後的孤兒並收取退出狀態。

正式入口在取得硬體、開 socket 或 spawn 前，驗證 cgroup v2、自身 `/proc/self/cgroup` 的路徑等於
§3.1 的專屬路徑，且 systemd 回報該 unit 的 `ControlGroup` 與 `MainPID` 分別等於該路徑及自己的 PID。
確認失敗即非零退出。只讀該 unit 的 `cgroup.procs`，排除 management 自己，禁止以父 cgroup、SSH session
或任意 scope 作替代。工作站測試以注入的 cleanup fixture 追蹤該次 spawn 產生的後代，搭配 subreaper；
測試不掃描或清理宿主 cgroup。真實 cgroup 清理於專用 units 下驗證。

App 主程序由 asyncio 完成 `await proc.wait()` 後，每次重讀 `cgroup.procs` 前以 `waitpid(-1, WNOHANG)`
回收已退出的被收養子程序，直到沒有已退出者可回收。若仍有其他交給 asyncio 等待的程序，先依各自的
handle 完成等待。App 仍活著時只可依已知且不由 asyncio 管理的被收養 PID 回收，避免搶收 App 主程序。
`cgroup.procs` 只用於找活程序，另以 `waitpid` 回收 zombie。參見 [Linux cgroup v2](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html#processes)。

對殘留活程序先送 TERM，最多等 5 秒。仍活著的程序送 KILL，再等最多 5 秒。兩階段皆重讀成員，
把清理途中出現的後代納入當前階段。逐一開啟 pidfd 並在送 signal 前確認目標仍在專屬 cgroup，避免 PID
重用時誤傷別的程序。最後確認沒有殘留活程序並再回收一次已退出後代，才完成清理。

若仍有無法清理的成員，management 記錄失敗並非零退出，讓 systemd 清理整個 cgroup；
不得為畫錯誤畫面與殘留 App 競爭 OLED。management 重啟後回時鐘依 §2.8，journal 保留原因。
這是資源隔離的失敗出口，不是額外 App 重試。

### 5.4 Retry 演算法

從 IDLE 接受 start／restart，或前一輪正常停止後執行仍有效的 restart 意圖，才開始新一輪並令 `retries_used=0`。
一次非顯式停止的異常退出、spawn 失敗或啟動逾時，在清理可完成的前提下：

- 若 `retries_used < 2`：加一、接回管理硬體，顯示本次 retry 序號；等待 5 秒，再釋放硬體啟動。
- 否則：進 ERROR，保留最後一次失敗的 stable code 及退出碼／signal。
- ready、運作時長、重複 start 均不重置額度；正常退出結束本輪。

重試中的暫態提示不稱為最後錯誤畫面。ERROR 只可由 OS 重啟或工程人員停止／重新啟動
management 解除；不提供 clear-error、force-start 或長按解鎖。

## 6. OLED 與按鈕交接

Management 直接使用既有 display／GPIO HAL，只在無 App 的管理狀態持有；不在 App Arbiter
內新增 owner、不跨 process 共用 HAL instance，也不在背景持有 SPI／GPIO handle。

按鈕使用 App 同一實體 pin 與設定的 debounce／長按門檻。時鐘待命時短按切換錶面。
沿用既有 edge-based 分類：每次接手／arm 都清空 pressed_at，只接受接手之後完整的按下→放開。
若接手時仍按住，第一個單獨 release 直接忽略；不需為此擴張 GPIO HAL 的 pin level API。
從完整的下一次按下到放開量測長按，才觸發 IDLE start。ERROR 不註冊啟動操作。
App 端維持同樣行為，arm 時不得沿用啟動期間累積的 pressed_at，避免把啟動手勢當成 shutdown。

### 6.1 時鐘待命時關閉 Pi

同一顆按鈕讓使用者在無 SSH 的情況下正常關閉 Pi。時鐘待命時，兩次有效短按的放開間隔
小於 350 毫秒，顯示亮白大字「關閉電源？」。單次短按在連按時間結束後才切換錶面。
確認畫面的三行置中排列。上方是 18 px 亮白「關閉電源？」，中間是 14 px 亮綠（`#39FF14`）
「短按-取消」，下方是 14 px 灰白「長按-確定」。
10 秒內完成一個新的有效長按才送出關機請求。
短按或逾時回時鐘。確認逾時時仍按住的按鍵，放開後不觸發 App。
工程指令從待命啟動 App 時會清掉確認操作。App 內的按鈕行為沿用既有契約。

確認後先以亮白色顯示「Pi 關機中」，再透過 systemd 要求正常關機。管理服務仍以原非 root 帳號運作，
部署只授予該服務帳號執行固定的 `systemctl --no-block poweroff` 指令。送出請求期間保留
狀態查詢且不受理 App 啟停。請求遭拒或未成功送出時，顯示「Pi 關機失敗」3 秒後回時鐘。

時鐘為 Pi OS 當地時間的 24 小時 `HH:MM`，使用 wall clock 取時，每分鐘或時間變更時更新；
計時與 retry 一律用 monotonic clock。不新增網路校時依賴。採既有離線字型、黑底低亮文字，
每分鐘在安全範圍內移動位置以分散 OLED 固定亮點；錯誤畫面也採相同保護。
無 App 時不得套用 App idle blank 導致時鐘／錯誤消失。

錯誤畫面顯示「App 已停止」、最後錯誤簡短分類及「重啟 Pi／SSH 處理」；不顯示 raw exception、
私有路徑、對話或 credential。retry 畫面顯示「重新啟動中 1/2」或「2/2」。
Management 啟動／App 返回時的 OLED 接線、首幀與畫面可讀性需在實體面板確認。

## 7. 本機 command 介面

`sbdctl` 獨立安裝為 `/usr/local/bin/sbdctl`，由 root 管理且可執行，採系統 Python 標準函式庫。
CLI 直接連 Unix stream socket `/run/snowboard/control.sock`，不需進入私有安裝目錄、venv 或讀 App config。
socket 由服務帳號與工程群組持有，mode `0660`。工程帳號須隸屬該群組才能連線，management 以服務帳號啟動 App。
每連線一個 newline-delimited JSON request／response，上限各 4096 bytes、IO deadline 5 秒；
未知 command／額外欄位拒絕。CLI 不在失聯時自行 spawn App 或啟動 management。

Request：`{"command":"start"}`；允許 start、stop、restart、status。
Response 共用 `ok`、`code`、`state`、`retries_used`；status 另回 `app_pid`（可為 null）與
`last_error`（null 或 stable code、exit code／signal）。不回傳 raw config、例外字串或日誌全文。

| CLI | 結果 |
| :--- | :--- |
| `sbdctl start` | IDLE 原子接受並回 ACCEPTED；不等待模型載入，不宣稱 App ready |
| `sbdctl stop` | 接受停止或取消 retry。STOPPING 回 ALREADY_STOPPING 並取消 pending restart／retry，IDLE 回 ALREADY_STOPPED，ERROR 回 APP_FAILED_LOCKED |
| `sbdctl restart` | 正常停止後開始新一輪；依 §4 限制，不解除 ERROR |
| `sbdctl status` | 即時狀態，無副作用，不重置額度 |

CLI exit 0：接受、status 成功或可冪等的 ALREADY_ACTIVE／ALREADY_STOPPING／ALREADY_STOPPED；exit 2：參數錯誤；
exit 3：BUSY／APP_FAILED_LOCKED；exit 4：管理層不可達、協定／IO 錯誤。request 已接受但 response
遺失時不能假定未啟動，operator 可查 status；start 冪等避免再送造成重複程序。

ERROR stable code 至少區分 APP_SPAWN_FAILED、APP_EXIT_NONZERO、APP_SIGNALLED、
APP_READY_TIMEOUT、APP_READY_CHANNEL_FAILED、APP_STOP_TIMEOUT、APP_CLEANUP_FAILED。
完整診斷保留在日誌，OLED 只映射簡短分類。

## 8. 安裝設定與 SSH 操作

Deploy 納入現有 Core repo。管理程序及 `sbdctl` 放在 `src/sbd/management/`，以不同入口啟動。
兩份 systemd unit template 與管理設定範例放在 `deploy/systemd/`，操作文件放在 `docs/runbooks/`，
測試與替身程序放在 `tests/`。部署安裝以 `scripts/install_app.py` 產出的安裝目錄與 `run.sh` 為基礎，
另由明確的 Deploy 安裝步驟產生及安裝 units。手動安裝與執行 `run.sh` 維持原流程。

新增獨立的 management local config，不擴張 App 的 strict schema。固定產品根目錄、launcher／
Python／App config 絕對路徑，與啟動期限 180 秒、停止期限 120 秒；retry 兩次、間隔 5 秒為本版
產品固定值。

以 management 專用局部載入器讀取同一份 App YAML，只將 `core.display`、`core.gpio`、
`input_sources.button` 投影為既有型別。沿用這三段的預設值與欄位規則，相對路徑以 App YAML
所在目錄解析。只驗證管理所需的欄位與 GPIO／按鈕對應關係，並初始化這些 HAL。實體部署必須使用
SSD1351 與實際 GPIO，工作站與 VM 測試可載入既有 mock。局部設定或硬體初始化失敗由 management 回報。

完整 `load_config()`、`.env` 和 App-only 欄位及資產的驗證由 App 啟動時處理。模型／Audio／Camera／MQTT
等設定損壞時，management 仍可正常準備時鐘與 socket，App 啟動失敗再依退出狀態與 retry 處理。
局部載入器及 management 啟動不新增內容 digest 檢查。直接沿用已 Accepted 的 SSD1351 `DisplayDriver`，
包含其現有 native library 驗證，不變更既有 App validator 或 M3 HAL。

安裝內容包含 management／CLI entry、兩份 unit template 與安裝／移除說明。安裝時建立 logs
目錄、套入本機路徑與硬體權限、檢查 unit、daemon-reload；啟用前由 operator 停止既有人工 App。
不在應用啟動時執行下載、安裝、sudo 或更新。具體路徑由安裝設定填入，不寫死工程人員 home。
App 安裝目錄由服務帳號持有，保留 [`install_app.py`](../../scripts/install_app.py) 的 `<prefix>`／`logs/` `0700`、
`config.local.yaml` `0600` 與 launcher `umask 077`。首次安裝與更新均以服務帳號建立私有 App 檔案，
systemd units 與獨立 CLI 由工程人員以系統權限安裝。工程群組只透過 socket 操作管理程序。

SSH 操作使用：

```sh
sbdctl status
sbdctl start
sbdctl stop
journalctl -u snowboard-management.service
sudo systemctl stop snowboard-management.service
# 將 service-user 和 /path/to/prefix 換成實際部署值。
sudo -u service-user -- /path/to/prefix/run.sh
sudo -u service-user -- tail /path/to/prefix/logs/application.log
sudo systemctl start snowboard-management.service
sbdctl start
```

若 SSH 帳號與服務帳號相同，可直接執行 `run.sh` 及查看 App log。帳號分離時以上述 `sudo -u` 方式
操作，維持 App 設定與 log 的擁有權。人工 App 退出後才能恢復管理服務。`systemctl` 及 journal 的
管理權限依部署主機設定。

App logging 沿用 [Ch 11](ch11_error_logging.md)，不以 management 再寫一份同名 App log。
management 將狀態轉換、retry、退出碼與自身錯誤寫 journal；child stdout／stderr 繼承 journal，
補足 config 載入前的錯誤。不開 DEBUG，不攜帶對話 payload；既有 App 檔案輸出與 rotation
由安裝 profile 配置。journal 保留容量沿用目標 OS 設定，交付說明列出查詢方式。

## 9. 實作順序與必要驗證

實作與驗證依 [Deploy Test Spec](../test_spec/test_spec_DEPLOY.md)。Pi 離線期間先在 Linux 工作站實作及測試，
再用 VM 驗 systemd 整合。同一套管理流程可使用 Core 現有 `MockDisplay`／`MockGPIO`；
替身 App 透過測試 fixture 接入，控制 ready FD、exit code、signal 回應及後代程序情境。
以暫存目錄隔離 socket 與 log，並注入 §5.3 的 cleanup fixture。工作站測試不需要安裝服務或載入模型。

| 環境 | 可以開發與驗證的行為 |
| :--- | :--- |
| Linux 工作站 | 以實際 Unix socket 跑 `sbdctl`，驗重複 start、stop 取消 retry、ERROR 鎖定及狀態回報。以替身子程序驗 ready FD、退出碼、SIGTERM 與清理順序。以可控制的單調時鐘驗清理後 5 秒才重試，並用 mock HAL 驗資源交接與同次長按不被重用。 |
| Linux VM，systemd 為 PID 1 | 在 `sbdtest.local` 安裝兩份測試 units，用替身 App 驗開機只送一次 start、management 崩潰後 systemd 清理 cgroup 並回待命，以及正常停止整個服務。可先用 [`systemd-analyze verify`](https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html#systemd-analyze%20verify%20FILE%E2%80%A6) 檢查帶入安裝路徑後的 unit 檔。 |
| Raspberry Pi 5 | 安裝同一份待提交內容，補齊正式 Verify。確認目標 OS 的 systemd、實際帳號權限、OLED／SPI／GPIO 交接、長按、Audio／LLM workers 清理，以及完整 App 的 ready 與 shutdown。實際啟停量測用來確認內外層 timeout 有足夠餘裕。 |

Tester 應從以下直接風險制定必要測項，不增加泛用 evidence matrix：

| 風險 | 最低需要觀察的結果 |
| :--- | :--- |
| 開機與管理層重啟混淆 | 真實開機只送一次 start；殺掉 management 後全組清理、回時鐘且不自動進 App |
| 競爭啟動與錯誤恢復 | 長按／command 競爭不生兩份 App；兩次 retry 間隔正確；耗盡保留錯誤且操作不解鎖 |
| 資源重疊與手勢重用 | Pi OLED／GPIO 接回可用；按住啟動／停止跨交接不觸發反向操作 |
| worker 殘留與誤清理 | 工作站 fixture 清理另開 session 的後代時，其他工作站程序繼續運作。正式入口位於其他 cgroup 時拒絕啟動。真實 unit 中收回已退出的孤兒，確認清理後無殘留活程序、管理層無誤重啟 |
| ready 與退出判錯 | App 忽略 SIGTERM 時，確認 SIGKILL、wait 及清理完成後才接回硬體與顯示 ERROR。STARTING 收到 stop 後清掉 workers 並回時鐘。停止中的 restart 可由 stop 取消。EOF 先到但 App 正常回報啟動失敗時，保留真實退出原因 |
| App 設定連帶使管理層無法啟動 | App-only 模型路徑損壞時，management 仍進時鐘並可查 status。App 啟動失敗則按次數重試，耗盡才保留錯誤畫面 |
| SSH 工程入口失效 | 工程帳號能用獨立 `sbdctl` 連線。停服務後以服務帳號手動執行與查看 log，退出後可正常恢復管理，App 不依附 SSH |
| 待命畫面誤導 | 實體面板時鐘可讀、錯誤持續顯示且無敏感內容；時間更新／位移不閃爍或裁切 |

既有 Accepted 的 BETA／Voice R1 不重開全套驗收。只針對 launcher、ready、按鈕與資源交接等
實際受影響處補測。在 Pi 對待提交的相同內容完成適用自動、整合、硬體與人工驗證後，才依
既有 Git 規則處理程式提交；本設計文件不宣稱已有測試結果。
