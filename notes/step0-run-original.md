# Step 0 メモ：本家 Zero-App OS をリモートの Ubuntu で動かす

状態：**未実施**（あとでやる）

## 方針

- リモートの Ubuntu（x86 + KVM）で QEMU を動かす
- 画面は QEMU の VNC 出力を、SSH トンネル経由で Mac から見る
- ビルドは不要。Hugging Face にビルド済みのファイルがある（2026-12-03 にファイル一覧で確認）
  - `os/zero-app-os.elf`（OS 本体）
  - `zappm/minicpm5-2b-zeroapp-v21-q8_0.zappm`（重み、約 2.5GB）

## 1. Ubuntu 機の条件を確認する

```bash
uname -m; nproc; free -g; ls -l /dev/kvm; grep -o -w -E 'avx2|fma|f16c' /proc/cpuinfo | sort -u
```

- [ ] `x86_64` と出る
- [ ] `/dev/kvm` がある（Ubuntu 自体がクラウドの VM だとないことがある）
- [ ] `avx2`、`fma`、`f16c` の 3 つが全部出る
- [ ] メモリの空きが 4GB 以上

## 2. QEMU を入れて、ファイルを取ってくる

```bash
sudo apt install -y qemu-system-x86
```

```bash
mkdir -p zeroapp/os zeroapp/zappm && cd zeroapp && curl -L -o os/zero-app-os.elf https://huggingface.co/alesha-pro/I-Deleted-Linux-ZeroApp-2B/resolve/main/os/zero-app-os.elf && curl -L -o zappm/minicpm5-2b-zeroapp-v21-q8_0.zappm https://huggingface.co/alesha-pro/I-Deleted-Linux-ZeroApp-2B/resolve/main/zappm/minicpm5-2b-zeroapp-v21-q8_0.zappm
```

ファイルの大きさを確かめる。下の `size=` と一致している必要がある。

```bash
stat -c %s zappm/*.zappm
```

## 3. 起動する（VNC に出力）

README のコマンドの最後に `-display vnc=127.0.0.1:0` を足したもの。`-smp` は `nproc` 以下にする。

```bash
qemu-system-x86_64 -enable-kvm -cpu host \
  -machine pc,nvdimm=on -smp 16 \
  -m 3G,slots=2,maxmem=8G -vga std \
  -object memory-backend-file,id=zmodel,mem-path=zappm/minicpm5-2b-zeroapp-v21-q8_0.zappm,size=2684620800,readonly=on \
  -device nvdimm,id=nv1,memdev=zmodel,unarmed=on \
  -kernel os/zero-app-os.elf \
  -display vnc=127.0.0.1:0
```

## 4. Mac から画面を見る

```bash
ssh -L 5900:127.0.0.1:5900 ubuntu-host
```

```bash
open vnc://localhost:5900
```

- Mac 標準の画面共有がパスワードなしの VNC を嫌がる場合は、TigerVNC などを使う
- VNC は 127.0.0.1 だけで待ち受けるので、外からは見えない

## 見るべきところ

1. 左に流れるアセンブリ：アプリが画面をどう描いているか（KPi-ABI の参考）
2. 落ちたときの画面：例外の情報を AI にどんな形で返しているか（Step 2 の参考）
3. 数字キー「2」のデモ：壊れたマンデルブロを AI が直す様子
4. 自由なお題（「clock」など）：成功するか、何分かかるか

## 記録欄

- 実施日：
- Ubuntu 機の CPU / コア数 / KVM の有無：
- 起動できたか：
- 試したお題と結果：
- 気づいたこと：
