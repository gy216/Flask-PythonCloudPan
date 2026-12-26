# PythonCloudPan

> 基于 Flask 的轻量级文件存储系统（个人网盘），单文件即可运行，支持文件上传、列表浏览、下载与删除，并提供基于 Waitress 的生产环境入口。

## 目录

- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [路由说明](#路由说明)
- [核心逻辑说明](#核心逻辑说明)
- [页面与前端结构](#页面与前端结构)
- [缓存设计说明](#缓存设计说明)
- [使用说明](#使用说明)
- [已知问题与待办](#已知问题与待办)
- [安全说明](#安全说明)
- [开发指南](#开发指南)
- [MIT-NC许可证](#许可证)

---

## 功能特性

- **文件上传**：通过浏览器表单（`multipart/form-data`）上传任意文件，保存到服务器 `uploads/` 目录，文件名沿用客户端原始文件名。
- **文件列表**：首页自动列出 `uploads/` 下所有文件，按文件名升序排序；仅显示文件，不显示子目录；列表为空时显示「暂无文件」。
- **文件下载**：点击列表中的「下载」链接，以附件方式（`as_attachment=True`）强制浏览器下载而非内联显示。
- **文件删除**：点击列表中的「删除」链接即可删除对应文件，删除后返回首页。
- **路径穿越防护**：删除接口会拦截包含 `..` 或 `/` 的非法文件名，返回 `400` 状态码。
- **自动建目录**：首次运行时通过 `os.makedirs("uploads", exist_ok=True)` 自动创建存储目录，已存在则不报错。
- **开发模式**：内置 Flask 调试模式（`debug=True`），修改代码自动重载，便于开发调试。
- **生产就绪**：提供独立的 [Waitress](https://docs.pylonsproject.org/projects/waitress/) 启动入口，适合长期运行或对外暴露。

## 技术栈

- **语言**：Python 3
- **Web 框架**：[Flask](https://flask.palletsprojects.com/)
- **WSGI 服务器**：[Waitress](https://docs.pylonsproject.org/projects/waitress/)（生产环境，可选）
- **标准库**：`os`（目录与文件操作）、`pathlib.Path`（面向对象的路径操作）

## 目录结构

```
PythonCloudPan/
├── pan.py                       # 主程序：Flask 应用、路由、上传/下载/删除逻辑
├── 生产服务器（按需启用）.py      # 生产环境入口，使用 Waitress 启动
├── uploads/                     # 文件上传存储目录（运行时自动创建）
├── LICENSE                      # MIT 许可证
├── README.md                    # 项目说明（本文件）
├── .gitignore                   # Git 忽略规则
└── .gitattributes               # Git 属性配置
```

## 快速开始

### 1. 环境要求

- Python 3.x
- pip 包管理器

### 2. 安装依赖

开发环境只需 Flask：

```bash
pip install flask
```

若要使用生产环境入口，还需安装 Waitress：

```bash
pip install waitress
```

一行命令安装全部依赖：

```bash
pip install flask waitress
```

### 3. 运行（开发模式）

直接运行主程序，默认监听 `http://127.0.0.1:8000`，并开启 Flask 调试模式：

```bash
python pan.py
```

浏览器打开 <http://127.0.0.1:8000> 即可使用。

> ⚠️ 调试模式（`debug=True`）仅供开发使用，会暴露交互式调试器，请勿在生产环境中开启。

### 4. 运行（生产模式）

生产模式使用 Waitress 作为 WSGI 服务器。操作步骤：

1. 打开 `pan.py`，注释掉底部的 `app.run(port=8000,debug=True)` 行（文件中已有提示注释）。
2. 执行生产入口脚本：

```bash
python 生产服务器（按需启用）.py
```

该入口通过 Waitress 在 `127.0.0.1:8000` 提供服务，适合长期运行。若需对外访问，建议配合 Nginx 等反向代理，并绑定到合适的主机地址。

## 配置说明

所有配置项均写在 `pan.py` 源码中，如需修改请直接编辑对应行：

| 配置项    | 位置                         | 默认值              | 说明                 |
| ------ | -------------------------- | ---------------- | ------------------ |
| 存储目录   | `UPLOAD = Path("uploads")` | `uploads`        | 上传文件的保存目录，相对当前工作目录 |
| 监听端口   | `app.run(port=8000, ...)`  | `8000`           | 开发模式监听端口           |
| 调试模式   | `app.run(..., debug=True)` | `True`           | 开发模式启用；生产模式需注释该行   |
| 生产监听地址 | `生产服务器（按需启用）.py`           | `127.0.0.1:8000` | Waitress 监听地址与端口   |

## 路由说明

| 路由     | 方法             | 参数       | 功能                                          |
| ------ | -------------- | -------- | ------------------------------------------- |
| `/`    | `GET` / `POST` | 无        | `GET` 返回上传表单与文件列表页面；`POST` 接收 `f` 字段并保存上传文件 |
| `/d`   | `GET`          | `n`（文件名） | 下载指定文件，以附件方式发送给浏览器                          |
| `/del` | `GET` / `POST` | `n`（文件名） | 删除指定文件；若文件名含 `..` 或 `/` 返回 `400`；删除后返回首页    |

请求示例：

- 上传：`POST /`，表单字段 `f` 携带文件，`Content-Type: multipart/form-data`
- 下载：`GET /d?n=example.txt`
- 删除：`GET /del?n=example.txt`

## 核心逻辑说明

### 全局初始化（`pan.py` 顶部）

```python
UPLOAD = Path("uploads")
os.makedirs("uploads", exist_ok=True)
```

- `UPLOAD` 为 `pathlib.Path` 对象，供 `send_from_directory` 使用做面向对象的路径操作。
- `os.makedirs(..., exist_ok=True)` 在启动时确保存储目录存在，已存在时不报错。

### `index()` —— 首页（上传 + 列表）

- 判断请求方法：`POST` 时从 `request.files.get("f")` 取上传文件，存在则用 `os.path.join` 拼接路径并 `f.save()` 保存。
- 生成文件列表：遍历 `uploads/`，用 `os.path.isfile` 过滤掉子目录，仅保留文件，并按文件名 `sorted` 升序排序。
- 每个文件渲染为列表项，包含「下载」「删除」两个纯文字链接（避免 POST 表单带来的兼容性问题）。
- 列表为空时显示 `<li>暂无文件</li>`。
- 最终返回一段内联 HTML 页面（见下文「页面与前端结构」）。

### `delete()` —— 删除文件

- 从 `request.args["n"]` 取目标文件名。
- 安全校验：若文件名包含 `..` 或 `/`，判定为非法，返回 `400`。
- 用 `os.path.join` 拼接完整路径，`os.path.isfile` 确认是文件后 `os.remove` 删除。
- 删除完成后调用 `index()` 返回首页内容。

### `download()` —— 下载文件

- 通过 `send_from_directory(UPLOAD, request.args["n"], as_attachment=True)` 将文件作为附件发送给浏览器，触发下载而非内联显示。

### 生产入口（`生产服务器（按需启用）.py`）

```python
from waitress import serve
from pan import app

serve(app, host="127.0.0.1", port=8000)
```

- 从 `pan` 模块导入已装配好的 `app` 对象，交由 Waitress 托管，监听 `127.0.0.1:8000`。

## 页面与前端结构

首页由 `index()` 返回的内联 HTML 构成，结构如下：

```html
<!DOCTYPE html>
<html>
<body>
    <h2>上传</h2>
    <form method="post" enctype="multipart/form-data">
        <input type="file" name="f">
        <button>上传</button>
    </form>
    <h2>文件列表</h2>
    <ul>
        <li>文件名 &nbsp; <a href="/d?n=文件名">下载</a> &nbsp; <a href="/del?n=文件名">删除</a></li>
        
    </ul>
</body>
</html>
```

特点：

- 纯原生 HTML，无任何前端框架或外部依赖。
- 上传表单使用 `multipart/form-data` 编码以支持文件上传。
- 文件列表项使用纯文字超链接（`<a>`）而非按钮/表单，规避了用链接触发 POST 的兼容性问题。

## 缓存设计说明

下载与删除链接均使用查询字符串形式（如 `/d?n=文件名`），其中的 `?` 为查询分隔符。源码注释中提到这一设计的考量：

> 加一个 "?" 质询符号，以后小黄云做缓存的时候直接选忽略质询缓存。

即通过携带查询参数，便于后续接入 Cloudflare CDN时，按「忽略带查询字符串的请求」策略处理，避免缓存过期或误删内容。

## 使用说明

1. 启动服务（开发模式 `python pan.py`，或生产模式 `python 生产服务器（按需启用）.py`）。
2. 浏览器打开 <http://127.0.0.1:8000>。
3. 在「上传」区域点击选择文件，再点击「上传」按钮，文件即保存到服务器 `uploads/` 目录。
4. 上传完成后，「文件列表」会显示该文件名，并提供「下载」「删除」两个链接。
5. 点击「下载」可保存文件到本地；点击「删除」可从服务器移除文件并自动返回首页。

## 已知问题与待办

源码注释中记录的待处理事项：

- **删除后 URL 未处理**：`delete()` 删除文件后直接调用 `index()` 返回首页内容，但浏览器地址栏仍停留在 `/del?n=...`，未做重定向（源码注释：「这里有一个 URL 没处理，以后搞吧」）。建议后续改为 `redirect("/")` 并使用 `303` 状态码。
- **上传文件名未校验**：直接使用客户端传入的 `f.filename` 保存，未做合法性校验、去重或重命名，可能存在重名覆盖、特殊字符等问题。
- **文件大小无限制**：未配置 `MAX_CONTENT_LENGTH`，大文件上传可能耗尽内存或磁盘。
- **无认证机制**：任何人访问到服务地址即可上传/下载/删除，未内置登录与权限控制。

## 安全说明

当前版本为最小可用实现，**不建议直接暴露到公网**。在生产环境中部署前，建议至少完成以下加固：

- 增加用户认证与权限控制（登录、Token、多用户隔离）
- 校验并重命名上传文件名，限制允许的扩展名
- 通过 `app.config["MAX_CONTENT_LENGTH"]` 限制上传文件大小
- 删除/下载接口改为 POST + CSRF Token，避免通过链接触发的 GET 副作用
- 使用 HTTPS，并配合 Nginx 等反向代理
- 限制 `uploads/` 目录的操作系统权限
- 对外暴露时，将 Waitress 绑定地址与端口纳入防火墙策略

## 开发指南

- 开发模式下 `debug=True` 会启用自动重载与交互式调试器，修改 `pan.py` 后服务自动重启。
- 调试时可取消注释 `print(UPLOAD)` 一行，打印存储目录的绝对路径以确认位置。
- 新增路由时，遵循现有风格：在 `pan.py` 内用 `@app.route` 装饰器定义函数即可。
- 切换到生产模式时，务必注释掉 `pan.py` 末尾的 `app.run(...)` 行，交由 Waitress 接管。

## 许可证

本项目基于 [MIT + 无捕获许可证（MITNC-1.1)](LICENSE) 开源。NC 意为禁止捕获——不是知识共享非商业许可。 对于非排除方的所有人，商业使用、分支和转售均完全免费。MITNC-1.1 授予 MIT 风格的权利，可使用、复制、修改、合并、发布、分发、再许可和销售代码、研究、散文、基准测试、数据集和权重；同时保留针对捕获公共知识、随后将公众拒之门外的 AI 实验室的一切权利，包括所有文本与数据挖掘权利（EU 2019/790 Art. 4(3)）。

```
MIT + No Capture License (MITNC-1.1)
SPDX-License-Identifier: LicenseRef-MITNC-1.1
Source-Available License (Not OSI Open Source)

Copyright (c) 2027 果园

Subject to the exclusions and conditions below (including Section 2(e)),
permission is hereby granted, free of charge, to any person or entity
other than an Excluded Party obtaining a copy of this software, source
code, research, prose, documentation, benchmarks, datasets, weights,
configurations, and associated files (the "Work"), to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell the Work.

1. NOTICE, CMI, AND FLOW-DOWN. Every copy or substantial portion of the
Work must keep the above copyright notice, this entire license (including
Sections 1 and 2), the SPDX identifier, and any attribution or
rights-management identifier the author links to this license. Where
protected as copyright management information (17 U.S.C. § 1202(c)) or
electronic rights-management information, none of it may be removed or
altered in copying, scraping, ingestion, or distribution. "Covered
Artifact" means the Work, any substantial portion or direct modification
of it, and any dataset, synthetic training corpus, benchmark, or
fine-tuned weights incorporating or derived from it (not independent
third-party material or unrelated end-user apps in ordinary commerce).
Redistributed or sublicensed Covered Artifacts remain subject to this
license. Grants under this license to Excluded Parties are void.

2. NO CAPTURE EXCLUSION AND RESERVATION OF RIGHTS. This Section limits the
grant. All text and data mining rights are expressly reserved (including
EU Directive 2019/790 Art. 4(3) and equivalent laws worldwide) and
licensed only to non-Excluded parties, except as non-waivable law
requires. No copyright, patent, database, or other right is granted to an
Excluded Party, absent written terms with the copyright holder.
(a) Excluded Party. Any public or private entity whose Controlled Group
trains, post-trains, or commissions a general-purpose or foundation AI
model on publicly available third-party works (directly or via base models
or synthetic data) and, for that model, its family, or successors:
(i) Asymmetric Research Restriction: offers a public model that blocks or
materially degrades lawful scientific, software, defensive security, or
AI/ML research (including pretraining, architecture, tokenizer, optimizer,
or scaling) by policy, classifier, or capability cap, while keeping an
internal or privileged model free of that restriction or cap; or
(ii) Asymmetric VIP Gating: externally offers or deploys a general-purpose
frontier model or capability tier to an invitation-only, discretionarily
vetted, government-selected, or exclusive partner group, but withholds
substantially equivalent capabilities from the public on practically
obtainable, non-discriminatory published terms ("Public Terms").
"Controlled Group" means the entity, its predecessors, assignors,
successors and assigns, any entity controlling, controlled by, or under
common control with it (by majority voting ownership or power to direct
management or policies), and any coordinating joint venture or funded
proxy. Excluded Parties also include (A) officers, directors, employees,
contractors, and agents, solely while acting for such a Controlled Group;
and (B) any third-party cloud distributor, marketplace, or hosting
intermediary, solely while and to the extent it hosts, fine-tunes,
evaluates, operates, or commercially distributes a model or service whose
restriction or gating triggers Section 2(a)(i) or 2(a)(ii) for an Excluded
Party, or supplies it training or evaluation data (never its unrelated
products, open-source teams, or non-Excluded customer workloads).
(b) Safe Harbors. Conduct as to a model does not trigger Section 2(a) if
the Controlled Group (i) publicly releases unrestricted weights of the
uncapped or gated model (or a substantially equivalent one) for public use
and research. Nor is an entity excluded solely for: (ii) narrow safeguards
strictly against unlawful acts, CSAM, non-consensual intimate imagery,
CBRN weapons, or unauthorized active cyberattacks or malware, never as a
pretext for Section 2(a) conduct; (iii) mandatory sanctions, export
controls, or binding law; (iv) one non-commercial pre-release testing,
red-teaming, or rollout window of up to 90 consecutive days from earliest
external access across a model family, not reset by renaming or
relaunching, after which the model goes generally available, open-weight,
or is permanently withdrawn; (v) for Section 2(a)(ii) only, strictly
internal models, non-commercial academic peer-review checkpoints up to 180
days before publication, bespoke single-client vertical models trained
predominantly on that client's proprietary data, or narrow single-domain
defensive cyber or bio vetting programs, while the Controlled Group's
general-purpose frontier models stay available on Public Terms; or (vi)
Public Terms pricing, usage quotas, or objective capacity waitlists.
(c) Excluded Uses. All reservable rights are reserved against any Excluded
Party, and any crawler, pipeline, harness, model, or service run by or for
one, to access, copy, scrape, ingest, train, post-train, reinforce,
distill, evaluate, benchmark, generate synthetic data from, modify,
distribute, or use any Covered Artifact for any purpose ("Excluded Uses").
(d) No Pass-Through; Independent Users; Good Faith. No licensee or data
intermediary may sublicense, transfer, sell, curate, or knowingly supply a
Covered Artifact for use by an Excluded Party; mere public hosting is not
a breach. Notwithstanding any other provision of this license, an
independent non-Excluded licensee may send any Covered Artifact to any
third-party AI service for its own non-Excluded purposes, and that service
may only perform ephemeral session-scoped inference, transient prompt
caching, and legally required security and abuse logging strictly for that
licensee (transient tokenized caches need not retain notices). No right is
granted to that service, including via its terms of service, to retain it
beyond that scope or for any other Excluded Use. Non-Excluded licensees
are not in breach for good-faith dealings with a party not publicly
announced as an Excluded Party, absent actual knowledge or written notice.
(e) Status Flip, Exit Ramp, Termination, Severability. On becoming an
Excluded Party, an entity's rights end immediately and prospectively: no
rights in later versions and no new or continuing Excluded Use on any
copy, though its earlier compliant artifacts do not retroactively
infringe. It and every member of its Controlled Group, including
later-formed ones, stay excluded (within any Section 2(a)(A)-(B) limit)
until 30 consecutive days of publicly verifiable cure of all triggering
conduct (e.g., satisfying Section 2(b)(i)); a Section 2(a)(B) intermediary
is cured 30 consecutive days after ceasing the covered activity, or when
its principal completes its cure; prospective rights then resume
automatically, without excusing prior infringement or overriding an
uncured breach termination. Any breach of Section 1 or 2 ends the
breaching party's rights; a non-Excluded licensee curing an unintentional
breach within 30 days of written notice is reinstated. Compliant
downstream recipients are unaffected. If any term is unenforceable, the
rest survives and no right passes to any Excluded Party, as far as lawful.

3. DISCLAIMER. THE WORK IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN
NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE WORK OR THE USE
OR OTHER DEALINGS IN THE WORK.
```
