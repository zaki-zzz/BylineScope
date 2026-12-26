# 全球机构与实验室 · Global institutions

[English](#english) · [返回首页 / Home](README.md)

下载通用 ZIP 并完整解压，双击 `index.html`，点「作者与论文 → 全球机构与实验室」。无须登录或安装 Python。可将本地页面地址以 `#institutions` 结尾，直接打开机构目录。

![微软亚洲研究院的名称来源、地区、编号和上级机构 / Local institution detail with source labels and parent link](byline-atlas.png)

## 试一次机构对照

1. 输入 `微软亚洲研究院` 或 `https://ror.org/0300m5276`，点检索。点机构名称，展开别名、登记地区、上级和下级机构。再点 Microsoft，可沿原始登记关系继续浏览。
2. 选择「加入清单」。切换到「中国香港」，输入 `香港大学`，检索后加入第二家机构。改看「中国澳门」或「中国台湾」时，清单仍会保留。选择快捷入口会重置其他筛选条件。
3. 导出 CSV 或 JSON。清单最多保存 50 个不同的 ROR 编号，重名机构可以共存。「释放目录内存」卸载索引并保留本页清单。关闭或刷新页面前请下载。
4. 如需查公开署名，自行运行 `start.cmd` 或 `sh start.sh`，在服务页面点「查关联署名」。这会使用机构编号请求 DBLP。另有「联网查 ROR 与实验室官网」入口。点击外部来源链接会离开本地页面。

**具体核查由使用者完成。** 机构检索、上下级浏览和导出都在浏览器内完成。工具不会自动抓取机构成员、提交材料或为人员打分。请按论文发表当年的材料核对署名。一个登记关系不能证明某人任职。FAIR 的快捷入口指向 Meta，查找具体实验室时可再看官网。

## 数据范围

| 本地数据 | 口径 |
| --- | --- |
| 149,903 家机构 | [ROR v2.17，2026-12-14](https://doi.org/10.5281/zenodo.25205091) 共 153,858 条。保留 active，排除 2,488 条 inactive 和 1,467 条 withdrawn。覆盖各学科的教育机构、企业、研究设施、政府机构等。 |
| 232 个地点代码 | 界面提供 229 个国家或地区筛选项。中国选项涵盖 8,946 个不同编号，可选 31 个内地省级地区以及单列的中国香港、中国澳门、中国台湾。导出保留源地点代码。 |
| 25,715 家有上级机构记录 | 下级列表按直接上级编号反向建立。未列明的关系留空。146 家机构有多处登记地址。城市和地区条件须在同一地址匹配，结果按机构编号去重。 |
| 26,124 个补充中文检索名 | 2026-12-26 从 Wikidata 取得，覆盖 17,137 个编号。仅在中文标签查询结果内编号双向唯一，且 ROR 反向记录也唯一一致时采用。详情中分列来源，导出仅使用 ROR 字段。 |

部分学校和内部实验室缺少独立编号或中文名。可改用机构原名、城市、缩写或上级机构查询。各类机构可以重叠。以上统计均为本版机构快照，和按地区浏览作者所用的学者目录分别计数。

## English

Extract the complete ZIP and open `index.html`. Choose **English navigation → Authors → Global institutions**. Append `#institutions` to the local URL to open it directly. You can use the directory without Python or a network connection.

- Search by original name, Chinese label, acronym, city, ROR identifier or registry URL. Try **MSR Asia**, open the name and follow the parent link. **FAIR** leads to Meta. The organization snapshot covers all disciplines and may omit individual labs.
- Add up to 50 organizations by identifier. Try **Inria** and page through its direct children. Changing the language or unloading the directory preserves the selection. Download CSV or JSON before refreshing.
- The release contains 149,903 active records from 153,858 ROR entries. It groups 232 geographic codes into 229 filter options. China includes 8,946 distinct identifiers and 34 regional choices including separate Hong Kong, Macao and Taiwan entries. The original codes remain in exports. 146 organizations have more than one location. City and region filters must match the same address.
- 25,715 records have at least one direct parent. Relationships describe this snapshot. Check the dates and primary sources yourself before interpreting an affiliation. Use the local server and choose **Find bylines** to send a registry ID to DBLP. The live registry form and external links also require a connection. The offline directory contains no faculty roster.

## 数据来源与复建 / Sources and reproduction

- [Research Organization Registry](https://ror.readme.io/docs/data-dump) · [pinned release](https://doi.org/10.5281/zenodo.25205091) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/). We select active records, compact names, preserve identifiers and types, and index direct parent relationships. Locations from [GeoNames](https://www.geonames.org/) via ROR under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) have been selected, deduplicated and region labels normalized for the UI and exports.
- [Wikidata P6782](https://www.wikidata.org/wiki/Property:P6782) · [structured data under CC0](https://www.wikidata.org/wiki/Wikidata:Licensing). 26,124 additional Chinese search labels for 17,137 organizations, retrieved 2026-12-26. We require a one-to-one mapping within the queried label set and a unique matching Wikidata ID in the ROR record. Detail views link to the source item. These labels never replace registry fields in an export.
- For live search see [ROR web search](https://ror.readme.io/docs/web-search). For reconciliation in OpenRefine see [ROR Reconciler](https://github.com/ror-community/ror-reconciler). For graph conversion see [rorio](https://github.com/cthoyt/rorio). Here the same local index supports bilingual searches, navigation and side-by-side export, even when disconnected.

The two compressed assets load on demand. A browser worker verifies the unpacked digests before indexing. Use a current browser with gzip decompression, Web Workers and Web Crypto. If loading fails, extract the entire archive again and reload. Compare the archive digest against the separately published SHA-256 file to check the download.

JSON `institutions/1` contains `source` with version, DOI and attribution, and `items` with `id`, `url`, `name`, `zh`, `aliases`, `types`, `locations` and direct `parents`. The UTF-8 CSV includes a BOM and prefixes formula-like values with an apostrophe. Use JSON for exact values and array boundaries.

### 本机复验 / Local checks

```sh
python3 -B -X utf8 -m unittest test_atlas
node --test atlas_query_checks.cjs atlas_list_checks.cjs atlas_snapshot_checks.cjs
# Optional browser test with playwright-core and Chrome (Edge on Windows)
node atlas_smoke.cjs
```

To rebuild independently, download the [pinned ROR ZIP](https://zenodo.org/api/records/25205091/files/v2.17-2026-12-14-ror-data.zip/content). Save the results of `QUERY` in [build_atlas_labels.py](build_atlas_labels.py) from [Wikidata Query Service](https://query.wikidata.org/) as SPARQL XML. Live labels change over time. The raw XML is not bundled. Compare the decoded label digest before replacing any data.

```sh
python3 -B -X utf8 build_atlas.py --archive ror.zip --check
python3 -B -X utf8 build_atlas_labels.py --archive ror.zip --xml labels.xml
```

| SHA-256 | Input or decoded output |
| --- | --- |
| `7811484f69ecc2db94d1ecf2f74a7a6e82d0103722295c36094cda9c996392e8` | ROR ZIP |
| `0474bb894c5fb6db82a434e3bf1cdd0e27eb26c1a7ceb41bbd0cd8e9c59e85f3` | ROR rows |
| `73a241d2a4f01d6a3a44b8e540a23bcfda351e9173403b38861d07d8d0044a9c` | Wikidata XML at capture |
| `4aecc2b563a4f6f299286040e1259a91c190e7abad153d14b3b218ba753f8d8d` | Supplemental rows |

For a deliberate rebuild, omit `--check` for ROR and add `--write` for the labels. Review any changed identifiers, counts and hashes in the worker and tests. The decoded rows are the comparison target because gzip output can differ between systems.
