# 无聊小明 · 个人知识库

基于 [MkDocs](https://www.mkdocs.org/) + [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) 搭建的个人知识库与博客，通过 GitHub Actions 自动发布到 GitHub Pages。

站点内容以中文为主，记录企业级应用架构与工程实践、CS / 软件工具、家居 DIY 和生活随笔。

- 站点首页：[https://copuzzle.github.io/](https://copuzzle.github.io/)
- 博客：[https://copuzzle.github.io/blog/](https://copuzzle.github.io/blog/)
- 仓库：[https://github.com/copuzzle/copuzzle.github.io](https://github.com/copuzzle/copuzzle.github.io)

## 技术栈


| 组件                        | 用途                              |
| ------------------------- | ------------------------------- |
| MkDocs                    | 静态站点生成器（本机验证版本 1.6.1）           |
| Material for MkDocs       | 主题、深色模式、代码复制、导航等（本机验证版本 9.5.45） |
| mkdocs-material `blog` 插件 | 博客列表、分页、归档、分类与标签                |
| GitHub Actions            | 推送 `mkdocs` 分支后自动构建             |
| GitHub Pages              | 托管 `gh-pages` 分支生成的静态站点         |
| Markdown                  | 所有文章与页面内容                       |


## 目录结构

```text
.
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

要求 Python 3.10+。

```bash
# 1. 创建并激活虚拟环境
python3 -m venv ~/.pyvenv
source ~/.pyvenv/bin/activate

# 2. 安装依赖（blog 插件随主题一起提供）
pip install mkdocs-material

# 3. 可选：配置 Google Analytics
export GOOGLE_ANALYTICS_KEY=G-XXXXXXXXXX

# 4. 启动本地预览
mkdocs serve
```

浏览器打开 [http://127.0.0.1:8000](http://127.0.0.1:8000)，修改文件后会自动热更新。  


### 构建

```bash
mkdocs build
```

产物默认输出到 `site/`（已被 Git 忽略）。也可以输出到临时目录检查：

```bash
mkdocs build --site-dir /tmp/copuzzle-site
```

### 发布

日常只需把改动推送到 `mkdocs` 分支：

```bash
git push origin mkdocs
```

`.github/workflows/ci.yml` 会安装 `mkdocs-material`，执行
`mkdocs gh-deploy --force`，把构建结果推送到 `gh-pages` 分支。
**不要手动修改 `gh-pages` 分支**，它由 CI 覆盖生成。

如需在本地手动发布：

```bash
mkdocs gh-deploy --force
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
- 博客分页为每页 5 篇，由 `mkdocs.yml` 中的 `blog` 插件配置控制。

## 站点配置说明

主要配置集中在 `mkdocs.yml`：

- `site_name`：站点名称「无聊小明」。
- `theme`：Material 主题，支持亮/暗色切换、代码复制、导航标签页与目录跟随。
- `nav`：页面导航结构；新增普通页面时要在这里登记。
- `plugins.blog`：博客分页、日期格式、摘要等。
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