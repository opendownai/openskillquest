# OpenSkillQuest

RPG for ClawHub/OpenClaw skills! 下载 skill = 接 quest → 安装 → 测试 → 升级 → 分享 build

## 快速开始

```bash
pip install rich click
python quest.py status
python quest.py quests
python quest.py quest tavily-web-search
python quest.py share
```

## 命令

| 命令 | 说明 |
|------|------|
| `python quest.py status` | 查看当前等级、经验、已安装技能 |
| `python quest.py quests` | 查看所有可接的任务 |
| `python quest.py quest <name>` | 接取并安装指定技能 |
| `python quest.py share` | 分享你的 build 到 Discord |

## 游戏机制

- **接 Quest**: 从 quests 列表选择技能安装
- **赚 EXP**: 完成任务获得经验值
- **升级**: 经验够了自动升级，等级需求递增
- **每日任务**: 每天前 3 个任务有额外 20 EXP 奖励
- **分享 Build**: 一键生成可分享的技能组合

## 数据存储

进度保存在 `openskillquest.json`，完全本地运行。

## 后续规划

- [ ] 从 opendown.ai 拉 Top Skills API
- [ ] Tauri GUI 版（美观的桌面 App）
- [ ] Discord bot 自动同步排行榜

## License

MIT
