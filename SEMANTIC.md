# 可选的本机多语言检索 / Optional local multilingual retrieval

## 用途

已分段的两篇文章可以在本机用多语模型找出语义相近的段落。适合回看字面重叠少、译法不同的内容。即使两边毫不相关，每个左段仍会列出右侧得分最高的三段或全部可用段落。请回看原文、引用、版本和上下文，不要把候选数、余弦值或排名当作重复发表的概率。

常规对照无需安装模型。以下步骤只用于额外的语义候选。首次准备需要联网下载公开数据和 Python 包。准备好后，程序只读取指定目录中的两份本地文件，不请求在线推理服务。

## 一次性准备 / One-time setup

使用独立安装的 Python 3.11–3.13 和系统支持的 CPU 轮子。建议使用 64 位 x86 与 AVX2。命令从含 `semantic_pairs.py` 的解压目录运行。Windows 便携版内置解释器不需要改动。请把模型和私人资料放在源代码目录外。

The default comparison needs no model. For optional local retrieval, use a separate Python 3.11–3.13 installation with compatible CPU wheels. The tested platform is Windows x64, Python 3.13. Run these commands in the extracted app directory. Keep private materials and model files outside the source tree. The initial downloads contact PyPI and Hugging Face. No model downloads occur at scoring time.

### 1. 下载或校验模型 / Download or verify the model

首次使用运行 `--download`。已有模型时只运行 `--verify` 即可离线校验。下载器默认在用户主目录新建 `BylineScope-model`。它仅在显式指定 `--download` 时联网，向原发布方请求下表中两份固定版本文件（约 128 MB）。两个文件的大小和 SHA-256 都通过校验后，模型目录才会出现。下载器不上传文章、不安装 Python 包，也不覆盖已有目录。

Run `--download` once, or just `--verify` for an existing installation. Only the explicit download contacts Hugging Face. The tool checks both file sizes and SHA-256 digests before publishing the folder under your home directory. It leaves existing folders untouched. The download requests carry no article text. Install Python packages separately in step 2.

**Windows PowerShell**

```powershell
py -3.13 -B -X utf8 fetch_encoder.py --download
py -3.13 -B -X utf8 fetch_encoder.py --verify
```

**macOS / Linux**

```sh
python3 -B -X utf8 fetch_encoder.py --download
python3 -B -X utf8 fetch_encoder.py --verify
```

自定义目录时，请先建好上级目录。给两条命令都加上 `--output "D:/Models/BylineScope-model"`，并在后续 `--semantic-dir` 或 `--model-dir` 中使用相同路径。也可以从[原发布方](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42)手动下载，按下表保存文件后运行 `--verify`。

For a custom location, append `--output PATH` to both commands. Choose an existing parent directory and use the same model path for `--semantic-dir` or `--model-dir` below. For manual setup, save both files from the pinned publisher links below (about 128 MB total), preserving their relative paths, then run `--verify`.

| 模型目录下的路径 / Relative path | SHA-256 |
| --- | --- |
| [tokenizer.json](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/tokenizer.json?download=true) | `2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8` |
| [onnx/model_quint8_avx2.onnx](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/onnx/model_quint8_avx2.onnx?download=true) | `98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f` |

### 2. 安装可选依赖并启动界面 / Install optional dependencies and start the local UI

如果 pip 找不到适用的二进制包，请使用受支持的 Python 版本和平台。If pip has no compatible wheel, choose a supported Python interpreter and platform.

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-semantic.txt
.\.venv\Scripts\python.exe -B -X utf8 serve.py --semantic-dir "$HOME\BylineScope-model"
```

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-semantic.txt
.venv/bin/python -B -X utf8 serve.py --semantic-dir "$HOME/BylineScope-model"
```

在两侧输入材料后，点击语义检索才会把段落发给本机的 Python 进程。分词器与权重的长度和 SHA-256 由程序在读入时核对。未开启 `--semantic-dir` 时该接口不可用。只运行下面的命令行流程也可以。

The optional endpoint is enabled only when you pass `--semantic-dir`. Scoring reads both sets of paragraphs in the local Python process. It verifies the byte length and SHA-256 of each pinned model file before parsing it. No API key is required. Use the CLI instead if you prefer a separate offline environment.

## 命令行 / CLI

从页面导出分段文件，或将以下虚构示例按 UTF-8 保存为 `input.json`。Export the paragraphs from the app or save this synthetic example as UTF-8.

```json
{
  "schema": "paragraphs/1",
  "left": ["服务器在每个事务结束后将日志写入磁盘。"],
  "right": [
    "Fog reduces visibility at night.",
    "The server writes its logs to disk when a transaction completes.",
    "The kitchen serves tea."
  ]
}
```

```powershell
.\.venv\Scripts\python.exe -B -X utf8 semantic_pairs.py input.json --model-dir "$HOME\BylineScope-model" --out candidates.json
```

```sh
.venv/bin/python -B -X utf8 semantic_pairs.py input.json --model-dir "$HOME/BylineScope-model" --out candidates.json
```

示例的第二句应排在第一位，索引为 `b=1`。请使用新的输出文件名。分段 JSON 含完整原文，也请将包含摘要的报告按敏感资料保管。相同的段落文本可通过摘要关联。重新排序、修改空格或替换段落后，请重新生成结果。

The transaction sentence should rank first, with zero-based index `b=1`. Choose a fresh output filename. The input contains the full text. The output contains linkable hashes and scores. Keep both private. Any change to the paragraph order or text, including whitespace, requires a fresh comparison.

## 算法与边界 / Method and limits

- 每边 1–240 段，每段最多 2000 个 Unicode 码点。CLI 文件最多 16 MiB，本机网页的语义请求最多 4 MiB。每段按[模型卡](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)取开头至多 128 个分词单元，包含特殊标记。截断位置在 `leftTruncated` 与 `rightTruncated` 中列出，从 0 起算。后半段没有参与计算时请先切短再重试。
- 量化 ONNX 按段运行，防止同批的其他段落影响动态量化。用注意力掩码对输出向量求均值并作 L2 归一化。按余弦相似度降序取每个左段最接近的三个右段。重复右段可能同时出现，同分按原次序排列。短句、共同背景、领域行话、否定词、近似数字都可能误导检索。
- `semantic-pairs/1` reports carry the model revision, file digests, package versions, exact per-paragraph UTF-8 hashes, zero-based truncation indices and pairs `{a,b,score}`. Each side accepts 1–240 nonblank strings of up to 2000 Unicode code points each. Input size limits are 16 MiB for the CLI and 4 MiB for the local web route.
- The [publisher's model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) describes masked mean pooling and the 128-token limit. We run a single paragraph per CPU inference, normalize each pooled vector, then rank right paragraphs by cosine in [−1, 1]. We retain up to three per left paragraph and break ties by input order. Long text loses its tail. Split flagged paragraphs and inspect the original wording, units, negations, citations and versions. No real-world accuracy estimate or acceptance threshold is supplied.

Use `python -B -m unittest test_semantic_pairs` for the offline contract tests. They exercise input limits, model pins, hashes and ranking with test doubles. The CLI example above exercises the actual model.
