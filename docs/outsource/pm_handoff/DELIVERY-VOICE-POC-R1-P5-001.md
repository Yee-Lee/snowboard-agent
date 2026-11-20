# DELIVERY-VOICE-POC-R1-P5-001 — R1 可選音色與 Pi 套用交付

- **ID**: `DELIVERY-VOICE-POC-R1-P5-001`
- **Date**: 2026-11-20
- **From**: Voice POC（依 USER 指示交付）
- **Owner / next action**: Core Designer，安排可選音色的採納處置與必要的受影響整合。
- **Status**: `DELIVERED — CORE INCORPORATION REQUESTED; ORIGINAL VOICE REMAINS DEFAULT`
- **Source commit**: `acac488d4f4f0bfef5ccbc0461dde41e1e0ff48d`（已推送 `origin/voice`）。
- **Tested Core base**: `13c110a34a197b77dcfc5026eefb5c3c5ae2d6a2`。
- **Authoritative input**: USER 要求完成最後風險確認、模型直接送 Pi、讓 Core 可以套用；原始需求見 [Voice POC 提案](proposal_voice_poc.md)。Core 產品採用依[目前階段路由](../../status/current.md)及現行 authority 處理。
- **Exit condition**: Core 記錄採納可選 profile、暫存或不採用的處置；若採納且改動了已驗證內容，完成直接受影響的整合／Pi 驗證後，按既有規則結束此 input。

## 1. 交付結論與使用邊界

P4 已由 USER 決定保留 R1 收尾，停止後續訓練與 Gemini 評聽。R2A／R2B／R3沒有值得採用的改善，均不採用。

R1 已在 Pi 經 Core adapter 合成、生成中斷後重建、真實音訊播放及完整 App 啟動共存檢查。USER 確認喇叭出聲，並在原聲／R1 比較後指出 R1 更悶糊、有被遮罩感。**技術相容結果成立；R1 的音質不列為升級，產品原聲維持預設，R1 僅顯式選用。**

本交付保留原模型的局部字音、英文偏弱及數字／時間前端限制，不保證任意未見句逐字正確。完整 App 檢查的實際範圍是啟動真實 ASR／LLM／TTS，並調用真實 Speak／ALSA；沒有新增收音驅動完整對話、LLM 生成壓力或 M5／M6 驗收的結果。

## 2. 程式、資產與證據的位置

