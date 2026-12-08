# 无聊小明的随机求索  · 个人知识库

基于 [MkDocs](https://www.mkdocs.org/) + [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) 搭建的个人知识库与博客，通过 GitHub Actions 自动发布到 GitHub Pages。

站点内容以中文为主，记录企业级应用架构与工程实践、CS / 软件工具、家居 DIY 和生活随笔。

- 站点首页：[https://copuzzle.github.io/](https://copuzzle.github.io/)
- 博客：[https://copuzzle.github.io/blog/](https://copuzzle.github.io/blog/)
- 仓库：[https://github.com/copuzzle/copuzzle.github.io](https://github.com/copuzzle/copuzzle.github.io)

## 技术栈


| 组件                        | 用途                              |
| ------------------------- | ------------------------------- |
| Python                    | 站点构建与脚本运行环境（本机验证 3.13.3）       |
| MkDocs                    | 静态站点生成器（固定 1.6.1）              |
| Material for MkDocs       | 主题、深色模式、代码复制、导航等（固定 9.5.45）     |
| mkdocs-material `blog` 插件 | 博客列表、分页、归档、分类与标签                |
| mkdocs-static-i18n        | 中英文双语构建（固定 1.3.1）               |
| GitHub Actions            | 推送 `mkdocs` 分支后自动构建             |
| GitHub Pages              | 托管 `gh-pages` 分支生成的静态站点         |
| Markdown                  | 所有文章与页面内容                       |


## 目录结构

```text
.
├── requirements.txt           # 固定站点构建依赖
├── scripts/translate_docs.py   # Markdown 中译英、保护标记与断点缓存
├── mkdocs.yml                  # 站点配置：主题、导航、blog 插件、统计
├── docs/
│   ├── index.md                # 站点首页
│   ├── README.md               # 本文件：项目开发说明（不参与站点构建）
│   ├── assets/                 # favicon 等静态资源
│   ├── enterprise-app/         # 企业级应用的研发实践
│   │   └── media/              # 系列文章配图
│   ├── CS & Software/          # Linux、CS 与软件工具
│   │   └── media/              # 技术文章配图
│   ├── other/                  # 家居等杂项文章
│   │   └── media/              # 杂项文章配图
│   └── blog/
│       ├── index.md            # 博客列表页
│       └── posts/              # 博客文章（按 front matter 自动收录）
│           └── media/          # 博客配图
└── .github/workflows/ci.yml    # 自动构建与部署流程
```

> `docs/README.md` 与 `docs/index.md` 都指向目录首页，构建时 MkDocs 会提示
> `Excluding 'README.md' from the site because it conflicts with 'index.md'`。
> 这是预期行为：本文件只作为仓库内的开发说明，不会出现在站点中。

## 内容地图

- **企业级应用的研发实践**：从 [ea-index.md](enterprise-app/ea-index.md) 进入，包含数据模型（EAV、大宽表）、数据访问、权限体系等主题。
- **Linux / 软件工具**：`systemd`、`linux-perf`、`tmux` 等使用笔记。
- **CS 基础**：如 BNF 范式。
- **家居 DIY**：铝型材、板材的选型与加工经验。
- **博客**：DIY、打字练习、色彩学习、生活记录等。

## 本地开发

站点构建固定使用 **Python 3.13**（本机验证 3.13.3），Python 依赖由 `requirements.txt` 固定；CI 也使用同一版本。

### 本机已有环境

本机已准备好共享虚拟环境 `~/.pyvenv`（Python 3.13.3），依赖已按 `requirements.txt` 安装并通过 `pip check`。为避免 PATH 指向其他 Python 或虚拟环境，建议直接使用绝对路径：

```bash
~/.pyvenv/bin/mkdocs serve
```

浏览器打开 [http://127.0.0.1:8000](http://127.0.0.1:8000)，修改文件后会自动热更新。构建、检查等命令同理，例如：

```bash
~/.pyvenv/bin/mkdocs build
~/.pyvenv/bin/python scripts/check_translations.py
~/.pyvenv/bin/python scripts/check_site.py
```

环境自检：

```bash
~/.pyvenv/bin/python --version    # Python 3.13.3
~/.pyvenv/bin/pip check           # No broken requirements found.
~/.pyvenv/bin/mkdocs --version    # mkdocs, version 1.6.1
```

### 全新环境

> 本机 `python3` 指向 Miniconda 的 Python 3.10，而站点固定使用 3.13。创建环境时必须显式调用 `python3.13`，不要用 `python3`。

```bash
# 1. 创建并激活虚拟环境（显式使用 3.13）
python3.13 -m venv .venv
source .venv/bin/activate

# 2. 安装固定版本依赖（blog 插件随主题一起提供）
pip install -r requirements.txt

# 3. 可选：配置 Google Analytics
#    未设置时统计 ID 为空，不影响本地构建
export GOOGLE_ANALYTICS_KEY=G-XXXXXXXXXX

# 4. 启动本地预览
mkdocs serve
```

以下命令统一以本机已验证的 `~/.pyvenv` 为例；若使用仓库内 `.venv`，把 `~/.pyvenv/bin/` 换成 `.venv/bin/` 即可。

### 构建

```bash
~/.pyvenv/bin/mkdocs build
```

产物默认输出到 `site/`（已被 Git 忽略）。也可以输出到临时目录检查：

```bash
~/.pyvenv/bin/mkdocs build --site-dir /tmp/copuzzle-site
```

### 发布

日常只需把改动推送到 `mkdocs` 分支：

```bash
git push origin mkdocs
```

`.github/workflows/ci.yml` 会按 `requirements.txt` 安装依赖，执行
`mkdocs gh-deploy --force`，把构建结果推送到 `gh-pages` 分支。
**不要手动修改 `gh-pages` 分支**，它由 CI 覆盖生成。

如需在本地手动发布：

```bash
~/.pyvenv/bin/mkdocs gh-deploy --force
```

## 写作指南

### 普通文章

1. 在 `docs/` 下对应目录新建 `.md` 文件（文件名支持中文）。
2. 在 `mkdocs.yml` 的 `nav` 中注册后，才会出现在顶部/侧边导航里。
3. 图片放在文章同目录的 `media/` 下，使用相对路径引用，例如 `![说明](media/图片.png)`。
4. 未注册进 `nav` 的文章仍会被构建，但不会出现在导航中，构建日志会给出提示。

### 博客文章

博客文章放在 `docs/blog/posts/`，由 `blog` 插件自动发现，**不需要**加入 `nav`。
推荐 front matter：

```yaml
---
date: 2025-01-23
categories:
  - diy
tags:
  - diy
draft: false
---
```

约定：

- `date`：发布日期，决定列表排序与归档。
- `categories` / `tags`：用于分类和标签页。
- `draft: true`：草稿，不会发布。
- 正文中用 `<!-- more -->` 分隔摘要与全文。当前配置为
`post_excerpt: required`，每篇博客都需要这个标记。
- 博客分页为每页 5 篇，由 `mkdocs.yml` 中的 `material/blog` 插件配置控制。

## 站点配置说明

主要配置集中在 `mkdocs.yml`：

- `site_name`：站点名称「随机求索」。
- `theme`：Material 主题，支持亮/暗色切换、代码复制、导航标签页与目录跟随。
- `nav`：页面导航结构；新增普通页面时要在这里登记。
- `plugins.material/blog`：博客分页、日期格式、摘要等。
- `extra.analytics`：Google Analytics，通过环境变量 `GOOGLE_ANALYTICS_KEY` 注入；
未设置时统计 ID 为空，不影响本地构建。

## 常见问题

**页面构建成功但导航里找不到？**
检查是否已加入 `mkdocs.yml` 的 `nav`。博客文章由插件自动收录，无需加入。

**修改后页面没变化？**
确认 `mkdocs serve` 仍在运行；必要时重启，或清理浏览器缓存。

**图片不显示？**
确认图片位于文章同目录的 `media/` 中，且 Markdown 中的相对路径大小写、文件名完全一致。

**构建时报 README 冲突警告？**
属于预期行为，见上文「目录结构」说明，可忽略。

## 多语言与翻译

中文版本使用原有 URL，英文版本使用 `/en/` 前缀。首次访问按浏览器 `navigator.languages` 的优先顺序匹配中英文（包括 en-US、zh-CN 等地区变体），没有匹配项则显示中文。手动选择优先，并通过 localStorage 记住；清除站点存储后恢复按浏览器语言选择。存储不可用时，手动选择通过 `?lang=zh` 或 `?lang=en` 保留在当前链接。跳转保留查询参数与锚点，页面顶部语言菜单可切换到对应文章。使用 [mkdocs-static-i18n](https://ultrabug.github.io/mkdocs-static-i18n/) 的 `suffix` 结构：`ea-identity.md` 是中文源稿，`ea-identity.en.md` 是英文译稿。正文链接仍写 `ea-identity.md`，构建时由插件解析到当前语言；媒体资源共用同目录的 `media/`。

当前翻译范围为 `docs/enterprise-app/` 下全部 15 个 Markdown 文件（包括大纲及未列入导航的草稿）。首页提供英文入口；其他栏目尚未翻译，英文站会回退显示中文。图内文字和代码块保留原样，图片说明会翻译。机器译稿仍需人工复核，尤其是工程术语和技术结论。

### 复用翻译环境

翻译复用[重构后的翻译工作台](codex://threads/01a2500d-e482-7242-913e-a94a5216b3b3)及其 `skills/booktranslate/SKILL.md`。本机路径为 `/Users/finn/Documents/ChatGPT/translate`。书籍 CLI 仅支持 PDF/EPUB 英译中，因此本站保留 Markdown 中译英适配层，直接调用工作台的 `booktranslate.providers.HTTPTranslator`，复用 completion/chat 协议、环境变量凭据和截断检查。

当前默认模型为本地 Hy-MT3-7B，使用 llama.cpp b13043 和 chat 接口（`:18266`），4 个并行工作线程。先检查并按需启动服务，不关闭其他任务的服务：

```bash
/Users/finn/Documents/ChatGPT/translate/scripts/model_ctl.sh status
/Users/finn/Documents/ChatGPT/translate/scripts/model_ctl.sh start hy-mt3-7b
```

权重与运行时不提交到本站仓库；迁移环境请按工作台说明配置。

在本站仓库根目录执行：

```bash
~/.pyvenv/bin/python scripts/translate_docs.py
~/.pyvenv/bin/python scripts/check_translations.py
# 可指定服务和并发
~/.pyvenv/bin/python scripts/translate_docs.py --toolkit /Users/finn/Documents/ChatGPT/translate --kind chat --model hy-mt3-7b --url http://127.0.0.1:18266/v1/chat/completions --workers 4
~/.pyvenv/bin/mkdocs build
~/.pyvenv/bin/python scripts/check_site.py
```

脚本保护 front matter、代码块、行内代码、链接目标及 HTML，按段落翻译。每段源文与协议、模型名、服务地址及目标语言/提示版本组成缓存键，缓存写入 `.translation-cache/`（不提交）；失败会非零退出，重跑复用已完成段落。检测空译文、生成截断、未译中文和保护标记丢失。每篇全部完成后才写入 `.en.md`，重跑会覆盖英文文件，人工修订前请先提交或备份。需要在续跑后保留的修订可写入 `scripts/translation-overrides.json`，以保护标记替换后的完整源段落为键、英文译文为值；该覆盖优先于模型缓存，保护标记仍必须一致。新增或修改中文后运行同一命令，再对照审阅英文差异。

提交前检查：15 个源稿均有英文对应文件；代码及链接目标保持一致；本地构建通过；检查语言切换、导航、图片、表格、页面内锚点。结构检查不能替代语义校对。新增语言时在 `mkdocs.yml` 的 `plugins.i18n.languages` 中登记，并增加对应后缀译稿与该语言的翻译提示及独立缓存键。

### 本轮重译验证（2026-12-07）

使用 Hy-MT3-7B、共享 HTTPTranslator、temperature=0.15、top_p=0.6、max_tokens=4096 和 4 个线程重新生成全部 15 篇英文稿；沿用人工覆盖，并增加占位符失败段落及标题的修订。Markdown 结构检查通过，MkDocs 构建通过，40 个双语文章/博客路由及其本地资源检查通过。仅作语义抽查，未完成逐句人工校对；原文中的疑似笔误和技术观点未作事实修订，图内文字及代码保持原样。

### 博客兼容处理

`scripts/mkdocs_hooks.py` 将 i18n 的文件选择事件安排在博客虚拟页面生成之前，以兼容当前固定的 Material / i18n 版本。否则博客文章对象会被替换，归档、分类及分页也可能被丢弃。升级依赖时须同时检查中文与英文的博客首页、历史文章、归档和第二页；不要只检查企业应用页面。

浏览器语言选择由 `overrides/main.html` 和 `docs/assets/javascripts/language.js` 实现，使用插件生成的当前页面语言地址，在页面头部执行。未翻译页面由 `fallback_to_default: true` 回退原文；不会跳到系列首页或显示空白。

本地浏览器已验证 en-US、zh-CN 与不支持语言的默认选择、手动选择优先及刷新/跨页保持、未翻译页面正文与原文一致，以及存储禁用时的手动切换。测试隔离了外部字体等网络请求，构建与本地链接检查也已通过。

## Agent 与 harness

Agent 工作约定见仓库根目录 `AGENTS.md`，执行与故障说明见 [harness 工程入口](../engineering/harness.md)。统一交付前检查：

```bash
~/.pyvenv/bin/python scripts/harness.py check
```

该命令与 PR / 推送 CI 共用，使用临时目录执行干净构建，失败即停止；不调用模型或部署。
