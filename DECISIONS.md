# 架构与产品决策记录（DECISIONS）

> 注：本仓库的 `docs/` 目录被 `scripts/build.py` 用作 GitHub Pages 静态构建输出目录（每次构建会清空重建），因此本决策记录固定放在仓库根目录，避免被构建脚本误删。

## ADR-001：在 `info-oracle` 内以“双刊共站”形式新增「每日白报（午报）」

- **日期**：2026-12-19
- **状态**：已接受（实施中）
- **决策背景与目标**：
  - 仓库原有内容为每日 20:00 发布的「信息先知 · 晚间日报」（源文件位于 `issues/YYYY-MM-DD.md`）。
  - 用户要求将原在聊天侧定时运行的“每日新知 + 推特活跃博主 + 高杠杆提示词”日报升级为「每日白报 / 午报」，并入 `xiaobaiworld/info-oracle` 仓库实现双刊共站，每天上午 **11:30（北京时间）** 自动发布，并在原有三件套基础上增加 **“今日科技/AI 简讯速览（3–5 条）”**，使其具备更完整的报刊形态。
- **已确认约束**：
  1. 现有晚报发布流程依赖 `issues/*.md`、`python3 scripts/sync_indexes.py` 与 `python3 scripts/build.py`（纯 Python 标准库、零第三方依赖），必须 100% 向前兼容，绝不破坏晚报既有 URL 与自动化脚本。
  2. GitHub Pages 源目录固定为 `docs/`。
- **考虑过的方案**：
  - 方案 A（已放弃）：新建独立 GitHub 仓库（如 `daily-noon`）单独部署 Pages。优点是完全隔离；缺点是用户需在两个站点之间切换，提示词库与月度归档分散。
  - 方案 B（已采用）：合并进 `xiaobaiworld/info-oracle`，新增独立源文件目录 `noon/YYYY-MM-DD.md` 与站点频道 `/noon/`、`/twitter/`、`/noon/feed.xml`，与晚报 `issues/` 物理分目录、统一由 `sync_indexes.py` 和 `build.py` 构建双刊共站。
- **选择理由与收益**：
  - 源文件按目录物理隔离（`issues/` vs `noon/`），上午 11:30 与晚上 20:00 两个定时发布流程互不覆盖、极低 Git 冲突概率（发布前 `git pull --rebase`）。
  - 首页同屏呈现「午报（白报）× 晚报」双刊头版；提示词库（`/prompts/`）与总 RSS（`/feed.xml`）自动汇聚合一；白报频道默认暖白纸媒亮色风格 + 墨青报刊强调色，与晚报暗色琥珀金形成“一白一黑、一午一晚”辨识度。
- **重开条件**：
  - 若未来午报与晚报需要完全不同的域名、构建框架或权限边界，可将 `noon/` 独立拆仓迁移。
- **影响范围**：
  - `scripts/sync_indexes.py`、`scripts/build.py`、`README.md`、`months/YYYY-MM.md`、`noon/*.md`、`docs/`、`tests/test_site_build.py`。

---

## ADR-002：采用 FxTwitter API v2 拉取推特博主近期 5 篇高价值图文博文并本地化托管配图

- **日期**：2026-12-21
- **状态**：已接受（已实测验证）
- **决策背景与目标**：
  - 用户要求在每日白报「03｜推特雷达」中，不仅介绍推荐博主的画像与主题，还必须**一并展示该博主最近约 5 篇高价值真实博文（包含配图）**。
- **已验证事实（2026-12-21 实测）**：
  - `https://api.fxtwitter.com/2/profile/{handle}/media` 免 Key、免 Cookie、支持游标分页，实测 7/7 位活跃博主均返回 `HTTP 200` 完整 JSON（含原文、日期、互动数据与 `pbs.twimg.com` 高清图片直链）。
  - 同日实测 `syndication.twitter.com`（429 限流）、Nitter/XCancel（410/451）与 FxTwitter `/2/search`（503）均不可稳定依赖。
- **最终方案**：
  - 新增纯标准库脚本 `scripts/fetch_x_posts.py`：先通过 `--check-only` 验证候选博主在 FxTwitter `/media` 上拥有至少 5 条近期高价值图文博文，再用 `--download` 自动筛选非碎片回复的高价值 Top 5 并将配图落盘至 `assets/noon/YYYY-MM-DD/`。
  - `scripts/build.py` 自动将 `assets/` 同步到 `docs/assets/`，确保 GitHub Pages 展示不因外链防盗链或过期裂图；`tests/test_site_build.py` 新增本地图片完整性零断图校验。
- **重开条件**：
  - 若未来 FxTwitter `/2/profile/{handle}/media` 变更接口或开始限流，可切换至官方 X API 或第三方按量 API，下游 Markdown 格式与 `assets/` 托管层无需改动。
