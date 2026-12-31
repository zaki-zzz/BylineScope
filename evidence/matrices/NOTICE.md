# Source and modifications · 数据来源与改动

Meera Desai, Sang T. Truong, Hanna Wallach, Alex Chouldechova, A. Feder Cooper, Jean Garcia-Gathright, Daniel E. Ho, Abigail Z. Jacobs, Sanmi Koyejo, Nicholas Pangakis and Angelina Wang (2026). [What AI Benchmarks Actually Measure: Adapting Convergent and Discriminant Validity to Interrogate Fifty-Six AI Benchmarks](https://arxiv.org/abs/2609.08812).

[Dataset card](https://huggingface.co/datasets/madesai/what-ai-benchmarks-actually-measure) · [Score files at the pinned revision](https://huggingface.co/datasets/madesai/what-ai-benchmarks-actually-measure/tree/312b2fc765628cadbdc6117afee77f76803f2ba1/scores) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

These six derived matrices retain the source model headers and item keys. We sorted items by key, encoded the published 0/1 values as digits and SQL NULL as a hyphen, and stored each task as `[model_names, [[item_key, score_string], ...]]`. Each character belongs to the corresponding model column. Use keys within a task only. [sources.json](sources.json) lists SHA-256 digests of the original Parquet files and these LF-normalized JSON derivatives, shared under the same license.

BylineScope constructed all tables, rounded comparisons and edits in this experiment. The authors of the source data did not report these comparisons. No endorsement is implied.

以上六份得分矩阵保留原始模型名和题目键，按键排序，每个字符对应一个模型，连字符代表缺失。转换后的数据沿用 CC BY 4.0。实验中所有检验及改动均由 BylineScope 构造。
