# Agent 工作约定

## 项目与入口

这是 Python 3.13 + MkDocs 的双语知识库，源码分支为 `mkdocs`。
先阅读本文件与 `docs/README.md`，再检查 `git status --short`；保留已有未提交修改。
仓库不需要 Node、数据库或模型服务即可完成构建与检查。

- `mkdocs.yml`：导航、主题、插件及语言配置。
- `docs/`：发布内容；`enterprise-app/*.md` 为中文源稿，`*.en.md` 为英文译稿。
- `docs/**/media/`、`docs/assets/`：文章媒体及全站资源。
- `scripts/mkdocs_hooks.py`：i18n 与 blog 事件顺序兼容；升级插件时重点回归。
- `overrides/main.html`、`docs/assets/javascripts/language.js`：语言选择与持久化。
- `scripts/check_translations.py`、`scripts/check_site.py`：结构与构建产物检查。
- `engineering/harness.md`：执行入口、验证边界与常见故障。

## 环境与执行

使用 Python 3.13 创建 `.venv`，安装 `requirements.txt`。不要依赖裸 `python3` 的版本。
本机也可用 `~/.pyvenv/bin/python`；CI 使用同一套 harness，不依赖个人绝对路径。

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/harness.py doctor
.venv/bin/python scripts/harness.py check
.venv/bin/python scripts/harness.py serve
```

`check` 是交付前的统一入口：环境检查 → harness 单元测试 → 翻译结构 → 临时目录构建 → 双语路由与资源检查。
任一步失败即退出非零。不要以已有 `site/` 的检查结果代替本次构建。

## 修改规则

- 普通文章按现有目录组织；需要导航入口时更新 `mkdocs.yml`。博客使用 front matter 和 `<!-- more -->`。
- 修改企业应用中文文章时同步审阅对应英文；保留代码、链接目标和表格结构。结构通过不代表语义正确。
- 翻译脚本依赖仓库外的工作台和模型，会覆盖英文文件；仅在任务需要翻译时使用，先查看差异与人工覆盖。详见 `docs/README.md`。
- 修改语言脚本、模板或插件时，额外验证浏览器语言、手动选择、刷新、禁用存储、未翻译回退及中英文博客分页。harness 不覆盖真实浏览器行为。
- 不编辑生成目录 `site/`，不提交缓存、虚拟环境或密钥。统计环境变量缺省不妨碍构建。
- 默认完成到可审阅的工作区差异。提交、推送、发布按用户任务范围执行；推送 `mkdocs` 会自动部署，`gh-pages` 由 CI 生成。

## 完成标准

运行 `check`；检查 `git diff --check` 与最终差异；报告改动、实际验证和剩余限制。
现有 MkDocs 警告须审阅，新增警告应修复或说明原因；项目已有历史警告，不能直接把全站 `--strict` 当作门禁。