| 交付項目 | 位置與用途 |
| --- | --- |
| Core 套用 patch | source commit 的 `integrations/voice_r1/core-r1.patch`；改 TTS config model、validation、factory、adapter、worker 共 5 檔 |
| 設定工具 | `integrations/voice_r1/configure.py`；從既有產品設定另存 R1 設定，只改 TTS 欄位，保留其他設定及相對路徑語意 |
| 驗證工具 | `integrations/voice_r1/verify_pi.py`、`test_profile.py`；由 operator 明確執行，未掛進產品 startup |
| Pi 版本目錄 | operator 帳號的 `$HOME/voice-r1/r1-20261116/`；下文稱 `R1_ROOT` |
| 模型與依賴 | `$R1_ROOT/assets/model/model-steps-6.onnx`、同 model 目錄的 lexicon／tokens／三個 FST／espeak-ng-data，以及 `$R1_ROOT/assets/vocos-16khz-univ.onnx` |
| 已驗證的 Core 副本 | `$R1_ROOT/core/`，已套上述 patch；原產品 `current` 未替換 |
| 可直接使用的設定 | `$R1_ROOT/config.r1.local.yaml` 選 R1；`$R1_ROOT/config.baseline.local.yaml` 選回原聲 |
| 私有交付索引 | `$R1_ROOT/delivery.json`；含實際完整路徑、既有 runtime 及 source commit，不應把索引內容或私有設定加入 Git |
| 操作細節 | [source commit 的 Core 套用說明](https://github.com/Yee-Lee/snowboard-agent/blob/acac488d4f4f0bfef5ccbc0461dde41e1e0ff48d/docs/voice_poc/README.md) |

模型、Vocos、前端及原始驗證結果已直接送 Pi，沒有進 Git。訓練 checkpoint／教材仍保留於訓練工作站的私有目錄，不是 Pi 推論依賴。移轉邊界已獨立核對一次內容一致，已提交程式與 Pi 驗證程式相同；不另加常態 digest 測試或 startup 核對成本。

## 3. Core 可以如何接手

### 在既有 Pi 上直接啟動交付版本

```sh
R1_ROOT="$HOME/voice-r1/r1-20261116"
APP_PYTHON="$HOME/snowboard-app/current/.venv/bin/python"
sh "$R1_ROOT/core/scripts/run-app.sh" \
  --python "$APP_PYTHON" --config "$R1_ROOT/config.r1.local.yaml"
```

這是前景 App，依原按鈕流程操作，Ctrl+C 正常停止。選回原聲時，把 config 改為 `"$R1_ROOT/config.baseline.local.yaml"`。既有產品目錄、current 指標與原設定均保留。

### 納入 Core 自己的程式樹

採用 source commit 中的 patch 與工具，Core 維持自己的 status／milestone 路由。在 Core checkout 可取出並套用：

```sh
VOICE_REV=acac488d4f4f0bfef5ccbc0461dde41e1e0ff48d
git fetch origin voice
git show "$VOICE_REV:integrations/voice_r1/core-r1.patch" > /tmp/voice-r1-core.patch
git apply --check /tmp/voice-r1-core.patch
git apply /tmp/voice-r1-core.patch
```

Core 若已前進到其他程式內容，先處理實際 patch 差異，並驗證直接受影響部分；本交付沒有驗證未來修改後的 bytes。設定工具與驗證程式也可從同 commit 或 Pi 的 `$R1_ROOT/integration/` 取得。完整設定生成指令見上表操作說明。

R1 profile 使用 `driver: sherpa_matcha`、`voice_profile: r1`、`voice_id: matcha-r1-sid-0` 與 `artifact_lock_path: null`。R1 檔案及 noise 設定走明確的新路徑，既有 baseline profile 與其原驗收結果保留。

| 執行項目 | R1 設定 |
| --- | --- |
| Runtime | 既有 sherpa-onnx／core 1.13.5、NumPy 2.5.2 隔離環境，實際路徑見私有 delivery.json |
| 合成 | ODE6 在 ONNX 內；noise0、sid0、speed1、length_scale1，CPU 2 threads |
| 前端／停頓 | 原 lexicon／tokens／FST／espeak；max_num_sentences1、沿用 silence_scale0.2 |
| PCM | 16 kHz mono S16_LE，沿用 Core Speak、音訊轉換及中斷／重建介面 |
| 增益 | 每句單一參考增益 +7.7033 dB，必要時整句降低以留 0.95 峰值空間；無 EQ 或壓縮 |

## 4. 已完成的 Pi 檢查與證據

所有下列 locator 均位於 `$R1_ROOT`；本機私有副本留於 Voice checkout 的 `private-evidence/voice-poc/runs/p5_r1_20261120/`。

| 檢查／觀察 | 結果 | Locator |
| --- | --- | --- |
| 受影響 TTS／config 與 R1 profile | 41 項通過 | `unit-01.log` |
| 設定工具 | 只有 TTS 欄位變更、原設定保留 | `config-check.json` |
| R1 短長句／中英／開發句及重複使用 | 6 次生成通過；首 PCM 約 0.56–0.97 秒，RTF 約 0.16–0.21，TTS 高水位約 236 MiB | `standalone-01/result.json` |
| 生成中斷／重建／再次生成／停止 | 通過；自身子程序釋放 | `standalone-01/result.json` |
| 真實 ASR／LLM／TTS 啟動共存及 Speak 播放 | 通過；首次 App 啟動約 12.59 秒，Speak 至 drain 約 4.45 秒，TTS 高水位約 244 MiB，exit0 | `app-01/result.json` |
| R1 重播與原聲比較 | 兩者皆可播放及正常停止 | `app-replay-01/result.json`、`app-baseline-01/result.json` |
| USER 要求的額外實聽 | 3 組、每組原聲／R1，共 6 段完成；R1 悶糊限制保留 | `paired-playback-01.json` |

Core worker 是按輸入片段整段合成後交出 PCM；首 PCM 數字不代表聲學串流首段或全流程語音反應時間。記憶體為 TTS 程序 RSS 高水位，不是整機或 LLM 推論峰值；啟動快取條件不同，原聲／R1 啟動時間不作模型因果比較。

## 5. Core requested action

1. 接收本交付為可選 R1 音色及已驗證實作輸入，保留原聲預設與已知品質限制。
2. 決定是否納入可選 profile；若納入產品，依既有 `Design → Test Spec → Developer → Verify` 處理實際變更，復用相同內容已有的適用證據，只補直接受影響部分。
3. 若暫不採用，保留 source commit 與 Pi 版本目錄即可，不重啟 P4 訓練或要求 Gemini 重聽全集。Core 完成處置後依現有 pm_handoff 流程更新狀態／移入 history。

本文件只交付現有成果與接手操作，不改寫 Core current gate、產品 TTS baseline 或既有 Accepted 結果。
