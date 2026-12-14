# 数据结构与维护

唯一维护源：[catalog.json](catalog.json)。生成视图：[全量索引](library-index.md)、[完整词条](library.md)、四档目录、[共用网感](netfeel.md) 和原分组索引。改 JSON 后重新生成，不同时手改生成页。

## 当前数据

- [抖音抽象表达](douyin.md) 220 条。douyin_evidence 保留发布日、检索线索和来源位置，like_observed_at 为快照查阅日。
- 原 ZIP：225 条，全部保留，现全部可用、权重 1。
- GitHub 词名：75 条。自编口播手法：5 条。全部可用，权重 1。
- 共用网感：53 条，是现有记录的交叉分类。
- 四档分类可重叠，不能把各档计数相加当总数。分类依据文案作用，口头／句式／人设／演绎仍只是检索标签。

## 词条字段

| 字段 | 含义 |
| --- | --- |
| record_id | 稳定检索键，不冒充原编号 |
| name | 梗名或网感词，原名不擅改 |
| status／weight | 当前均为 available／1，无待审或优选层 |
| scenario／position／medium | 使用场景、适合位置、口播或画面条件 |
| example／unsuitable_contexts | 简短自拟例句、具体不适用语境；不存旧审批门槛 |
| tags | 检索标签，不决定档位 |
| classified_levels／primary_level | 常见分类档位（可多选）及浏览主分类；不改变权重或启用状态 |
| classification_reason | 为什么可作落句、框架、演绎或共用措辞 |
| shared_netfeel／netfeel_category | 是否四档共用、词汇功能分类 |
| origin_type／sources／source_note | 原 ZIP、GitHub 或自编口播手法，以及实际来源和核对边界 |
| spoken_function／plain_rewrite | 全部条目的口播作用与白话对照，用于按句子需要查找和核对 |
| work_likes／comment_likes／like_observed_at | 两种赞数及采集时间；缺失均为 null，不记 0 |
| original | 原分组、原编号、行序、四个原始单元格；新增 GitHub 项为 null |

## 原文与现行规则

原五文件按字节保存在 [history/v0.3](history/v0.3/SKILL.original.txt)，原入口存档改用非入口文件名，避免被重复识别为旧 Skill。[哈希清单](history/source-manifest.json) 保留原哈希并记录存档路径映射。JSON 的 original.cells 逐字保存原四列。历史中的旧审批和旧档位规则不能覆盖当前用户定义。

当前档位和篇幅要求见 [档位与篇幅控制](level-control.md)：升档同时增加梗密度和抽象程度，数量随原稿篇幅调整；主要在原句内修改，不大面积扩写、不换论点和例子。

「渣皮」的旧禁用状态已取消；原包未明确其独立词义，因此只保留能理解的行为场景，不编词义。2778、91 的受众语境与 67 的画面要求照常匹配；它们不是低权重或未启用项。原包未附全文的固定尾句不补猜，这不影响现有条目可用。

## 命令

在 Skill 根目录运行：

```text
python scripts/render_library.py
python scripts/validate_library.py
```

校验原文哈希、全部原行、编号、当前状态与权重、四档覆盖、共用网感、GitHub 词名证据、生成视图同步和相对链接锚点。修改 SKILL.md 后另运行环境提供的 skill-creator `quick_validate.py`。这些检查不声称验证观众反馈或传播效果。

## v1.2 维护

catalog.json 中 delivery 引用 delivery_modes 的语气、前提和后续建议。逐条的 scenario、example、plain_rewrite 与禁用条件优先。relations 以两个 record_id 关联，填 kind、when 和 stop。题材字段 topic 是新增示范所属场景，不限制跨题材使用。更新后重新生成视图。保留原编号，勿按数组顺序重排。

[试跑数据](trial-cases.json)单独维护，记录自拟原稿、保留词、档位、改稿与用法。先运行 python scripts/check_trials.py --write 更新试读报告，再运行 python scripts/check_trials.py 与 python scripts/validate_library.py。字数是非空白字符含标点，只报告差异。语气、事实和好笑程度由人复查。

## v1.4 日期和证据

本次新增 145 条。近期用例按作品发布时间排序，未能确定评论的具体发布日期。作品赞 1 万至不足 5 万的近期补充单列，其他沿用 5 万门槛。评论用例另要求单条 1 万。作品与评论的片段仅用于回查。一个作品可能提供多个不同的用法。时间和赞数不改基础权重。发布新批次时检查日期范围、词条重复和同义换壳。

## v3 笑点字段和测试

每条记录新增 joke 对象。mechanism 对应顶层 mechanisms 的一个键，kind 从网感、写法、反应、情境、音画、抽象选一。trigger 写原稿需要具备的具体条件，move 写怎么转，cues 填事件检索短语数组，styles 填适配的风格数组，智能混合与近期热梗由程序动态决定。优先人工填写具体动作。weekly 条目也要给出这些字段。机制不增加权重。更新后运行 scripts/render_library.py、scripts/check_trials.py、scripts/check_fusion.py、scripts/validate_library.py，并用本机 quick_validate.py 核对入口。原项目入口与安装版调用名分别保留。

[按机制查找](mechanisms.md) · [试写与验收](playbook.md) · [跨题材试读](trials.md)
