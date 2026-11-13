# ReviewRadar

在 Philadelphia 的 Yelp 评论中搜索餐厅，按 Food、Service 和 Atmosphere 调整排序，查看正反证据，并用 Qwen 生成带评论引用的对比。项目使用固定种子从原始数据构建 Philadelphia 评论子集。

## 1. 安装项目依赖

推荐使用 64 位 Python 3.12。克隆仓库后，在包含 `requirements.txt` 的目录打开终端。首次安装与下载模型需要访问 PyPI 和 Hugging Face。

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
$rrPython = ".\.venv\Scripts\python.exe"
$rrHf = ".\.venv\Scripts\hf.exe"
& $rrPython -m pip install --upgrade pip
& $rrPython -m pip install -r requirements.txt huggingface_hub
& $rrPython -c "import faiss, gradio; print('FAISS', faiss.__version__); print('Gradio', gradio.__version__)"
```

`requirements.txt` 包含 `faiss-cpu`、`gradio`、NumPy、PyTorch 和 Transformers。项目在 Windows 11、Python 3.12.10、FAISS 1.16.0 和 Gradio 6.32.0 上通过验证。

### macOS / Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt huggingface_hub
.venv/bin/python -c "import faiss, gradio; print('FAISS', faiss.__version__); print('Gradio', gradio.__version__)"
```

以下 PowerShell 命令在 macOS / Linux 上可用 `.venv/bin/python` 替换 `& $rrPython`，用 `.venv/bin/hf` 替换 `& $rrHf`。macOS / Linux 的命令未在本次交付环境实测。

## 2. 下载 MiniLM 和 Qwen

以下两个公开模型可直接下载到当前用户的 Hugging Face 缓存。

```powershell
& $rrHf download sentence-transformers/all-MiniLM-L6-v2 config.json model.safetensors tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt
& $rrHf download Qwen/Qwen2.5-0.5B-Instruct config.json generation_config.json model.safetensors tokenizer.json tokenizer_config.json vocab.json merges.txt
```

## 3. 准备数据

从 [Philadelphia 数据源](https://www.kaggle.com/datasets/reisdrj/finaldata) 下载原始 ZIP，保存为 `finaldata.zip`，然后在项目根目录运行：

```powershell
& $rrPython prepare_data.py --archive finaldata.zip
```

脚本生成 `data/philadelphia_yelp.csv` 和对应的清单。请在本地保存数据，并查阅数据源的使用条款。

## 4. 验证并启动

```powershell
& $rrPython verify_project.py --local-only
& $rrPython gradio_app.py --local-only
```

打开 http://127.0.0.1:7860。首次验证会为评论计算并缓存向量，可能需要几分钟。第一次点击解释时会加载 Qwen。运行期间请保留终端，结束时按 Ctrl+C。如果端口被占用，启动时加 `--port 7861`，再打开 http://127.0.0.1:7861。

可用 `quiet Italian restaurant with excellent food` 验证。先把 Food / Service / Atmosphere 设为 1 / 0 / 5，再设为 5 / 0 / 1，分别搜索。展开摘录查看 Review ID，然后点 **Compare top two** 和 **Generate cited Qwen explanation**。

如果 Windows 上启动时报 `socksio` 缺失，可在模型下载完成后，在同一个 PowerShell 窗口临时移除代理变量，再离线启动。此操作仅影响当前窗口和它启动的进程。

```powershell
Remove-Item Env:ALL_PROXY,Env:HTTPS_PROXY,Env:HTTP_PROXY -ErrorAction SilentlyContinue
$env:NO_PROXY = '127.0.0.1,localhost'
& $rrPython gradio_app.py --local-only
```

## 5. Project report

See [the project report](ReviewRadar_Project_Report.md) for evaluation results by configuration.
The evaluation scripts are included. Reproduction from the original judgment files requires
the separate course submission package.

[Project overview](project.html)
