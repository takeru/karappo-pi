# Step 1 メモ：脳の候補を測る

状態：**未実施**

ねらい：[PLAN.md の「脳の選び方」](../PLAN.md#脳の選び方) の候補から、見習いを 1 つ選ぶ。決め手は次の 3 つ。

1. **素の正答率**：卒業試験の 10 問を素のまま（v0）解ける割合が 5〜30% か
2. **Air で学習が続くか**：1〜2 時間続けて学習しても、一晩に収まる速さが残るか。長い例でメモリがあふれないか
3. **1080 Ti で動くか**：llama.cpp で正しく、十分な速さで書けるか

モデル名・リポジトリ名・コマンドの引数は 2026 年 12 月時点の調べで、**実行前に確認**します（新しいモデルは名前や道具の対応がよく変わるため）。

## 測る順番

| 順 | どこで | 何を | だめなら |
|---|---|---|---|
| A | 1080 Ti | 候補が llama.cpp で動くか、速さ | その候補を外す |
| B | Mac（短時間） | 4bit にして LoRA が数十歩回るか、長さごとのメモリ | 長さを縮める / 候補を外す |
| C | 1080 Ti + Mac | 卒業試験 10 問の素の正答率 | 5〜30% から外れたら大きさを変える |
| D | Mac（1〜2 時間） | 熱で速さがどこまで落ちるか | 2B に下げる / 4B は週末だけ |
| E | 両方 | 学習の往復（SFT → 合体 → GGUF → 1080 Ti） | 変換のどこで腕が落ちたか切り分ける |

A と B は短いので先に済ませ、通った候補だけ C と D に進めます。

候補（上から順に試す）：Qwen3.5-4B、Qwen3.5-2B、（ライバル）Qwen3.5-9B、控えに Gemma 4 E4B / E2B、Qwen3-4B。

---

## A. 1080 Ti で動くか

```bash
# Pascal（sm_61）向けに CUDA でビルド
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=61
cmake --build build -j --config Release
git rev-parse HEAD; nvidia-smi --query-gpu=driver_version --format=csv; nvcc --version | tail -1
```

- [ ] 動いた組み合わせ（llama.cpp のコミット・ドライバ・CUDA）を記録した

各候補の GGUF（Q4_K_M と Q8_0）を用意して、速さを測ります。

```bash
# 例：Hugging Face の GGUF を取ってきて速さを測る（リポジトリ名は要確認）
./build/bin/llama-bench -hf <GGUF のリポジトリ>:Q4_K_M -ngl 99 -p 2048 -n 512
```

- [ ] 読み込みでエラーが出ない（Qwen3.5 は新しい仕組みなので、ここが最初の関門）
- [ ] 出てくる文がこわれていない（短い質問を 1 つ投げて目で見る）
- [ ] `pp`（読む速さ）と `tg`（書く速さ）を表に記録した

次に `llama-server` を立てて、同時に何本書かせると合計で何 tok/s 出るかを見ます。

```bash
./build/bin/llama-server -hf <GGUF のリポジトリ>:Q4_K_M -ngl 99 -c 32768 -np 4 --host 0.0.0.0 --port 8080
```

- Qwen 系は **「考える」モードを切る**（長い思考の文が出ると、試行の数が大きく減る）。リクエストに `"chat_template_kwargs": {"enable_thinking": false}` を付ける
- `-np`（同時に書く本数）を 1・2・4・8 と変えて、合計の tok/s を記録する

| モデル | 量子化 | VRAM | pp tok/s | tg tok/s（1 本） | 合計 tok/s（-np 4） | 備考 |
|---|---|---|---|---|---|---|
| Qwen3.5-4B | Q4_K_M | | | | | |
| Qwen3.5-2B | Q4_K_M | | | | | |
| Qwen3.5-9B | Q4_K_M | | | | | ライバル |
| （控え） | | | | | | |

---

## B. Mac で LoRA が回るか（短時間）

準備：

```bash
cd ~/proj/karappo-pi
python3 -m venv .venv && source .venv/bin/activate
pip install -U mlx-lm
python -c "import mlx_lm, mlx.core as mx; print(mlx_lm.__version__, mx.__version__)"

# 4bit に縮める（元の精度のモデルは、あとで合体に使うので残す）
mlx_lm.convert --hf-path Qwen/Qwen3.5-4B -q --q-bits 4 --mlx-path models/qwen35-4b-4bit
```

学習データは、実際の修復に近い長さのダミーで十分です（中身の正しさはここでは問わない）。`data/dummy/train.jsonl` と `valid.jsonl` に、`{"messages": [...]}` の形で 200 件ほど。長さは 1,000・2,000・4,000 トークンの 3 種類を用意します。

```bash
# 長さを変えて、それぞれ 50 歩だけ回す
for L in 1024 2048 4096; do
  mlx_lm.lora --model models/qwen35-4b-4bit --train --data data/dummy \
    --batch-size 1 --num-layers 8 --iters 50 --max-seq-length $L \
    --grad-checkpoint --adapter-path runs/b-$L 2>&1 | tee runs/b-$L.log
done
```

- [ ] 各長さで、出力の `Tokens/sec` と `Peak mem` を記録した
- [ ] メモリがあふれた長さを記録した（Qwen3.5-4B は 1,024 であふれた報告あり。M4 Max 36GB、2026 年 5 月）
- [ ] LoRA がかかった層の数・学習するパラメータ数が、ほかのモデルと比べて少なすぎないか見た（Qwen3.5 は層の名前が普通と違う）

あふれたときに試すこと：

- GPU が使えるメモリの上限を上げる：`sudo sysctl iogpu.wired_limit_mb=19456`（約 19GB。再起動で戻る。ほかのアプリを閉じておく）
- `--num-layers` を減らす
- mlx / mlx-lm を新しい版にする
- それでもだめなら、長さの上限を決めて、それより長い例を学習から外す（切り捨てた割合を記録）

| モデル | 長さ | Tokens/sec | Peak mem | あふれた？ |
|---|---|---|---|---|
| Qwen3.5-4B | 1024 | | | |
| Qwen3.5-4B | 2048 | | | |
| Qwen3.5-4B | 4096 | | | |
| Qwen3.5-2B | … | | | |

---

## C. 卒業試験 10 問の素の正答率

- [ ] **10 問を先に決めて固定する**（まだない。模様・カウンタ・跳ねるボールなど、PLAN の「たぶんできる」帯から。問題文と、KPi-ABI を説明する共通のプロンプトを `exam/` に置く）
- 各問を 5 回ずつ書かせる（温度 0.7、種は固定して記録）。1 モデルあたり 50 本
- 判定はこの時点では 2 段だけ（実行はまだしない）
  1. **アセンブルに通る**：Mac なら `brew install aarch64-elf-binutils` のあと `aarch64-elf-as -march=armv8-a app.s -o app.o`
  2. **KPi-ABI を守っていそうか**：`frame` があるか、`svc` を勝手に使っていないか、`x30` と sp の扱いなど。最初は人の目で、ずれの種類をメモする

| モデル | アセンブルに通った | ABI もよさそう | 問題ごと（10 問） | メモ |
|---|---|---|---|---|
| Qwen3.5-4B | /50 | /50 | | |
| Qwen3.5-2B | /50 | /50 | | |
| Qwen3.5-9B | /50 | /50 | | ライバル |

読み方：

- 「ABI もよさそう」が **5〜30%** に入るモデルを見習いにする
- 0% に近い → 大きいほうに替える
- 50% を超える → 小さいほうに替えるか、問題を難しくする
- 実機で動かす本当の正答率は Step 3 から。ここは「出発点の目安」

---

## D. Air で 1〜2 時間続けて学習する（熱の試験）

B で通った長さで、**同じ条件のまま 1〜2 時間**回します。ファンがないので、最初の数分の速さは当てになりません。

```bash
# 端末 1：学習（歩数は 1〜2 時間かかるように B の速さから決める）
mlx_lm.lora --model models/qwen35-4b-4bit --train --data data/dummy \
  --batch-size 1 --num-layers 8 --iters 2000 --max-seq-length 2048 \
  --grad-checkpoint --steps-per-report 10 --adapter-path runs/d \
  2>&1 | while IFS= read -r l; do echo "$(date +%H:%M:%S) $l"; done | tee runs/d.log

# 端末 2：1 分ごとに熱の状態を記録（CPU_Speed_Limit が 100 から下がったら熱で絞られている）
while true; do echo "$(date +%H:%M:%S) $(pmset -g therm | tr '\n' ' ')"; sleep 60; done | tee runs/d-therm.log
```

- 置き方を記録する（机に平置き / 立てて置く / 冷却台）。できれば 2 通り試す
- 電源につないで、ふたは開けたまま
- 部屋の温度も 1 行メモ

記録すること：

- [ ] 最初の 5 分と、30 分・60 分・90 分の `Tokens/sec`
- [ ] 速さが落ちはじめた時刻と、落ち着いた値
- [ ] 落ち着いた値で、一晩（たとえば 6 時間）に何トークン学習できるか

| モデル | 置き方 | 最初 tok/s | 60 分 tok/s | 落ち着いた値 | 一晩で学べる量 |
|---|---|---|---|---|---|
| Qwen3.5-4B | 平置き | | | | |
| Qwen3.5-4B | 立てて / 冷却台 | | | | |
| Qwen3.5-2B | | | | | |

読み方：PLAN の「② 鍛える」の時間の見積もりを、落ち着いた値で置き換えます。4B が一晩に収まらなければ、毎晩は 2B、4B は週末だけにします。

---

## E. 学習の往復

D の LoRA（または短い学習）で、一度だけ最後まで通します。

```bash
# 元の精度（bf16）のベースに合体する（4bit のベースには合体しない）
mlx_lm.fuse --model Qwen/Qwen3.5-4B --adapter-path runs/d --save-path models/qwen35-4b-v0test

# 1080 Ti 側（または Mac 側）で GGUF にして縮める
python llama.cpp/convert_hf_to_gguf.py models/qwen35-4b-v0test --outtype bf16 --outfile v0test-bf16.gguf
./build/bin/llama-quantize v0test-bf16.gguf v0test-q4_k_m.gguf Q4_K_M
./build/bin/llama-quantize v0test-bf16.gguf v0test-q8_0.gguf Q8_0
```

- [ ] 各段階（4bit + LoRA → 合体 → GGUF bf16 → Q8 → Q4）で同じ短い確認問題を通し、答えが大きく変わらないか見た
- [ ] 合体と変換にかかった時間、メモリの最大を記録した
- [ ] 1080 Ti の llama-server で読み込めた

---

## 結果をまとめる先

測った数字は、この表を埋めたうえで PLAN.md の「推測」を「実測」に置き換えます。決めたモデルと理由は PLAN.md の「脳の選び方」に 1 行で残します。
