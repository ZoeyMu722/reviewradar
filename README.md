# ReviewRadar

[Project website and interactive example](https://taloos113.github.io/reviewradar-showcase/) · [Source data](https://www.kaggle.com/datasets/reisdrj/finaldata)

Ping Li, Zongyu Mu, and Yongli Bao · CS 547 / DS 547 Information Retrieval

ReviewRadar searches Yelp reviews for Philadelphia restaurants. Adjust the Food, Service, and Atmosphere weights to rerank results, inspect supporting and contradicting review excerpts, and use Qwen to generate a comparison with review citations. The project builds the Philadelphia review subset from the source archive using a fixed random seed.

## 1. Install dependencies

Use 64-bit Python 3.12. After cloning the repository, open a terminal in the directory containing `requirements.txt`. Installing dependencies and downloading models for the first time requires access to PyPI and Hugging Face.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
$rrPython = ".\.venv\Scripts\python.exe"
$rrHf = ".\.venv\Scripts\hf.exe"
& $rrPython -m pip install --upgrade pip
& $rrPython -m pip install -r requirements.txt huggingface_hub
& $rrPython -c "import faiss, gradio; print('FAISS', faiss.__version__); print('Gradio', gradio.__version__)"
```

`requirements.txt` includes `faiss-cpu`, `gradio`, NumPy, PyTorch, and Transformers. The project was tested on Windows 11 with Python 3.12.10, FAISS 1.16.0, and Gradio 6.32.0.

### macOS and Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt huggingface_hub
.venv/bin/python -c "import faiss, gradio; print('FAISS', faiss.__version__); print('Gradio', gradio.__version__)"
```

For the commands below, use `.venv/bin/python` in place of `& $rrPython` and `.venv/bin/hf` in place of `& $rrHf`. The verified setup used Windows.

## 2. Download MiniLM and Qwen

Download both public models into your local Hugging Face cache.

```powershell
& $rrHf download sentence-transformers/all-MiniLM-L6-v2 config.json model.safetensors tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt
& $rrHf download Qwen/Qwen2.5-0.5B-Instruct config.json generation_config.json model.safetensors tokenizer.json tokenizer_config.json vocab.json merges.txt
```

## 3. Prepare the data

Download the ZIP from the [Philadelphia dataset page](https://www.kaggle.com/datasets/reisdrj/finaldata), save it as `finaldata.zip` in the repository root, and run the data preparation script.

```powershell
& $rrPython prepare_data.py --archive finaldata.zip
```

The script generates `data/philadelphia_yelp.csv` and its manifest. Keep the dataset local and consult the source terms of use.

## 4. Verify and launch

```powershell
& $rrPython verify_project.py --local-only
& $rrPython gradio_app.py --local-only
```

Open [http://127.0.0.1:7860](http://127.0.0.1:7860). The first verification run computes and caches review embeddings, which can take a few minutes. Qwen loads the first time you request an explanation. Keep the terminal open while the app runs. Press `Ctrl+C` to stop it. If port 7860 is in use, add `--port 7861` to the launch command and open [http://127.0.0.1:7861](http://127.0.0.1:7861).

To test the app, search for `quiet Italian restaurant with excellent food`. Set the Food, Service, and Atmosphere weights to `1 / 0 / 5` and search, then repeat with `5 / 0 / 1`. Expand an excerpt to see its review ID, then try **Compare top two** and **Generate cited Qwen explanation**.

If startup on Windows reports that `socksio` is missing, finish downloading the models, then clear the proxy variables in the current PowerShell session and launch the app offline. This affects only the current session and its child processes.

```powershell
Remove-Item Env:ALL_PROXY,Env:HTTPS_PROXY,Env:HTTP_PROXY -ErrorAction SilentlyContinue
$env:NO_PROXY = '127.0.0.1,localhost'
& $rrPython gradio_app.py --local-only
```

## 5. Check the ranking logic

Run `python -m unittest -v test_evidence` inside the activated environment. The tests exercise negation, ordering, and verbatim evidence citations with synthetic input. The [public website](https://taloos113.github.io/reviewradar-showcase/) includes an interactive example that runs entirely in a browser.
