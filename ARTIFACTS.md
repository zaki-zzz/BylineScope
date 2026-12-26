# 论文仓库核查 / Research artifact links

## 在本机使用

进入「论文仓库」后先点「查看离线示例」。这组虚构记录显示仓库创建比给定的录用日晚七天。点击「导出 JSON」保留日期和比较依据。「清空」移除当前表单与展示结果。

联网核对时，每次粘贴一个公开仓库首页，必要时填写论文录用日期。以下是支持的链接格式，其中 owner 和 repo 代表占位名称。

- GitHub 代码库 `https://github.com/owner/repo`
- Hugging Face 模型 `https://huggingface.co/owner/repo`
- Hugging Face 数据集 `https://huggingface.co/datasets/owner/repo`
- Hugging Face Space `https://huggingface.co/spaces/owner/repo`

仅接受完整 HTTPS 首页链接。请先去掉文件路径、分支、参数、锚点和 .git 后缀。点击「查询公开记录」后，本机只向对应平台的公开 API 请求一次仓库元数据。录用日期留在本机。不获取文件内容、凭据或个人资料，不跟随跳转，不运行仓库中的代码。API 请求超时设为 10 秒，响应上限 1 MiB。

### 怎样读时间线

- 创建日期按 UTC 与填写的日历日相减，差值保存在 `days`。正值代表仓库创建较晚。仓库可能迁移、重建、转为公开或仅作为镜像。该时间无法确定首次写代码或首次开放下载的日期。
- GitHub 的 `updated_at` 和 `pushed_at` 分开列出。归档不等于文件已丢失。Hugging Face 提供最近修改时间、可取得的当前修订标识和模型或数据集的访问审批标记。早期创建日期可能处于平台记录下限，程序标为 `history_floor` 并省略日期差。
- `metadata` 只代表读到了与目标对应的公开元数据。404 可能来自私有仓库，403 可能来自访问限制。限流、网络失败、重定向和来源不一致各有单独状态。可打开来源链接自行核实。
- 判断论文发布时提供了哪些材料，还需核对论文中的固定版本、补充材料和归档副本。工件完整性、下载权限和重跑结果需另行记录。

## English

Try the offline example first. Its fictional repository was created seven days after the supplied acceptance date. To check one public repository, paste a root URL in one of the formats above, optionally enter the acceptance date and select **查询公开记录**. Save a report with **导出 JSON**. The lookup sends the repository identifier to the relevant public API. The date comparison stays local. No credentials, file downloads, code execution or redirects are required.

The report distinguishes a public metadata response, an unavailable record, a redirect, throttling, an unverified identity and service or network failures. The optional `days` is the repository creation date in UTC minus the supplied calendar date. A positive difference alone establishes neither initial publication time nor what was available at acceptance. A private project may return HTTP 404. Archive, disabled and gating fields are reported independently when available. Missing dates remain unknown.

The local POST route `/api/artifact` accepts `{"demo":true}` or `{"url":"https://github.com/owner/repo","accepted":"2025-04-02"}`. Replace the placeholder with the intended public repository before a live request. Omit `accepted` if unknown. Only the single requested repository is checked. The JSON schema is `artifact/1`. Run `python -B -m unittest test_artifact_check` to exercise mocked responses.

## 数据来源 / Sources

[GitHub · Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository) · [Hugging Face Hub API](https://huggingface.co/docs/hub/api) · [Hugging Face repository metadata and field definitions](https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api)
