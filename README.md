# 烂梗 Skill · lan-geng

把中文短视频原稿改成能直接念的口播稿。先理顺观点和例子，再找合适的梗。你可以逐句决定哪些留下，哪些换掉。

## 快速体验

从本仓库的 Code 菜单下载 ZIP，解压后在含有 manage.py 的目录运行下面的一条命令。需要 Python 3.10 或更高版本，无需额外安装 Python 包。

- Windows 用 `py -3 -X utf8 manage.py install`
- macOS 和 Linux 用 `python3 -X utf8 manage.py install`

默认安装到用户目录下的 `.agents/skills/lan-geng`。重新打开 Codex 会话，输入下面这段话，再贴上原稿。

> $lan-geng 用三档，偏抽象烂梗，保留开头和事实，给我出个试看版。

打开生成的本地页面，对比不同档位，锁定喜欢的句子，给不合适的句子去梗，下载净稿。也可以在聊天里直接说「留第 2 句，第 3 句换一个，其他照原稿」。

## 四档怎么选

| 档位 | 改到什么程度 |
| --- | --- |
| 1 原味 | 改节奏和逻辑，保留原意 |
| 2 轻度（默认） | 在合适的地方加一句 |
| 3 中度 | 用梗组织例子，讲概念时回到大白话 |
| 4 高度 | 用角色反差或小剧场带动整段，结论直说 |

v3.0 收录 525 条记录，含 53 条通用网感表达，另有 92 组搭配。原词、句式和写作手法都在其中。热度数据来自采集快照。每周审核工具需要维护者运行和确认，安装后不会自动联网抓取热梗。

## 验证和维护

- `python manage.py check` 校验梗库、引用、跨题材试稿与梗的融合方式。
- `python manage.py build` 在 dist 目录生成 Skill 安装包和 SHA-256 校验文件。
- 升级前先备份自己的修改。获取新版源码后运行 `python manage.py install --replace`，需要恢复时运行 `python manage.py rollback`。
- [使用规则](lan-geng/SKILL.md) · [梗库索引](lan-geng/references/library-index.md) · [交互与周审](lan-geng/references/studio.md) · [试稿](lan-geng/references/trials.md)

本项目提供 Skill、数据和本地工具。使用时需自行准备支持 Skill 的 AI 客户端及模型服务。

程序与原创说明采用 [MIT](LICENSE)。原创词条解释、搭配和示例采用 CC BY 4.0。第三方资料的署名和许可见[来源说明](THIRD_PARTY_NOTICES.md)。
