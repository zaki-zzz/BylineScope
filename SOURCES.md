# Local notices and optional API access · 离线通告和可选查询配置

Open **Authors → Data sources and offline notices → Try synthetic example**. A five-row fixture shows four updates to the same publication. The fifth lacks an original DOI. Search for `10.1234/notice` to check that an update identifier cannot stand in for the original paper. The sample contains no real people.

打开**作者与论文 → 数据源与离线通告 → 载入虚构示例**。同一篇虚构论文有更正、关注声明、撤稿和恢复四条记录。第五条缺原文 DOI。改查 `10.1234/notice` 可验证通知编号不会被误当作原文编号。

## Import · 导入

Download [the CSV from Crossref](https://gitlab.com/crossref/retraction-watch-data) separately and select it on this page. Use the UTF-8 export with its header intact, up to 160 MiB and 300,000 records. Lookup uses only the original DOI. The browser displays record IDs, update types, source dates and notice links when available. Follow the notices to determine the current status. A missing record may reflect limited coverage. No author-level inference is supported.

请另取 [Crossref 的 CSV](https://gitlab.com/crossref/retraction-watch-data)，按原始表头以 UTF-8 导入，上限 160 MiB 和 30 万条。按原论文 DOI 查看记录号、事件类型、日期和通知链接。判定当前出版状态前要阅读相关通知。未命中可能来自收录不全。不能据此评判个人。

The index stays in the current tab. The app does not upload or save the CSV. Clear the index or close the tab to discard it. Import builds a candidate before replacing an existing index. Invalid quoting, unknown notice types, duplicate record IDs, malformed original DOIs above 5% of nonempty identifiers or loss of over 5% of the previous DOI set prevent replacement. To compare an intentionally different corpus, first clear the old index. The displayed SHA-256 identifies the file bytes. It cannot authenticate the publisher.

索引在当前标签页内生成，清除或关闭页面即可丢弃。候选索引通过检查后才替换原索引。引号错误、未知更新类型、重复记录号、非缺失原文 DOI 中超过 5% 格式错误，或旧版 DOI 集合损失超过 5%，都会阻止替换。如需改查完全不同的数据集，可先清空。SHA-256 标识文件字节，不能证明发布者身份。

## Optional online access · 可选在线配置

The loopback app accepts an [OpenAlex key](https://developers.openalex.org/how-to-use-the-api/rate-limits-and-authentication) and a [Crossref contact address](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/). Basic access remains available. Apply replaces both fields for all tabs using this local service process. Blank disables a field. Clear both disables both until the next restart or replacement. The status reports configuration only. Enter settings only in your own trusted loopback instance.

For reuse, set `BYLINESCOPE_OPENALEX_KEY` or `BYLINESCOPE_CROSSREF_MAILTO` outside the repository before starting the service or CLI. The app does not write a credential file. A session override lasts until the server process exits. OpenAlex work requests use an Authorization header, Crossref work requests a User-Agent contact. Do not include a real key or address in screenshots, Git, bug reports or agent chat.

本机服务可选填密钥和联系邮箱，留空保留基础查询。应用时两项一起替换，对同一本机服务的所有标签页生效。清除后本进程不再使用两项配置，直到重启或重新设置。状态只表示是否配置。仅在可信的本机服务中填写。跨会话可在仓库外通过上述专用环境变量配置。界面不会把凭据写入文件。请勿在截图、提交、问题报告或助手对话中附上真实凭据。

## Compatibility check · 兼容性检查

Reviewed 2026-12-27. [Retraction Radar](https://github.com/HelenoPaiva/Retraction-Radar) already builds a DOI index. This implementation keeps separate publication events and checks overlap with the previous import in one browser tab. See the [Crossref field definitions](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/).

On the 69,224,835-byte source snapshot with SHA-256 `5c84931f842b092594bd87b3125cc96f8df8bb2be53ce82d02340b53cc62bdd5`, the local Node importer read 74,980 records, counted 5,956 missing original DOIs, rejected zero malformed original identifiers and indexed 65,916 distinct original DOIs. These are input coverage counts. The source changes and is excluded from this repository. Run `node --test notice_checks.cjs` on the included synthetic records for offline regression tests.

本次官方快照按文件字节摘要标识。Node 导入器读入 74,980 条记录，原文 DOI 缺失 5,956 条，格式无效 0 条，索引 65,916 个不同的原文 DOI。统计仅描述这一快照的字段覆盖，完整快照不随仓库分发。离线测试只使用合成数据。
