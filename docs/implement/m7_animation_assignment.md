# M7 Display 動畫：Gemini 視覺設計交辦

狀態：**M7 視覺交辦已整理入 Core，Design 已選定**。原先的開機、關機、WAKE Main 與思考圖示素材已在 Core；SI-03 的雙側音波、SI-05 的眼珠左右移動由 Core Designer 直接產出。USER 決定只有 `SI-03`、`SI-05`、`SI-06` 使用左側動態圖示，`SI-06` 保持單色；其他七款靜態，SI-02 的動態小圖為舊稿。SI-10 選用 D13 實心警示三角。本文件保存與 Gemini 協作時的素材位置與邊界；**正式產品行為以 `docs/display_spec.md` §7 為準**，目前可交 Tester。往後若需改圖，不以本交辦覆蓋選定規格。

## 1. 我們如何一起工作

- **USER** 已選定本輪視覺方向。Normal 預設黑底；觀看／工具與終止時整條 StatusBar 改深綠／深黃，右側能力圖示暫時反白，見 D12。待命時音量、訊息連線和能力都要顯示。十種左側狀態圖示 ID 已定；只有 SI-03／05／06 需要逐格動態，SI-10 採 D13 新圖形。
- **Gemini** 負責原先四項視覺任務的圖形、逐格畫面、節奏與可編輯素材；其中思考屬 `SI-06`。先做可播放預覽供 USER 判讀，再依回饋改稿。只修改本文件指定的動畫素材工作區；不要改 Core 程式、正式 Display 規格、測試或狀態文件，也不要 commit／push。
- **Core Designer（本對話）** 負責畫面在 App 狀態、內容來源、Display ownership 和失敗路徑中的位置。若視覺方案需要新 state、新資料來源、跨 owner 覆蓋、持續重繪或改動主流程，請先在與 USER 的對話中指出，由 USER 帶回 Core Designer 判定；其餘不受影響的動畫可繼續。
- **後續實作**：USER 選定視覺方向後，Core Designer 固定正式規格；Tester 編寫有產品風險的 M7 測項；Developer 整合；Verify 在 Raspberry Pi／SSD1351 上對待提交的相同內容檢查可讀性、閃爍、更新成本及 lifecycle。Gemini 的預覽是設計輸入，不是 Pi 驗收結果。

每次給 USER 看稿時，請在 Gemini 對話中列出預覽檔名、動畫名稱、總時長／循環週期、想請 USER 判斷的一個具體問題。對架構或資料來源不確定時，提出具體情境與需要的判定；不要自行改寫 App 契約。USER 的回饋再用來更新同一動畫的下一版，保留版本化檔名方便比較。

## 2. 工作位置與檔案

在 Core 工作樹內使用：

```text
src/sbd/core/display/assets/animations/m7/
  boot/
  shutdown/
  wake/
  status_icons/
    si_03_listen/
    si_05_look/
    si_06_think/
```

每個動畫資料夾保存可編輯原檔、逐格匯出與一份簡短 `motion.txt`，記錄幀順序、建議間隔、循環或停留規則、取消時的靜態／黑屏畫面，以及任何非原創素材的來源與授權。使用簡單命名如 `frame_00.png`。產出的圖形須能離線隨 App 提供；預覽 GIF／影片本身不作 runtime asset。

給 USER 檢查的預覽只寫到 Core 根目錄的 `./.m7_design/review/` 入口。這是**目錄 symlink**，指向 USER 的共用檢查資料夾：新預覽直接寫入此入口就會出現在共用資料夾，**不必也不得為每個檔案另建 symlink**。可編輯原檔與逐格檔仍留在上述 Core 素材目錄，不會自動出現在共用資料夾。symlink 的目標路徑與預覽檔均不進 Git。

預覽資料夾按 USER 查看方式分成 `review/00_static_scenes/`、`review/01_boot/`、`review/02_shutdown/`、`review/03_wake/` 與 `review/04_status_icons/SI-01…SI-10/`。`01`／`02` 是 Fullscreen 動畫，`03` 是 WAKE Main 場景，左側動態狀態圖示只放在 `04_status_icons/` 的 SI-03／05／06；思考沙漏屬 `SI-06`，不另設頂層 `04_think/`。其他 SI 子目錄只放靜態圖。Gemini 只寫入對應動畫子目錄；每項預覽、放大版和代表幀放在同一選項下，根目錄 `README.txt` 說明目錄。新增版本時 Gemini 告知 USER 相對檔名；Core Designer 維護根目錄的檢視索引。USER 已確認目錄連結可見。

## 3. 現行 App 邊界

- 面板為 128×128 RGB OLED（SSD1351）；Normal 畫面上方 StatusBar 高 20 px，下方 Main；Fullscreen 互斥覆蓋整個畫布。主字型是隨產品離線提供的 Noto Sans TC。
- 狀態由 State Manager 唯一擁有：`IDLE → WAKE → PERCEPTION → THINK → ACTION`，另有 `ERROR` 與 shutdown。動畫只能表達權威狀態，不能為畫面新增狀態。
- `WAKE` 是喚醒準備：須等喚醒提示及 Conversation start／claim，實際可能持續數秒；尚未開始 listen／ASR。`THINK` 時長也不固定。兩者離開該 state 必須立即停止動畫，文字要保持可讀。
- 開關機使用 fullscreen stable owner；不同 owner 競爭時拒絕且不排隊。動畫可取消、有上限，缺件或失敗回 Blank；不能阻擋 App ready、shutdown、audio 或 LLM。Gemini 只需提供能支援這些規則的視覺與節奏提案，不直接操作 HAL 或 Arbiter。
- Normal 預設黑底白字；觀看／工具與中止的整條深色狀態欄及能力圖示反白見 `docs/implement/m7_display_static.md` §2／D12。小動畫幀保持透明背景，由 Renderer 套用活動色，勿把背景烘焙進圖示幀。圖示須與文字搭配，不靠顏色獨自傳意。避免大面積長時間常亮、快速閃爍及不必要的逐幀更新。現有 POC 草稿與 logo 都不是已採用的產品契約。

