# Agent 与 harness 工程入口

Agent 先读仓库根目录的 `AGENTS.md`，详细内容维护约定见 `docs/README.md`。
本项目的 harness 是 `scripts/harness.py`，用当前 Python 解释器执行所有子命令，避免本机与 CI 环境错配。

| 命令 | 行为 |
| --- | --- |
| `python scripts/harness.py doctor` | 校验 Python 3.13、直接依赖固定版本及 pip 依赖一致性 |
| `python scripts/harness.py check` | 环境检查、单元测试、翻译结构、干净构建及双语链接/资源检查 |
| `python scripts/harness.py build` | 环境检查后生成 `site/`，供查看产物 |
| `python scripts/harness.py serve` | 环境检查后启动本地预览，Ctrl-C 结束 |

命令中的 `python` 应替换为 `.venv/bin/python`，或已安装依赖的 Python 3.13 解释器。
首次运行先执行 `python3.13 -m venv .venv` 和 `.venv/bin/python -m pip install -r requirements.txt`。
所有命令都可从其他工作目录调用，脚本会以仓库根目录运行子进程。

## 验证与 CI

`check` 遇到错误立即非零退出。构建写入独立临时目录，成功或失败后清理，已有 `site/` 不参与判定。
需要保留产物排查时，运行 `build`，再运行 `python scripts/check_site.py --site-dir site`。
PR 执行同一套检查；推送 `mkdocs` 分支在检查通过后部署。harness 本身不执行提交、推送、发布或翻译。

检查覆盖企业应用中英译稿的受保护内容、标题、表格与覆盖率，以及双语文章、博客分页、归档、分类和指定历史文章的本地链接与资源。
它不覆盖全站所有路由、翻译语义、外部链接可用性或浏览器 JavaScript。涉及交互时需另做浏览器验证。

## 常见故障

- Python 或依赖版本不符：使用正确解释器，重新安装 `requirements.txt`，不要为了通过检查直接放宽版本。
- 翻译结构失败：对照同名中文与英文，检查代码、目标链接、表格及占位符；语义修订仍须人工审阅。
- 博客路由缺失：检查 `scripts/mkdocs_hooks.py` 的事件顺序与固定插件版本。
- 构建警告：当前存在 README 首页冲突、未列入导航的页面及历史内容问题，暂不启用全站严格模式。检查日志，修复本次引入的问题。
