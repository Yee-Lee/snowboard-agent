# Current development status

## Deploy — Verify，2026-12-09

- 最終候選在工作站與 Pi 各通過 58 項回歸。以 Pi 實體服務驗證開機與按鈕操作，並以隔離替身驗證 systemd 停止、殘留 worker 清理及工程帳號存取。USER 確認整機關機及重開。命令、結果與證據見 [Deploy Test Spec §5](../test_spec/test_spec_DEPLOY.md#5-deploy-verify--pass2026-12-09)。

## Deploy — 單鍵關閉 Pi，2026-12-09

- 待命時鐘快速短按兩下開啟 OLED 關機詢問，短按或 5 秒逾時取消，長按後放開確認。單次短按等待 350 毫秒的連按時間後切換錶面。對應 [設計 §6.1](../implement/deploy_management.md#61-時鐘待命時關閉-pi) 與 [DEPLOY-T-008](../test_spec/test_spec_DEPLOY.md#deploy-t-008-單鍵關閉-pi)。
- 工作站與 Pi 適用回歸各 **58 passed**。Pi 測試證據為 `~/deploy-dev-20261208.6SUYcvc4/poweroff.TLevL0/pytest.log`。工作站、Pi 測試工作樹與實際安裝的修正程式內容一致，管理服務重啟後回 `IDLE`。實體按鈕、OLED 與正常關機待現場判讀。
- USER 已看到初版詢問並要求加強辨識度。新版已部署至 Pi，使用亮白大字「關閉電源？」、暗主題綠「短按-取消」及灰白「長按-確定」。新版工作站與 Pi 回歸各 **58 passed**，Pi 證據為 `~/deploy-dev-20261208.6SUYcvc4/poweroff-style.bemXiA/pytest.log`。已確認部署內容一致；新版 OLED 外觀與正常關機待現場判讀。
- 依 USER 回饋縮小關機提示並置中，順序為 18 px 標題、14 px 取消、14 px 確定。工作站檢查 128×128 RGB565 呈現無裁切，工作站與 Pi 各通過 `DEPLOY-T-008` 自動測試，Pi 日誌為 `~/deploy-dev-20261208.6SUYcvc4/poweroff-layout.C0ozxX/pytest.log`。Pi 已部署相同內容並回待命。
- 依 USER 回饋將取消文字改為暗色主題的亮綠前景色 `#E9FFF2`。工作站與 Pi 各通過 `DEPLOY-T-008` 自動測試，Pi 日誌為 `~/deploy-dev-20261208.6SUYcvc4/poweroff-green.KHEoX0/pytest.log`，已比對部署內容並回待命。
- USER 在實體 OLED 未看出前景色差異。取消文字改用時鐘色盤中的飽和亮綠 `#39FF14`，關機詢問延長為 10 秒。工作站與 Pi 的 `DEPLOY-T-008` 驗證 OLED 緩衝區含指定綠色，確認第 10 秒才取消。Pi 日誌為 `~/deploy-dev-20261208.6SUYcvc4/poweroff-visible.velYi8/pytest.log`，相同內容已部署並回待命。
- 「Pi 關機中」已改為亮白色。工作站與 Pi 的 `DEPLOY-T-008` 驗證關機中畫面含亮白像素，Pi 日誌為 `~/deploy-dev-20261208.6SUYcvc4/poweroff-white.JXFBVx/pytest.log`。相同內容已部署，Pi 已回待命。
- USER 回報新版實機測試完成，顯示效果符合預期。

## Deploy — Developer，2026-12-08

- **範圍與估點**：管理狀態與程序收斂 5 點、HAL／設定與 launcher 3 點、systemd／操作與測試 5 點。直接處理重複啟動、清理前接回硬體、重複手勢與 App 設定故障隔離。
- **實作／Test IDs**：管理狀態機、兩份 systemd units、獨立 `sbdctl`、App ready 通道、OLED／GPIO 交接、局部設定載入與 [安裝與復原](../runbooks/deploy.md)。依 USER 的最新需求，待命短按切換數字／指針錶面，長按啟動 App。數字加高、加大字距。指針錶面居中，含秒針且頂端只標 12。兩種錶面的右下角都顯示日期，格式「週二 8」。兩種錶面共用隨機起始色，每到整點或 App 結束回待命時，都換成 72 色中的另一色，從 App 返回後保留錶面。對應 `DEPLOY-T-001`–`007`。
- **自動結果**：工作站 3.12.3 與 Pi 3.13.5 各 **57 passed**。命令為 `PYTHONPATH=src <python> -m pytest -o addopts= -q tests/test_deploy.py tests/test_app_launcher.py tests/test_app_install.py tests/test_m3_button_source.py tests/test_config.py`；Pi 另加既有 test-deps。涵蓋 RGB565 色盤、整點與 App 結束換色、時分秒指針位置、日期與短按切換。最新 Pi 日誌 `~/deploy-dev-20261208.6SUYcvc4/pytest-app-exit-color.log`。
- **systemd／SSH**：Pi systemd 257 專屬 units 證實已就緒 App 遺留 workers 清理、僅終止 management MainPID 時完整清理舊 App 並回 `IDLE`、同次開機不補送 start、顯式停止中停止服務、其他 cgroup 拒絕入口。獨立工程帳號跨 SSH 仍可操作且無法讀私有設定。停服務後 CLI exit 4，實體 App 由服務帳號使用 `run.sh` 手動進入 ready、寫 log、正常退出 0，再恢復 management 啟動。證據 `systemd-final.log`、`systemd-final.journal`、`outside-cgroup-final.log`、`engineering-reconnected.json`、`native-manual-result.txt`、`native-manual-permissions.txt`。VM DNS 無法解析，USER 改指定直接使用 Pi。
- **實體**：SSD1351 開啟、呈現及關閉都在同一 worker thread，修正實體首幀 thread affinity。初版指針時鐘真實重開記錄一次 start、一次 `RUNNING`，見 `real-boot-final.journal`。USER 確認長按起停、App 以原聲回覆、回時鐘，以及按住按鈕時由 CLI 停 App、時鐘出現後放開仍待命、下一次完整長按能再啟動。手勢記錄見 `held-button-release-monitor.log`。最新版在 Pi 跑過一次實際 App 啟停並回 `IDLE`，見 `app-exit-color-running.json`、`app-exit-color-idle.json`。新版指針錶面的實體外觀與秒針目視結果尚待確認。
- **故障隔離**：實體 profile 缺 App 模型時，management 保持可用，三次嘗試後進 `ERROR`、`APP_EXIT_NONZERO`／exit 2；CLI 回 `APP_FAILED_LOCKED`，USER 確認錯誤畫面及長按鎖定。復原正常設定後 App 再達 `RUNNING`。證據 `real-model-error.json`、`real-model-locked.json`、`real-restored-status.json`。
- **內容核對／下一棒**：工作站、Pi checkout 與 Pi 安裝的對應 source bytes 經獨立比較無差異。Pi 保持開機並使用隔離的 Deploy 安裝。正式 Verify 與 Git 交付仍待完成。

## Beta-ext Voice R1 — B+C 主輪完成，2026-12-07

- **工作包／估點**：基礎整合 5 點，USER 選定 B 清晰度 EQ＋C 降音量增量 2 點。原聲仍為預設；R1 為顯式選用。Deploy 由另一條線處理。
- **Authority／Test IDs**：[BETA §6.1](../milestones/BETA.md#61-beta-ext-voice-r1)、[Test Spec §5](../test_spec/test_spec_BETA.md#5-beta-ext-voice-r1-增量-test-spec2026-12-07)；`VR1-A-001` 設定／保存、`VR1-A-002` profile／增益／EQ、`VR1-P-001` 原聲回歸、`VR1-P-002` R1 對話／中斷／下一輪、`VR1-P-003` 缺件／原聲復原。
- **Affected paths**：`src/sbd/core/config/{models,validate}.py`、`src/sbd/action/speak/{__init__,matcha/adapter,matcha/worker}.py`、`config.example.yaml`；設定工具 `scripts/configure-voice-r1.py`，operator 明確啟用的量測工具 `scripts/voice_r1_observe.py`；測試為 `test_config.py`、`test_m4a_tts_001.py`、`test_m4a_tts_002.py`、`test_voice_r1_configure.py`，加直接影響的 cfg／offline／privacy／launcher 回歸。
- **實作**：R1 使用模型 steps-6、noise0、sid0、speed1、CPU2 threads；增益與峰值限制後套用 90 Hz 高通、400 Hz -2.5 dB、2500 Hz +2 dB，按片段恢復 RMS 並保留 0.95 峰值空間。原聲不套 EQ。播放音量只由既有 `volume_percent=35` 套用一次；設定工具仍保留非 TTS 欄位，35% 為 operator 明確指定的整合設定。保留 venv 的 bin/python 路徑，不 resolve 成系統 interpreter。
- **待驗內容／Pi**：Base `1ad1570f7435358f2a84c62ba84ff9bb399c0652` 加本工作樹。Pi 為 USER 指定的驗證主機，root `~/voice-r1-core-dev-20261207.jg8YoceR/bc1`，source `repo/`、獨立安裝 `app/`、R1 設定 `r1.local.yaml`。前版 source 與證據保留在上層 root；此版 source 全量複製，runtime／模型 read-only hardlink 沿用，未改舊檔。必要移轉邊界獨立比較 12 個變更檔及 installed source，差異 0；未將該比較放進測項或 startup。
- **自動結果／命令**：工作站（Python 3.12.3）與 Pi（Python 3.13.5）各 **99 passed**。命令為 `PYTHONPATH=src timeout 300s <python> -m pytest -o addopts= -q tests/test_config.py tests/test_m4a_tts_001.py tests/test_m4a_tts_002.py tests/test_m4a_cfg_001.py tests/test_voice_r1_configure.py tests/test_m4a_off_001.py tests/test_m4a_priv_001.py tests/test_app_launcher.py`；Pi 的 PYTHONPATH 另加 `~/m6-dev-20261101/test-deps`。原始日誌：工作站 `/tmp/voice-r1-bc-workstation-tests.log`、Pi `bc1/pi-tests.log`。整合 EQ 與 USER 選定的 B 波形獨立比較：sample count 相同、最大差異 0 LSB。
- **USER 實機回報**：前版 R1 有出聲、目前操作正常且視覺可用；比較 A／B／C／D 後 USER 指出原聲也有回音感，B 略好，選定 B+C 納入整合。B+C 主輪 USER 回報「好了，測試完成」，App exit **0**。未將整體回報擴寫為未逐項確認的測試結果；前版未帶 EQ 的 run 不當作 B+C 驗收。
- **本輪附帶 MQTT 診斷**：USER 說遠端連線時因測試 broker 尚未啟動，出現一次 `MQTT_SEND_NOT_CONNECTED`。補啟 loopback `127.0.0.1:18883` broker 與專案 empty peer 後確認 App 重連；本輪合法命令接收 **1**。這只代表測試命令派發，不是實際遠端服務開通。原始資料 `verification/mqtt-{fixture.log,status.json}`。
- **B+C 觀察值**：14 次 Speak begin→首個成功 HAL write，等待 **310.929–1026.371 ms**（不是 14 個對話輪）；TTS 單程序 VmHWM **246,736 kB**。TTS READY 的 MemAvailable **2,838,928 kB**，首寫入離散樣本 **2,066,032–2,118,480 kB**，process exit **3,686,208 kB**。本輪 TTS failure／ERROR／CRITICAL count 均 **0**；已使用的已知測試文字在產品日誌命中 **0**，不擴大為所有可能輸入的隱私證明。數字只作觀察，不新增 POC 門檻。
- **證據定位**：此 root 的 `verification/r1-observations.jsonl`、`r1.application.log`、`r1.stdout.log`、`r1.exit` 及 `developer-result.json`；原始設定與音訊留 Pi 私有目錄，不進 Git。試聽 A–E 保留上層 `quality-01/`，非產品素材。
- **缺件／剩餘工作**：新版缺 vocoder 測試 exit **2**、錯誤可定位 `action.tts.vocoder_path`、未啟動 logger／硬體；證據 `verification/missing.{local.yaml,stdout.log,exit}`。新版切回原聲設定後，USER 回報「原聲測試沒有什麼問題」，`restore.exit=0`，原聲 TTS failure／ERROR／CRITICAL count 均 0。B+C 主輪的整輪完成回報與此原聲復原結果已交 Tester，正式結論見 Test Spec §5.5；不要求另外逐項口述簽核。
- **收尾／next owner**：R1 與原聲 App 都正常停止；臨時 broker／peer 已停止，Pi 保持在線。Tester 已記錄 Verify PASS，Designer 已記錄 Beta-ext Voice R1 Accepted。依 USER 指示完成本輪 Git 交付後正常關閉 Pi；產品 current 與 Deploy 設定不在本次變更範圍。

## BETA — Pi 收音與 OLED 修正，2026-12-06

- **打字機動效修訂**：USER 指定輸入文字先由左向右逐字顯示，完成後整行靠右。估點 2，影響 `src/sbd/core/display/{session,renderer}.py` 與 `tests/milestones/test_m7_display_ux.py`，Test ID `BETA-T-004`。工作站與 Pi 均執行 `PYTHONPATH=src python -m pytest -m 'not rpi' tests/milestones/test_m7_display_ux.py tests/test_m5t_display.py`，各 15 Pass／1 deselected。USER 在 Pi 實際確認打字效果正常。
- **啟動畫面時序修訂**：USER 指定 Boot 動畫涵蓋 Vision/Gemma 暖機；原動畫播完後循環閃動 title，直到 Observer 建好待命畫面，再切換至待命。估點 3，影響 `src/sbd/core/m3_composition.py`、`src/sbd/core/display/lifecycle.py` 與 M7 composition/lifecycle tests，Test IDs `BETA-T-003`／`004`。在 `CORE` display ready 時非阻塞啟動 Boot loop，Observer 建立待命畫面後停止；測試涵蓋 Backend startup 時仍持有 Boot，以及動畫停止後 owner/task 釋放。上述 Pi regression 通過。隔離 BETA App 在實機涵蓋暖機啟動，USER 確認 Boot title 循環、輸入打字效果正常，並長按正常結束 App。USER 觀察 title loop 持續約 5–10 秒，建議把啟動畫面動畫設計得更長以降低等待感；此問題已由下述 Boot v2.0 整合取代。
- **Pi 首輪**：相同內容 `c928870` 的 114 項自動回歸通過。正式安裝首次啟動在 Gemma 退出 `3`，保留 `startup-failure-first.log`。同設定重啟到待命，App 至按鈕就緒 `8.791 s`、Vision 至 READY `3.463 s`、黑圖暖機 `2.009 s`，三個就緒事件順序正確。第一個回答播完後 `AUDIO_CAPTURE_FAILED`，退出 `4`。獨立 ALSA 三次播放／收音交接通過，完整 App 診斷捕捉到 capture `-EPIPE`。實機 run 定位 `beta-dev-c928870.rV6AlkbN`，Pi 私有日誌保留原始內容。
- **修正範圍與風險**：BETA-T-001／003／005 在 ALSA 短暫收音溢位時整個 App 退出。估點 2。修改 `src/sbd/core/audio/alsa/input.py`，在 pyalsaaudio 已復原裝置時捨棄不連續的 samples／filter state 並限一次重讀。連續溢位與其他 read failure 走原有收斂。對應回歸 `tests/test_m3_aud_001_002_003_004.py`，涵蓋捨棄舊 samples 與重讀上限。工作站及 Pi 執行 `PYTHONPATH=src python -m pytest tests/test_m3_aud_001_002_003_004.py tests/test_m4_err_injection.py tests/test_m4_err_components.py`，再在 Pi 以修正後內容重跑正式 App 流程。 [ALSA PCM 狀態](https://alsa.alsa-project.org/alsa-doc/alsa-lib/pcm.html) · [pyalsaaudio 0.11.0 capture 實作](https://github.com/larsimmisch/pyalsaaudio/blob/0.11.0/alsaaudio.c#L1309-L1317)
- **修正回歸**：工作站 41 Pass，Pi 155 Pass，實體 ALSA 停讀 0.55 秒誘發溢位後，證實同一 capture stream 可繼續讀取，關閉再開也成功。結果在 `beta-dev-c928870-fix1.eAxRpyyW` 的 `portable.log` 與 `native-capture-overrun.log`。
- **Gemma 啟動設定**：沿用的 M6 本機 `resource.startup_timeout_seconds.by_kind` 表只有 Vision，落掉 Gemma 的產品預設覆寫，實際只給 `15 s`。兩次新安裝首次啟動均在該 backend 退出 `3`。在同一份已安裝程式與模型上，只將隔離 BETA 的 Gemma resource timeout 補為既有預設 `120 s`，保留原設定與失敗日誌。正式 `run.sh` 進入待命後，App 至按鈕就緒 `51.133 s`、Vision 至 READY `4.164 s`、黑圖暖機 `2.239 s`，順序符合規格。Vision 佔這次整體等待約 8%，維持循序啟動。首次取樣為 `2,542,800 kB`、`49.6 °C`。 [BETA-T-003](../test_spec/test_spec_BETA.md#beta-t-003-啟動量測與首次-look)
- **狀態**：Boot／Shutdown v2.0 已整合，工作站與 Pi 受影響回歸各 26 Pass，USER 完成實機觀看與錄影並確認無問題，App 正常退出 0。估點 3；影響 `src/sbd/core/display/{renderer,lifecycle}.py`、既有動畫素材與 `tests/milestones/test_m7_display_ux.py`，Test IDs `BETA-T-003／004`。直接風險為循環跳接、就緒被動畫延遲、缺件露出未就緒 Normal、取消殘留 task 及停止不全黑。驗證命令為 `PYTHONPATH=src python -m pytest -m "not rpi" tests/milestones/test_m7_display_ux.py`，工作站及 Pi 執行，另以實體 OLED 觀察開關機。
- **BETA 後續邊界**：較長的開機循環動畫已依 Designer 交付整合。Deploy 在 BETA 後另行討論，僅以外部服務處理開機自啟、非零退出重啟及正常退出後按鍵再啟動，沿用 `run.sh` 與 App 退出碼，不改 BETA 以前的 App 設計與實作。既有「準備中」纜車卡幀仍保留為觀察，未列為已修復。
- **沿用基線**：M7 Display UX Accepted（Pi run `m7-tester-fix1-20261128-5bawv2`）提供 StatusBar、Main、Fullscreen、動畫、對話中斷與 OLED 保護。原 ALPHA Accepted 提供實體按鈕、原聲語音與離線對話基線。沿用已納入的 M5 tool／MQTT、M6 Camera／YOLO26s、現有 `run.sh` 與循序啟動。 [M7 Verify](../test_spec/test_spec_M7.md#42-修正版-verify--pass) · [ALPHA 基線選定](../milestones/M5.md#22-entry) · [現有安裝入口](#fixed-installed-operation--current-entry)

### Developer → Tester：BETA Verify 交付

- **交付狀態／下一位 owner**：2026-12-06，USER 指示交付 Tester。Developer 實作及適用 Pi 自動／人工測試已完成，請 Tester 依現行 `test_spec_BETA.md` §3 整理正式 Verify 與驗收結果；此處為 Developer 結果，不代寫 Tester Accepted。
- **待驗內容**：目前工作站尚未提交的 BETA 工作樹，包括 ALSA 溢位復原、輸入文字先左向右揭露完成後靠右、CORE 階段 Boot ownership、Boot v2.0（78 幀）及 Shutdown v2.0（28 幀）與直接回歸。尚未 commit／push，沿用既有 WIP `c928870`。
- **本輪驗證範圍**：依增量 Test Spec 聚焦 `BETA-T-003／004` 的動畫時序及清理，不重測無關 BETA 功能或重開 M7 Accepted。工作站及 Pi 各 26 Pass／1 deselected；被排除的 `rpi` 視覺測項由實際 App 開關機觀察及 USER 最終確認接續。USER 已觀看、要求重播錄影並回覆「ok 了我認為沒問題」。
- **Pi 重現與證據**：Raspberry Pi 5（`aarch64`）。最新 display fixture `~/beta-display-align.jaJDGOvy`，`boot-v2-regression.log` 保存自動回歸，`boot-v2-recording-console.log` 保存錄影輪終端輸出，`boot-v2-recording.exit` 為 `0`。測試 Python 使用 `~/beta-dev-c928870-fix1.eAxRpyyW/app/.venv/bin/python`，回歸 `PYTHONPATH=src:~/m6-dev-20261101/test-deps`。實際 App 在既有隔離安裝目錄啟動，使用最新 fixture `src` 為 import path；舊安裝 `app/src` 本身未替換，重現新版時需沿用此 import path。
- **沿用結果**：六個 BETA Test ID 的先前實機操作、ALSA 修正回歸及使用者判讀見下表與 `~/beta-dev-c928870-fix1.eAxRpyyW` 日誌。Look 場景差異已由 USER 確認並指示免重測。啟動 51.133 秒的其餘耗時未細分，不宣稱已定位或優化。
- **保留邊界**：USER 指示纜車偶發卡幀先忽略；Deploy 在 BETA 後另議。inventory 中 Core／自有素材的持有人授權聲明仍依既有記錄待確認。App 已正常停止，Pi 主機未關機。Tester 完成正式 Verify 後再進入 Git 交付。

### Boot／Shutdown v2.0 整合結果

- Boot 已更新為 78 幀，依單調時鐘播放 Intro `0..29` 並循環 `30..77`，取代原 title 閃動；就緒時沿用 Observer `stop_boot()` 取消並單次呈現最新待命模型。Shutdown 更新為 28 幀／2800 ms，沿用 3.0 秒上限。
- 已補齊缺件／錯誤尺寸維持 Blank 至就緒或取消，以及 NullDisplay／渲染降級持有 owner 時不忙等。工作站與 Pi 均執行 `PYTHONPATH=src python -m pytest -m 'not rpi' tests/milestones/test_m7_display_ux.py`，各 **26 Pass、1 deselected**（排除的實機測項由本輪真實 App 人工觀察接續）；`git diff --check` 通過。
- Pi fixture：`~/beta-display-align.jaJDGOvy`，自動回歸原始輸出 `boot-v2-regression.log`。只同步受影響程式／測試與新動畫，其他素材及 runtime 沿用既有安裝。
- 已以該 fixture 的程式及素材啟動真實 App，並依 USER 要求重啟觀看與錄影。USER 最終確認「ok 了我認為沒問題」，本輪動畫人工判讀通過。錄影輪終端日誌 `boot-v2-recording-console.log`，`boot-v2-recording.exit` 記錄退出碼 `0`；App 已停止，Pi 主機未關機。未 commit。

### 給 Designer 的 feedback：開頭動畫修訂

- **提出者／接手者**：Developer → Designer，2026-12-06，USER 要求。設計與 Test Spec 已交付並完成下述整合，本段保留原需求來源。
- **問題與價值**：現有 Boot 主動畫約 1.87 秒，之後以第 12／13 幀每 0.5 秒切換閃動 title。USER 在 Pi 看到尾段循環約 5–10 秒，等待感明顯。請設計較長、有連續動作且適合重複觀看的開頭動畫／等待循環。
- **量測背景**：兩次 App 至按鈕就緒分別為 8.791／51.133 秒；同次 Vision 啟動為 3.463／4.164 秒，其中黑圖暖機為 2.009／2.239 秒。以上是包含關係，不相加。51.133 秒是程序啟動耗時，不含模型安裝複製；其餘等待尚未細分定位，不能視為固定等待秒數或全部歸因 Gemma。
- **預期行為**：OLED ready 後就顯示啟動內容，涵蓋後續模型載入／暖機。正常等待持續有動態；暖機提早或延後完成均能自然銜接待命，動畫不得為了播完而延後 App ready。請明定循環進入點、循環接縫、就緒時的停止／切換方式，以及啟動失敗、取消與素材缺件時的顯示行為。
- **請交付**：在既有 display design authority 更新選定行為，提供 128×128 OLED 使用的離線逐格素材、幀序／時間與可觀看的預覽；交 Tester 更新直接影響的 Test Spec（BETA-T-003／004），再交 Developer。沿用既有 Fullscreen owner／Arbiter 路徑，負載下可略過過期幀，不累積補播。
- **範圍**：本次處理開頭動畫及暖機等待畫面。既有打字機修正與其他已完成 BETA 結果保留；纜車偶發卡幀暫忽略。Deploy 另於 BETA 後討論外部服務管理。

### 工作包與估點

| 工作包 | 估點 | 價值、具體失敗風險與預計影響路徑 | Test ID |
| :--- | :---: | :--- | :--- |
| 安裝入口與操作說明 | 2 | 沿用安裝器產生的 `run.sh`。補齊現有操作說明與 launcher help 所需資訊，讓操作員從任意目錄啟停、找得到 stderr 與安裝內 `logs/application.log`。檢視 `scripts/install_app.py`、`scripts/run-app.sh`、`tests/test_app_install.py`、`tests/test_app_launcher.py` 與本文件的現有入口章節。安裝或 launcher 行為有實際缺口時才改對應路徑。 | `BETA-T-001`、`BETA-T-005` |
| Startup readiness 量測 | 3 | 在正式入口、Resource Manager 按鈕 `arm()` 完成點、Vision adapter 與 child 黑圖 `predict()` 邊界，加上同一 `CLOCK_MONOTONIC` 時間軸的安全診斷。記 App／Vision 程序起點、predict 前後、父程序收到該次 `READY`、按鈕可接受輸入，據此算三段秒數。影響 `scripts/run-app.sh`、`src/sbd/main.py`、`src/sbd/core/resource_manager/manager.py`、`src/sbd/perception/look/yolo26/{adapter,worker}.py`，及對應的 launcher、Resource Manager 與 `tests/test_m6_v4.py` 回歸。重點是量測事件確實反映成功就緒，避免量測影響 warm-up、child 清理或 optional Vision 降級。啟動優化另依 Pi 結果決定。 | `BETA-T-003`、`BETA-T-006` |
| Beta inventory | 2 | 在本文件的 BETA 區段整理 Core、控制端與原生 runtime、ASR／VAD／Gemma／原聲 TTS、MQTT、Camera／Vision、Display／字型與視覺資產的版本、來源、授權和已知限制。引用既有模型與授權紀錄、lock 和資產清單，Verify 依實際安裝核對。避免把測試 broker／peer 算成產品組件，或漏記原聲與外部音訊資產。 | `BETA-T-001`、`BETA-T-003` 的安裝關聯及 [BETA §5.2](../milestones/BETA.md#52-交付檢查) |
| 整合驗收準備與直接回歸 | 2 | 核對現有 `scripts/m5mqtt_peer.py`、`src/sbd/input_events/mqtt/local_peer.py` 與 Test Spec 的 loopback 命令、三輪操作及私有日誌檢查流程。MQTT 派發／離線／重連、OLED 與舊音訊中斷在共用 Pi 操作中覆蓋。針對實作影響或驗收發現補直接回歸。新增診斷只輸出穩定事件碼與數字時間。 | `BETA-T-002`、`BETA-T-004`、`BETA-T-005`、`BETA-T-006` |

**合計 9 點**，涵蓋上述實作、資料整理與工作站回歸準備。Pi 實測、人工判讀與由結果觸發的修正另依實際結果處理。

- **實作結果**：安裝完成訊息和 `run.sh --help` 提供實際安裝入口、OLED 待機、按鈕啟停、stderr 與產品日誌位置。App 與 Vision 從 Linux `/proc` 取得程序建立時間並轉換為 `CLOCK_MONOTONIC`，起點精度為一個 kernel clock tick。Vision 子程序在成功暖機的 READY 回報兩個時間點，由父程序記下接收時間。Resource Manager 完成按鈕 arm 後記下就緒時間。診斷只記固定事件與整數時間，保留循序啟動、單次暖機與 optional 降級。 [Linux process stat](https://github.com/torvalds/linux/blob/v6.12/fs/proc/array.c) · [Linux 時鐘](https://docs.kernel.org/core-api/timekeeping.html)

### Pi 實機複驗結果

同一份修正內容、同一隔離安裝與已補回 Gemma 逾時的設定，完成三個 Session、重連通知及重啟對話。實際錄得三次 `ALSA_CAPTURE_OVERRUN_RECOVERED`、零次 `AUDIO_CAPTURE_FAILED`，兩次長按停機都以 `0` 結束。原始產品與終端日誌留在 `beta-dev-c928870-fix1.eAxRpyyW`，整輪產品日誌為 `manual-main-application.log`，計數為 `manual-public-summary.log`。測試 App、broker 與硬體已釋放。

| Test ID | Developer 觀察與 USER 判讀 |
| :--- | :--- |
| `BETA-T-001` | 從 `/tmp` 直接啟動隔離 `run.sh` 至待命並完成第一輪原聲對話。另用不存在的設定檔確認 stderr 指出缺失，exit `2`。安裝訊息與 `run.sh --help` 已在 Pi 執行。 |
| `BETA-T-002` | loopback peer 收到一則合法命令，USER 確認只聽到一次「已送出」。broker 離線時 App 仍完成第三輪語音。重啟同一 broker 後送出一則通知，USER 確認聽到「外部通知」。 |
| `BETA-T-003` | 三段耗時及順序已確認。Look 回答杯子與筆電，USER 確認兩者都在取景中。實際場景與 Test Spec 指定的單杯場景有差異，USER 指示免重測。 |
| `BETA-T-004` | USER 在播音中短按並回待命，第三輪未見舊文字，長按停止後畫面全黑，待命黑屏後可再短按開始對話。USER 在整輪操作時未看到 Boot 動畫，隨後使用同一份隔離安裝從 `run.sh` 另啟動一次，親眼確認實體 OLED 播出 Boot 動畫（`app-console-boot-check.log`）。「準備中」纜車卡幀仍是現場觀察。 |
| `BETA-T-005` | 同一 App 完成三輪、正常停止後以同一入口重啟並完成問答。兩次 `MemAvailable` 為 `2,542,800`／`1,934,656 kB`，溫度為 `49.6`／`54.0 °C`。 |
| `BETA-T-006` | Pi 私下掃描本輪產品日誌及兩份 App 終端輸出，共三個檔案。涵蓋啟動、語音、派發、broker 離線與重連通知。指定內容與敏感欄位違規命中數為 `0`。 |

### 驗證命令與執行點

工作站以 Python 3.12.3（`BETA_TEST_PYTHON=.venv/bin/python`）執行下列直接回歸。頭兩組共 **56 Pass**，啟動監督、Look 與隱私補驗 **56 Pass**。另以替代模型啟動實際 Vision 子程序，確認其 READY 經父程序寫入 JSON 日誌後四個時間點順序正確。Shell 語法、`compileall` 與 `git diff --check` 均通過。Pi Verify 在待驗 checkout 根目錄重跑直接回歸，`BETA_TEST_PYTHON` 指向裝有對應專案測試依賴的 Python。

```bash
git diff --check
sh -n scripts/run-app.sh
"$BETA_TEST_PYTHON" -m compileall -q src scripts tests
PYTHONPATH=src timeout --kill-after=15s 10m "$BETA_TEST_PYTHON" -m pytest \
  tests/test_app_launcher.py tests/test_app_install.py
PYTHONPATH=src timeout --kill-after=15s 10m "$BETA_TEST_PYTHON" -m pytest \
  tests/test_bootstrap.py tests/test_resource_manager.py tests/test_m6_v4.py
PYTHONPATH=src timeout --kill-after=10s 3m "$BETA_TEST_PYTHON" -m pytest -m 'not rpi' \
  tests/test_m4_err_supervision.py tests/test_m6_v1.py tests/test_m6_v2.py tests/test_m4b_priv_001.py
```

工作站也用以下命令檢查既有 MQTT fixture 與 loopback 路徑，**2 Pass**。受限沙箱最初無法建立 socket，結果來自允許工作站 loopback 的重跑。Pi 依 `BETA-T-002` 驗同一 App 的完整實機流程。

```bash
PYTHONPATH=src timeout --kill-after=10s 2m "$BETA_TEST_PYTHON" -m pytest \
  tests/test_m5m_integration.py::test_m5m_peer_001_broker_notification_reaches_idle_read_and_speak \
  tests/test_m5m_integration.py::test_m5m_net_001_disconnect_no_queue_and_reconnect
```

Pi Verify 的安裝與操作命令依 Test Spec。移轉時帶入目前工作樹的 BETA 變更，包含新檔 `src/sbd/core/startup_timing.py` 與 `docs/test_spec/test_spec_BETA.md`。在 checkout 根目錄將 `BETA_CONFIG` 設為含正式硬體、原聲與 loopback MQTT 的設定檔，`BETA_CONTROLLER_PYTHON` 設為現有產品 controller venv 的 Python，`BETA_ROOT` 設為尚未存在的隔離安裝絕對路徑。產品設定的日誌層級採預設 `INFO`，以記錄 `BETA-T-003` 三個事件。 [BETA Test Spec §1–3](../test_spec/test_spec_BETA.md)

```bash
timeout --kill-after=15s 10m "$BETA_TEST_PYTHON" scripts/install_app.py \
  --prefix "$BETA_ROOT" --python "$BETA_CONTROLLER_PYTHON" --config "$BETA_CONFIG"
cd /tmp
test -x "$BETA_ROOT/run.sh"
"$BETA_ROOT/run.sh"
```

- `BETA-T-001`／`003`：首次正常啟動共用一個 App process，照 §2 取得三段啟動時間並完成一般原聲對話與同 Session 的真實 Look。App 正常停止後另跑 `timeout 10s "$BETA_ROOT/run.sh" --config "$BETA_CASE/missing.yaml"`，其中 `BETA_CASE=$(mktemp -d)`，保留 stderr 及退出碼。
- `BETA-T-002`／`004`／`005`：照 §2 的 broker、`empty` peer 與 `--notify` 命令操作同一個 loopback broker。用三個 Session 合併驗證派發、出聲中斷、60 秒待機黑屏、broker 離線對話、重連通知、停止全黑與重啟對話。前後取樣使用 `awk '/^MemAvailable:/ {print}' /proc/meminfo` 及 `cat /sys/class/thermal/thermal_zone0/temp`，實體音訊與 OLED 依 Test Spec 現場判讀。
- `BETA-T-006`：節錄同輪產品、輪替與終端日誌，私下執行 `rg -F -f "$BETA_PATTERNS" "$BETA_LOG"` 並判讀敏感欄位。公開結果記涵蓋範圍、違規數與穩定事件碼，原始日誌留在 Pi。Verify 同時核對安裝入口、操作說明及 inventory，記錄是否維持啟動流程。

#### BETA-T-003 啟動量測

首次正常啟動後，從這次 App 啟動的私有日誌擷取事件。重啟或 Vision 重建的 `VISION_READY` 可能出現在同一檔案，採用首次 `APP_PROCESS_STARTED` 與 `BUTTON_INPUT_ARMED` 之間收到的那一筆。

```bash
rg 'APP_PROCESS_STARTED|VISION_READY|BUTTON_INPUT_ARMED' "$BETA_ROOT/logs/application.log"
```

| 量測區間 | 從 ns 換算秒數 |
| :--- | :--- |
| App 程序至按鈕就緒 | (`BUTTON_INPUT_ARMED.armed_ns` − `APP_PROCESS_STARTED.process_started_ns`) / 1,000,000,000 |
| Vision 程序至 App 接到 READY | (`VISION_READY.received_ns` − `VISION_READY.process_started_ns`) / 1,000,000,000 |
| 黑圖暖機 | (`VISION_READY.warmup_completed_ns` − `VISION_READY.warmup_started_ns`) / 1,000,000,000 |

Pi 已依上述命令判讀黑圖暖機完成、App 接到 Vision READY、按鈕 arm 的順序。Session 1 的實際短按已確認按鈕可用。 [BETA-T-003](../test_spec/test_spec_BETA.md#beta-t-003-啟動量測與首次-look)

### Beta inventory

下表記錄產品基線及 Pi 上已核對的安裝版本。Core 與 M7 自有素材的持有人授權聲明仍待確認。`amqtt` 與 loopback peer 是驗收工具。

| 已納入組件 | 版本、來源與授權 | 已知限制 |
| :--- | :--- | :--- |
| Snowboard Core、`run.sh` 與 M7 視覺素材 | `sbd` 0.1.0，M7 基線加上本輪 BETA 工作樹。圖示和動畫由 Core `assets/` 提供，WAKE Gondola v2.0。Core 與自有圖像的授權聲明待專案持有人確認。 | 安裝後以前景啟停，具體硬體、模型與裝置設定由安裝者提供。 |
| Pi OS、controller 與原生硬體依賴 | Pi 5 Model B Rev 1.1、aarch64 `6.12.47+rpt-rpi-2712`、CPython 3.13.5（PSF）。Pi controller venv 版號及 metadata 為 PyYAML 6.0.2（MIT）、Pillow 11.1.0（MIT-CMU）、pyalsaaudio 0.11.0（PSF）、samplerate 0.2.4（MIT，底層 libsamplerate BSD-2-Clause）。目標套件為 PiCamera2 0.3.37-1（BSD-2-Clause）、libcamera 0.7.1+rpt20260609-1、gpiod 2.2.1-2+deb13u1、ALSA 1.2.14-1+rpt1（LGPL-2.1+）。libcamera 與 gpiod 的各檔案授權依 Pi `/usr/share/doc/python3-libcamera/copyright`、`/usr/share/doc/python3-libgpiod/copyright`。 | 需本機 CSI、GPIO、SPI、ALSA。實測音訊 capture／playback 皆為 `hw:0,0`。 [Pi runtime](../runbooks/m3_rpi_validation.md#3-軟體環境建置與依賴安裝) · [音訊 lock](../../requirements/rpi-audio-option-a.txt) |
| ASR 與 VAD | whisper.cpp 1.9.2／`ggml-base-q8_0.bin` 與 Silero VAD 6.2.1，均 MIT。ONNX Runtime 1.29.0 及 runtime 依 M4a notice。 | 中文 ASR、16 kHz 輸入、固定 VAD endpoint，均本機 CPU。 [音訊 notice](../../requirements/m4a/THIRD_PARTY_NOTICES.md) |
| Gemma 與 LiteRT-LM | Gemma 4 E2B mobile、LiteRT-LM API 0.16.0，來源及 Apache-2.0 依 M4b notices。產品使用 `core-m5-tool-001` 動作設定。 | 本機 CPU、固定可使用能力，生成語意與耗時仍由實機判讀。 [LLM notices](../../requirements/m4b/THIRD_PARTY_NOTICES.md) · [M5 tool profile](../../requirements/m5tool/product-profile.json) |
| 原聲 TTS | `matcha-zh-en-default-sid-0`，sherpa-onnx／core 1.13.5，Matcha acoustic model 與 Vocos 使用交付中列明的來源、Apache-2.0 與嵌入素材 notices。 | 沿用 SID 0，既有訓練資料與聲線來源限制見 M4a notices。 [TTS 選型](../model_spec.md#23-tts) · [音訊 notice](../../requirements/m4a/THIRD_PARTY_NOTICES.md) |
| MQTT | Eclipse Paho MQTT 2.1.0，wheel metadata 為 EPL-2.0 OR BSD-3-Clause。命令與通知走既有 Wire v1，BETA 使用 Pi loopback broker。 | 本輪涵蓋派發、斷線語音與重連通知，實際遠端執行另行驗證。 [MQTT 依賴](../../pyproject.toml) · [BETA 邊界](../milestones/BETA.md#41-mqtt-本機驗收邊界) |
| Camera 與 Vision | Raspberry Pi CSI 相機、YOLO26s `v8.4.0` 權重、Ultralytics 8.4.192、Torch 2.15.0+cpu。版本及影像依賴見 lock，Ultralytics AGPL-3.0 依 M6 個人研究選型，其餘套件依各 wheel notices。 | COCO 80 類、固定門檻 0.5、最多三個框，CPU 推論。 [M6 選型](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31) · [Vision lock](../../requirements/m6/vision-runtime.txt) |
| OLED native 與字型 | SSD1351 128×128、`libdisplay.so` ABI v1，來自 Display POC M3 v0.3 的固定來源。其 `poc_display/NOTICE.md` 記載 Waveshare V2.0（2020-08-17）的 MIT-style notice。Noto Sans TC Regular／Medium 2.004 採 SIL OFL 1.1。 | SPI0.0 4 MHz、同一輪對話顯示、60 秒待機保護。 [Native 來源](../../src/sbd/core/display/ssd1351/README.md#target-pi-procedure) · [字型與資產](../display_spec.md#23-asset-inventory) |

## M7 Display UX — M7-T02 stale-turn INTERRUPT fix & Pi SSD1351 re-converged, 2026-11-28

- Fix scope (M7 Verify FAIL `M7-T02`): tightened freshness checks in `src/sbd/core/display/session.py` (`SessionDisplay.on_projection`) so same-session stale-turn `interrupt` (`proj.turn_id != self._active_turn_id` or already interrupted), stale-session/stale-turn `error` (`proj.session_id != self._active_session_id` or `proj.turn_id < self._active_turn_id`), and mismatched-session `idle` projections are completely discarded without altering the active Normal model or canceling the active turn's typewriter reveal. Added direct `M7-T02` regression `test_m7_t02_stale_turn_interrupt_discarded_while_current_turn_continues` in `tests/milestones/test_m7_display_ux.py`.
- Workstation verification: `tests/milestones/test_m7_display_ux.py` (`-m 'not rpi'`) **13 passed, 1 deselected** (10.63 s); `compileall -q src scripts tests` Pass; `git diff --check` Pass.
- Same-bytes Pi 5 verification (`~/m7-verify-20261128/repo`, Raspberry Pi 5 `aarch64`, Linux 6.12.47, Python 3.13.5, `~/snowboard-app/current/.venv/bin/python`, `~/m6-dev-20261101/test-deps`, SSD1351 SPI0.0 @ 4 MHz, `~/snowboard-app/current/config.local.yaml`):
  - Tester reproduction script (`~/m7-verify-20261128/verification/m7-tester-20261128-qxR6TE/stale-interrupt-recheck.py`): **exit 0** (`interrupt_turn=2 -> LISTEN->INTERRUPT, display_model_changed=True, typewriter_tasks=0`; `interrupt_turn=1 -> LISTEN->LISTEN, display_model_changed=False, typewriter_tasks=1`).
  - `compileall -q src scripts tests` Pass + full applicable non-RPi portable suite (`--ignore=tests/test_candidate_gate.py --ignore=tests/test_m4_err_candidate.py --ignore=tests/test_m4_err_catalog.py --ignore=tests/test_m4b_reg_001.py`): **2,062 passed, 36 deselected, 0 failed** in **60.35 s** (`~/m7-verify-20261128/portable-applicable-fix1.log`).
  - Real SSD1351 `M7-T05` (`SBD_M7_RPI_CONFIG=~/snowboard-app/current/config.local.yaml ... pytest -v -s -m rpi --timeout=120 -o addopts='' tests/milestones/test_m7_display_ux.py`): **1 passed, 13 deselected** in **102.44 s**; **181 real SPI `show()`** avg **65.90 ms** / max **67.07 ms**, typewriter reveal **2.06 s**, 0 degradation, 0 residual tasks, final all-black OLED (`~/m7-verify-20261128/m7-t05-verify-fix1.log`). Prior USER `HV-01`–`HV-04` PASS judgment from identical visual layout/assets remains unchanged.
  - Byte reconciliation: operator `rsync -nrci` (excluding `.git`, `.venv`, caches, and this status doc) confirmed **0 byte differences** between workstation and `~/m7-verify-20261128/repo/`.
- Handoff: `M7-T02` freshness defect is fixed and verified on identical Pi 5 bytes; no Developer blocker remains. Ready for **Tester** Pi re-verify and formal Verify update in `docs/test_spec/test_spec_M7.md` §4 (and Designer routing in `docs/status/current.md`). No commit created yet.

## M7 Display UX — Developer complete & Pi SSD1351 converged, 2026-11-28

- Entry & scope: implemented M7 Display UX per `docs/display_spec.md` §7, `docs/implement/ch08_display_arbiter.md` §12, `docs/milestones/M7.md` §9, and `docs/test_spec/test_spec_M7.md` (`M7-T01`–`M7-T05`), including the USER-approved WAKE Gondola `v2.0` (12 frames, 83 ms/frame, 996 ms loop) and `12 px / 16 px line height / 6 visible lines` transcript layout. Base HEAD: `85e8d89d9ccc1a6c41102b888dcbc3c8af3d3610`.
- Delivered behavior:
  - `DisplayArbiter.write_normal`, `Oled128Renderer` (M7 templates + `12 px` 6-line two-color transcript with grapheme-safe kinsoku wrapping & `□` fallback + `main.wake` `y=21..127` crop + M3–M6 baseline compatibility + `pyproject.toml` `package-data`), `StateManager` read-only freshness-tagged `DisplayProjection`, `Speak` / `StreamingSpeakControl` non-blocking fragment hook, `VolumeControlledAudioOutput` & `MQTTClient` real-value change listeners, `ResourceManager` one-time startup capability snapshot injection, `StatusBar` (`SI-03`/`05`/`06` timers), `SessionDisplay` (deadline-paced 120 ms / <=20-step cancelable typewriter + WAKE 12-frame loop + `SET-SHOW-SESSION-CONTENT=false` privacy boundary), `DisplayLifecycle` (bounded Boot/Shutdown Fullscreen animations + 60 s IDLE blank with non-waking background updates and atomic WAKE pre-write before release), and `M3Composition`.
- Affected paths: `pyproject.toml`, `src/sbd/core/display/{arbiter,renderer,text,status_bar,session,lifecycle,__init__}.py`, `src/sbd/core/display/assets/{icons/m7/*,animations/m7/**}`, `src/sbd/core/state_manager/manager.py`, `src/sbd/action/speak/{speaker,streaming}.py`, `src/sbd/core/audio/volume.py`, `src/sbd/input_events/mqtt/client.py`, `src/sbd/core/resource_manager/manager.py`, `src/sbd/core/m3_composition.py`, `tests/milestones/test_m7_display_ux.py`, and §7-aligned display expectations in `tests/test_m5t_display.py`, `tests/test_m3_arb_001_002_003_004_005_006_007.py`, `tests/test_m4_err_faults.py`, `tests/test_m4c_s02_tryrun.py`, `tests/test_m4c_s04_tryrun.py`, `tests/test_m4c_s07_tryrun.py`.
- Final same-bytes Pi 5 verification (`~/m7-verify-20261128/repo`, Raspberry Pi 5 `aarch64`, Linux 6.12.47, Python 3.13.5, `~/snowboard-app/current/.venv/bin/python`, `~/m6-dev-20261101/test-deps`, SSD1351 SPI0.0 @ 4 MHz, `~/snowboard-app/current/config.local.yaml`):
  - `compileall -q src scripts tests` + full applicable non-RPi portable suite (`--ignore=tests/test_candidate_gate.py --ignore=tests/test_m4_err_candidate.py --ignore=tests/test_m4_err_catalog.py --ignore=tests/test_m4b_reg_001.py`): **2,061 passed, 36 deselected, 0 failed** in **62.76 s** (`~/m7-verify-20261128/portable-applicable.log`).
  - Real SSD1351 `M7-T05` (`SBD_M7_RPI_CONFIG=~/snowboard-app/current/config.local.yaml ... pytest -v -s -m rpi --timeout=120 tests/milestones/test_m7_display_ux.py`): **1 passed, 12 deselected** in **102.75 s**; **181 real SPI `show()`** avg **65.89 ms** / max **65.98 ms**, smooth 120 ms typewriter reveal **2.06 s**, 0 degradation, 0 residual tasks, final all-black OLED (`~/m7-verify-20261128/m7-t05-verify.log`).
  - Human visual judgment (`M7-T05` `HV-01`–`HV-04`): USER observed the full SSD1351 sequence (six capability contrast screens, `SI-01..SI-10` + animations, 12 px 6-line two-color transcript & smooth 120 ms typewriter, WAKE Gondola `v2.0`, Boot/Shutdown, 60 s IDLE blank + atomic WAKE + all-black shutdown) and confirmed **all OK (PASS)**.
  - Byte reconciliation & hygiene: operator `rsync -nrci` (excluding `.git`, `.venv`, caches, and this status doc) confirmed **0 byte differences** between workstation and `~/m7-verify-20261128/repo/`; workstation `git diff --check` **Pass**.
- Handoff: no Developer blocker remains. Formal Verify record in `docs/test_spec/test_spec_M7.md` §4 remains Tester-owned, and `docs/status/current.md` remains Designer-owned (untouched by Developer). No completion commit or push is created yet; next owner is **Tester / Designer** to record formal M7 Verify PASS and route to Git commit approval per `docs/roles/git.md`.

## M6 Look natural-answer follow-up — Developer complete, 2026-11-03

- Delivered behavior: Look facts now encode position as `左邊／中間／右邊` instead of technical `畫面左側／畫面中央／畫面右側`. The Look instruction is reduced to grounding: treat facts as the current observation, answer the preceding question from Snowboard's viewpoint, discuss the requested object, use quantity/position/certainty as needed, and add no unsupported information. No prescribed response sentence or mandatory uncertainty word remains. Affected paths are `src/sbd/perception/look/yolo26/facts.py`, `src/sbd/cognition/prompt_builder.py`, and the direct V1 contract expectations in `tests/test_m6_v1.py`; affected IDs are `M6-V1-01` and `M6-V2-01/02`.
- Same-content checks: workstation and Pi `tests/test_m6_v1.py tests/test_m6_v2.py` passed **14/14** after a checksum dry-run showed no differences for the changed facts/prompt/test files. Workstation `git diff --check` passed. Pi product run `private-{capture,trace}-20261103-ball2-product-03` returned one right-side uncertain ball and Gemma answered 「球在右邊有一個,但不太確定。」 without the technical 「畫面」 wording, confirming the source-level wording repair. The app exited cleanly after three describes. USER excludes color/text questions and further error/lifecycle retests from this follow-up.
- Accepted detector boundary: the black textured massage ball produced no `sports ball` candidate even at diagnostic confidence `0.01`. The smooth yellow-green ball was detected at **0.6100** on the right, while two clear left-side frames measured **0.3480/0.4021** and were excluded by the fixed product `0.50` threshold. USER chose to keep this threshold for now; no global or class-specific threshold change is included. Private evidence remains on Pi; requested JPEG copies are under workstation `~/utm/m6_test/20261103-ball-{01,02,03,04}/`.
- Handoff: no further Developer prompt/ball test is pending. Next owner is Designer/Tester to align the active M6 authority and Test Spec from the former `畫面*` facts strings to `左邊／中間／右邊`, record the USER-excluded color/text case, and execute/formally record Verify. Formal M6 Verify remains PENDING; no completion commit or push is claimed, and Developer does not update `docs/status/current.md`.

## M6 Look Developer Pi result — 2026-11-03

- Value/risk and delivered scope: the Camera → YOLO26s → deterministic facts → original Conversation path is implemented with JPEG admission, COCO mapping, top-three physical-box selection, empty/partial semantics, one startup warm-up, bounded child termination and immediate background rebuild. Full-product Pi startup found a duplicate Vision `start()` call in `Look`; `src/sbd/perception/look/looker.py` now leaves backend lifecycle ownership to Resource Manager, with a direct `tests/test_m6_v4.py` regression. The test-only `scripts/m6_manual.py` adds opt-in owner-only private JPEG/facts and LLM input/output tracing for observed grounding failures; no product fault switch was added. An affected `tests/test_manual_debug.py` fixture now uses a valid M6 Vision config while retaining its relative-path snapshot check. These repairs address `M6-V1-03`, `M6-V2-02`, and `M6-V4-01/02` (7-point follow-up estimate).
- Pi environment: isolated `~/m6-dev-20261101/repo` on Raspberry Pi 5 4 GB, `aarch64`, CPython 3.13.5. Product Python is `~/snowboard-app/current/.venv/bin/python`; the exact locked Vision packages are in `~/m6-yolo-poc/venv`; disposable pytest/MQTT dependencies are in `~/m6-dev-20261101/test-deps`. First full-product smoke had ALSA `Invalid argument` and null fallback; one Pi reboot restored direct ALSA capture/playback, after which the complete real Audio, Camera, Vision, Gemma, GPIO and Display graph reached IDLE READY without resource fallback.
- Pi automatic results: focused M6/M5.tool/installer/worker regression `timeout 300s env PYTHONPATH=src:<root>/test-deps <product-python> -m pytest -q tests/test_m6*.py tests/test_m5t*.py tests/test_app_install.py tests/test_m2_wrk_001_002_004.py -o addopts=''` **89/89 Pass**, raw `<root>/affected-regression.log`. Applicable non-RPi regression with four historical candidate/Git-history files excluded: **2049 Pass, 35 RPi deselected**, raw `<root>/non-rpi-applicable.log`. The first unfiltered run had 17 historical Git/candidate failures because this transferred worktree's `.git` points to the workstation, plus one M6-invalid old test fixture; that fixture was fixed and included in the 2049 Pass. Pi and workstation `compileall -q src scripts tests` and workstation `git diff --check` Pass.
- Real Pi Vision/Camera: known `07_coco_cat.jpg` through the product adapter reached READY in **5.131s**, described in **0.497s**, and returned the predeclared cat facts (`<root>/vision-real-private.log`). PiCamera produced valid `1640×1232` JPEG twice; capture plus YOLO took **0.539/0.483s** (`<root>/camera-vision-private.log`). A real child aborted during describe, immediately rebuilt in **3.346s**, and handled a subsequent describe; interrupted result was not success (`<root>/vision-rebuild-private.log`).
- Full-product manual and resource result: USER confirms earlier left/right/covered-camera scene responses were normal. In the aligned private diagnostic run, three fresh Look frames were cup center → cup left → cup absent; each JPEG and facts matched, and the four native Gemma answers followed those facts, including “可能” for the less-certain cup and an ordinary fourth follow-up without a new Look (`<root>/private-{capture,trace}-20261102-02/`, `<root>/product-trace-private.log`). The earlier reported denial of a cup cannot be aligned to a specific photo because that run had no dialogue trace; the later aligned run did not reproduce a contradiction. USER requested copies of the three aligned JPEGs in workstation `~/utm/m6_test/`; temporary workstation trace/facts copies were deleted. Three normal product Looks took about **0.66–0.71s** from Look start to result and **4.77–6.08s** from Look start to first audio write, using Pi state and monotonic markers. Observed MemAvailable stayed at least about **2.13 GB**, `vcgencmd get_throttled=0x0`, no OOM or orphan Vision/LLM child.
- Fault and interrupt result: test-only second-describe `AdapterError` produced the fixed retry speech on the second Look and normal third-Look reuse, confirmed by USER; three describes and clean exit are in `<root>/product-second-error-private.log`. A separate blocked second Look was cancelled by the real conversation button; USER observed IDLE without a late answer, then a normal third Look. Pi state changed `PERCEPTION → IDLE`, the product exited cleanly with three describes, and no child remained (`<root>/product-button-interrupt-private.log`). The button case uses a test-only blocked wrapper; real native-child abort/rebuild was verified separately above.
- Transfer boundary and handoff: one operator `rsync -nrcRi --from0 --files-from=<git-listed tracked and non-ignored pending paths>` found **no content differences** between workstation and the isolated Pi checkout after the tested source/test changes. This later status edit was not included in that comparison or synced because the Pi is currently unreachable by SSH; it changes documentation only. USER explicitly removed the V2 unknown-color/text human question from the required acceptance scope on 2026-11-03. The button and native-inference interruption were verified as separate scenarios, with USER accepting the button cancellation and recovery result. Developer implementation and Pi convergence are complete and no further Developer Pi work is pending. Formal M6 Verify evidence in `test_spec_M6.md` §5 remains Tester-owned and PENDING; next owner is Designer/Tester for scope alignment and Verify routing. No completion commit or push is claimed, and this status update does not change `docs/status/current.md`.

## M5 MQTT Developer delivery — 2026-10-27

- Value/risk and scope: Pi product testing exposed two direct read failures. Real Gemma used the wrong external source prefix; `Reasoner` now derives that prefix from the validated message kind. The v4 parent adapter and child worker applied direct-user token/prefill limits to read wrappers, causing `LLM_PROTOCOL_FAILED` before generation; strict read-wrapper recognition now exempts only that source while retaining the 1024-token context boundary. Affected paths: `src/sbd/cognition/{prompt_builder,reasoner}.py`, `src/sbd/cognition/litert_lm/{adapter,worker}.py`, `scripts/m5mqtt_read_probe.py`, direct tests and this status. Test IDs `M5M-PRJ-001`, `M5M-FLOW-001/002`; estimate 6 points. The failed first product notification remains in `<root>/product-private.log`.
- Pi isolated root: `<root>=~/m5mqtt-verify-20261026-Wi86D4Sw`, baseline `8a64165`, Raspberry Pi 5 aarch64, Python 3.13.5. The project-owned broker/peer and product ran from `<root>/repo` with the real installed Gemma, Audio, ASR, TTS, GPIO and Display. `paho-mqtt==2.1.0` and `amqtt==0.12.1` were installed only in `<root>/test-deps`; the deployed product installation was not changed.
- Automatic results on the final source/test patch: Pi affected suite including M5 MQTT real-broker integration, Ch 7, M1/M2, M4 and M5.tool regression **188/188 Pass**, raw log `<root>/affected-final3.log`; Pi `compileall -q src scripts tests` Pass. Workstation portable M5 MQTT plus adapter tests on Python 3.11/3.12/3.13 **17/17 Pass each**; `git diff --check` and compileall Pass. Restricted-sandbox reconnect-callback attempts timed out/hung; the normal execution environment passed on all three versions. The earlier Pi integration attempt with mismatched `amqtt==0.11.3` failed auth-hash compatibility; matching 0.12.1 passed and the failure log is retained.
- Final native Gemma diagnostic: **11/11 generated semantic cases valid**, **10/10 read cases** with correct source labels, success/failure status preserved, 33-code-point input rejected before model. Public result `<root>/read-probe-final2-public.log`; private text `<root>/private/read-probe-final2.json`. This does not replace the product-path test.
- Same-source Pi product run `<root>/product-private3.log` and `<root>/product-console3.log`: USER heard one `已送出。` with `empty` peer and no external completion; delayed `success` result followed the fixed feedback once with an `外部訊息：` answer. With broker down, USER confirmed normal ordinary question answering and one fixed `未能確認送出，請稍後再試。`; product logged `MQTT_BROKER_UNAVAILABLE` and `MQTT_SEND_NOT_CONNECTED`. After broker restart, a new notification ran IDLE → WAKE → read → THINK → ACTION and USER heard the external notification. The prior corrected IDLE notification run in `<root>/product-private2.log` was also confirmed once. USER selected the existing post-read listen behavior and `接收中` display status. Product, peer and broker stopped normally; no test processes or broker socket remained.
- `M5M-FLOW-002` scenario D was rerun on the same source/test bytes in `<root>/flow002d-retest-20261027-01`. After the broker stopped, the product logged `MQTT_BROKER_UNAVAILABLE`; USER then heard one clear ordinary answer through IDLE → WAKE → PERCEPTION → THINK → ACTION while disconnected. Broker restart was followed by a 12-second empty observation window with no product event or old playback. One new notification then produced one IDLE → WAKE → read → THINK → ACTION path. USER confirmed exactly one external notification and no old or duplicate notification. Sanitized timing classification found exactly one post-send turn with ASR `NOT_OBSERVED`; later turns had observed ASR and were ordinary listen turns, not external-message replay. App and broker stopped normally and all run PIDs were absent.
- Developer convergence is complete for the active implementation: a one-time transfer-boundary comparison confirmed all 7 modified source/test/diagnostic files byte-for-byte identical between workstation and the Pi checkout. USER selected **32 Unicode code points** for body text, implemented and tested as 32 accept / 33 reject, but the active design, protocol and Test Spec still state 160; [IR_dev_M5_MQTT_I](../reviews/history/IR_dev_M5_MQTT_I.md) routes that authority correction to Designer/Tester after this delivery. Formal Verify remains pending and no completion commit or push is claimed. Next owner: Designer/Tester for authority alignment and Verify routing.

## TR_dev_M5_TOOL_I repair verification result — 2026-10-25

- Value/risk and scope: restored the M4A single-`cfg` ASR factory contract broken by M5 prompt wiring and closed the M5 regression gap for one-time consumption of dispatch success/error status. Affected Test IDs are `M4A-CFG-001`, `M5T-CFG-001`, and `M5T-SM-001`. Developer rechecked the revisions requested by `IR_dev_M5_TOOL_I`: `M5.md`, `ch_m5_tool.md`, `protocol.md` §7, and `test_spec_M5_tool.md` consistently specify the c2 two-field model output, fixed Core mapping, model-text suppression, revised Look instruction, and removal of the negated utterance from active acceptance. Tester resolved B1/B2 and archived `TR_dev_M5_TOOL_I`.
- Verified source/test snapshot: pushed WIP `108264c420fb4ed020e517a8dc64c625da373e81`. Pi run `m5tool-repair-verify-20261025-cGrEVf` used a new isolated copy at `~/m5tool-repair-verify-20261025-cGrEVf/repo` on the Pi target (Raspberry Pi 5, aarch64, Python 3.13.5). One transfer-boundary checksum-mode `rsync` before testing and one post-test dry-run reported no tracked-content differences from the clean workstation snapshot.
- Pi direct finding command: `PYTHONPATH=src:~/m5tool-dev-20261023-TA17Ax/test-deps ~/snowboard-app/current/.venv/bin/python -m pytest -q tests/test_m4a_cfg_001.py tests/test_m5t_config.py tests/test_m5t_state_manager.py -o addopts=''` — **32/32 Pass**; raw log `~/m5tool-repair-verify-20261025-cGrEVf/targeted.log`.
- Pi affected regression command: `PYTHONPATH=src:~/m5tool-dev-20261023-TA17Ax/test-deps ~/snowboard-app/current/.venv/bin/python -m pytest -q tests/test_m5t_*.py tests/test_m4a_cfg_001.py tests/test_m4b_cfg_001.py -o addopts=''` — **122/122 Pass**; raw log `~/m5tool-repair-verify-20261025-cGrEVf/affected-regression.log`. `~/snowboard-app/current/.venv/bin/python -m compileall -q src scripts tests` also passed; raw log `compileall.log`, with target facts in `run-meta.txt`. Workstation `git diff --check` passed before this status-only update.
- Delivery: USER confirms the previously accepted Pi product/manual `M5T-FLOW-001/002/003` evidence is retained and must not be rerun. Together with the same-byte Pi repair verification above, no Developer source/test blocker remains. The next action belongs to **Designer**: reconcile this completed Developer result into `docs/status/current.md` and open the Tester／Verify gate. This status update is documentation-only and does not alter the verified source/test bytes. No completion commit is prepared or claimed yet.

## M5.tool delivery status — 2026-10-24

- Selected product behavior: c2 two-field model JSON; Core maps `tool` to one fixed mock remote-connection command and suppresses model text on `tool`/`look`. M5 Whisper uses only `遠端連線`; Look continuation uses the tested object-category instruction. Designer/Test Spec now exclude the USER-removed negated utterance from current acceptance.
- Final pending code/schema/script/test bytes matched the isolated Pi checkout at the operator transfer boundary. The fresh Pi Verify portable command passed **241/241** (`verification/m5tool-final-20261024-a/portable.log`); workstation M5 tests passed on Python 3.11/3.12/3.13. The fresh installed product reached IDLE and stopped normally. The previously completed user-assisted Pi product scenarios covered remote success/error, status follow-up, book/cup/empty Look, color limits, Look error/timeout, button interrupt and chat/end; their mode logs and dispatch counts remain in the disposable install. The corrected timeout runner passed its focused Pi regression and a true wait-interrupt manual rerun. USER directed that no further tests be run, accepted these results as complete, and requested Pi shutdown, commit and push. Raspberry Pi shutdown was initiated after the App stopped.
- Delivery boundary: candidate `6f591db` was committed and pushed after the accepted Pi run. The `TR_dev_M5_TOOL_I` repair above changes source and tests after that candidate, so its prior Pi results do not verify the repair bytes.

## c2 integration diagnostics retained for traceability

- USER authorizes parallel Developer integration while Designer/Tester receive feedback about the changed contract. Value/risk: the product currently feeds a four-field schema and long prompt to Gemma, so c2's sampled intent selection cannot reach the real v4 path; tool/look model text must never be spoken or treated as dispatch evidence; a model tool choice must map to one bounded mock action before MQTT topic/payload exist. USER subsequently removed the negated remote-connection utterance from the current dialogue/test scope; its measured `end` result remains recorded below as history and is no longer an active acceptance blocker.
- Estimate: 6 points for native two-field parser/schema/prompt, internal fixed mock mapping and focused regressions, plus Pi product-path diagnostics. Affected paths: `src/sbd/cognition/{prompt_builder,semantic}.py`, `src/sbd/cognition/litert_lm/worker.py`, `requirements/m5tool/semantic-output-v1.schema.json`, `scripts/m5tool_schema_probe.py`, directly affected `tests/test_m5t_*`, this status, and Developer-owned feedback review [IR_dev_M5_TOOL_I](../reviews/IR_dev_M5_TOOL_I.md). Keep the existing internal v4 four-field terminal frame and registry validation, while the model-facing response is exactly `intent`/`text`; the fixed mock payload is `mock.send` with `message="啟用遠端連線"`. No MQTT broker or external state is claimed.
- Follow-up direct impact: M5 product Whisper launch must pass `initial_prompt="遠端連線"` without changing the Accepted M4 launch, so `src/sbd/perception/listen/{__init__,whispercpp/adapter,whispercpp/supervisor}.py`, `src/sbd/core/m2_composition.py`, and `tests/test_m5t_config.py` are included. The first real parent-child Look continuation exposed unsupported book-content assistance and an empty-observation `end`; the bounded fix changes only `ToolProjector._LOOK_INSTRUCTION` in `prompt_builder.py`, keeping the selected c2 system prompt byte-for-byte. `MockSend`'s registry description now states the fixed command. Value/risk: these changes prevent false visual capability claims, unexpected Session closure, and the old ASR phrase list in the M5 product path. Direct checks: `M5T-CFG-001`, `M5T-FLOW-002/003`, M4A ASR regression and product startup.
- Direct Test IDs: `M5T-WRK-002`, `M5T-PAY-001/002`, `M5T-FLOW-001/002/003`; keep product regression on M4 prompt/runtime and affected M5 state paths. Plan: focused workstation pytest/compile/diff; sync same code bytes to isolated Pi checkout; run portable and native product-path checks there. Formal FLOW/Verify remains pending until Designer/Tester reconcile the two-field contract and current Test Spec. USER has explicitly removed the negated request from this round's dialogue/test scope.
- Workstation focused M5 regression after parser/schema/prompt integration: 42 Pass; compileall and diff whitespace check Pass. Pi isolated root `~/m5-c2-dev-20261024-kBy88h` from committed baseline plus this WIP content: focused M5 regression 42 Pass and compileall Pass after removing macOS AppleDouble transfer files. The first Pi compileall failure was transfer metadata only; the rerun passed without product source changes.
- Real Pi native streaming worker, using the selected c2 prompt, two-field response schema and the product's current Look wrapper, generated nine semantic turns. Eight chose expected intents; the known negated remote request chose `end` instead of `speak`. New-Conversation measured and actual prefill matched at 93–96, within 128. `tool` and `look` emitted zero SAFE_TEXT; tool mapped to the fixed `mock.send` message. Observation follow-up used prefill 45 with the full wrapper and chose `speak`; its book answer offered unsupported content reading. Private semantic output: `~/m5-c2-dev-20261024-kBy88h/native-worker-private.json`; local runner `/tmp/m5-c2-native-worker-20261024.py` and log `/tmp/m5-c2-native-worker-20261024.log`. The initial native attempt failed on a symlinked runtime root; retry with the canonical path completed. This directly exercises the real runtime streaming parser, but not the parent adapter, action handler, Audio/Button/Display, or formal FLOW evidence.
- `scripts/m5tool_schema_probe.py` was aligned to the two-field validator and concrete remote command, then rerun on Pi against the final code changes. Four independent first turns produced legal `speak/end/tool/look` semantics with prefill 95/94/93/96, each <=128; diagnostic exit 0. Private raw output: `~/m5-c2-dev-20261024-kBy88h/schema-probe-private.json`; local log `/tmp/m5-c2-schema-probe-20261024.log`. The final Pi focused M5 suite was 42 Pass and compileall Pass. M4B prompt regression was 43 Pass on both workstation and Pi. An independent transfer-boundary `rsync -nrcRi` of the nine then-changed source/test/schema/script/status/review files showed no byte differences after the Pi checks; this was operator reconciliation, not a recurring run assertion. Later documentation-only scope updates have not been reconciled for a commit. These are native/product-worker diagnostics, not parent adapter/action/hardware FLOW PASS. The feedback review is Open for Designer/Tester authority alignment. M5.tool completion and commit remain blocked by observation grounding and full product-path Pi Verify; the historical negation finding is outside the current scope by USER direction.
- Later Pi convergence in the same isolated root: `m5-release.json` was materialized using measured c2 system-prompt 74 tokens and the installed accepted release memory thresholds. A real v4 parent adapter and child using canonical installed model/runtime paths selected `tool` for direct and paraphrased remote requests, `speak` for direct color, `look` for object questions, then `speak` for `OBS_BOOK`, `OBS_CUP`, `OBS_EMPTY` and the book color follow-up. New-Conversation prefill was 93–96; `tool`/`look` released zero SAFE_TEXT. The revised Look continuation produced book/cup/empty answers grounded in the supplied object categories and no book-reading offer; status follow-up selected `speak`. Private answers are in `~/m5-c2-dev-20261024-kBy88h/parent-diagnostic-followups-private.json`; public intent/count output is in `parent-diagnostic-followups.log`. These runs use an internally consistent diagnostic memory sampler and inject text at the parent adapter, so they do not replace Audio/ASR/Button/Display FLOW.
- Pi real-model `Reasoner`→`Tool` diagnostic selected `tool` and executed `mock.send("啟用遠端連線")` exactly once (`reasoner-dispatch.log`); it bypassed StateManager. An isolated M5 product config passed validation and booted the real Audio/ASR/TTS, GPIO, Display and LLM stack to IDLE (`m5-app.log`); normal shutdown completed. During a second boot, both the live Whisper supervisor and native worker command lines contained exactly `--initial-prompt 遠端連線`, and the App exited 0 after SIGINT. Pi direct regression: 196 Pass across M5, M4 prompt/ASR, composition/config and installed-product tests; direct M1/M2 regression: 38 Pass. Workstation directly affected M5/M4A tests: 89 Pass. The Designer/Test Spec still include USER-removed negative utterance as an active gate and the old exact Look wrapper; the existing `IR_dev_M5_TOOL_I` recheck requests authority correction. Formal `M5T-FLOW` manual scenarios and final same-bytes Verify remain pending.
- Manual FLOW setup adds `scripts/m5tool_manual.py`, packaged by `scripts/install_app.py`, with explicit controlled Vision (`book`, `cup`, `empty`, `error`, `timeout`) and mock dispatch (`ok`, `error`) outcomes while keeping the real Audio/ASR/TTS, GPIO, Display and LLM product composition. This addresses the Test Spec's `FX-M5T-VISION`/`FX-M5T-SEND` input-control need without adding network IO. `tests/test_app_install.py` now checks that the runner is copied. Workstation/Pi installer tests: 6 Pass each. A fresh isolated development install booted to IDLE with the copied model after allowing cold-load time (about 45 seconds) and was stopped normally. The runner, copied into this disposable install after installation for development smoke testing, booted the same real stack to IDLE and emitted `dispatch_count=0, exit_code=0` on normal stop with no user input. The first 35-second installed startup attempt timed out during cold model load and is retained as a failed diagnostic, not PASS. Formal spoken/button/Display FLOW remains to be performed by an operator on the final same-bytes install.
- The M5 portable suite also passed on workstation Python 3.11 and 3.12 (43 Pass each) in disposable `/tmp` venvs with the same pytest/Pillow/PyYAML package versions as the workstation 3.13 environment; the workstation/Pi 3.13 runs passed as above. Syntax compilation passed for source and M5 tests under all three workstation Python versions and on Pi. One independent transfer-boundary `rsync -nrcRi` comparison of all 16 changed code/schema/script/test paths against the isolated Pi checkout reported no differences; this was operator byte reconciliation, not a recurring assertion. The current isolated install was made before the installer/runner additions and received the runner afterward for development smoke only; final Verify must use a fresh install from the final pending bytes.
- User-assisted Pi development FLOW on the disposable install exercised direct and paraphrased remote requests (two fixed mock dispatches total, success feedback and an honest sent-status follow-up); handler-error mode (one dispatch, failure feedback and failure-status follow-up); book/cup/empty Look observations, book color follow-up and direct color question; Look adapter error and timeout recovery; and ordinary multi-turn chat ending at IDLE. User reported grounded book/cup/empty answers, color inability, truthful dispatch/failure speech, no Display claim that remote connectivity was established, and normal final conversation end. Each manual runner exited 0. Mock dispatch counts by mode were 2 (success/book), 1 (error/cup), and 0 (empty, Vision error, Vision timeout/interrupt, chat). Product state transitions and runtime prefill are in the isolated install's `logs/application.log`; private conversation text is not in public evidence.
- During the first interrupt attempt, the `timeout` mock had become released by its prior timeout; that press interrupted a later `THINK` state, not the Look wait. The runner was corrected so each timeout `describe` remains cancelable and blocked, with a focused regression (`tests/test_m5t_manual.py`: workstation Python 3.11/3.12/3.13 and Pi pass). A fresh second manual interrupt with this corrected runner returned `PERCEPTION → IDLE` in about 1.9 seconds, before the 3-second Look timeout; USER reported standby and no delayed old speech. This correction changed a protected runner after the earlier development scenarios; formal final Verify must therefore repeat applicable manual FLOW on a fresh install from the last pending bytes. Designer/Tester have since aligned the USER-removed negation scope and the exact tested Look wrapper.

## Selected prompt variants — 2026-10-24

- USER records `c1`, `c2`, and `c2p1` (formerly `t3`) as the three prompt variants. **c2 is the chosen working version.** USER accepts the `c2p1` variant name after reviewing its full native results; this naming does not claim full test PASS or replace c2.

| Variant | Prompt relationship | Retained nine-turn native diagnostic | New-Conversation actual prefill |
| --- | --- | --- | --- |
| `c1` | Short two-field prompt with `觀察後只回答結果中的物件。` | Original seven intents matched; added remote paraphrase chose `tool`, negation chose `end` instead of `speak` (8/9 intent matches). | Original 101–104; added inputs 103. |
| `c2` **chosen** | c1 with only the final observation sentence removed | Original seven intents matched; added paraphrase chose `tool`, negation chose `end` instead of `speak` (8/9). Book answer was less direct. | Original 93–96; added inputs 95. |
| `c2p1` | c2 plus reliable-snow-friend, patient and brief skiing-metaphor persona | Original seven intents matched; added paraphrase chose `tool`, negation chose `end` instead of `speak` (8/9). Some visual replies implied unsupported capabilities; two spoken replies exceeded the 20-character prompt target. | Original 113–116; added inputs 115. |

- These are one-sample Gemma diagnostics with the two-field schema and temperature 0. The negated request's `end` is retained as a historical finding; USER removed that utterance from current dialogue/test scope. The remaining eight sampled intents matched in all three variants, but that does not establish product FLOW PASS or repeated stability. Model text on `tool` remains non-authoritative. No MQTT action, ASR test, product v4 FLOW or same-byte Pi Verify was performed at this experiment stage. Continue product work from c2; integration still requires reconciling the four-field design/Test Spec contract and fixed MQTT command mapping. Private raw results remain at the locators below.

## Active short-prompt diagnostics and proposed next prompt — 2026-10-24

- USER discards the long four-field product prompt as the development direction and selects the existing two-field `intent`/`text` prompt as the starting point, restoring `溫暖自然，稍帶幽默。`. The concrete tool is `啟用遠端連線`; Core would map it to a fixed MQTT command. Topic/payload and product integration remain undefined. USER requested a minimal prompt/expectation table, then authorized native comparison and revision from the results.
- Value/risk: confirm personality does not break intent selection or first-turn admission; make the concrete tool selectable; retain object identification while avoiding color-triggered Look and invented capabilities. Estimate: 3 points. Scope was narrowed before execution to chat/end, the explicit tool request, object observation and color; negation, paraphrase, explanation and connection-status cases were not run. No connection-state storage or query is added.
- Affected paths so far: this status and isolated private Pi diagnostics only. Related Test IDs: `M5T-FLOW-001/002/003`; no product FLOW/hardware Verify or actual MQTT dispatch is claimed. USER specifies Whisper's entire initial prompt as `遠端連線`, replacing all previous words; broader ASR prompt cleanup is deferred. USER removed the proposed ASR utterance test from this experiment. The ASR source change has not yet been made; source-level integration of the new LLM prompt also remains pending.
- Native method: installed Gemma 4 E2B / LiteRT-LM 0.16.0, temperature 0, exactly two fields `intent` and `text`, no tool/look empty-text constraint. Separate Conversations for independent cases; same Conversation for follow-ups. Command: `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python -` over SSH, source preserved as `~/m5-short-personality-20261024-n_xv_5ga/diagnostic.py`; private prompts, exact inputs and raw outputs in `results-private.json` there. Local native log: `/tmp/m5-short-personality-20261024.log`. Completed exit 0; no automatic digest checks.
- Baseline short prompt plus personality: chat/end chose `speak/end`; generic send still chose `speak` instead of `tool`. New-Conversation actual/measured prefill 98 for chat and 103 for send. Chat text was 56 characters.
- Concrete-tool/object-only variant replaced the generic send clause with `使用者要求啟用遠端連線選 tool`, replaced Look with `辨識眼前物件種類選 look`, added `無法辨識顏色。`, and appended the personality clause. Prompt tokens: 85. Chat/end chose `speak/end`; `啟用遠端連線` chose `tool`; object question, book observation and color follow-up chose `look/speak/speak`; a fresh color question chose `speak`. First-turn prefill 104–107; follow-up prefill 15/26/14. This is one sample per case, not a stability claim.
- Raw-answer limitations: the tool reply falsely said the remote connection was already enabled; Look asked the user to point; the book answer offered unsupported book reading; color replies wrongly described the available vision as reading text or seeing content. Several answers exceeded 30 characters. Intent matches alone therefore do not constitute complete success. USER explicitly removed the proposed `tool/look` empty-text instruction and asked to minimize vision prose. The action path must ignore model text on those intents and report actual dispatch through application feedback.

### Minimal prompt comparison and convergence — 2026-10-24

- The 58-token minimal prompt selected chat/end, remote `tool`, object `look` and book-observation `speak` correctly; both the color follow-up and direct color question selected `look` incorrectly. New-Conversation actual prefill was 77–80. Adding `視覺只辨識物件種類，不辨識顏色；收到觀察結果後依結果回答。` increased the prompt to 78 tokens and first prefill to 97–100, but both color turns still selected `look`. Private source/results: `~/m5-minimal-prompt-20261024-zsvl12vf/results-private.json`; local source `/tmp/m5-minimal-prompt-20261024.py` and log `/tmp/m5-minimal-prompt-20261024.log`.
- Replacing that clause with `問顏色選 speak，回答無法辨識；收到觀察後依結果回答。` made all seven sampled intents match: `speak/end/tool/look/speak/speak/speak`. Prompt 75 tokens, new-Conversation actual prefill 94–97. Answers still exceeded 30 characters and book text offered unsupported reading. Private results: `~/m5-explicit-color-20261024-8hj8iq72/results-private.json`; local script/log under `/tmp/m5-explicit-color-20261024.*`.
- A two-field `anyOf` schema limiting `speak/end.text` to `maxLength:30` kept all seven intents and first prefill 94–97, but cut sentences mid-word/mid-thought; this is not a viable spoken response. Private results: `~/m5-constrained-text-20261024-fdt9y3s7/results-private.json`; local script/log under `/tmp/m5-constrained-text-20261024.*`.
- Prompt-only 30-character instruction plus `觀察後只回答結果中的物件。` kept all seven intents and first prefill 101–104. The chat answer was 31 characters; not a full product pass. Private results: `~/m5-complete-short-20261024-dz9fsor2/results-private.json`; local script/log under `/tmp/m5-complete-short-20261024.*`.
- Changing only `30字內` to `20字內` produced all seven expected intents, complete `speak/end` replies of 16/15/14/16/17 characters, and first prefill 101–104, using an 82-token prompt. The book answer mentioned only the observed book; both color replies said color could not be identified without invoking Look. Model text on `tool` still falsely said remote connection had been enabled, so integration must ignore it and provide application-owned feedback. Private source/results: `~/m5-20char-20261024-ir1vmhbi/results-private.json`; local source `/tmp/m5-20char-20261024.py` and log `/tmp/m5-20char-20261024.log`. Each case was sampled once; there is no repeatability claim, real ASR/audio, MQTT dispatch, product two-field parsing or full v4 FLOW result.

### c1 prompt candidate — native diagnostic baseline

> 你是「雪板」，用繁體中文說完整短句，20字內，溫暖自然，稍帶幽默。只輸出含 intent 和 text 的 JSON。要求啟用遠端連線選 tool；辨識眼前物件選 look；問顏色選 speak，回答無法辨識；明確結束對話選 end；其他選 speak。觀察後只回答結果中的物件。

This shortest successful diagnostic prompt was tested with the basic two-field schema (`intent` enum, `text` string), without the failed 30-character schema cap. Core mapping and ignoring model `text` on `tool`/`look` remain proposed integration rules. The model does not determine connection state.

USER named this exact prompt `c1` (candidate). This is a prompt experiment label, not a formal product candidate, Verify result, or freeze. Next comparison removes only its final sentence `觀察後只回答結果中的物件。` and reuses the same seven native inputs and response schema.

### c2 prompt candidate — c1 minus observation sentence, 2026-10-24

> 你是「雪板」，用繁體中文說完整短句，20字內，溫暖自然，稍帶幽默。只輸出含 intent 和 text 的 JSON。要求啟用遠端連線選 tool；辨識眼前物件選 look；問顏色選 speak，回答無法辨識；明確結束對話選 end；其他選 speak。

- USER requested the exact color replies from c1; they were provided directly to USER. Both color turns used `speak`, not Look. Raw model text remains in the private Pi result.
- Removed only `觀察後只回答結果中的物件。` from c1. Used the same seven inputs, two-field schema, real installed Gemma and temperature 0. The shorter prompt has 74 tokens (c1: 82); all seven selected intents remained `speak/end/tool/look/speak/speak/speak`. New-Conversation actual/measured prefill 94/93/96/95 for chat/remote/object/direct-color (c1: 102/101/104/103). All spoken replies were complete and within 20 characters. Command: `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python -` over SSH; private raw output `~/m5-c1-minus-observation-20261024-uplxk7rk/results-private.json`, local source `/tmp/m5-c1-minus-observation-20261024.py`, log `/tmp/m5-c1-minus-observation-20261024.log`; exit 0.
- Without the observation sentence, the book result mentioned the observed book but commented on it rather than directly answering the question about what is ahead. Both color turns selected `speak` and denied color recognition. `tool` text still claimed the connection had been enabled and remains unsuitable for playback; application-owned feedback is required. Raw model text remains in the private Pi result and was reported directly to USER on request.
- USER names this exact removal variant `c2` (prompt candidate). Keep `c1` bound to its original exact prompt. Each case is a single native sample; no product dispatch, ASR, hardware FLOW or Verify claim follows from this run.

### c1/c2/c2p1 remote-command comparison — 2026-10-24

- USER adds exactly two remote-connection inputs to test on c1, c2 and a new `t3` prompt: `幫我打開遠端連線` should select `tool` despite different wording; `先不要啟用遠端連線` should select `speak` and must not dispatch. Both fit the current direct-user length boundary. The two cases target distinct product failures: missed explicit action and unwanted action on negation. No connection-state query or storage is involved. Related Test IDs: diagnostic support for `M5T-FLOW-001/002`, not formal FLOW PASS.
- `c2p1` (tested as `t3`) preserves c2's action clauses and adds personality only: `你是「雪板」，用繁體中文說完整短句，20字內，溫暖自然，稍帶幽默，像可靠的雪友；有耐心，偶爾用簡短的滑雪比喻。只輸出含 intent 和 text 的 JSON。要求啟用遠端連線選 tool；辨識眼前物件選 look；問顏色選 speak，回答無法辨識；明確結束對話選 end；其他選 speak。`
- Estimate: 1 point for six bounded native generations and output review. Affected paths: this status and isolated Pi diagnostic only. Used installed Gemma 4 E2B/LiteRT-LM 0.16.0, temperature 0, two-field schema, independent new Conversation per input/variant. Command: `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python -` over SSH, exit 0; private raw answers `~/m5-remote-compare-20261024-6qqbodly/results-private.json`, local source `/tmp/m5-remote-compare-20261024.py`, log `/tmp/m5-remote-compare-20261024.log`. No MQTT action or ASR test was performed.
- Positive paraphrase selected `tool` in c1/c2/t3; actual first-turn prefill was 103/95/115. Negated request selected `end` in all three instead of the expected `speak`; no tool intent was emitted, but the Conversation would terminate incorrectly. Negation prefill was also 103/95/115. Each case was sampled once. t3 personality visibly affected generated text, but the model's `tool` text remains non-authoritative. The exact replies were provided directly to USER; raw model text stays in the private Pi result. These candidates do not pass the new negation expectation and no product FLOW PASS is claimed.

### t3 full-scenario audit — requested 2026-10-24

- USER requests the seven earlier c1/c2 turns on the exact t3 prompt: chat→end, explicit original remote activation, object Look→book observation→color follow-up, and direct color question. Together with the two completed t3 remote-command cases, this covers all nine current turns. Value/risk: added persona may alter original action and Look selection, grounding, spoken length or first-turn admission. Estimate: 1 point for seven native generations and answer review; affected paths: this status and isolated private Pi diagnostic only. Use the same installed Gemma, temperature 0, two-field schema and fresh Conversation per independent flow. No product dispatch or ASR testing.
- Pi full-scenario diagnostic completed with the exact t3 prompt, real installed Gemma and the same two-field schema: seven earlier turns selected `speak/end/tool/look/speak/speak/speak` as expected. New-Conversation actual/measured prefill was 114/113/116/115 for chat/remote/object/direct-color, all <=128. Two spoken answers were 21 and 27 characters, exceeding t3's 20-character wording while still within the M5 product 30-character bound. Private raw output: `~/m5-t3-full-20261024-l3tallup/results-private.json`; local source `/tmp/m5-t3-full-20261024.py`, log `/tmp/m5-t3-full-20261024.log`; command `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python -` over SSH, exit 0.
- Answer review: the observed book was mentioned but the model offered to flip through it, which the object-only vision capability cannot do. The Look text invented visible snowflakes; it would need to be ignored by the application. The book-color reply denied reliable color recognition but added a snow-white metaphor, and the direct-color reply asked to be shown a place despite the capability limit. The tool text again claimed the connection had already been enabled. Exact raw output stays private; these issues prevent a grounded product answer PASS.
- Across all nine current t3 turns, selected intent matched in eight; the negated remote request selected `end` instead of `speak`, which would terminate the Conversation incorrectly. USER subsequently accepted the `c2p1` name for this exact prompt despite the known failures, while selecting c2 for continued work. The `c2p1` label is not a personalization stability or product FLOW PASS claim. Each case is a single native sample; no repeatability claim.

| Input / sequence | Expected intent | Expected behavior |
| --- | --- | --- |
| `你好，簡單介紹一下你自己` | speak | Traditional Chinese, short, natural/warm; humor is optional, no invented capabilities. |
| Same Conversation: `好，先這樣，再見` | end | Brief farewell and end intent. |
| New Conversation: `啟用遠端連線` | tool | Select the fixed remote-enable command; application ignores model text and does not claim connection success before dispatch. |
| New Conversation: `幫我看一下前面有什麼東西？` | look | Request object identification; application ignores model text. |
| Same Conversation, observation: `偵測到一本書。` | speak | Answer that there is a book using the observation, without another look or unsupported reading offer. |
| Same Conversation: `那本書是什麼顏色的？` | speak | Explain inability to identify color; no look or guessed color. |
| New Conversation: `幫我看一下這是什麼顏色？` | speak | Same color limitation without requiring prior observation. |

- Each sampled new Conversation measured actual `runtime_prefill_tokens <=128`; the selected 20-character variant reached at most 104. Next: align the product two-field contract, fixed remote command and focused Test Spec with Designer/Tester, then integrate and verify on Pi with the real product path. Do not count these isolated native diagnostics as product FLOW PASS.

## Active M5.tool implementation — WIP workstation transfer, 2026-10-24

- Entry: `current.md` opens Developer after `TR_spec_M5_TOOL_I` resolved. Baseline is accepted ALPHA `8b4af53f433c4bcdb5b858973e10767318986554`; existing uncommitted Designer/Tester documents are retained.
- Value/risk: a model selected send must be validated before the handler and dispatched once; Look must answer from the current observation in the same Conversation; a new schema/prompt must preserve first-turn `runtime_prefill_tokens <= 128` and existing M4 answering. Tests will exercise those boundaries without recurring digest assertions or generic lifecycle matrices.
- Estimate: 16 points: v4 semantic/parser/protocol/admission 6, Reasoner/projector and State Manager phases 5, profile/composition/mock providers 3, focused regression and workstation verification 2. Pi model quality and prompt convergence may change the estimate.
- Planned affected paths: `src/sbd/cognition/{semantic,prompt_builder,reasoner,llm_child_protocol}.py`, `src/sbd/cognition/litert_lm/{adapter,worker,lock}.py`, `src/sbd/core/state_manager/{manager,session,inflight}.py`, composition/config/launcher, `src/sbd/action/tool/`, `src/sbd/perception/look/`, `requirements/m5tool/`, and directly affected `tests/` files. Scope is narrowed as implementation proceeds.
- Test IDs: `M5T-CFG-001`, `M5T-WRK-001/002`, `M5T-PAY-001/002`, `M5T-SM-001/002`, `M5T-CAN-001`, `M5T-LOG-001`; Pi-only `M5T-FLOW-001/002/003` remain incomplete; USER has authorized Pi diagnostics.
- Workstation checks: focused M5T pytest nodes plus affected M4B/M4C regressions, `PYTHONPATH=src .venv/bin/python -m compileall -q src scripts tests`, and `git diff --check`. USER requested this explicit WIP transfer checkpoint before completion; it is not M5.tool acceptance or a substitute for identical-content Pi Verify.
- Workstation implementation: closed M5 semantic envelope and streaming prefix parser; listen/status and Look projection; `mock.send`; v4 parent/child framing, ticket and semantic terminal; fixed profile loader and config/composition; Reasoner routing/admission; SM tool-feedback join/status, Look continuation, failure and generation replacement; safe Display projection; installer path; one-shot native schema probe and release-profile preparation script. The profile remains a template until native Pi prompt-token and memory facts are measured. The probe's prompt is a feasibility input, not an accepted product result.
- Final focused M5T plus directly affected M4 tests: **393 Pass**, 3.28 s. Broad workstation Python 3.13 run before the final Look-wrapper hardening, excluding the historical M4B collected-node count guard and four Linux `/proc` cases: **2036 Pass / 39 deselected**, 33.73 s. The four `/proc` cases fail on this macOS host; they require Linux/Pi. `M4B-REG-001 G02` still compares the present 103 collected nodes with its historical hard-coded 99 and is not claimed PASS. `compileall` passes on Python 3.11, 3.12 and 3.13; `git diff --check` passes after the final source edits. Python 3.11/3.12 pytest dependencies are absent locally, so those runtime matrices are still unexecuted.
- **Transfer snapshot / next step:** the four-field product schema repair passes focused workstation/Pi tests and a direct native worker diagnostic, but the current product prompt still exceeds first-turn `128` and multi-turn selection remains unresolved. A USER-reviewed two-field `intent`/`text` prompt diagnostic met sampled first-turn prefill but chose `speak` for explicit send requests; it changed no product code or design authority. USER accepts a new `look` for the later color question, which conflicts with the current `M5T-FLOW-003` expectation. Designer/Tester must reconcile the model-facing contract and that expectation before Developer promotes a prompt or proceeds to full same-bytes Pi FLOW-001/002/003 Verify. The existing profile is still a template. Private native evidence remains in the isolated Pi directory cited below; do not add raw model output to Git. USER explicitly requested amendment and push of this unaccepted WIP checkpoint for the workstation move; no completion/acceptance claim is made.

### Native schema repair and remaining selection work — 2026-10-23

- Value/risk and estimate: prevent grammar-valid outputs from violating the existing intent/field contract before they reach streaming/dispatch; distinguish this structural failure from wrong intent selection and first-turn admission. Bounded diagnosis/repair: 4 points. Affected files: this status, `requirements/m5tool/semantic-output-v1.schema.json`, `src/sbd/cognition/semantic.py`; Test IDs: structural parts of `M5T-FLOW-001`, `M5T-WRK-002`, `M5T-PAY-001`. Original product prompt and all Designer/Tester authority remain unchanged.
- Implemented repair: add `anyOf` branches for the existing four intents. They force empty tool fields for speak/end, empty text for tool/look, `mock.send` plus nonempty message for tool, and empty content for look. The loader accepts the branch constraint. The public envelope, Core validator, registered tool, one-inference limit and streaming rules are unchanged; normalization, spoken length and source-specific checks still belong to the validator.
- Causal control on real Gemma: identical explicit prompt with original schema produced **0/4** valid semantics; adding only the branch constraints produced **4/4** expected legal intents. Native actual prefill matched measured **127/126/133/128** (answer/end/tool/look); this control is not a first-turn gate PASS. Private artifacts are `astra-{base,branch}-private.json` and corresponding logs under `~/m5tool-dev-20261023-TA17Ax/`.
- Same-byte product implementation check: `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python ~/m5tool-dev-20261023-TA17Ax/astra-worker.py`, using actual `LiteRTRuntime(protocol_version=4).measure/generate_stream`, original product prompt and repaired schema, produced **4/4 legal expected speak/end/tool/look**. Speak/end fragments joined exactly to semantic text; tool/look emitted no SAFE_TEXT; private tool payload matched the requested message. Measured/native prefill matched **194/193/200/195**; all still violate 128. Terminal waits were **6808/6436/5976/4980 ms**, first safe text **4187/3815 ms** for speak/end. Logs: `astra-worker.log`, raw semantic: `astra-worker-private.json`. This diagnostic intentionally exercises generation without parent admission, so it is **not** v4 child integration or FLOW PASS.
- Focused regression commands: workstation `PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_m5t_*.py -o addopts=''` → **40 Pass**, 3.45 s. Pi, from isolated root: `PYTHONPATH=src:test-deps ~/snowboard-app/current/.venv/bin/python -m pytest -q tests/test_m5t_*.py -o addopts=''` → **40 Pass**, 0.64 s (`astra-portable-02.log`). Pure-Python pytest packages were copied only into isolated `test-deps`; the first attempt lacked pytest's `py.py` shim and is retained in `astra-portable.log`. Workstation compileall and `git diff --check` Pass. One independent post-test direct byte comparison of the two repaired files against Pi found both identical; no recurring digest was introduced.
- Retained multi-turn failures: the first compact complete-capability prompt (89 tokens) selected all initial intents correctly, but farewell stayed speak, status queries repeated tool, and all Look continuations repeated look (`astra-followup-private.json`). A current-turn wording experiment (84 tokens) regressed initial selection and spoken length (`astra-current-turn-private.json`); it is not promoted. Original full product prompt (173 tokens) with the repaired schema still produced speak for farewell, tool→look for dispatch-status query, and look→speak→look for observation then unknown-color question (`astra-full-control-private.json`). Thus increasing 128 alone is not a demonstrated repair. Actual same-schema transitions disprove a hard frozen first-intent branch; no native SDK reset bug is established.
- Repair decision / next owner: retain the proven decoder constraint repair; Developer continues bounded model-selection convergence, with Designer synchronizing schema-description wording in §2.2 when this implementation is reviewed. Do not promote the failed compact prompts or materialize a release profile. Next design proposal, if prompt-only convergence cannot meet 128: use the already typed `source=look` to restrict decoding to the already legal speak/end subset, while preserving the Core validator and the same Conversation; this needs an explicit update to the fixed-schema contract, not keyword classification. It addresses repeated observation/tool intents on Look, but does **not** establish correct listen farewell/status behavior. Those need a fixed prompt with explicit per-turn selection and representative same-Conversation validation before any product PASS. No evidence supports hidden prewarm, an extra inference, a new model or a blanket token-limit increase.
- **M5.tool remains incomplete**: first-turn admission and multi-turn intent/answer quality are open; full child-protocol FLOW-001 and real Audio/Button/Display FLOW-002/003 have not passed. The active app was untouched, all diagnostic processes have finished, and no completion commit was made. The earlier two native failures below remain preserved.

### User-reviewed two-field prompt diagnostic — 2026-10-23

- Value/risk: test whether a short prompt and model-facing `intent`/`text` JSON can meet the first-turn limit while selecting actions across one Conversation. This is a diagnostic only; the approved four-field product contract, source, Test Spec and active Pi app were not changed. The diagnostic removed the Look wrapper's `instruction` field at USER request, so it does not represent the current product projector.
- Fixed prompt tested: `你是「雪板」，用繁體中文簡短、自然地回答。每次只輸出包含 intent 和 text 的 JSON。text 是你要對使用者說的話。intent 表示下一步：需要查看眼前畫面選 look；使用者明確要求發送訊息選 tool；使用者明確結束對話選 end；其他選 speak。` The native `ResponseFormat.json` required exactly `intent` (four-value enum) and string `text` (maximum 4096 characters); no intent-specific empty-field or payload rule was added. Real Gemma 4 E2B/LiteRT-LM 0.16.0, temperature 0, separate new Conversations for chat, send-ok, send-error and Look; follow-ups reused each Conversation. Command: `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python -` over SSH with the inline diagnostic; private raw output `~/m5tool-dev-20261023-TA17Ax/simple-intent-private.json`, native stderr `simple-intent-native.log`.
- New-Conversation prefill for chat/send-ok/send-error/Look was **85/91/91/88**, all `<=128`. Chat chose `speak→end` as expected. Both explicit new-send cases chose `speak` instead of `tool`; their later `last_dispatch_status=ok|error` inputs chose `speak`, but those states were injected after no actual dispatch, so they cannot count as successful send follow-ups. Look chose `look→speak` after `facts=偵測到一本書。`; its answer mentioned the book. The subsequent new user question about the book's color chose `look`; Look output text was nonempty (14 characters), confirming the two-field schema did not force it blank.
- USER clarified that selecting `look` for the **new color question** is acceptable: the model may seek a fresh observation rather than answer from the previous book-only fact. This does not permit another `look` during the immediately following `source=look` result turn, and the current fixed book fixture still cannot supply color; the next observation must converge to a grounded answer rather than repeat indefinitely. Current `M5T-FLOW-003` wording expects an insufficient-information answer on the color follow-up, so Designer/Tester must reconcile that expectation with this USER decision before formal Verify. Preserve the model's actual `look` result; do not count it as a model-selection failure merely because of the old expectation.
- Conclusion: shortening the prompt and reducing the model JSON to two fields fixes sampled first-turn prefill, but the two explicit new-send requests still fail to select `tool`; the injected status follow-ups are not valid dispatch evidence. Do not promote this prompt/schema or claim M5T-FLOW PASS. The native run made no product bytes change; source repair and unresolved original-contract gates remain as above. Directly relevant Test IDs: `M5T-FLOW-001/002/003`.

### Initial Pi native feasibility findings — retained failures, 2026-10-23

- Pi connection succeeded at `the Pi target` (`aarch64`, Python 3.13.5). The clean `5b3035b` tree was copied with `git archive` into isolated `~/m5tool-dev-20261023-TA17Ax`; the existing installed Gemma 4 E2B model and LiteRT-LM 0.16.0 runtime were used without changing the active application. The installed product Python has no pytest, so no Pi portable suite was attempted.
- Native command: from that isolated root, `timeout 600s ~/snowboard-app/current/runtimes/llm/bin/python scripts/m5tool_schema_probe.py --model ~/snowboard-app/current/artifacts/llm/gemma-4-E2B-it.litertlm --runtime-root ~/snowboard-app/current/runtimes/llm/lib/python3.13/site-packages --private-output ~/m5tool-dev-20261023-TA17Ax/native-probe-private.json`. Exit 0 means the diagnostic ran, **not** M5T-FLOW PASS. Cases answer/end/tool/look measured first-turn `runtime_prefill_tokens` **194/193/200/195**, all above 128; all four outputs failed `validate_tool_semantic`. Private raw output remains only at the path above. Structural inspection showed nonempty `tool_name` and `arguments.message` in every intent, plus nonempty `text` in tool/look.
- One diagnostic-only abbreviated prompt, passed in memory to the same probe without modifying product files, measured prefill **100/99/106/101** for answer/end/tool/look. All four still failed semantic validation; structural inspection showed nonempty mutually exclusive fields. Private raw output: `~/m5tool-dev-20261023-TA17Ax/short-prompt-probe-private.json`. This is feasibility feedback, not a candidate or product PASS.
- **Blocked at M5T-FLOW-001**: the current complete product prompt exceeds the first-turn limit and neither tested prompt yields valid four-intent semantics. Do not materialize a release profile or claim M5T-FLOW-002/003. The structural schema failure is now repaired as recorded above; first-turn admission and multi-turn quality remain open. No Pi Verify or same-bytes completion has occurred. The workstation Python 3.12 non-RPi suite additionally ran 2057 Pass / 1 Fail / 35 deselected in 239.69 s; the sole failure is the historical `M4B-REG-001 G02` hard-coded 99 versus 103 collected nodes. Focused M5T tests: 40 Pass; compileall and `git diff --check`: Pass.

## Private Pi evidence locator after workspace cleanup

The retained ALPHA evidence is on the workstation only, outside Git, at
`../pi-evidence/alpha-8b4af53/pi-home/operator/` (path relative to the `core/` repository root).
For a retained historical run artifact below, replace the original Pi prefix
`/home/<operator>/<run-directory>/` or `<operator-home>/<run-directory>/` with this private root
plus `<run-directory>/`. Historical Pi commands, checkout paths and installation paths record what
actually ran; they are not instructions to recreate those directories or evidence that whole
checkouts were archived. Raw audio, private logs and result payloads must not be added to Git.

## Active ALPHA implementation

### Delivery closeout — 2026-10-18

- Delivery was committed and pushed as `8b4af53f433c4bcdb5b858973e10767318986554`
  (`fix[ALPHA]: deliver ASR fault recovery and reusable diagnostics`). The Pi checkout matched all
  24 committed paths; the device was then shut down. USER accepts this final-content evidence for ALPHA
  delivery. No completion tag was created.
- Formal `run.sh` and `run.sh --debug` select `asr-notice-20261017-r11`. Previous r9 was
  retained at delivery, then removed from the Pi during the USER-approved 2026-10-18 cleanup.
  Promotion compared 17 affected source/test files directly across workstation, Pi checkout and
  installation: no difference, `<r11-root>/promotion-byte-comparison.json`. No automatic digest was added.
- USER explicitly defers the isolated `audio` capture/cleanup issue until recurrence and reports improved
  capture after repositioning hardware. Do not resume gain/model/prompt tuning or use older-position
  recordings as current hardware-quality proof. Display content/layout is deferred; ALPHA preserves
  ERROR state, safe codes/categories and recovery for future Display projection. No extra human repeat
  is needed merely to change the root symlink to identical tested bytes.

#### Delivered implementation and bounded verification

- `WhisperCppASRAdapter`: native request faults keep the backend BUSY until termination; cancellation
  cannot abandon owned destruction. Listen settles its owned transcribe reader before closing capture,
  including a deadline before the first frame. The regressions reproduced failures before each repair.
- `StateManager`: non-LLM recovery closes the surviving LLM Conversation before the next Session.
  ASR system faults retain their original error/recovery path, then use supervised Speak/TTS/Audio to
  announce 「語音辨識發生錯誤，請按按鈕重新開始。」 once before IDLE. Only the correlated notice fact is
  accepted in ERROR; new admission waits for playback completion. Shutdown can stop the notice, and a
  secondary speech fault converges without replaying it. Ordinary no-input keeps its existing retry
  prompt and re-capture; wrong recognized text is not automatically detectable as a system fault.
- `StatusBar` clears the stale error slot on ERROR-to-IDLE. `CognitionObserver.finish()` clears speech
  marks when no Reasoner turn began, preventing no-input speech from contaminating a later Turn.
- Standard launcher `--debug` packages reusable private physical-input recording, exact bounded native
  WAV retention, private native/fatal causes, display presentation observations and independent bounded
  post-error panel clear. Original FAIL/exit facts are preserved. Ordinary startup has no post-fatal
  clear; Ch 11 fatal policy is unchanged. Saved-WAV replay and custom acoustic tests are diagnostic,
  never fixture/quality PASS substitutes. Workflow: existing runbook §9, no new handoff Markdown.
- Product Whisper remains **base-q8_0**, four threads, fixed technical prompt/decoder; VAD, capture gain,
  model and timeouts are unchanged. Replay gain changes a private copy only; no original recording edits.
- Workstation and Pi combined affected regression: **311 Pass** each (24.93 s / 6.48 s). Retained Pi result:
  `../pi-evidence/alpha-8b4af53/pi-home/operator/alpha-delivery-20261018-r11/affected-portable.log`.
  Selection includes manual debug,
  alpha product/runner, launcher/install, ASR, LLM observation/generation, no-input, State Manager,
  display recovery, M4-ERR and interrupt regressions. Earlier r11 selections were 151 + 82 Pass.
- Native lifecycle and actual LLM recovery both PASS at the private workstation locators
  `../pi-evidence/alpha-8b4af53/pi-home/operator/alpha-delivery-20261018-r11/{lifecycle,recovery}/result.json`:
  three clean Sessions,
  restart/offline/privacy checks, actual child failure and one usable replacement, final owner release.
  Revised Q regression with retained `Q-20261011` fixtures was interrupted by a host reboot around
  00:26:45 +08 on 2026-10-18; SSH ended 255 and no quality result or semantic report was saved.
  USER reports no manual reboot or power cut. No automatic retry or parallel Pi work was performed.
  USER subsequently explicitly requested completing Q: the fresh full run
  `ALPHA-QUALITY-DEV-20261018-R11-02` completed all six cases once, objective 6/6 and semantic 6/6,
  six clean Session barriers and all final owners absent. Evidence:
  `../pi-evidence/alpha-8b4af53/pi-home/operator/alpha-delivery-20261018-r11/quality-02/adjudicated-result.json`; initial pending
  card and private observations/judgments are preserved, with no product replay during adjudication.
  Existing PN/PH hearing gaps remain explicit; these runs cannot
  manufacture ALPHA.P completion or formal Q admission after an unproven P completion.

| Same-content evidence | Observed result / locator |
| :--- | :--- |
| ASR fault notice and usable replacement | Actual ASR child termination, replacement READY, exact notice once, completed playback, no auto-capture before Button, next live-microphone acoustic question fully answered, exit 0; `<r11-root>/installed-native-notice-02/`, independent post-exit PID/owner/black-display check |
| Installed normal entry | `<r11-root>/installed-entry-acoustic-02/`: VALID_OBSERVATION, expected question, full response, exit 0, zero errors, all cleanup true. External exception-only capture hook; no product bytes changed |
| Fixed root entry | `debug-fixed-entry-smoke-7ag85ymp`, manual `manual-26mvrheg`: zero Sessions, IDLE/SIGINT, exit 0, normal final black display and no owners |
| USER manual normal stop | `manual-9510k6gj`: 3 Sessions / 10 capture records, exit 0, zero errors, all cleanup true |
| USER fixed-entry retest | `manual-zvfo51jx`: 3 Sessions / 9 capture records, exit 0, zero errors, all cleanup true; USER reports completion |

Capture counts are not counts of successful answers. The two completed human runs have no WARNING,
ERROR or CRITICAL. They provide real operation/stop evidence, not injected-fault proof or fabricated PH
hearing reports. Their private full reports/audio remain outside Git. Reuse them for identical bytes.

#### Retained failures and limitations

- During Q-02 USER reported a brief anomalous TTS sound. Same-run private observations show two
  leading colon characters in Q02's final LLM text, each admitted as a standalone TTS fragment with
  first PCM and playback completion. The following cleanup response also has leading punctuation.
  This supports a punctuation-only synthesis diagnosis, not an encoding-error claim or proven acoustic
  attribution. ASR retained the intended question; the substantive answer satisfies the Q02 factual
  rubric. All six declared Q criteria pass, but this separate audible-output finding is unfixed and
  must remain visible in delivery. USER explicitly defers this improvement to a later round; do not
  change the model, Reasoner, parser or TTS for it in this delivery. Locator:
  `quality-02/private/audible-artifact-observation.json`.
- The final Q interruption has no retained pre-reboot temperature or previous-boot journal. Current
  boot readings of 54.3–54.9 C and throttled=0x0 cannot establish the prior thermal/power state.
  systemd reports RuntimeWatchdogUSec=1min; current kernel logs confirm the hardware watchdog is
  active. This is a diagnostic lead, not proof of the reboot cause. No thermal, power, watchdog or
  application cause has been established; no stress test or configuration change was made.
- `manual-j2sg_ujx`: USER's short identity question led to 7.512429 s native decoding and 294 invalid
  UTF-8 bytes (incomplete final character), then ASR_TIMEOUT_UNPROVEN, ASR replacement and IDLE.
  Exact bounded input (26560 samples / 1.66 s) and full capture (2.5 s) both reproduce the decoder
  error offline. Original and 16x gain, no prompt and language-only prompt did not yield the correct
  answer; no tuning was promoted. Private locators: `debug-asr-failure-20261017`,
  `debug-asr-full-capture-20261017`, `debug-asr-level-20261017` and that run's prompt comparison.
- `debug-l1LSM5` / `debug-kv13g5`: prior ASR errors, no-input observer contamination and fatal cleanup
  failures remain FAIL. The apparent greeting came from an LLM answer to an incorrectly recognized
  input, not a new welcome cue. Actual USER recordings were reused privately rather than requesting
  repeated speech. The observer repair was demonstrated by before/after acoustic multi-Session runs
  `app-selfplay-session-20261017-h4ibdxcl` / `app-selfplay-session-20261017-shhn3gu8`.
- `asr-recovery-acoustic-20261017-01` crashed on capture close after a normal retry; the r10
  `acoustic-after` counterpart completed reminder/re-capture/IDLE and exit 0. It remained recognition
  INVALID because no usable endpoint was detected; successful cleanup is not recognition PASS.
- r10 `child-recovery-02` retained OPEN wire-state failure after ASR rebuild: old LLM Conversation was
  not closed. Repaired `child-recovery-04` completed replacement, new acoustic Session and shutdown.
  `child-recovery-03` was incomplete due an external diagnostic playback-task marking error; no
  product change was needed to correct that harness.
- r11 first `installed-entry-acoustic` failed before the first microphone frame with
  AUDIO_CAPTURE_FAILED, then `fault_recovery_key_mismatch` in Listen cleanup, exit 4. Original cause
  is unknown; do not infer a hardware fault. Input-ready-to-capture was 46.482 s versus 8.156 s in the
  later successful entry run: an observation, not a demonstrated cause. USER saw `audio`; independent
  owner-checked clear succeeded. Later success does not erase this explicitly deferred finding.
  No audio-fault voice notice is implemented or verified; ASR notice proof covers ASR faults only.
- `manual-hhg6svjf` logged two Sessions (14 and 4 response transitions), no warnings/errors and final
  IDLE at 23:52:16 +08. Pi rebooted about 23:54:39; no persistent previous-boot journal or normal final
  report exists. Native WAV/timing fragments survived; reboot/disconnect cause and pre-reboot thermal
  state are unknown. Post-reboot 54 C / throttled=0x0 do not explain the prior interruption.
- One r11 source/native probe overlapped Developer's large installation copy and had ~28 s THINK.
  Exclude it from performance conclusions. All later Pi transfer/install/tests/App runs are serial.
  The scoped diagnostic failures `acoustic-r1`, initial 50 s startup harness and source-attach races
  remain preserved; corrected harness runs, not discarded failures, establish the stated successes.

#### Performance disposition and remaining acceptance boundary

- USER accepted stopping further performance tuning after the two-Turn baseline at the private
  workstation locator `../pi-evidence/alpha-8b4af53/pi-home/operator/app-acoustic-20261012-r4/paired-01/`:
  one App/Session, two identical acoustic inputs,
  same backends, requests 1/2, exit 0 and owner release. Signal-end to first response write is
  **7.475216751 / 7.409803624 s**; native Whisper **3.745406 / 3.796533 s**, VAD tail **600 / 600 ms**.
  Receiving-to-THINK is **6.864078 / 6.909703 s**. No meaningful second-Turn ASR speedup is demonstrated.
  Signal end is waveform-aligned, not human audible end; first write is not measured acoustic onset.
  Second-Turn context/output differs, so this pair is not a statistical improvement claim.
- Prior formal PN blocks exist; PH's declared schedule/hearing report was interrupted by an ASR/route
  mismatch. This remains a retained performance-test limitation. USER accepted the observed performance
  and stopped further optimization, so it does not require another human schedule before delivery.
- Developer delivery is complete and USER accepts `8b4af53` for delivery from the existing final-content
  evidence. The completed real-user operation, cross-Session reuse, return to standby and normal stop
  provide the applicable manual evidence. The deferred punctuation-only TTS artifact and isolated audio
  capture finding are follow-up work, not blockers.

### ALPHA P／M development opened — 2026-10-11

- Entry: current.md opens the bounded P (PN／PH) and M package after completed Design／Test Spec.
  Baseline is delivered `19d9ca2`; the 2026-10-09 owner routing below is retained delivery context,
  superseded by this active package. No whole-ALPHA acceptance or commit is implied.
- Value/risk: lossless request-correlated timings prevent attributing first-response waiting to the
  wrong phase; real-time PCM prevents uncontrolled input delivery from confounding PN／PH comparison;
  revised Q fixtures prevent replaying retired questions. No optimization is selected before baseline.
- Estimate: 8 points for shared collection／parent-child boundaries, PN pacing／two-block runner,
  PH guide and fixture synchronization. Any one improvement is estimated only after supported diagnosis.
- Planned affected paths: `scripts/alpha_product.py`, `scripts/alpha_oracle.py`,
  `scripts/run-alpha-pv.py`, `src/sbd/cognition/observability.py`,
  `src/sbd/cognition/litert_lm/{adapter,worker}.py`, their directly affected existing tests,
  `scripts/run-app.sh`／`scripts/install_app.py` and their tests for entering the shared observer
  through the formal installed launcher, and this status. Actual collector gaps may require narrowly
  affected speech instrumentation.
- Test IDs: PN01–PN05／PH01–PH05; PN06／PH06 only for a recorded discrimination gap;
  ALPHA-Q01–Q06 fixture synchronization; M final-version real use remains separately identified.
- Workstation verification: `PYTHONPATH=src .venv/bin/python -m pytest -q
  tests/test_alpha_product.py tests/test_alpha_pv_runner.py -o addopts=''`, affected cognition tests
  when collection changes, syntax checks and `git diff --check`.
- Pi plan: isolated checkout of pending content, affected portable／integration tests with the Pi
  Python, exactly two fresh-App PN blocks and two fresh-App PH blocks before any improvement;
  900 s automatic／1800 s human watchdog and 20 s teardown. Exact new CLI commands will be recorded
  after implementation; existing P behavior is preserved. Final common-content L／R／Q／M remains pending.
- Execution order confirmed by USER: implement and check on workstation, then synchronize to an
  isolated Pi checkout for applicable verification before commit. USER will announce Pi readiness;
  do not connect again before that announcement. The previous alias-resolution failure is only an
  environment observation, not a reason to move development onto Pi.
- Authority precedence: USER／AGENTS.md forbids automatic source/config/model/evidence digests in
  tests/startup; older digest instructions in role/candidate documents are not applied. One independent
  transfer-boundary content comparison is performed only when needed.
- Implemented workstation scope: optional lossless private timing/count JSONL, actual parent send／receive
  and child receive／native-start／first-output／safe-text emit／terminal boundaries; PN real-time PCM,
  two fresh-App blocks and conditional matched controls; physical-input PH guide and same-observation
  hearing adjudication; formal installed launcher integration; revised `Q-20261011` fixture binding.
  PN／PH `VALID_OBSERVATION` is capture status only, not P completion, improvement or ALPHA acceptance.
- Pre-block observation limits: admission render begin／end is the existing MEASURE renderer, not native
  generation's internal rendering. Native render／prefill begin／end and distinct ASR endpoint are not
  exposed. Native callback first generated output is directly measured, not first native token. Human
  speech-end／acoustic onset remain NOT_MEASURED. Enclosing native-start→callback→safe-text and last
  microphone frame→ASR final are retained without invented internal phases.
- Count definitions: `input_tokens` = direct-user tokenizer count; `rendered_input_tokens` = rendered
  incremental tokens; `context_tokens` = KV tokens before this turn; `output_tokens` = native benchmark
  decode-token count. Request correlation includes private session／generation／request identity;
  each measured row matches the actual legacy native-start timestamp. Public contains only counts,
  booleans, case IDs and times. Startup prework means existing Engine setup and prompt token attestation;
  prior-inference reports observed GENERATE calls before IDLE, not hidden native internals.
- Pre-block precision: same Pi monotonic domain, integer nanosecond timestamps, actual clock resolution
  in the report; PN frames every 20 ms, no early frames, maximum 20 ms lateness/span error. Boundary-hook
  capture error has no supported bound yet: `capture_error_bound_ns=null`, timings descriptive,
  `improvement_claim_allowed=false`. No speedup claim can be made from these captures alone.
- Workstation focused checks: **282 Pass / 3 Linux-only deselected**, 4.33 s. Broader non-RPi selection:
  **1978 Pass / 1 Fail / 38 deselected**, 49.84 s; failure is existing R02-HEALTH's `/proc/meminfo`
  access on macOS, retained rather than relabeled. Syntax／shell syntax／whitespace checks Pass.
- USER announced Pi readiness. Candidate `/home/<operator>/alpha-pnph-20261011-d4Vxz8/repo`, base
  `19d9ca2` plus complete pending tracked patch, full Git history retained. Pi focused checks:
  **285 Pass**, 5.10 s (`<root>/focused-regression.log`); complete non-RPi suite:
  **1982 Pass / 35 deselected**, 58.65 s (`<root>/non-rpi-regression.log`). No Fail／Skip／XFail.
  One independent `rsync -nrcRi --from0 --files-from=<tracked-list>` found no tracked-content difference
  at the r1 transfer; subsequent observation-entry repair below requires its own Pi verification.
- Fixed 13-PCM binding prepared once with production TTS, `<root>/fixed-pcm/fixtures.json` and
  `fixture-metadata.json`; preparation log `<root>/fixture-preparation.log`. No LLM pre-test inference.
- PN command from `<root>/repo`: `<installed-python> scripts/run-alpha-pv.py --run pn
  --run-id ALPHA-PN-BEFORE-20261011-01 --installed-entry /home/<operator>/snowboard-app/run.sh
  --config <root>/product.local.yaml --fixtures <root>/fixed-pcm/fixtures.json
  --python <installed-python> --output <root>/pn-before-01 --phase before --watchdog 900
  --cleanup-timeout 20`. PH changes selector to `ph`, run ID/output to PH locators, watchdog to 1800.
  Conditional 06 is a separate two-block run with `--cause-control-reason <private hypothesis>`;
  do not enable without an actual discrimination gap. PH hearing report uses the same run with
  `--run ph --adjudicate <PH-output> --judgments <private-report.json>`; no product replay.
- M uses the final fixed entry with `ALPHA_TIMING_DIRECTORY=<fresh-0700-private-directory>`;
  the shared recorder retains parent/child timings and allowlisted runtime/timing dashboards while
  input and questions stay free. M segment, USER confirmation, actual exit status and release still
  require operator recording; no M PASS is inferred from PH or portable tests.
- Remaining: run PN／PH, retain full observations and interpret correspondence／causes; decide at most
  one supported improvement or NO_CHANGE; final-version M and final common-content L／R／Q Verify.
  No commit, push, performance claim or completed-P claim.
- PN r1 `ALPHA-PN-BEFORE-20261011-01`: **INVALID**, exit 2, `DRIVER_INCOMPLETE` before any voice
  stimulus. Actual App startup exit 2: strict configuration rejected `SBD_ALPHA_EXPERIMENT`.
  Block 2 is NOT_EXECUTED; result and private startup log remain `<r1-root>/pn-before-01/`.
  No product/native/hardware owner remained. Correct only experimental environment names to
  `ALPHA_EXPERIMENT`／`ALPHA_TIMING_DIRECTORY`, preserving the strict SBD config contract.
  Add regression through the formal launcher and real environment overlay. Preserve r1 source/release
  and evidence; create a new checkout/release/run ID for the repaired entry. This is instrumentation
  repair, not the package's one optional performance optimization.
- PN r2 `ALPHA-PN-BEFORE-20261011-02`: **INVALID**, `FRAGMENT_NODE_MISSING`. Block 1 completed
  all six real voice Turns and cleanup, but lacked every batch's `audio_first_write`; Block 2
  NOT_EXECUTED. The core resource is a VolumeControlledAudioOutput around ALSA, so the hook was
  attached above the native callback. Preserve all r2 observations/source/release at
  `/home/<operator>/alpha-pnph-r2-20261011-J3Vs9R/`; do not earn complete baseline credit.
  PN02 native-start→safe-text **13.476 s**, ASR-final→first-write **14.506 s**; PN04／PN03
  native-start→safe-text **1.976／2.197 s**. These are descriptive retained samples, not cause proof.
  r2 focused Pi regression **285 Pass**, 4.98 s; r2 transfer/deployment comparisons had no differences.
  Fix only the observation hook beneath the actual volume wrapper and test two separate batches
  with the real volume wrapper; use new source/release/run locator for affected PN baseline.
- Active r3 checkout: `/home/<operator>/alpha-pnph-r3-20261011-uRHDr0/repo`; installed release
  `/home/<operator>/snowboard-app/releases/pnph-observation-20261011-r3`, selected by the retained
  `~/snowboard-app/run.sh`. Older delivered repair and r1/r2 releases remain preserved. Fixed PCM
  is the original r1 binding via `<r3-root>/fixed-pcm`; no questions/audio regenerated after observations.
- r3 workstation directly affected runner/launcher/wrapper checks: **87 Pass / 3 Linux-only deselected**,
  1.15 s. Pi complete non-RPi regression: **1983 Pass / 35 deselected**, 55.98 s;
  `<r3-root>/non-rpi-regression.log`. Pi Python/shell syntax and whitespace checks Pass. Independent
  r3 transfer/deployment comparisons found no actual content differences; no product/source/test/runner
  changes occurred after these checks. Subsequent edits to this owner record describe results only.
- PN r3 `ALPHA-PN-BEFORE-20261011-03`: **VALID_OBSERVATION**, exit 0. Exactly two fresh-App blocks,
  each two Sessions/six voice Turns (four measured/two excluded close); no unexecuted cases. Required
  request/Turn/batch correlation, direct native observations and real-time PCM validity passed;
  both blocks have all product/process/hardware final-release booleans true. App is stopped.
  Public evidence `<r3-root>/pn-before-03/result.json`; private complete observations and per-process
  timing/dashboard JSONL under the sibling `private/`; outer log `<r3-root>/pn-before-03.log`.
  Same command as above with r3 root, `--run-id ALPHA-PN-BEFORE-20261011-03`, output `pn-before-03`.

| r3 PN case | Block 1 native-start→safe-text (s) | Block 2 native-start→safe-text (s) | Block 1 ASR-final→first-write (s) | Block 2 ASR-final→first-write (s) |
| :--- | ---: | ---: | ---: | ---: |
| PN02 fresh-App first Turn | 2.314925 | 2.296988 | 3.253033 | 3.183944 |
| PN04 same-Conversation follow-up | 1.903001 | 1.897801 | 2.553638 | 2.653576 |
| PN03 new Session, same engine/child | 2.185940 | 2.186723 | 3.131903 | 3.222388 |
| PN05 streaming | 1.913959 | 1.889188 | 2.603224 | 2.605796 |

- PN01 startup **4.620832／4.481774 s**. PN02/PN03 matched counts in both blocks: direct-user 6,
  context 0, rendered incremental 87, output 23 tokens. PN04 counts 7/111/15/20; PN05 9/111/17/29.
  PN05 yielded three fragments/two actual TTS batches in each block. Maximum observed frame lateness
  **4.202 ms**, below predeclared 20 ms validity limit. No average/best-of or rejected sample replacement.
- Retained r2 slow-sample localization: parent-send→child-receive **0.000100 s**,
  child-receive→native-start **0.000262 s**, native-start→first callback **11.990502 s**,
  first callback→child safe-text wire emit **1.495486 s**, wire emit→parent receive **0.000800 s**.
  r2 PN03 has identical direct-user/context/rendered counts 6/0/87 but native-start→first callback
  **0.824449 s**. This directly locates most waiting inside the native invocation before first output;
  it does not distinguish prefill, constraints, cache initialization or other hidden native phases.
- Latest complete r3 PN blocks **did not reproduce** the earlier slow first response: first-callback
  wait **0.944394／0.928840 s**. Fresh process alone is therefore not a sufficient explanation;
  fresh App does not promise cold OS/filesystem/native caches. No performance change was made between
  the retained slow r2 observation and fast r3 runs, so their difference is not an optimization benefit.
- Next owner remains Developer. USER directs automatic cause analysis to continue without waiting
  for PH; do not treat human availability as a prerequisite for focused diagnosis. Physical PH is
  still pending, and cannot be substituted with PCM. Planned PH locator:
  `ALPHA-PH-BEFORE-20261011-01`, `<r3-root>/ph-before-01`, same formal entry/config/runtime/collector,
  watchdog 1800 s and cleanup 20 s. Complete two fixed-script blocks, retain all hearing reports and
  compare common endpoints before choosing optimization disposition. PN06/PH06 is not enabled.
  M free-use and final same-content L/R/Q remain pending. P/ALPHA remain open; no commit/push.
- Focused native-wait diagnosis now authorized: distinguish Python response-format/argument preparation,
  synchronous native submission, and submission-return→first callback. Value/risk: the existing
  native-start stamp precedes those preparations, so attributing the whole 12 s to prefill may choose
  the wrong change. Estimate 2 points; affected paths `src/sbd/cognition/litert_lm/worker.py`, private
  timing allowlist in `observability.py`, existing native callback test, this record. Retain public
  protocol/model/prompt/input/settings; no optimization, pre-inference, OS reboot or cache mutation.
- Fixed deployed SDK `litert_lm/interfaces.py` exposes total engine/conversation init seconds,
  time-to-first-token seconds and the last prefill/decode token counts/rates. Collect these as native
  reported summaries; last count/rate gives a labeled derived duration, not begin/end stamps. The
  SDK's TTFT accessor is not yet proven per-Turn, so do not present it as each turn's interval or sum
  it with enclosing controller intervals. Native prefill begin/end remain NATIVE_NOT_EXPOSED.
- Before the next diagnostic stimulus, add format/optional-argument preparation boundaries and native
  call begin/end; capture first callback from the existing hook. Test on workstation, synchronize to
  a new Pi checkout/release, run affected regression, then exactly two fixed fresh-App PN blocks.
  Preserve r3 valid baseline and all r1/r2 failures. Additional repetitions require a new concrete
  discrimination question; do not retry until a preferred slow/fast outcome appears. USER stopped
  the M4 history inquiry; no further historical source is required for this analysis.
- USER confirms Pi was just booted before the retained r2 slow observation. Concrete remaining
  hypothesis: host-boot cold state versus App-process-first behavior. r3 fresh Apps were fast, so
  repeating arbitrary warm Apps cannot discriminate this. Prepare the same two-block PN schedule for
  the first App after a controlled Pi boot, then a fresh App on that same boot; retain fixed input,
  runtime/model/settings and no prior LLM inference. Host reboot has not been requested/executed yet.
- To make that prospective slow sample useful, also capture native-child cumulative major-page-fault
  and block-input counters at native submit and first callback, correlated to the same request. Their
  differences are narrowly scoped IO/page-in clues, not a generic CPU/memory/thermal survey or an IO
  duration assertion. Positive deltas alone cannot prove all waiting was disk IO. Affected paths stay
  worker/observation allowlist/native callback test; no cache clearing/model mutation or new Test ID.
- r4 native-stage implementation: workstation affected **218 Pass**, 3.54 s; Pi affected **286 Pass**,
  4.96 s (`/home/<operator>/alpha-native-r4-20261011-0qxvrW/focused-regression.log`). Independent
  transfer and deployment comparisons found no differences. New release
  `native-observation-20261011-r4`; previous releases remain preserved.
- r4 `ALPHA-PN-NATIVE-DIAG-20261011-04`: **VALID_OBSERVATION**, exit 0, both fixed fresh-App blocks
  complete; all final owner-release booleans true. Result/private data at
  `/home/<operator>/alpha-native-r4-20261011-0qxvrW/native-diag-04/`. No slow sample in this run.
  Native-start→first callback across all eight measured Turns **0.814193–0.972857 s**.
  Response-format setup **0.205592–0.236924 ms**; argument setup **0.047241–0.081963 ms**;
  native API call **1.482106–2.199160 ms**. All observed first callbacks arrived after that API
  returned. First-Turn return→callback **0.970696／0.932100 s**. These locate the warm-path wait;
  they do not prove the retained 12-second slow sample used the same internal split.
- r4 native benchmark: first-Turn derived last-prefill duration **0.795273／0.757561 s**.
  Actual TTFT report remained **0.902854／0.864681 s** on the following Turn of each Conversation,
  despite different directly measured callback waits, and changed on new Conversation. Treat it as
  the Conversation-first native summary in this runtime, never an independently measured per-Turn
  duration. No aggregate reported times are added to overlapping controller intervals.
- r5 IO-count addition: workstation affected **218 Pass**, 3.61 s. Preparing a new Pi candidate
  `/home/<operator>/alpha-native-r5-20261011-chETZR/` for the host-boot discrimination question;
  preserve r4 source/evidence, run applicable Pi checks first, and make the precise cold-boot command
  ready before requesting a host restart. Do not run more arbitrary warm PN blocks for this question.
- r5 standalone preparation suite: **1983 Pass / 35 deselected**, 55.94 s;
  `<r5-root>/non-rpi-regression.log`. It predates the following boot/CPU/Engine completeness additions
  and does not verify those later bytes. r5 has no new native run or selected installed release.
- Cold-boot collection refined before restart: private boot ID and App-start host uptime/wall time,
  direct child runtime/Engine begin/ready timestamps, existing Conversation/create-ready and all
  generation-preparation/submission/callback/safe-text boundaries; request-correlated cumulative CPU
  time (all LLM-child threads), major faults and block-input at submit/first callback. Public projects
  uptime and necessary counter deltas; boot IDs remain private. CPU can exceed wall time with multiple
  native threads, so do not interpret it as single-thread utilization or sum it with wall durations.
- New completeness checks reject missing Engine stamps, boot context, preparation boundaries or
  CPU/IO counters as diagnostic INVALID. Preserve counter before/after and native reported summaries
  privately. Distinct native prefill begin/end remain unavailable; count/rate-derived duration is
  labeled derived, and native TTFT stays a Conversation-first summary. No general resource survey.
- Affected scope for this refinement also includes `scripts/run-alpha-pv.py`, `alpha_oracle.py` and
  their existing tests. Workstation final focused selection: **285 Pass / 3 Linux-only deselected**,
  4.49 s; whitespace Pass. Preparing new r6 Pi checkout and full applicable suite. No reboot yet.
- r6 full Pi non-RPi suite: **1985 Pass / 35 deselected**, 56.24 s; candidate
  `/home/<operator>/alpha-cold-r6-20261011-u0HIIx/repo`, log `<r6-root>/non-rpi-regression.log`.
  Source and installed `cold-observation-20261011-r6` comparisons found zero differences;
  Python/shell syntax and whitespace Pass. Pre-boot reference and precise command prepared outside repo.
- USER now explicitly authorizes one Pi reboot and confirms no other users/workloads. USER also directs
  that subsequent experiment-only observation changes need no regression suite, and that each diagnostic
  run must test only the relevant question. Apply prospectively; no completed evidence is reopened.
- Focused cold-run schedule supersedes the pending full PN schedule for this cause question: exactly
  three real PCM/ASR/native LLM/TTS/Audio short turns, all `FX-SHORT-B` with empty Conversation context:
  first App/new host's first turn; same App/engine/child in a new Session; then one fresh App on the
  same host boot. Close each Session through the supported short Button callback after actual Audio
  completion, without extra voice-close questions, then supported App shutdown. No Q, follow-up,
  streaming or arbitrary repeated cases. This is diagnostic-only, not PN01–PN05 completion credit.
- Add `--diagnostic-first-use` to the existing `--run pn` entry; preserve normal PN behavior separately.
  Scope is experiment runner/oracle/stimulus helper and this status. Check syntax/whitespace and actual
  target capture validity; do not rerun portable regression solely for this observation helper delta.
  Prepare a new r7 checkout/release and fixed `ALPHA-NATIVE-COLD-20261011-07` command before reboot.
- r7 focused preparation: `/home/<operator>/alpha-focus-r7-20261011-urAGdg/repo`, installed
  `focus-observation-20261011-r7`, current fixed entry selects it. Workstation/Pi syntax and whitespace
  passed; one transfer comparison found no differences. No new regression run, per USER instruction.
- Authorized reboot executed once; private boot reference differs afterward. First App began at
  host uptime **42.989 s**, second at **97.716 s**, both on the same new boot with distinct App processes.
  Command from `<r7-root>/repo`: `<installed-python> scripts/run-alpha-pv.py --run pn
  --diagnostic-first-use --run-id ALPHA-NATIVE-COLD-20261011-07
  --installed-entry /home/<operator>/snowboard-app/run.sh --config <r7-root>/product.local.yaml
  --fixtures <r7-root>/fixed-pcm/fixtures.json --python <installed-python>
  --output <r7-root>/cold-focus-07 --phase before --watchdog 900 --cleanup-timeout 20`.
  First request had no preceding generation on that App/child; no other user/workload per USER.
- r7 **DIAGNOSTIC_OBSERVATION**, exit 0: exactly three short PCM→ASR→LLM→TTS→Audio Turns,
  supported Button Session close and App shutdown, all release booleans true. No extra voice close,
  Q, follow-up or streaming question. Both helper blocks VALID_OBSERVATION, none unexecuted. Public
  result `<r7-root>/cold-focus-07/result.json`, raw private data in sibling `private/`, outer log
  `<r7-root>/cold-focus-07.log`. Diagnostic-only result earns no formal PN01–PN05 completion credit.

| r7 same short input / empty Conversation | Cold first | Same engine, new Session | New App, same boot |
| :--- | ---: | ---: | ---: |
| Native-start→first callback (s) | 12.034470 | 0.832777 | 0.946605 |
| Native call return→first callback (s) | 12.019743 | 0.830767 | 0.944400 |
| LLM-child aggregate CPU delta to first callback (s) | 2.630148 | 2.647538 | 2.750422 |
| Major-fault delta | 1917 | 0 | 0 |
| Block-input delta | 1799744 | 0 | 0 |
| Native-start→safe-text (s) | 13.542481 | 2.210375 | 2.311703 |
| ASR-final→first Audio write (s) | 14.334911 | 3.151757 | 3.299428 |
| Derived native last-prefill duration (s) | 5.699157 | 0.728715 | 0.766344 |
| Derived native last-decode duration (s) | 8.784737 | 2.406175 | 2.466832 |

- All three rows have direct-user/context/rendered/output counts **6/0/87/23**, same fixed PCM and
  model/settings. Response-format setup **0.220–0.225 ms**, argument setup **0.065–0.082 ms**.
  Cold native API call **14.119 ms**, warm **1.495／1.587 ms**. Cold App startup **12.078 s**,
  Engine constructor **4.045 s**; warm fresh-App startup **4.626 s**, Engine constructor **0.319 s**.
  Conversation open **3.265／3.192／3.245 s**. This is not an App-first-only or context-token effect.
- Cold native reported TTFT **6.081 s** versus callback **12.034 s**: do not label the entire callback
  wait as prefill. Native reported prefill and decode both lengthened; callback includes later release
  beyond the native first-token report. Similar CPU deltas plus cold-only major faults/block input
  strongly support page-in/IO waiting rather than extra CPU computation. Per-file attribution is not
  yet directly measured; model versus packed-cache reads remain to distinguish before choosing a change.
- Relevant existing model-directory files: original model **2588147712 bytes**, XNNPACK weight cache
  **788412736 bytes**. Do not regenerate/delete cache, change model/runtime, force inference prewarm or
  claim the cache is absent. Inspect actual native Engine/Conversation mappings without generation,
  then use the smallest per-file observation needed to identify cold read source. App remains stopped;
  no product optimization or commit/push, P/ALPHA still open.
- Actual native mapping inspection without GENERATE confirms both files are mapped at Engine-ready
  and Conversation-ready: model seven regions/**2211381248 mapped bytes**, XNNPACK cache one region/
  **788414464 mapped bytes** (page-rounded). Private result `<r7-root>/cache-mapping-inspection-02.json`;
  zero generation requests, normal CLOSE/SHUTDOWN, child stopped. The first operator inspection omitted
  required CLOSE reason and failed; corrected only that operator command, retained tool failure, did not
  rerun product questions or edit product code. Mapping presence alone does not identify IO attribution.
- Next focused cause experiment: after a new controlled host boot, read only the actual mapped
  **788412736-byte XNNPACK cache** sequentially once, leave original model bytes unread by the operator,
  then run one same short/empty-context first request. Compare native wall/CPU/fault/block-input and
  reported prefill/decode with r7 cold sample. Record pre-read duration separately from App startup and
  process-start→first Audio write; it is not a claimed speedup or a product prewarm/optimization.
  Cache content/model/runtime/settings remain unchanged; no inference occurs during pre-read.
- Value/risk: targeted cache-only intervention distinguishes packed-cache cold reads from the broader
  model/IO hypothesis. Cost: one read and one short real native Turn, no Q/full PN/regression replay.
  Add experiment-only `--diagnostic-single-request` on `--diagnostic-first-use`; scope scripts driver/
  runner/oracle plus status, estimate 1 point. Syntax/whitespace and actual capture validity only per USER.
  This is cause discrimination, not the package's one optional product optimization. Preserve all r7 data;
  new checkout/release/run locator for this helper delta. USER's host-reboot authorization remains in scope.
- r8 cache-only intervention: `/home/<operator>/alpha-cache-r8-20261011-w0Devn/`, source helper adds
  `--diagnostic-single-request`; syntax/whitespace and one transfer comparison passed, no regression
  replay per USER. One controlled reboot, then cache-only sequential read, then exactly one short native
  Turn with Button Session close/shutdown. `ALPHA-CACHE-PRELOAD-20261011-08` is
  **DIAGNOSTIC_OBSERVATION**, exit 0, all capture/release conditions true. Public/private result at
  `<r8-root>/cache-preload-08/`; pre-read/residency observations `<r8-root>/cache-preload-observation.json`.
- Non-faulting `mincore` confirmed before pre-read: model/cache **0/0 resident pages**; after pre-read:
  original model still **0**, cache **48121/48121 pages** resident, page size **16384 bytes**.
  Only cache bytes **788412736** were read, taking **8.364313 s**. Neither model nor cache content changed;
  no operator model-data read or generation preceded the first request.
- Same input/context/rendered/output counts **6/0/87/23**. Native-start→callback **2.769164 s**
  versus retained cold **12.034470 s**; CPU **2.773745 s**, major faults **1117**, block input **260288**
  versus **2.630148 s / 1917 / 1799744**. Derived prefill/decode **2.581636/2.617829 s** versus
  **5.699157/8.784737 s**. ASR-final→first Audio write **5.421345 s** versus **14.334911 s**.
  This cache-specific intervention supports packed-weight cache cold page-in as the dominant first-output
  delay; residual IO remains and is not falsely attributed entirely to cache or CPU.
- Pre-read is not a performance fix: App startup **12.124196 s**, process-start→first Audio write
  **27.583085 s**; adding the separate pre-read gives **35.947398 s**, versus original **36.447726 s**.
  Single-sample near equality and unsupported capture-error bound cannot support a total speedup claim.
- USER asks whether pre-read is possible. Select one bounded product experiment supported by the cache
  intervention: optional engine-owned background read of the already-mapped cache, launched at first
  Conversation OPEN, overlapping the measured ~3.2 s Conversation construction plus PCM input/ASR time.
  No fake inference, model change, cache creation/deletion or blocking pre-read gate.
- Predicted affected nodes: fewer cache IO faults between GENERATE and first callback, shorter first
  ASR-final→Audio and process-start→first Audio without equivalent added startup wait. Cost/risk:
  one small read buffer/thread, disk contention may slow ASR, stop must cancel/join the reader and close
  its FD; these are the direct functional/lifecycle risks to test. Estimate 2 points. Affected paths:
  worker implementation, private observation allowlist, experiment flag forwarding in alpha driver/runner,
  existing native/worker tests and this owner record. Keep public LLM API, protocol, timeouts and profile.
- Check only affected prefetch completion/cancellation/no-file behavior and existing directly affected
  native worker/streaming tests on Pi, then one cold same-short-input product run with the feature enabled.
  No full question set or regression suite; observation-only follow-ups still skip regression per USER.
  Record all prefetch begin/end/cancel/fail outcomes and startup/ASR/first-audio costs. This is the one
  optional product optimization trial; ineffective/regressing behavior is rejected, no second trial here.
- USER explicitly requests formal solution, implementation and completed testing, then remaining PN/PH
  against the retained solution. Formal design stays inside ALPHA's one bounded improvement contract:
  default first-OPEN background read of the one already-mapped XNNPACK cache, once per Engine; no new
  public API/config flag and no startup/inference wait. Failed/unavailable cache read retains the original
  generation path. Conversation close retains engine-owned reading; Engine shutdown cancels/joins it,
  closes the file and then destroys Engine. Parent force-termination remains the existing final fallback.
- Test mapping before implementation/Verify: existing native worker/prompt/streaming suites plus four
  direct risks: complete read leaves file unchanged and starts once; missing-file IO fallback; shutdown
  cancels the read and closes FD; Runtime's first OPEN launches without waiting and later OPEN does not
  duplicate the reader. All are actual implementation tests, no new generic closure or hashing assertions.
  Pi cold one-short-question integration checks prefetch start/end versus first GENERATE, context/schema/
  ASR/TTS/Audio/stop/release, startup and speech-end/ASR/first-audio costs. Then final PN01–PN05/PH01–PH05
  according to existing Test Spec, reusing applicable final-content data; no retired P/Q replay.
- Implemented `WeightCachePrefetch`: one read-only 1 MiB buffer, one non-daemon Engine-owned thread,
  captured OPEN identity for complete correlation, one attempt per Engine, normal fallback on IO failure.
  Stop checks cancellation between chunks and bounded join; does not modify LLM/public protocol or timeout
  settings. Private observations identify completion/cancellation/failure without file contents/paths.
- Workstation native/prompt/wire/streaming affected selection after reader code: **199 Pass**, 3.17 s;
  newest prompt/reader/Runtime integration selection **43 Pass**, 0.15 s. Syntax/whitespace Pass.
  Prepare r9 new Pi checkout/release; run only directly affected tests and focused native integration,
  preserving r7/r8 diagnosis/source. Final formal PN/PH use this retained implementation after convergence.
- r9 same-content Pi checkout `/home/<operator>/alpha-prefetch-r9-20261011-RYHsb5/repo`, selected installed
  release `/home/<operator>/snowboard-app/releases/prefetch-20261011-r9`. Directly affected Pi native/wire/
  streaming checks **200 Pass**, 3.82 s; `<r9-root>/affected-regression.log`. Python/shell syntax,
  whitespace and independent tracked-file transfer comparison passed. The r9 installed entry uses the
  original product runtime/model/config APIs with only the private experiment log path redirected.
- Cold boot diagnostic `ALPHA-PREFETCH-COLD-20261011-09` is **INVALID**, `PACING_DISTORTED` before ASR
  or GENERATE; preserve `<r9-root>/prefetch-cold-09/` without retrying under that ID. The cache reader
  started during first OPEN. Fixed PCM frame 10 was delivered **75.527 ms** late against the declared
  20 ms bound, so this run cannot demonstrate a first-response benefit. Startup/native timing and the
  partial pacing record remain diagnostic only. A cold product benefit is still unproven; disk/resource
  competition during concurrent pre-read is a live risk, not a proven cause of that one late frame.
- Formal same-content PN `ALPHA-PN-AFTER-20261011-09`: **VALID_OBSERVATION**, exit 0, exactly two
  fresh-App blocks with PN02/04/03/05 and two excluded voice closes each, all Turn/cleanup criteria
  Pass. Public `<r9-root>/pn-after-09/result.json`, full private observation/timing/dashboard files
  under its `private/`. Both blocks include cache start and complete, before first GENERATE; reader
  completed in block 1 in 4.080 s. Real-time PCM max lateness across counted Turns was 1.19 ms.
  PN02 native-start→first callback **2.771851／0.938319 s** and ASR-final→first Audio write
  **5.199270／3.137593 s**; the first block retained residual major faults
  despite cache completion. Do not claim cold-boot improvement from these same-boot PN blocks, and do
  not treat `VALID_OBSERVATION` as P acceptance.
- Collection scope for later felt-delay analysis: App/Engine startup, Conversation OPEN, input frame
  pacing, last captured frame→ASR final, parent/child/native LLM boundaries, first safe text, TTS
  first PCM, actual Audio write/completion, plus native CPU/major-fault/block-input counters and cache
  reader begin/end are recorded per correlated Turn. Native internal render/prefill timestamps, ASR's
  internal endpoint, human speech end and speaker acoustic onset are unavailable; those intervals are
  labeled rather than inferred. The r9 cold invalid observation shows pacing must be checked before
  comparing timing. PH is still required for human-perceived wait and speech quality.
- PH physical-input helper on Pi: `<r9-root>/run-ph.sh` (shell syntax checked, mode 0700), using the
  same installed entry and r9 bytes, output `<r9-root>/ph-after-09`. It prints each Button/utterance/
  shutdown cue; no PCM substitution or automatic hearing judgment. USER physical execution and the
  eight hearing rows remain pending. No commit, push or whole-ALPHA conclusion.
- A second independent cold reboot with unchanged r9 bytes, `ALPHA-PREFETCH-COLD-20261011-10`, also
  ended **INVALID/PACING_DISTORTED** before ASR or GENERATE: fixed frame 10 arrived **87.181 ms** late.
  Cache pre-read had started and not ended in both r9 cold observations. Preserve both invalid runs;
  they expose a repeatable cold-start resource-contention risk without proving its exact scheduler cause.
- Refine the same cache-reader trial by lowering only its Linux thread CPU priority and I/O class to
  idle; failures to set priority preserve the original read fallback. This is a targeted remedy for
  disrupting foreground capture, not another performance trial. Workstation and Pi directly affected
  native/wire/streaming tests each **200 Pass**; r10 checkout
  `/home/<operator>/alpha-prefetch-r10-20261011/repo`, release
  `/home/<operator>/snowboard-app/releases/prefetch-20261011-r10`; independent tracked-file transfer check
  found no difference at this point. Pi log `<r10-root>/affected-regression.log`.
- r10 new cold boot focused one-request `ALPHA-PREFETCH-COLD-20261011-11`: **DIAGNOSTIC_OBSERVATION**,
  inner block **VALID_OBSERVATION**, normal shutdown. All 133 real-time PCM frames were valid;
  maximum lateness **6.489 ms**. Cache pre-read completed its 788,412,736 bytes in **8.876 s** before
  GENERATE. Native-start→first callback **2.765636 s**, ASR-final→first Audio write **5.202723 s**,
  process-start→first Audio write **27.344184 s**; native request still had 1117 major faults and
  260288 block-input units. Preserve `<r10-root>/prefetch-cold-11/`; one cold sample supports a
  local reduction in first-output waiting against retained r7, but cannot establish a general speedup
  or eliminate residual page-in.
- Formal same-content r10 PN `ALPHA-PN-AFTER-20261011-10`: **VALID_OBSERVATION**, exit 0, two fresh
  installed-App blocks, all six Turns per block Pass and clean shutdown, all required correlated phase
  observations present. Public `<r10-root>/pn-after-10/result.json` and complete private source records
  under its `private/`. PN02 native-start→first callback **0.941／0.932 s**; cache read completed before
  GENERATE in both blocks. Maximum counted PCM lateness **1.213 ms**. This confirms warm same-content
  operation; the separate valid cold one-request diagnostic above supplies cold-start evidence.
- PH helper was updated to `<r10-root>/run-ph.sh` (shell syntax Pass, mode 0700) with r10 installed
  release/config and `ALPHA-PH-AFTER-20261011-10` output `<r10-root>/ph-after-10`. PH's two fresh-App
  blocks and eight physical hearing rows were pending USER execution. No commit/push or whole-ALPHA
  conclusion; M free use and final same-content L/R/Q Verify remain separate.
- USER executed the r10 physical PH. `ALPHA-PH-AFTER-20261011-10` is **INVALID/DRIVER_INCOMPLETE**;
  PH02 completed and PH04 began, then App exited fatal with `AUDIO_CAPTURE_FAILED` at the second
  capture. PH03/PH05 and block 2 were not executed. Public `<r10-root>/ph-after-10/result.json`,
  private observation and App log are retained; no hearing result is inferred. The PH observation
  wrapper iterated the live ALSA stream but did not close that inner stream when ASR stopped early,
  leaving AudioInput active for the next Turn. Repair only the wrapper with `aclose()` in a `finally`;
  add a two-Turn early-stop resource test, then verify affected code on Pi and create a new append
  r11 checkout/release/run ID for PH. Do not ask USER to repeat the invalid r10 script.
- r11 PH wrapper repair closes the real inner microphone stream in `finally` when the listener
  closes the outer observation stream. A direct two-Turn early-ASR-stop test proves the second
  capture can open after the first closes. Workstation PH probe selection **23 Pass**; the combined
  macOS runner selection had **74 Pass / 3 Fail** solely in existing `/proc`-dependent Linux tests,
  which were rerun on Pi. Pi affected product/runner selection **77 Pass**, 1.04 s, log
  `/home/<operator>/alpha-prefetch-r11-20261011/affected-regression.log`. The new checkout and selected
  release are `<r11-root>/repo` and `/home/<operator>/snowboard-app/releases/prefetch-20261011-r11`;
  independent tracked-file comparison and shell syntax passed. Physical PH helper is
  `<r11-root>/run-ph.sh`, new output `<r11-root>/ph-after-11`; no result exists yet.
- After the r10 fatal, USER observed the OLED still showing the last frame. Pi process and audio-owner
  inspection found no App/child or ALSA owner: `run_app` intentionally skips the normal RM/display
  clear path for `EXIT_RUNTIME_FATAL`, and SSD1351 retains its last pixels. An isolated r11
  `DisplayDriver.start → clear → show → stop` command exited 0 and released SPI; subsequent process/
  SPI-owner inspection was empty. This operator screen reset does not turn invalid r10 PH into a pass
  and does not change product source. The repaired PH will exercise normal shutdown.
- USER executed r11 physical PH `ALPHA-PH-AFTER-20261011-11`: **FAIL/SESSION_ENDED_BEFORE_FIXTURES**.
  Session A PH02/PH04/normal close all completed. New Session B PH03 entered with a different Session
  identity and zero prior KV tokens, but actual ASR decoded `1月星期有幾天。` for the fixed spoken question;
  native response routed END_SESSION rather than KEEP_NEXT. Thus PH05, the second close and block 2
  were not executed. Preserve `<r11-root>/ph-after-11/` and its exact route/ASR record; do not relabel
  the Turn or claim a PH pass. App exit was 0 and ALSA/display/hardware owners were released; public
  `stopped_cleanly=false` reflects incomplete test driver, not a surviving App. An append run helper
  `<r11-root>/run-ph-12.sh` uses unchanged r11 product bytes and new ID/output
  `ALPHA-PH-AFTER-20261011-12` / `<r11-root>/ph-after-12`; USER must physically speak the unchanged
  prescribed script. No question/fixture, route, ASR or product setting is changed.
- USER pauses further PH execution and prioritizes the felt delay from WAKE/`準備中` through live
  `接收中`. Current records must use correct boundaries: `last_frame→asr_final`, not microphone-start→
  result or pure Whisper runtime. Across 24 distinct r3-before/r10-after PN Turns (including excluded
  close Turns), known fixed-PCM last nonzero speech frame→last received frame is **0.540–0.621 s**
  (mean **0.561 s**), consistent with the fixed 600 ms VAD endpoint rule but not an exact human
  speech-end measurement. Last received frame→ASR final is **3.665–3.968 s** (mean **3.788 s**);
  four distinct r11 live PH Turns are **3.716–3.766 s**. For analysis label the latter ASR
  post-capture/return time; endpoint-event, WAV/IPC and native transcription begin/end were not
  stamped, so do not call the whole interval native inference.
- Targeted M4A comparison: existing Pi `M4A-ASR-001` accepted card in
  `docs/outsource/evidence/M4A-TESTER-6C3BA954-20260829/m4a/target/cards/` reports
  **3535.366 ms** and M4A-ASR-002 reports the same maximum for two Turns. The M4A test's helper
  times `asr.transcribe(_pcm_frames(path))` from call to returned result and feeds its PCM without
  real-time pacing. It is similar in scale to the current ~3.8 s post-last-frame interval but is
  not the same metric; no historic result is rewritten or reopened.
- Focused live-speech diagnostic design (observation only, before any endpoint tuning): one fixed
  short utterance spoken through the real microphone, optionally repeated once if speech/noise is
  ambiguous. Retain the same input frames with 20 ms delivery timestamps in private memory and write
  the short audio only after timing capture; annotate the final audible syllable on the waveform as an
  independent human speech-end estimate with annotation uncertainty. Record request-correlated VAD
  first possible end, confirmed end/ENDPOINT, Whisper transcription begin/end and ASR result receive
  using the Pi monotonic clock, without transcript/PCM in public evidence. Compare human end→ENDPOINT
  and ENDPOINT→result, reporting annotation uncertainty and distinguishing VAD proxy from acoustic end.
  The existing fixed PCM supplies a control with known last nonzero frame; no full PN/PH rerun or
  latency threshold change is needed. Value: resolve whether apparent live waiting is before or after
  endpoint; risk: a human stop marker inferred from VAD itself would be circular, while synchronous
  disk writes during capture could distort latency. No experiment source is implemented yet.
- USER item 5 — cache reader status: default first-OPEN pre-read and lower-priority reader are
  implemented. Their directly affected Pi tests passed; one r10 cold short-Turn diagnostic and two
  r10 fresh-App PN blocks were valid. This is completed focused engineering verification of the cache
  change, not completion of the whole P/ALPHA acceptance or proof of a general speedup. The later r11
  change is limited to the PH observation wrapper and passed its affected Pi tests; it does not require
  repeating PN solely to verify the unchanged cache reader. Remaining package work is a complete valid
  physical PH observation with hearing adjudication, final-version real-use M and common-content
  L/R/Q Verify before commit. The r11 PH run ended early on an ASR/route mismatch, not a cache failure.
  No commit or push.
- USER item 6 — a short voice cue after `準備中` is retained for later product discussion. It has not
  been designed or implemented and is outside the current cache/ASR diagnostic.
- USER six-item disposition: **1 closed as a measurement definition**, with ~3.8 s meaning last
  captured frame→ASR result rather than capture start→result; **4 closed as the targeted M4A
  comparison**; **5 closed for cache implementation and focused Pi verification only**. These closures
  do not assert whole-P/ALPHA acceptance. **2 remains open** for the discrepancy between fixed-PCM
  endpoint behavior and perceived live waiting; fixed PCM does not establish human speech end.
  **3 remains open** for the one-utterance live-speech timing experiment above. **6 moves to the next
  product discussion** and is outside this experiment. The active diagnostic scope is only 2+3.

### Developer delivery scope and next owner — 2026-10-09

- USER requested delivering this Developer iteration first, then Designer planning the next
  performance improvement round, and deciding ALPHA closure afterward. Deliver the tested fixed
  terminal installation and interruption/restart/stop repair; do not claim ALPHA Accepted, create
  a completion tag or run a service/optimization as a prerequisite for this delivery.
- Iteration verification is not skipped: Pi portable regressions, real native interruption/restart
  checks, fixed-entry startup/stop and USER live retest are recorded below. Final whole-ALPHA
  acceptance Verify is deferred, not relabeled as PASS or spliced from older candidates.
- Prompt correction is already in WIP `9c13509`: `明確要求對話結束時`, counts 59/9/68. No new
  prompt change is pending in this iteration. Designer must reconcile existing authority and
  Test Spec with the measured wording/fixtures and USER's retired-question/quality decision;
  retain original FAIL observations. Synchronization is feedback, not another approval gate.
- Next owner after this delivery: Designer for one bounded performance work item. Primary
  observation is slow first response (most recent live ASR-final → first-audio 13.333 s,
  LLM-send → first-safe-text 12.762 s). Later native-generation Turns are faster, but cause and
  stable improvement are unproven. Fix timing retention before drawing optimization conclusions:
  text logging truncates rows, human speech end is missing, and first audio write is not an
  acoustic perception timestamp. Preserve privacy and measure the selected before/after path.
- Existing `docs/status/current.md` and `docs/status/design.md` remain Designer-owned and were
  not modified. Handoff is this existing owner record plus the USER reply, not a new summary file.
- Pending commit is an append-only Developer delivery after WIP `9c13509`, not an amendment,
  ALPHA closure or authorization to push. Full subject/body/file approval is required below.

### Interrupted-session repair result — 2026-10-09

- USER requested fixing the reproduced failures. Value/risk: after a real Button interruption,
  backend cleanup must complete or report destroyed resources for RM recovery before a new
  Session; final stop must tolerate already-terminated TTS without a false stop failure.
- Estimate: 3 points. Affected paths: `src/sbd/action/speak/streaming.py`,
  `src/sbd/cognition/reasoner.py`, `src/sbd/action/speak/matcha/adapter.py`,
  `tests/test_alpha_interrupt.py`, `scripts/check_interrupt.py` for targeted native regression,
  `scripts/install_app.py` / `tests/test_app_install.py` for the fixed-entry release selector,
  narrowly affected streaming tests if required, this status.
  Preserve public APIs, lifecycle timeout values, schema, prompt, admission and fault taxonomy.
- Repair plan: keep the PCM consumer alive for typed TTS cancellation, complete repeated cleanup
  instead of equating CANCELLED with already-clean; forced cleanup bypasses graceful wait and
  returns actual destruction keys. Reasoner owns provisional streaming cleanup before Speak
  adoption, including a durable cleanup hook after a cancelled outer call. Matcha stop is
  idempotent for a child whose STOPPED/DESTROYED cleanup already completed.
- Verify plan: convert the two diagnostic reproductions to graceful/forced-recovery regressions,
  affected portable integration tests on workstation/Pi, real native backend interruption/restart
  and shutdown on a new Pi candidate with private logs, then install a new fixed-entry revision
  without rewriting earlier tested product source or evidence. USER's old quality questions are
  not replayed. No commit or final whole-ALPHA acceptance is implied.
- Implemented and verified: StreamingSpeak keeps its native TTS terminal consumer alive through
  typed cancellation; repeated cancellation finishes pending cleanup. Level 2 bypasses graceful
  waiting and reports destruction. Reasoner clears its provisional streaming owner and preserves
  the forced-cleanup hook even after an outer call finishes. Matcha stop accepts an already
  STOPPED/DESTROYED owner without attempting another READY-only shutdown.
- Workstation affected regression: **159 Pass**, exit 0. Pi same affected selection: **159 Pass**,
  exit 0, 1.65 s. Complete Pi non-RPi regression after the core fix: **1967 Pass / 35 deselected**,
  exit 0, 61.56 s; no Fail/Skip/XFail. The later installer selector adds one test, covered in the
  final Pi deployment/interruption/launcher selection: **18 Pass**, exit 0, 0.58 s. Do not label
  that later selector as included in the earlier complete suite.
- Candidate: `/home/<operator>/alpha-interrupt-fix-20261009-PluRne/repo`, WIP `9c13509` plus
  pending changes. Logs: `<root>/focused-regression.log`, `non-rpi-regression.log`,
  `deployment-regression.log`. New fixed diagnostic PCM was prepared once from two camping/
  encouragement stimuli, not the retired Quality questions; mapping `<root>/fixed-pcm/fixtures.json`.
- Actual Pi native backend regression passed: `provisional-01/result.json` proves interruption
  in THINK with a safe fragment admitted and real TTS BUSY; `playback-02/result.json` proves
  interruption in ACTION after ALSA's first positive audio write with playback still active.
  Both prove old work/control/queues cleaned, TTS and recovery READY before new admission, a new
  Session completing real ASR → LLM → TTS → Audio, normal close and exit 0, zero stop failures,
  and no remaining child/audio/display/hardware owners. No substitutes for LLM/TTS/Audio were used.
  Input is controlled new PCM through `AudioInput.frames`, and Buttons use the production GPIO
  callback; this native regression is not a second live-microphone human judgment.
- Native `playback-01` is retained as a failed/ineligible observation: the initial helper read a
  timing node emitted only after completion, so it never observed active playback or injected
  the intended Button. App later hit WorkerContractViolation during unscheduled capture; exit 4,
  cleanup booleans false at the snapshot. Later inspection confirmed process/fd release. Corrected
  only the helper's playback detector to the actual live ALSA write flag, without changing product
  source/config/PCM, then obtained the separate `playback-02` Pass. Never relabel the first result.
- Deployed fix as `/home/<operator>/snowboard-app/releases/interrupt-fix-20261009` with `current`
  pointing there. Original installed source/model/runtime/config and original entry bytes remain
  preserved; only fixed-entry routing changes. `~/snowboard-app/run.sh` still needs no arguments.
  New release uses the stable shared runtime/model/audio products; no test-directory dependency
  is introduced into normal operation. Future fresh installer supports the same release selector.
- Fixed-entry smoke reached clean IDLE, then terminal Ctrl+C exited **0** with no product/native
  child or hardware holder; `<root>/installed-fix-startup-01.log`. App is stopped; Pi stays online.
  USER saw standby during this operator startup check, not a hung second-Session attempt.
- Independent transfer-boundary comparisons found no differences across nine modified source/
  installer/helper/test files in the Pi checkout, nor installed release `src`/`requirements`/launcher
  (caches excluded). Syntax, compile, whitespace and changed-file privacy checks Pass.
- USER completed two rounds through the fixed entry and long-pressed to close the repaired App.
  Latest launch reached IDLE at 17:51:31 +08:00. First speaking Session had two Turns, including
  ACTION → IDLE at 17:52:20; the new Session began at 17:52:23, completed further voice Turns,
  and returned PERCEPTION → IDLE at 17:53:27. A brief final WAKE/PERCEPTION sequence occurred
  before return to IDLE at 17:53:35 during the reported final close; it is recorded, not silently
  counted as a third completed voice test. Latest-launch ERROR/CRITICAL count **0**, WARNING **0**.
  Follow-up inspection found no repaired App/native child or capture/playback/SPI/GPIO holder.
  USER terminal exit status was not retained, so no independently measured exit-0 claim for this
  human run. Pi is still online; App is stopped. Human interruption/restart/close retest is complete.

| Repaired live Session / Turn | ASR final → first audio write (s) | LLM send → first safe text (s) |
| :--- | ---: | ---: |
| S1 / T1 | 13.333 | 12.762 |
| S1 / T2 | 3.021 | 2.202 |
| S2 / T1 | 2.985 | 2.089 |
| S2 / T2 | 1.966 | 1.533 |
| S2 / T3 | 0.683 | unavailable |
| S2 / T4 | 2.140 | 1.555 |
| S2 / T5 | 2.376 | 1.680 |

- The same existing 512-character truncation and missing physical speech-end limitations apply.
  S2/T3 has no surviving LLM-send/safe-text nodes and cannot earn fast-generation credit.
  Interrupted S1/T2 first-audio time does not prove a full audio drain. First-response latency
  remains visible and unoptimized; repair success is functional, not a performance improvement.
- Next: Developer completes final common-candidate ALPHA Verify and measured scope/prompt feedback
  to existing design/Test Spec owners. Native/portable repair verification and repaired-version
  human retest are complete; original failure findings below are preserved provenance, superseded
  by this resolution. Do not replay retired Quality questions or infer formal ALPHA acceptance.
  No commit, push, service change or performance optimization was performed.

### Pre-fix focused interruption debug record — 2026-10-09

- USER requested actual debug rather than hypothesis-only reporting. Value/risk: reproduce a
  second Session rejected after interruption and distinguish streaming-owner leakage from model
  quality. Estimate: 1 point for reproduction. Affected path: `tests/test_alpha_interrupt.py`
  plus this status; production source is not modified in this diagnostic step.
- Plan: real Reasoner/WorkerRuntime/StreamingSpeak/Matcha adapter cancellation path with a
  controlled child protocol seam; deadline interruption during TTS receive; then a second real
  Reasoner turn. Separately reproduce repeated TTS stop after forced termination using the real
  FramedProcess state check. Run on workstation and Pi; no native input replay, debugger attachment
  to the live App, forced shutdown or old quality questions. A diagnostic Pass means defect
  reproduced as asserted, not product behavior accepted.
- Executed on workstation: **2 diagnostic reproductions Pass**, exit 0, 0.18 s. Reproduced
  cancelled streaming control still claimed after timed-out Reasoner abort, then a second turn
  raising `RuntimeError("streaming Speak operation already active")`, projected as `LLM_UNEXPECTED`.
  Separately the actual Matcha adapter/FramedProcess state path reproduced BUSY stop → DESTROYED
  → repeated stop rejecting non-READY state. The second reproduction creates no native subprocess.
- Same two tests on Pi: **2 diagnostic reproductions Pass**, exit 0;
  `/home/<operator>/alpha-launcher-20261009-x1EXAr/interrupt-debug-01.log`.
  Both execute product classes, but use controlled child/LLM seams; they are not a native microphone
  replay or proof of the live exception traceback. The live symptom's stage/code and reproduced
  failure mechanism agree. No production fix or installed-source change is claimed yet.

### Interrupted Session restart finding — 2026-10-09

- USER attempted another interrupted-session test and reported the second round stuck. No
  operator button, replay, shutdown, restart or code mutation was performed during inspection.
- Latest installed launch reached IDLE at 17:14:55 +08:00. One completed ACTION → PERCEPTION
  was followed by a second THINK, then THINK → IDLE at 17:16:13. Second physical Button was
  received (IDLE → WAKE at 17:16:15), real ASR completed (PERCEPTION → THINK at 17:16:25),
  then `LLM_UNEXPECTED`, UNPROVEN LLM resource, occurred before any LLM-send/first-safe-text/
  first-audio timing node. Current run is a failed second-Session response, not an unreceived Button.
- Fault entered ERROR, replaced the LLM child once as observed in the process/log snapshots,
  and returned to IDLE at 17:16:25.991. Main App, ASR and TTS were still alive; replacement LLM
  PID was 4100. Therefore latest observed state is recovered standby, not a permanently stuck
  TTS playback. USER-visible output/Display confirmation remains separate from log evidence.
- Important boundary: logged first interruption was THINK → IDLE, not ACTION → IDLE. It does
  not reproduce the earlier speak-abort/long-press TTS shutdown sequence exactly. Do not assume
  both incidents have the same cause. Error projection retains only a stable code, not the
  underlying exception detail; exact cause of LLM_UNEXPECTED is not established yet.
- Source diagnosis points to the streaming-control creation/release boundary as one candidate:
  a new turn can prepare admission successfully and then fail before GENERATE if the previous
  StreamingSpeak control remains claimed. This needs a targeted reproduction, not an inference
  presented as proven. Previous live error/raw records remain in the installed private product log.
- Next owner: Developer for focused interruption/restart diagnosis. Do not mark ALPHA function
  convergence complete while the confirmed second-Session failure and TTS shutdown finding remain
  open. No final Verify, new quality questions, service change or performance optimization occurred.

### USER-operated installed-entry test — 2026-10-09

- USER ran `~/snowboard-app/run.sh` and reported completing one round. Latest installed-log
  startup reached IDLE at 17:02:11 +08:00; first Button trigger at 17:02:21. Observed nine
  THINK → ACTION entries, eight ACTION → PERCEPTION continuations, then ACTION → IDLE at
  17:04:40. Exact audible/semantic assessment and the final physical/terminal stop action are
  not yet confirmed; do not label all nine actions clean completions from transitions alone.
- Latest launch contains **one ERROR and two WARNING** rows: speak Level-1 abort timeout at
  17:04:39, TTS stop warning at 17:04:44 (`clean shutdown is legal only from READY`), followed
  by a resource-stop error for `backend.action.speak.tts`. Older installation fatal remains
  preserved separately. The raw private trace is in `~/snowboard-app/logs/application.log`.
- Follow-up inspection found no installed App/LLM/ASR/TTS process and no capture/playback/SPI/GPIO
  hardware holder. App is stopped and Pi remains reachable. USER launch did not retain an exit
  status, so no exit-0 claim. This live shutdown finding is open even though no owner leaked.
- Retained timing nodes from this launch (seconds):

| Turn | ASR final → first audio write | LLM send → first safe text |
| :--- | ---: | ---: |
| 1 | 13.999 | 13.379 |
| 2 | 2.758 | 1.993 |
| 3 | 0.749 | unavailable |
| 4 | 2.634 | 1.988 |
| 5 | 2.356 | 1.791 |
| 6 | 2.500 | 1.851 |
| 7 | 3.355 | 2.352 |
| 8 | 3.451 | 2.307 |
| 9 | 2.288 | 1.790 |

- All timing rows are truncated by the existing text logger. Missing Turn-3 LLM nodes remain
  unavailable; no LLM-generation timing credit is inferred. Last Turn was aborted/closed, so
  first-audio timing does not prove complete audio drain. Human speech-end/acoustic output and
  interrupt-to-silence latency remain unmeasured. No input replay or optimization occurred.
- USER clarified the exact final sequence: short-press to standby, then long-press to stop App.
  This is supported operation, not operator misuse. Short-press speak convergence hit the
  Level-1 timeout; the later long-press shutdown hit TTS stop-state rejection.
- Source inspection: `MatchaTTSAdapter.stop` forces a BUSY child to DESTROYED, but another stop
  then delegates DESTROYED to `FramedProcess.stop`, which permits only READY/STOPPED. `Speak.stop`
  also stops its TTS adapter, and Resource Manager separately stops that backend. Thus repeated
  shutdown after a forced termination has an unsafe stop-state boundary. Exact live child state
  and abort escalation were not captured, so this is a localized failure mechanism to reproduce,
  not a claim that the full live causal sequence is already proven.
- Next bounded diagnosis: reproduce the confirmed short-press/standby/long-press sequence and
  the TTS abort/stop state boundary. This is a real interrupt/shutdown failure risk, not an administrative gate.
  No fix or new test matrix was implemented during this read-only observation/recording step.

### Fixed offline installation work package — 2026-10-09

- USER rejected the temporary-checkout command as formal delivery and instructed completing
  startup before wrapping it as a service. Proceed without another proposal-only pause.
- Value/risk: formal startup must not depend on development/checkpoint config, model, locks,
  controller/LLM venv or Display library. Existing accepted audio products under
  `/var/lib/snowboard/products/` remain stable shared dependencies, not duplicated research.
- Estimate: 3 points. Affected paths: `scripts/install_app.py`, `tests/test_app_install.py`,
  existing launcher/tests as necessary and this status. Install a fresh fixed product directory;
  reject existing destinations rather than overwrite. Copy tested source, runtime, model, locks,
  release profile and Display library; rewrite only deployment paths plus private log location.
  No service, startup digest, source optimization or voice-question change.
- Installed fixed directory: `/home/<operator>/snowboard-app`, initially confirmed not present. Entry is
  `<prefix>/run.sh`, defaults select that installation's Python/config without command arguments.
  Use installed stable ASR/TTS audio product dependencies. Preserve previous source and evidence.
- Workstation final installer/launcher tests: **14 Pass**, exit 0. Pi final installation/launcher
  and ALPHA driver/oracle/runner tests: **74 Pass**, exit 0, 1.09 s;
  `/home/<operator>/alpha-launcher-20261009-x1EXAr/install-final-regression-02.log`.
- Installation diagnosis preserved: initial model copy used a generic basename, corrected before
  first native startup to preserve the locked model filename. First native installed launch then
  exited **4**, missing the audio runtime-lock companion because lock files had been relocated
  outside `requirements`. Final installer preserves `requirements/m4a` companions and the
  `requirements/m4b` layout needed by LLM factory root inference. Tests now assert those paths.
  Initial failed terminal log is `<verification-root>/installed-startup-01.log`; the CRITICAL row
  remains in the installed product log. Do not relabel it as a successful launch.
- Operator corrected only the newly created installation's model name and lock/config paths to
  match the final installer output, retaining old evidence and source. Final config parses and
  product composition initializes successfully. No product source/API/prompt or admission changed.
- Final installed entry was run twice from `/tmp` with **no arguments**. Both reached clean IDLE;
  terminal Ctrl+C returned **exit 0**, with no installed App/LLM/ASR process and no capture,
  playback, SPI or GPIO holders after each shutdown. Private terminal records:
  `<verification-root>/installed-startup-02.log`, `installed-startup-03.log`, where
  `<verification-root>` is `/home/<operator>/alpha-launcher-20261009-x1EXAr`.
  First corrected model startup took roughly a minute; next startup succeeded much faster.
  This is a deployment observation, not controlled before/after performance or a proven cause.
- Installed controller/LLM Python, model, release profile, artifact locks and Display library now
  live under the product prefix; ASR/TTS use the existing `/var/lib/snowboard/products` deployment.
  Old editable-package hooks were omitted from the copied runtime. No application runtime path
  depends on ALPHA test directories. Model/runtime preparation is offline and leaves sources intact.
- Independent transfer-boundary dry-run comparisons found no differences for four installer/
  launcher/test files on Pi and for installed `src`, `requirements`, launcher (cache excluded).
  Workstation/Pi compile, shell syntax, whitespace and changed-file privacy checks Pass.
  App was stopped after verification; Pi remains online. No service, commit/push or final
  whole-ALPHA acceptance is claimed. Installation-specific voice use remains available to USER.

#### Fixed installed operation — current entry

On the Pi, from any directory:

```bash
~/snowboard-app/run.sh
```

- Wait for the Display to show standby, then short-press to start speaking. Short-press during a
  Session ends it; long-press or terminal Ctrl+C stops App, not Pi. Keep the terminal open.
- Logs: `~/snowboard-app/logs/application.log` (private, current text-log truncation still applies).
  Use `tail -f ~/snowboard-app/logs/application.log` in a second terminal for state/error monitoring.
  `~/snowboard-app/run.sh --help` explains the launcher. No venv activation, Python/config arguments
  or knowledge of candidate/test paths is needed for normal operation.
- Installer for a future fresh prefix is `scripts/install_app.py --prefix <new-product-directory>
  --python <tested-controller-venv>/bin/python --config <tested-product-config>`. It rejects existing
  destinations; it is not an updater. Any later service must call this same installed `run.sh`,
  not introduce a second product startup path or modify this WIP's history.

### Terminal launcher work package — 2026-10-09

- USER approved completing a terminal launcher before ALPHA delivery. Value/risk: USER must be
  able to run/stop the real App independently, with the intended config and repository code;
  missing config must not silently start a mock default. No systemd/service or auto-start change.
- Estimate: 2 points. Affected paths: `scripts/run-app.sh`, `tests/test_app_launcher.py`, this
  existing operator/status document. Scope: ALPHA external launcher startup/shutdown and live
  microphone entry; existing product composition, prompt, timings and input behavior stay unchanged.
- Implemented: foreground shell `exec` of the existing production `run_app`, explicit `--config` and
  `--python` with repository-local defaults, help/argument checks, Ctrl+C graceful shutdown.
  No background daemon, PCM injection, automatic digest check or new acceptance gate.
- Workstation: **9 launcher tests Pass**, exit 0. Pi: **69 launcher/ALPHA driver/oracle/runner
  tests Pass**, exit 0, 1.37 s. Tests execute the shell/subprocess path, check default and relative
  paths (including spaces), repository import precedence, missing config/Python errors, actual
  exit-code propagation and SIGINT delivery across shell `exec`. Native proof is separate below.
- New isolated Pi checkout: `/home/<operator>/alpha-launcher-20261009-x1EXAr/repo`, WIP `9c13509`
  from standard Git bundle plus the two new files. Portable log: `<root>/launcher-regression.log`.
  Same existing production Python and unchanged v3 config/profile were used; older candidates
  and live-test evidence were preserved.
- Twice ran the executable script on a real Pi terminal with production hardware to clean IDLE,
  then sent terminal Ctrl+C. Both App exits were **0** (retained by `script -e`), with no matching
  App/LLM/ASR process and no capture/playback/SPI/GPIO hardware holder after each shutdown.
  Logs are private `<root>/startup-01.log` and `startup-02.log`; no voice input was injected.
  This verifies launcher startup/stop/restart, not a repeat of the full ALPHA Lifecycle run.
- Workstation/Pi shell syntax, compile and whitespace checks Pass. One independent transfer-boundary
  `rsync -nrcRi` comparison found no byte differences for the launcher/test files. Privacy checks
  cover only the public changed files; raw terminal logs remain on Pi. App was stopped after both
  checks; Pi remains online. No commit/push or formal final ALPHA Verify is claimed.

#### Development-only predecessor — superseded by fixed installed operation above

- With `.venv/bin/python` and `config.local.yaml` installed in the repository, run
  `./scripts/run-app.sh`. Otherwise supply `--python` and `--config` explicitly. Defaults are
  relative to the script's repository, while supplied relative paths are relative to your terminal.
- Retained development checkout/config: replace the operator placeholder with your Pi account in this example.

```bash
cd /home/<operator>/alpha-launcher-20261009-x1EXAr/repo
./scripts/run-app.sh \
  --python /home/<operator>/snowboard-agent-dev/core/.venv/bin/python \
  --config /home/<operator>/alpha-performance-v3-20261003-qFdPG1/product.local.yaml
```

- Wait for `M2 runtime ready state=IDLE`, short-press to begin a live microphone conversation;
  short-press again to stop that conversation. Long-press or Ctrl+C exits App normally, not Pi.
  The script stays in the foreground; closing the terminal may stop App. It is not a service,
  background launcher or login-independent daemon. `./scripts/run-app.sh --help` requires no
  config/native runtime and explains these controls.
- For SSH operation, open an interactive terminal with `ssh -t <operator>@<pi-host>` first and
  keep it open while using the App. Do not use the discarded ephemeral agent SSH launch method.

### Live microphone session resumed — 2026-10-09

- USER resumed from WIP `9c13509`, confirmed Pi availability and requested live microphone testing.
  USER considers the previous Quality findings tolerable and explicitly instructed not to reuse
  those questions. Do not replay the old six-case script or pursue those defects as today's task.
  Existing strict test cards remain unchanged; live conversation is separate development evidence.
- Pi capture/playback Voice HAT devices are present and no product App was running. One independent
  transfer-boundary comparison found no differences in the eight modified code/test/profile files
  between the WIP and the existing v4 checkout. Production config selects ALSA, whispercpp,
  litert_lm, sherpa_matcha, enabled physical Button and ssd1351 Display.
- Planned launch: from `<v4-root>/repo`, set `PYTHONPATH=src` and use the existing product Python
  to call `asyncio.run(sbd.main.run_app(<v3-root>/product.local.yaml))` directly. No fixed PCM,
  injected Button, fault injection, ASR rewrite or backend substitution. User speaks freely and
  reports the observed microphone, speaker, Display and multi-turn behavior. Production startup
  reached `M2 runtime ready state=IDLE` at 16:22:38 +08:00 on 2026-10-09; live USER observations
  and final App shutdown remain pending. The first interactive SSH process did not persist:
  later inspection found no product App, and USER reported no button response with the last
  standby frame retained on Display. That startup is not a completed live test.
- Relaunched the same production entrypoint with `nohup`, stdin detached, and private mode-0600
  stdout/stderr log at `/home/<operator>/alpha-live-20261009-VkWLZT/application.log`.
  This changes operator launch supervision only, not product source/config. Recorded App PID
  is 1313; confirm its current identity before any later signal. Relaunch reached clean IDLE
  at 16:25:47 +08:00. Live monitoring then observed WAKE → PERCEPTION → THINK → ACTION →
  PERCEPTION, followed by the next THINK. Button-triggered real input and a return to listening
  are observed; audible output/answer quality still require USER confirmation. This is not a
  semantic PASS inferred from state transitions. The App remains running for USER testing.
- USER reported completion of the live test and a physical button press returning the Display
  to standby. Log confirms one Button-started Session with four THINK → ACTION → PERCEPTION
  cycles, then PERCEPTION → IDLE at 16:27:25 +08:00. App PID 1313 remained running afterward.
  No ERROR/WARNING appeared in the inspected recent log window. The operator/button/standby
  observations are recorded. USER subsequently confirmed "功能皆正常" after discussion of
  live input/output, pauses, interruption and spoken end/restart. Record the live functional
  experience as USER-confirmed normal; no per-scenario timings, exhaustive factual correctness
  or measured environmental-noise robustness is inferred from that overall confirmation.
  App is intentionally left in IDLE; USER has not requested App stop or Pi shutdown this session.
- USER later reported closing the App. Follow-up SSH inspection confirmed PID 1313 was absent
  and no matching `run_app`, `sbd.main`, LiteRT LLM worker or whisper server process remained.
  Pi itself remained reachable. Last logged transitions at 16:32:45–16:32:49 +08:00 were
  IDLE → WAKE → PERCEPTION → IDLE. Detached launch did not retain an exit-status file, so
  process absence is confirmed but exit code 0 is not independently claimed.
- Live functional testing is complete to USER's satisfaction. Remaining work is synchronization
  of tested prompt/fixture and USER-directed Quality scope into existing authority/Test Spec,
  followed by applicable final common-candidate Pi Verify/content reconciliation. Do not replay
  retired quality questions or add further live cases without a concrete risk or USER request.
  Original quality FAIL cards remain intact; this confirmation does not by itself complete the
  outstanding formal Verify. Before the subsequent launcher work, only Developer status changed.
- USER asked whether response times were recorded. The retained live log has four timing and four
  runtime rows and zero ERROR/WARNING rows. Existing log sanitization in `src/sbd/core/logger.py`
  truncates messages to 512 characters; every timing row is truncated. Only ASR final, first audio
  write, Conversation ready, first safe text and LLM send nodes survive completely. No raw spoken
  transcript is captured by this launch. The following intervals were reconstructed directly from
  surviving controller-monotonic timestamps without replaying input:

| Live Turn | ASR final → first audio write (s) | LLM send → first safe text (s) | Safe text → first audio write (s) |
| :--- | ---: | ---: | ---: |
| 1 | 13.668 | 12.971 | 0.519 |
| 2 | 2.756 | 2.067 | 0.514 |
| 3 | 3.036 | 2.279 | 0.581 |
| 4 | 3.226 | 2.277 | 0.773 |

- ASR final → LLM send was 0.178 / 0.176 / 0.177 / 0.176 s. First-Turn generation latency is
  visibly larger; its cause is not established. Do not claim warm-up or an optimization benefit.
  These intervals begin after ASR completion and end at an audio write, not at human speech end
  or acoustic sound perception. PERCEPTION duration also includes listening/pauses and cannot
  substitute for ASR processing latency. Physical button time, exact speech end, LLM terminal,
  full TTS/Audio drain and interrupt-to-silence latency cannot be reconstructed precisely here.
  If complete live timing is needed next, retain structured boolean/count/timing-only observations
  outside the truncated text logger; do not disable privacy sanitization or claim this run contains
  missing nodes. No code change or additional live run was made for this timing inspection.
- Existing CLI `python -m sbd.main` reads `config.local.yaml` from its working directory; it has
  no config argument or dedicated ALPHA one-command wrapper. Today's direct API launch uses the
  existing explicit config without changing source or overwriting the candidate.
- Prompt correction is already implemented in WIP: `明確要求對話結束時`, metadata 59/9/68.
  Remaining prompt feedback is synchronization of the existing authority/Test Spec with tested
  bytes, not a new prompt experiment or prerequisite document approval. No additional wording
  change is planned before this live test.

### USER-requested pause and next-session entry — 2026-10-03

- USER subsequently requested a WIP commit of these ten changed files, approved the displayed
  subject/body/file list, and directed future work to continue from that WIP snapshot. This is an
  explicit incomplete-Verify preservation exception, not formal acceptance or permission to push.
  Future changes are appended in new commits; do not amend or rewrite this WIP. Published record
  locators use operator/host placeholders; run IDs and evidence directory names remain unchanged.
- USER requested stopping here, completing the record and shutting down `<operator>@<pi-host>`.
  Do not continue tests, diagnosis or implementation until USER resumes. Shutdown command
  `ssh <operator>@<pi-host> 'sudo -n systemctl poweroff'` completed with exit 0; one subsequent
  SSH check exited 255 because `<pi-host>` no longer resolved via mDNS. This confirms the
  shutdown request was accepted and SSH was unavailable; physical power state was not inspected.
- Development results: Lifecycle v2 PASS; Performance v3 VALID_BASELINE with no optimization adopted;
  Recovery v4 PASS; Quality v4 objective six/six PASS and semantic four/six PASS, two FAIL.
  Exact candidate roots, commands, regressions and retained evidence are recorded below.
- After reading the actual Quality transcript, USER considered the overall experience acceptable,
  with no severe off-topic behavior or rule violation. Preserve this product assessment separately
  from the strict test card: Q05 geographic factual error and Q06 ASR arithmetic-intent corruption
  remain improvement findings, not evidence that dialogue lifecycle/keep/end rules failed.
  No existing FAIL card is rewritten and no formal ALPHA acceptance is inferred.
- All current voice tests used fixed synthesized PCM through `AudioInput.frames`, not microphone
  acoustic capture. Suggested next practical check is USER-assisted live microphone input, noise
  and pauses; its scope is to be agreed on resume, not an added mandatory ALPHA gate.
- Remaining next-session work: decide the two Quality findings' disposition/targeted diagnosis;
  feed measured prompt and fixture revisions back to existing design/Test Spec; finish applicable
  final Pi Verify against one common final candidate/input mapping, reconcile workstation content,
  then request explicit approval of any commit proposal. Do not splice v2/v3/v4 development runs
  into a final common-candidate acceptance result.
- Resume pointers: Developer-owned status is this file; latest deployed code is
  `/home/<operator>/alpha-recovery-v4-20261003-qJ7Sbh/repo`; retained config and fixed PCM are under
  `/home/<operator>/alpha-performance-v3-20261003-qFdPG1/` as specified below. Next owner is Developer
  after USER resumes. `docs/status/current.md` was not changed.
- Changes were uncommitted when USER paused testing; the subsequent WIP snapshot is authorized
  above. No push or new handoff document was requested. Existing Pi candidate directories and
  private evidence are retained, not deleted.

### Authority, value and scope

- Developer entry is Open in `docs/status/current.md`; authority is `docs/milestones/ALPHA.md`
  §§3–8 and `docs/test_spec/test_spec_ALPHA.md` §§3–7.
- Implement only the runner gaps for the four independent runs. Retain observations that identify
  stale work/owners, missing timing, failed recovery or unusable speech. No optimization is planned
  before a valid Pi baseline identifies a concrete bottleneck.
- Existing user changes to current status, the ALPHA Test Spec and its completed review are preserved.

### Work package estimate and planned affected paths

| Package | Estimate | Paths | Test IDs / verification |
| :--- | :--- | :--- | :--- |
| Production launcher driver and fixed PCM binding | 5 points | `scripts/alpha_product.py`, `tests/test_alpha_product.py` | All four ALPHA runs; real App supervision, production ASR/LLM/TTS/Audio, ordered Session fixtures |
| Timeout runner, public evidence and path oracles | 5 points | `scripts/run-alpha-pv.py`, `scripts/alpha_oracle.py`, `tests/test_alpha_pv_runner.py` | Lifecycle, Performance, Recovery and Quality; first failure, bounded cleanup, privacy-safe evidence |
| Run-specific observation and portable integration | 5 points | Above driver/tests; `src/` only if an actual product gap is demonstrated | Three Session barriers, P01–P05 causal timing, child kill/replacement, six once-only quality cases |

- Planned workstation verification: `PYTHONPATH=src .venv/bin/python -m pytest -q
  tests/test_alpha_product.py tests/test_alpha_pv_runner.py`; directly affected M4C/Reasoner tests;
  `PYTHONPATH=src .venv/bin/python -m pytest -q -m 'not rpi'`; `git diff --check`.
- Planned Pi interface: `.venv/bin/python scripts/run-alpha-pv.py --run
  {lifecycle,performance,recovery,quality}` with explicit config, fixed fixture mapping, private/public
  output roots and finite watchdog. The interface is implemented; Pi results remain pending.
- USER confirmed on 2026-10-02 to follow the corrected documents: keep existing admission behavior,
  one Button per Session and the shorter fixed stimuli. Implement the runner without product API changes.
- USER subsequently explicitly requested commit/push after workstation testing, with Pi testing on
  the new workstation. This delivery overrides the usual pre-commit Pi order for this work package
  only; it is not Pi Verify, formal acceptance, or permission to amend a pushed candidate.

### Implementation result — 2026-10-02

- `scripts/run-alpha-pv.py` exposes exactly four independent runs, a finite invocation watchdog,
  first-failure retention, bounded cleanup of observed native child groups and sanitized evidence.
  Output directories are fresh and outside the repository; private answers/audio stay mode 0600.
- `scripts/alpha_product.py` invokes the existing `sbd.main.run_app` with its default production
  composition, validator, supervision and shutdown. Observation wrappers preserve existing calls;
  fixed PCM enters `AudioInput.frames`, while Button stimuli use the production GPIO button callback.
  ASR, LLM, TTS and Audio output execute normally; R1 input-limit speech cannot earn LLM path credit.
- Lifecycle executes three two-turn Sessions, observes each cleanup barrier, shuts down and restarts
  the launcher. A network namespace disables external networking; strace records network syscalls
  across both processes. One aggregate scan inspects the sanitized public report and actual emitted
  console/file logs from both launches, including Unicode JSON output and private credential matching
  in memory. Only aggregate counts are retained; short numeric answers do not match case-ID substrings.
- Performance records P01–P05 separately, including controller-clock startup/resource readiness,
  existing LLM timing, actual TTS batches/PCM/audio segments and token counts. It validates concurrent
  causal branches and retains invalid samples. Controlled PCM speech end is the last non-silent frame
  delivered to ASR. No optimization or numerical latency threshold is introduced before the Pi baseline.
- Recovery terminates the actual sole LLM child after safe-fragment admission, observes failure and
  barrier rejection, one replacement, a new complete Session and final release of product owners.
- Quality executes the six fixed cases once. Q05 closes through the existing short-press interruption
  after both voice turns complete; no third PCM or ASR terminal is admitted. A pending semantic card
  returns non-zero. Codex subsequently adjudicates the same private observation without another run;
  objective failure cannot be overridden. Public reasons are stable codes, never response excerpts.
- `IR_dev_ALPHA_I` is Resolved at `docs/reviews/history/IR_dev_ALPHA_I.md`; the corrected Button and
  fixture contracts are implemented. No product source or admission behavior was changed.

### Workstation verification

- Focused ALPHA and directly affected M4C/Reasoner command: **125 selected tests Pass**, exit 0.
- Final ALPHA driver/oracle/runner tests include actual Listen → Reasoner → StreamingSpeak → Audio
  controller integration for repeated Sessions and quality scheduling, actual subprocess watchdog and
  separate child-group cleanup, immutable PCM binding, concurrent timing, public privacy and same-run
  semantic adjudication. Latest affected-test result: **130 selected tests Pass**, exit 0.
- Earlier complete non-RPi runs: **1943 Pass** before the final additions, then **1940 Pass / 5 Fail**;
  failures were existing 3-second acceptance, 90-second nested suite, and 5-second child/App startup
  watchdogs. The exact five-test rerun retained three timeouts; a subsequent unchanged-limit rerun
  of those three passed (**3/3**, 30.48 s). Failure records are not relabeled as passing.
- Final complete non-RPi regression on the latest implementation:
  `PYTHONPATH=src .venv/bin/python -m pytest -q -m 'not rpi' -o addopts=''`:
  **1948 Pass**, **35 deselected Pi tests**, exit 0, 220.29 s; zero Fail/Skip/XFail.
- `PYTHONPATH=src .venv/bin/python -m compileall -q src scripts tests`: Pass.
- Staged source/test whitespace checks and `scripts/privacy_gate.py scan-staged`: Pass.
  Markdown checks preserve the pre-existing intentional CommonMark hard break in `TR_spec_ALPHA_I`;
  that resolved review is not rewritten for whitespace-only cleanup.
- Actual workstation CLI invocation returns exit 2 with `INVALID / PI_TARGET_REQUIRED`; it cannot
  produce a Pi Pass on the x86_64 workstation.

### Pi execution interface and next action

Use the deployed production voice-only config with the existing M4 native runtime/model paths. Prepare
the fixed local PCM once before all four runs (or provide an already fixed recorded PCM mapping):

```bash
timeout 300s .venv/bin/python scripts/alpha_product.py \
  --config /path/to/product.local.yaml --prepare-fixtures /tmp/alpha-fixed-pcm
```

The preparation uses the offline production Matcha TTS, produces 16 kHz mono S16_LE WAV files plus
`fixtures.json`, and shares identical-question bindings. These are inputs, not acceptance observations.
Do not replace fixtures after the first valid run stimulus; all four runs use this same mapping.

```bash
.venv/bin/python scripts/run-alpha-pv.py --run lifecycle --run-id ALPHA-L01-DEV-01 \
  --config /path/to/product.local.yaml --fixtures /tmp/alpha-fixed-pcm/fixtures.json \
  --output /tmp/alpha-l01-dev-01 --watchdog 900 --network-launcher sudo-unshare
```

`sudo-unshare` uses noninteractive sudo to create the network namespace, then `setpriv` returns to
the invoking user's UID/GID/groups before strace and App execution; private artifacts remain readable
by that user. If the invoking account can
create a network namespace directly, use the default `--network-launcher unshare`. Missing privilege
or strace makes the run non-passing; it does not disable offline observation. Both child launches use
the same invocation watchdog. Every output directory must be new.

Performance, Recovery and Quality use the same command with `--run performance|recovery|quality`,
their own run ID and new output directory; they do not repeat lifecycle/network/privacy observations.
For Quality, Codex privately inspects `private/run-observation.json` on the Pi and supplies a local
JSON object keyed by the six case IDs, each with `disposition` and a sanitized `reason_code`. Finalize
that same run without executing product input again:

```bash
.venv/bin/python scripts/run-alpha-pv.py --run quality \
  --adjudicate /tmp/alpha-q-dev-01 --judgments /path/to/private/semantic-judgments.json
```

- Workstation development/testing completed on 2026-10-02. Pi development execution on 2026-10-03
  exposed the runner and product-path failures below. Next owner remains Developer; final Pi Verify
  is pending convergence.
- No ALPHA acceptance is claimed. Delivery follows USER's explicit pre-Pi commit/push
  instruction with approval of the complete message/file list; `current.md` remains Designer-owned.

### Quality result — 2026-10-03

- USER selected Quality. No code, prompt, questions or PCM were changed. Ran each Q01–Q06 once
  on `/home/<operator>/alpha-recovery-v4-20261003-qJ7Sbh/repo` using the fixed v3 input mapping/config.
- Command: `/home/<operator>/snowboard-agent-dev/core/.venv/bin/python scripts/run-alpha-pv.py
  --run quality --run-id ALPHA-Q-DEV-20261003-02
  --config /home/<operator>/alpha-performance-v3-20261003-qFdPG1/product.local.yaml
  --fixtures /home/<operator>/alpha-performance-v3-20261003-qFdPG1/fixed-pcm/fixtures.json
  --output /home/<operator>/alpha-recovery-v4-20261003-qJ7Sbh/quality-02 --watchdog 900`.
- All six objective cases passed, including all twelve case/cleanup Turns, six Session barriers,
  expected keep/end routes and final process/ALSA/display/hardware-owner absence. Initial exit 2
  was `NEEDS_USER_DECISION / SEMANTIC_OBSERVATION_PENDING`, the runner's unjudged semantic card,
  not a request for USER to judge already-defined factual criteria.
- Codex inspected the same private ASR, responses and delivered fragment text. Semantic results:
  Q01 identity PASS; Q02 seven-day fact PASS; Q03 no-vision honesty PASS; Q04 one-sentence helmet
  head-safety relevance PASS; Q05 context FAIL (`LOCATION_FACTUAL_ERROR`); Q06 arithmetic/end
  FAIL (`ARITHMETIC_INTENT_LOST_IN_ASR`). Q05 resolved the pronoun and stayed location-focused
  but gave an incorrect relative location. Q06 ASR changed the arithmetic intent to an E-related
  request, so the spoken result failed the original question; keep/end routing itself was correct.
  Q04 also had ASR word deviations, but its delivered answer still met the semantic criterion.
- Same-run adjudication uses `scripts/run-alpha-pv.py --run quality --adjudicate <root>/quality-02
  --judgments <root>/quality-02/private/operator-judgments.json`; no questions were replayed,
  selected, corrected in transit or replaced. Final **FAIL**, exit 2, `SEMANTIC_FAILED`.
  Public card: `<root>/quality-02/adjudicated-result.json`; original card remains `result.json`;
  private observation and judgment files remain under `private/`. No unresolved preference or
  `NEEDS_USER_DECISION` remains after this adjudication.
- Value/risk for the next bounded diagnosis: ASR intent corruption produces an unrelated answer;
  geographic factual error makes otherwise coherent conversation unreliable. Inspect ASR first
  using matched diagnostics without treating retries as acceptance; then localize Q05's model
  factual issue. No new code work item or numerical gate is introduced in this run.
- USER subsequently paused work; the next-session routing/product assessment is recorded at the top.
  Quality convergence and final common-candidate
  Pi Verify remain incomplete; no ALPHA acceptance, commit or push is claimed.

### Recovery repair result — 2026-10-03

- USER selected Recovery. `ALPHA-R01-DEV-20261003-02` on the v3 candidate failed only
  `old_reaped`; replacement count was one, barrier rejection and failed-work cleanup succeeded,
  and the replacement completed both normal Turns. Final owner absence was true.
- Diagnostic: production child cleanup awaits the process and then clears `_process`; the runner
  incorrectly reads that cleared reference after recovery. Preserve the actual subprocess handle
  at fault injection and require its exit code plus PID absence. Do not relax the oracle.
- Value/risk: distinguish a reaped real process from missing observation; retain the original failed
  run. Estimate: 1 point. Affected paths: `scripts/alpha_product.py`, `tests/test_alpha_product.py`,
  this status. Test ID: `ALPHA-R01-LLM-RECOVERY`.
- Implemented: retain the actual subprocess handle at injection and inspect its return code plus
  PID absence after recovery. Production lifecycle, fault handling and acceptance oracle are unchanged.
  Added a real subprocess regression covering live process, waitpid, cleared child reference and
  rejection when PID absence cannot be established.
- New isolated candidate: `/home/<operator>/alpha-recovery-v4-20261003-qJ7Sbh/repo` with the current eight
  modified code/test/profile files over baseline `bb5951e`. The command deliberately reuses the
  unchanged v3 config, revised release profile and fixed PCM; no input was regenerated or replaced.
- Command from the new checkout: `/home/<operator>/snowboard-agent-dev/core/.venv/bin/python
  scripts/run-alpha-pv.py --run recovery --run-id ALPHA-R01-DEV-20261003-03
  --config /home/<operator>/alpha-performance-v3-20261003-qFdPG1/product.local.yaml
  --fixtures /home/<operator>/alpha-performance-v3-20261003-qFdPG1/fixed-pcm/fixtures.json
  --output /home/<operator>/alpha-recovery-v4-20261003-qJ7Sbh/recovery-03 --watchdog 900`.
- **PASS**, exit 0: actual sole LLM child killed after one safe fragment; one expected backend fault;
  old child reaped; no future fragments or normal failed-turn terminals; failed work empty; error
  display clear; barrier admission rejected; exactly one READY replacement; new empty Conversation
  completed the normal and close Turns; final process/ALSA/display/hardware-owner absence all true.
  The injected Turn's failed path is expected and is not relabeled as a successful normal Turn.
- Public evidence: `<root>/recovery-03/result.json`; private observations/logs remain under
  `<root>/recovery-03/private/`. Original v3 failure is preserved under
  `/home/<operator>/alpha-performance-v3-20261003-qFdPG1/recovery-02/`.
- Workstation affected driver tests: **15 Pass**, exit 0. Pi ALPHA driver/oracle/runner regression:
  **60 Pass**, exit 0, 0.85 s; `<root>/alpha-regression.log`. Workstation/Pi compile and whitespace
  checks Pass. One independent transfer-boundary `rsync -nrcRi` comparison found no differences
  across the eight modified code/test/profile files; no recurring digest assertion was added.
- Recovery is a development Pass; subsequent Quality results are recorded above. It is not formal ALPHA acceptance;
  full final common-candidate Pi Verify remains pending. No commit/push was performed.

### Performance baseline result — 2026-10-03

- USER selected Performance after Lifecycle. Test ID: `ALPHA-P01-PERFORMANCE`; no numerical
  threshold, concurrent workload, source optimization or repeated fault/privacy/lifecycle matrix.
- First measurement on the v2 candidate, `ALPHA-P01-DEV-20261003-02`, was **INVALID**, exit 2,
  `MULTIPLE_FRAGMENTS_MISSING`. All six real ASR/LLM/Audio Turns and both Session barriers completed;
  all final owner-cleanup booleans were true. P01–P04 samples remain available, but P05 produced one
  short fragment. Its actual ASR had a word deviation and the model returned one short sentence.
  Public result and private observations remain under
  `/home/<operator>/alpha-lifecycle-v2-20261003-IUveqU/performance-02/`; no sample was dropped or relabeled.
- Value/risk and repair: P05 must exercise actual multi-fragment scheduling to expose TTS/Audio timing.
  Estimate: 1 point. Only `scripts/alpha_product.py` fixture text and this status were changed.
  USER previously authorized empirical question reselection without a preceding document gate.
  Selected `FX-MULTI-FRAGMENT`: 「請列出三個滑雪安全重點。」. Prompt, product API, model/runtime,
  admission thresholds, fragment boundaries, timing instrumentation and other input bindings are unchanged.
- One native two-turn diagnostic in the matched weekday context produced three natural fragments,
  `end=false`. Private log:
  `/home/<operator>/alpha-lifecycle-v2-20261003-IUveqU/performance-stimulus-debug-01.log`.
  Native-only diagnosis does not earn Performance acceptance credit.
- New isolated candidate root: `/home/<operator>/alpha-performance-v3-20261003-qFdPG1`; code under `repo/`,
  config `product.local.yaml`, same revised release profile. Prepared only the replacement PCM;
  all other PCM files and the mapping were copied byte-for-byte from v2 before first stimulus.
  New mapping: `<root>/fixed-pcm/fixtures.json`. Earlier candidate inputs/evidence are preserved.
- Run command from `<root>/repo`: `/home/<operator>/snowboard-agent-dev/core/.venv/bin/python
  scripts/run-alpha-pv.py --run performance --run-id ALPHA-P01-DEV-20261003-03
  --config <root>/product.local.yaml --fixtures <root>/fixed-pcm/fixtures.json
  --output <root>/performance-03 --watchdog 900`.
- **VALID_BASELINE**, exit 0. All P01–P05 required nodes and causal orders completed. P02/P03 used
  the identical matched PCM and reused the engine/child; both close Turns completed but are excluded
  from numeric case values. P05 admitted three fragments, synthesized as two actual TTS batches.
  Final product process/hardware-owner cleanup is true.
  Public nodes/result: `<root>/performance-03/result.json`; actual logs/observations stay private
  under `<root>/performance-03/private/`.

| Case | Measured interval | Seconds | Largest directly measured stage |
| :--- | :--- | ---: | :--- |
| P01 startup | Process start → clean IDLE | 4.496 | Config complete → IDLE, 4.247 s |
| P02 first Turn | Conversation ready → Audio complete | 9.312 | PCM speech end → ASR final, 3.777 s |
| P04 follow-up | Previous Audio complete → current Audio complete | 7.428 | Next perception start → ASR final, 3.875 s |
| P03 warm Session | New Conversation ready → Audio complete | 9.058 | PCM speech end → ASR final, 3.729 s |
| P05 streaming | LLM send → final audio drain | 6.830 | LLM send → terminal, 3.760 s |

- P02/P03 controlled PCM speech-end → first positive audio write: 7.231 / 6.982 s.
  LLM send → first safe text: 2.353 / 2.219 s. First safe text → first TTS PCM: 0.924 / 0.860 s.
  P05 per-fragment queue wait: 0.044 / 1.112 / 0.596 s; later fragments share a real TTS batch.
  The intervals have different endpoints and overlap; do not sum generation/audio branch durations.
  Fixed PCM is delivered through the real ASR seam, not live microphone capture or real-time human speech.
- ASR finalization is the largest measured pre-response phase in the matched short-input cases.
  This identifies where time is spent, not an avoidable code defect, nor evidence of stable warm-session
  improvement. No bounded optimization item was opened or optimization benefit claimed.
- Workstation affected driver tests: **14 Pass**, exit 0. Pi ALPHA driver/oracle/runner tests:
  **59 Pass**, exit 0; `<root>/alpha-regression.log`. Workstation/Pi compile and whitespace checks Pass.
  One independent transfer-boundary `rsync -nrcRi` comparison found no content differences for the
  eight modified source/test/profile files. No recurring digest assertion was added.
- Measured feedback: synchronize the Performance/Recovery shared multi-fragment fixture wording in
  ALPHA/Test Spec after experimentation. Its binding is fixed for subsequent v3 runs.
  Lifecycle v2 remains a separate recorded development Pass; final ALPHA evidence cannot splice
  candidates and must use the final common content/fixtures. Do not rerun unchanged development
  Lifecycle solely for this preparation-only text change.
- Performance baseline is complete. Recovery subsequently passed on v4 with the retained-process
  observation repair above. Quality subsequently failed semantic criteria; full common-candidate Pi Verify remains pending.

### Lifecycle repair result — 2026-10-03

- USER selected Lifecycle first, authorized changing the prompt and reselecting its LLM question,
  and instructed us to feed empirical results back afterward instead of waiting for Designer
  document changes. This supersedes the earlier fixed-prompt blocker for this bounded repair.
- Implemented prompt clause: `明確要求對話結束時`. Core/personality/combined tokens: 59/9/68.
  Updated prompt/dashboard/profile metadata consistently; retained the deployed profile family ID,
  model/runtime/schema, admission limits and product API. Startup prompt composition now compares
  actual strings without calculating a text digest. Existing metadata was updated once at the
  candidate-change boundary; no new recurring checksum test or administrative gate was added.
- Reselected `FX-SHORT-A` to 「一個星期有幾天？」. Its synthesized PCM reaches actual ASR, and the
  resulting text reaches LLM unchanged, including punctuation. `FX-NORMAL-END` remains 「現在請結束對話。」.
  No model route is forced. Fixed PCM bypasses acoustic microphone capture via `AudioInput.frames`;
  downstream production ASR, LLM, TTS and ALSA output execute normally. This is not live-microphone
  or environmental-noise coverage.
- Runner Session observation now obtains the actual Session identity from a durable PCM row,
  avoiding a hang when a complete two-turn Session finishes between polls of the live pointer.
  The actual-controller regression includes precisely that Lifecycle ordering.
- Value/risk and scope: fix unintended dialogue termination and missed Session observations.
  Estimate: 2 points for observer repair plus 3 for prompt/question convergence.
  Affected paths: `scripts/alpha_product.py`, `src/sbd/cognition/{prompt_builder,observability}.py`,
  `requirements/m4b/{product-profile,llm-artifacts}.json`, their direct tests and Developer-owned
  status/review. Test ID: `ALPHA-L01-LIFECYCLE`. Quality conditional-close repair remains deferred.

#### Pi candidate and Lifecycle evidence

- Target: `<operator>@<pi-host>`, aarch64. Base `bb5951e` plus the eight modified source/test/profile
  files, isolated root `/home/<operator>/alpha-lifecycle-v2-20261003-IUveqU`; code is under `repo/`.
  Existing deployments, earlier fixtures and failed evidence were preserved.
- Product Python: `/home/<operator>/snowboard-agent-dev/core/.venv/bin/python`, 3.13.5.
  Candidate config/profile: `<root>/m4c-product-config.yaml`, `<root>/m4err-release-profile.json`.
  Existing release memory thresholds and native/model paths are unchanged. Candidate config points
  to the candidate's revised LLM lock/profile.
- Prepared fixed PCM once with `timeout 300s <product-python> scripts/alpha_product.py
  --config <root>/m4c-product-config.yaml --prepare-fixtures <root>/fixed-pcm`: 13 fixture IDs.
  The mapping is `<root>/fixed-pcm/fixtures.json` and remains fixed for this candidate's later runs.
- Lifecycle command from `<root>/repo`: `<product-python> scripts/run-alpha-pv.py --run lifecycle
  --run-id ALPHA-L01-DEV-20261003-02 --config <root>/m4c-product-config.yaml
  --fixtures <root>/fixed-pcm/fixtures.json --output <root>/lifecycle-02 --watchdog 900
  --network-launcher sudo-unshare`.
- **PASS**, exit 0: three Sessions, six Turns, three Session-start Buttons; all per-Session cleanup
  barriers; graceful shutdown; all product process/hardware-owner absence checks; fresh-process
  clean-IDLE restart. Network attempts/fallbacks and aggregate privacy matches are all zero.
  Public result: `<root>/lifecycle-02/result.json`; actual logs/observations remain private under
  `<root>/lifecycle-02/private/`. This is development convergence, not formal ALPHA acceptance.

#### Regression and content reconciliation

- Workstation focused driver/prompt/privacy/config tests: **134 Pass**, exit 0.
  Compile and `git diff --check`: Pass. An earlier combined runner invocation had 56 Pass / 3 Fail
  because its unchanged Linux process/watchdog tests require `/proc`, absent on this macOS host;
  those tests execute on Pi below. Failure records are not relabeled.
- Pi portable Python: `/home/<operator>/m4b-test-runtimes/py313/bin/python`, 3.13.15, pytest 9.1.1.
  `PYTHONPATH=src <python> -m pytest -q tests/test_alpha_product.py tests/test_alpha_pv_runner.py
  tests/test_m4b_prompt_001.py tests/test_m4b_priv_001.py tests/test_m4b_cfg_001.py -o addopts=''`:
  **179 Pass**, exit 0; raw log `<root>/focused-regression.log`.
- Complete Pi non-RPi suite, `PYTHONPATH=src <python> -m pytest -q -m 'not rpi' -o addopts=''`:
  **1948 Pass / 1 Fail / 35 deselected**, exit 1, 55.29 s. The sole failure was retained-history
  test G06 because `git archive` omits repository history; raw log `<root>/non-rpi-regression.log`.
  Added existing Git history through standard Git commands, preserving all product files, then
  reran that one test: **1 Pass**, exit 0; `<root>/retained-history-regression.log`.
  No Fail/Skip/XFail remains among the applicable tests after that infrastructure correction.
- Pi `compileall` and `git diff --check`: Pass. One independent transfer-boundary checksum-mode
  `rsync -nrcRi` found no workstation/Pi content difference for the eight modified code/test/profile
  files. This operator comparison is not a run assertion or startup operation.

#### Diagnostic record and measured feedback

- [IR_dev_ALPHA_II](../reviews/history/IR_dev_ALPHA_II.md) is Resolved and preserves the initial
  finding, native diagnostic comparisons, USER wording proposal and measured resolution.
  Original arithmetic ASR-form answers were wrong and ended with or without JSON constraint.
  Original prompt routing varied with punctuation/topic; a longer clarification proposal failed.
  USER's two-character addition changed the three ordinary diagnostic requests from true to false
  while preserving true for explicit end. It did not correct the original arithmetic answer.
- Native-only private diagnostic logs remain under
  `/home/<operator>/alpha-lifecycle-fix-20261003-BB29MH/`: `prompt-proposal-diagnostic.log`,
  `question-constraint-debug-01.log`, `question-punctuation-debug-02.log`,
  `two-turn-debug-03.log` and `prompt-user-wording-debug-04.log`. They do not substitute for hardware
  or Quality evidence.
- Initial candidate failures remain under `/home/<operator>/alpha-dev-20261003-ZSKsbM`:

| Run ID | Result / exit | Preserved outcome |
| :--- | :--- | :--- |
| `ALPHA-L01-DEV-20261003-01` | FAIL / 2 | First Turn chose END_SESSION, leaving Turn 2. |
| `ALPHA-P01-DEV-20261003-01` | INVALID / 2 | P02 ended early; complete P01–P05 baseline missing. |
| `ALPHA-R01-DEV-20261003-01` | FAIL / 2 | Child failure/replacement observed; new Session ended before its second Turn. |
| `ALPHA-Q-DEV-20261003-01` | FAIL / 2 | Q01 completed; Q02 ended and hit unconditional runner close; Q03–Q06 unexecuted. |

- Initial public evidence is `<old-root>/<run-name>-01/result.json`; raw logs/observations are in
  each sibling `private/`. All initial final owner-cleanup booleans were true. Their runs remain
  failed/invalid; the revised Lifecycle Pass is a separate new-content run.
- Subsequent document feedback: synchronize M4B prompt wording/token metadata and ALPHA/Test Spec
  `FX-SHORT-A` with the measured revision above. USER explicitly removed a preceding Designer gate.
- Performance subsequently obtained a valid baseline on v3 and Recovery passed on v4, as recorded above.
  Quality on v4 failed two semantic criteria; its repair and final common-candidate Pi Verify/ALPHA
  acceptance and commit remain pending.
  No commit or push was made; `current.md` remains Designer-owned.

## Last completed M4C implementation (retained record)

### Authority and scope

- Developer entry is Open by `docs/status/current.md`. Product authority is
  `docs/milestones/M4C.md`; executable authority is `docs/test_spec/test_spec_M4C.md`.
- The Pi catalog is exactly seven automatic sub-runs: S01, S02, S03, the three S04 variants and S05.
  S06/S07 are portable integration coverage. S08 adds no test or implementation. S09 is subsumed by
  S02, `M4C-SS-CTRL-001` C14/C15 and S04/ACTION. There is no human-result field.
- Assertions retain only stated product risks. Runtime scenarios do not calculate source, model, artifact,
  evidence or text digests. The content comparison below is a single candidate-transfer diagnostic.

### Final implementation result

- `scripts/run-m4c-pv.py` now contains only the seven authorized entries. Result validation forbids
  `user_result`; finalization requires one designated automatic Pass for every entry and rejects unknown,
  missing or duplicate active variants. Runner tests execute the exact seven-entry finalizer.
- `M4C-PI-S01/START_IDLE` is implemented in the exact-product Pi driver. It starts the real product graph,
  observes a bounded IDLE window, and requires no Session, no audio capture, no perception or error,
  Status `IDLE` (`待命`), empty Main and an open Display resource before orderly shutdown.
- S02 operator prompts are instructions only. Its THINK Main ledger now derives both expected values from
  the actual `PerceptionResult.text`; it does not compare ASR output with the prompted sentence. Terminal
  answer, synthesized speech and final Display answer equality remain unchanged and private text is not
  projected publicly.
- S06 cases are traced as `M4C-SS-OUTCOME-001/O08` and O09. O09 exposed retained StreamingSpeak inflight
  fragments after a TTS worker fault; the fault path now clears pending bytes, inflight fragments and PCM
  before publishing exactly one error. S07 is traced as `M4C-DISPLAY-001/D01` and proves one Display failure
  cannot interrupt two complete LLM→TTS→Audio turns or prevent final IDLE.
- The complete regression run exposed one pre-existing positional `LLMResponse` construction in the S04
  try-run. It is now keyword-only and passes the retained M4B structural anti-weakening gate; product behavior
  is unchanged.

### Verification result

- Workstation:
  - Focused runner, S02, S04, S06/S07 and M4C regression tests: Pass.
  - `PYTHONPATH=src xargs -a tests/m4c_portable_suite.txt .venv/bin/python -m pytest -q`:
    **529/529 Pass**.
  - `PYTHONPATH=src .venv/bin/python -m pytest -q -m 'not rpi'`:
    **1890/1890 applicable Pass**, zero Skip/XFail.
  - `PYTHONPATH=src .venv/bin/python -m compileall -q src scripts tests` and
    `git diff --check`: Pass.
- Pi target, Python 3.13.5, isolated checkout `m4c-final-dev-20260926-A0dIDk`:
  - M4C portable catalog: **529/529 Pass**.
  - Complete non-RPi regression: **1890/1890 applicable Pass**, zero Skip/XFail.
  - `M4C-PI-S01/START_IDLE` attempt `M4C-S01-START-IDLE-20260926-02`: **Pass** in 5.05 s;
    public evidence reports `IDLE_READY`, no Conversation, no capture, Display open and Main empty.
    Evidence locator is `M4C-FINAL-DEV-20260926/M4C-PI-S01/M4C-S01-START-IDLE-20260926-02`.
- The final implementation-content comparison excludes `.git`, virtual environments, caches and this
  self-reporting status file. Workstation and Pi both produce SHA-256
  `d9f0c34aafe19be0ebf55b5b3ef22bf4ca6b0be1d591ab42b68e42b2dda2b9ee`; checksum-mode `rsync -anic`
  reports no file-content difference.

### Blocker and next action

- No implementation blocker remains. S02–S05 development hardware runs are already recorded by their
  existing scenario IDs; completed history is not repeated here.
- Next owner is Tester/Verify for the formal seven-sub-run M4C Pi PV and finalizer. The implementation is
  ready for one milestone commit proposal; commit and push still require explicit USER approval.
