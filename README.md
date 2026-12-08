# ReviewRadar

[Public project website](https://taloos113.github.io/reviewradar-showcase/) · [Public code and setup guide](https://github.com/taloos113/reviewradar-showcase)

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

### Other ways to run the search

```powershell
# Command-line search with custom weights
& $rrPython reviewradar.py "quiet Italian restaurant with excellent food" --food 1 --service 0 --atmosphere 5 --local-only
# Summary of the prepared subset
& $rrPython reviewradar.py --audit
# Lightweight HTML demo without Gradio (add --rag-model Qwen/Qwen2.5-0.5B-Instruct for explanations)
& $rrPython app.py --local-only
```

## 5. Run the tests

The tests use a small temporary CSV and a stand-in encoder, so they need neither the dataset nor the models.

```powershell
& $rrPython -m unittest test_evidence test_pipeline
```

## 6. Evaluation workflow

Each command refuses to overwrite existing outputs so completed labels are never lost.

```powershell
# 1. Pool and blind the top five restaurants from both rankers for the test queries
& $rrPython evaluate.py pool --local-only --output evaluation/run
# 2. Fill in relevance (0, 1, 2) and insufficient_evidence (yes, no) in evaluation/run/judgments.csv, then:
& $rrPython evaluate.py score evaluation/run
& $rrPython evaluate.py diagnostics evaluation/run
# 3. Agreement between two reviewers who labeled copies of the same judgments file
& $rrPython annotation_agreement.py reviewer_a.csv reviewer_b.csv
# 4. Evidence classifier: sample excerpts, label each as support, contradict or unknown, then score
& $rrPython evaluate.py evidence-sample evaluation/run/judgments.csv evaluation/evidence.csv
& $rrPython evaluate.py evidence-score evaluation/evidence.csv
# 5. Qwen claims: collect, fill in claim_supported (yes, no), then score
& $rrPython evaluate_explanations.py collect --local-only --output evaluation/claims.csv
& $rrPython evaluate_explanations.py score evaluation/claims.csv
```

## 7. Project report

See [the project report](ReviewRadar_Project_Report.md) for evaluation results by configuration. The repository includes the evaluation scripts. Reproducing the reported scores from the original judgment files requires the separate course submission package.

[Project overview](project.html)