若日後需要調整視覺素材，只讀 `docs/display_spec.md` §7、`docs/milestones/M7.md` §9 與 `docs/implement/ch08_display_arbiter.md` §12 的當前契約；不要預讀整個 `docs/` 或歷史。舊 baseline 的 `M7 Deferred` 條目已由 `display_spec.md` §7 對 M7 覆蓋。

## 4. 原先四項視覺設計任務

| 動畫 | 場景與需產出的視覺 | 必須說明的動態邊界 |
| :--- | :--- | :--- |
| `boot` | 開機 Fullscreen；提出簡單、可辨識的啟動圖形及逐格變化，搭配 `啟動中`。不要預設 POC 暫定標誌已核准 | 可在 Normal ready 時中途切換；啟動久等時的靜態／Blank 畫面；失敗回 Blank |
| `shutdown` | 關機 Fullscreen；與 boot 同一視覺語言，最後全黑，搭配 `關機中` | 即使只播出第一幀也能辨識；不得為播完動畫延後 resource stop；任何中斷最後全黑 |
| `wake` | `wake/` 是 WAKE 的 128×128 Main 吊椅場景；`SI-02` StatusBar 吊椅為靜態。文字為 `準備中` | Main 場景可持續數秒、但不靠高頻刷新；轉入 PERCEPTION／終止時立即停止；不能誤示「已開始聽」 |
| `SI-06 think` | `THINK` 的 12×12 單色沙漏翻轉，素材歸 `status_icons/si_06_think/`，並提供完整畫面預覽；文字為 `思考中` | 時長不固定；循環上限與停止後靜態幀；Main 的本回合內容不被動畫清掉 |

原四項先做一套風格一致的視覺動態。開關機圖形可提供至多兩個不同方向供 USER 選擇；每個方向以少量代表幀和可播放預覽說明。若 12×12 單色沙漏在實際像素下不清楚，請展示問題及一個同樣能表達「思考」的單色替代圖形，供 USER 判讀。新增動態圖示只有 §6 的 SI-03 與 SI-05；SI-06 已在原四項內。SI-02 彩色／動態小圖舊稿不進 active runtime。

## 5. 第一輪完成條件

原四項視覺任務的逐格 PNG、`motion.txt` 與可播放預覽已留在 Core／共用檢查資料夾。需要再改稿時，預覽應可讓 USER 在 128×128 原尺寸及放大版查看；若新圖形改動觸發、取消或 fallback，先回到 Core Designer 更新 `display_spec.md` §7，不添加 SHA／digest、簽核或其他行政證據。

## 6. 左側狀態圖示的動態範圍

USER 已定案十種 12×12 圖示 ID；[Core 圖示／動態範圍](m7_display_static.md#8-左側狀態圖示-id-與動態範圍)是當前清單。編號為 `SI-01` 待命、`SI-02` 準備中、`SI-03` 聆聽、`SI-04` 讀取、`SI-05` 觀看、`SI-06` 思考中、`SI-07` 回答、`SI-08` 工具、`SI-09` 終止中、`SI-10` 錯誤。多來源接收與內部 `ACTION rest` 不製作圖示。只有 SI-03／05／06 製作小動畫；其他七款維持靜態。SI-10 選用 D13 重畫圖示。

動畫的逐格檔與 `motion.txt` 留在 Core 的 `src/sbd/core/display/assets/animations/m7/status_icons/si_XX_name/`；SI-03／05 的五幀候選與 SI-06 的單色八幀候選都已存在。SI-03 的麥克風固定，雙側短音波向外移動；SI-05 的眼框固定，眼珠中心→左→中心→右→中心各移一像素。D14 有原尺寸、放大與 128×128 場景 GIF；SI-06 保持 D13，不再修改。SI-02 的舊動態圖示候選移入設計視覺舊稿，不能當成 active runtime asset；`wake/` 的 128×128 Main 場景仍有效。靜態形狀在 `src/sbd/core/display/assets/icons/m7/status_*.png`，缺幀／取消回到同 ID 的靜態圖。右側能力圖示保持靜態，不能混入本任務。小動畫只改左側 StatusBar 圖示，Main 對話不因圖示逐幀重排；動畫在對應活動離開時停止。

預覽沿用 §2 的共用檢查入口；在 `review/04_status_icons/SI-XX_name/` 依 ID 放原尺寸畫面、放大細節與可播放預覽。整條深綠／深黃狀態欄與右側能力圖示反白已選定；D12 色值的實體可辨識性由 Verify 在 Pi／OLED 判讀。SI-03／05 由 Core Designer 製作，SI-06 保持單色版本；SI-01／02／04／07／08／09／10 不製作圖示動畫。正式規格已修入 `docs/display_spec.md` §7，Tester／Developer／Verify 依唯一流程接續。
