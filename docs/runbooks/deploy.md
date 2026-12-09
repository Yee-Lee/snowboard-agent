# Deploy Management 安裝與復原

使用 Linux cgroup v2、system-level systemd 和既有 App 安裝。Pi 的 App profile 使用 SSD1351 與
gpiod，VM 的隔離測試可用 mock。服務帳號需要物理裝置的存取權，SSH 工程帳號加入工程群組，
例如 `sudo usermod -aG snowboard operator`，再重新登入使群組生效。

## 安裝

1. 以服務帳號執行 `scripts/install_app.py` 產生 App 安裝。以
   `scripts/install_app.py --help` 查詢所需的 profile、controller venv 與 runtime。
   安裝根目錄及 `logs/` 維持 `0700`，`config.local.yaml` 維持 `0600`。
2. 複製 `deploy/systemd/management.example.yaml` 至私有安裝的 `management.local.yaml`。
   設定四個絕對路徑，並將設定檔設為服務帳號持有、權限 `0600`。Pi 應保留預設啟動／停止期限。
3. 複製兩份 `deploy/systemd/*.service.in` 至暫存目錄，去掉 `.in`，填入下列值。
   `@DEVICE_GROUPS@` 為空時移除 `SupplementaryGroups=` 整行。

   | Placeholder | 部署值 |
   |---|---|
   | `@SERVICE_USER@` | 私有安裝的非 root 擁有者 |
   | `@ENGINEERING_GROUP@` | 可操作 Unix socket 的工程群組 |
   | `@DEVICE_GROUPS@` | 該主機所需的裝置群組，例如 `gpio spi audio video` |
   | `@PREFIX@` | App 安裝的絕對路徑 |
   | `@PYTHON@` | 安裝目錄內 `.venv/bin/python` 的絕對路徑 |
   | `@MANAGEMENT_CONFIG@` | `management.local.yaml` 的絕對路徑 |

4. 從工作樹安裝獨立 CLI。以下假設 `unit_dir` 指向已填值並保留正式 unit 名稱的暫存目錄。
   在 Pi 上也將 `deploy/systemd/snowboard-poweroff.sudoers.in` 複製為暫存目錄中的
   `snowboard-poweroff`，將 `@SERVICE_USER@` 換成正式服務帳號，並安裝關機權限。既有部署
   更新至支援關機的版本時也要執行下列 `visudo` 與 sudoers 安裝步驟。

   ```sh
   sudo install -o root -g root -m 0755 src/sbd/management/sbdctl.py /usr/local/bin/sbdctl
   sudo systemd-analyze verify "$unit_dir/snowboard-management.service" "$unit_dir/snowboard-app-boot.service"
   sudo install -o root -g root -m 0644 "$unit_dir/"*.service /etc/systemd/system/
   sudo visudo -cf "$unit_dir/snowboard-poweroff"
   sudo install -o root -g root -m 0440 "$unit_dir/snowboard-poweroff" /etc/sudoers.d/snowboard-poweroff
   sudo systemctl daemon-reload
   ```

5. 停止既有人工 App，然後啟用兩個 services。立即測試可執行 `start snowboard-app-boot.service`，
   它會等待管理服務 ready 後送一次 start。單獨啟動 management 時只進入待命。

   ```sh
   sudo systemctl enable snowboard-management.service snowboard-app-boot.service
   sudo systemctl start snowboard-app-boot.service
   sbdctl status
   ```

## 操作與復原

OLED 顯示待命時鐘時，短按切換數字和指針錶面，長按後放開會啟動 App。
快速短按兩下進入「關閉電源？」。在 10 秒內長按後放開以確認關機，短按或等 10 秒可回到時鐘。
指針錶面每秒更新秒針。兩種錶面的右下角都顯示日期，例如「週二 8」。
管理服務啟動時從 72 色中隨機選色，每到整點或 App 結束回到待命時鐘時換色。兩種錶面共用當前顏色。

```sh
sbdctl status
sbdctl start
sbdctl stop
sbdctl restart
journalctl -b -u snowboard-management.service -u snowboard-app-boot.service
```

`ACCEPTED` 表示 management 已受理。以 `status` 查 App 是否 `RUNNING`。
若 App 持續失敗，先從 journal 找到最後的失敗分類並修復設定或資產，再重新啟動管理服務。
用人工 App 診斷時，先停止管理服務，再用服務帳號啟動同一份安裝及查看其日誌。

```sh
sudo systemctl stop snowboard-management.service
sudo -u service-user -- /path/to/prefix/run.sh
sudo -u service-user -- tail /path/to/prefix/logs/application.log
sudo systemctl start snowboard-management.service
sbdctl start
```

待人工 App 完全退出後再啟動管理服務。管理服務重啟後回待命，需再送 start。
journal 保留容量沿用部署 OS 的 journald 設定。

## 隔離 systemd 測試

VM 或 Pi 上先準備獨立的私有目錄與可匯入 Core、PyYAML、Pillow 的 Python。依安裝步驟填入該目錄
與服務／工程身分。將 `tests/deploy_fixture_app.py` 與下述測試 `run.sh` 裝入該目錄。
舊的測試若要保留，另建私有測試安裝目錄並在停止 units 後更新設定路徑。

```sh
#!/bin/sh
set -eu
umask 077
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "$root/.venv/bin/python" "$root/deploy_fixture_app.py" --config "$root/config.local.yaml" "$@"
```

測試 App YAML 只需 mock 的 display／gpio 與合法的對話 pin。

```yaml
core:
  display:
    driver: mock
  gpio:
    driver: mock
    pins:
      conversation:
        pin: 17
        active_low: true
```

`fixture.json` 是逐次啟動的設定，例如
`[{"worker":true,"exited_worker":true},{"worker":true},{"hold_term":true},{}]`。
`fixture-count` 及 `attempt-N/`（從 0 起）記錄已啟動的次數及 PID。
在對應 attempt 內建立 `exit` 可讓 App 結束，`hold_term` 會先寫 `term` 並等待 `exit`。
`worker` 記錄獨立 session 的後代 PID。依 Test Spec 執行開機、故障清理與 SSH 操作，保留該次 journal。

## 移除

依序停止並停用 boot 與 management units，再移除本次安裝的兩個 unit 檔及 CLI，
並執行 `sudo systemctl daemon-reload`。若已安裝關機權限，移除 `/etc/sudoers.d/snowboard-poweroff`。
App 安裝與設定保留，可由服務帳號人工執行 `run.sh`。
