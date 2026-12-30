# 史诗英雄 1.04 · GitHub 与腾讯 CNB 开发者工具

**试用版 0.2.0**　适用 HotA 1.8.0 汉化高清版的双 DLC 开发基底。开发者可以预约英雄编号，制作普通兵种特长英雄数据，提交全局功能或修复提案，并取回经过校验的最新稿。

[下载开发者工具 ZIP](https://raw.githubusercontent.com/TonyUB/hota-hero-specialty-patch/devkit-104/DeveloperKit/DeveloperKit104.zip)　·　[SHA-256](https://raw.githubusercontent.com/TonyUB/hota-hero-specialty-patch/devkit-104/DeveloperKit/DeveloperKit104.zip.sha256)　·　[查看源码](https://github.com/TonyUB/hota-hero-specialty-patch/tree/devkit-104/DeveloperKit/src)　·　[查看预约表](https://github.com/TonyUB/hota-hero-specialty-patch/blob/devkit-104/DeveloperKit/registry.json)

> **目前只到开发候选库。** 现有双 DLC 基底已经使用 0–246 号。247–254 只供提前协调，尚不能直接写入游戏。所有投稿都带有 `auto_install=false`。玩家无需下载这个工具。

## 选择平台

国内开发者请先读 [腾讯 CNB 投稿指南](https://github.com/TonyUB/hota-hero-specialty-patch/blob/devkit-104/DeveloperKit/CNB.md)，解压后也可直接打开 CNB.md。用 `python cnb.py doctor` 检查仓库，`python cnb.py status` 查看最新同步的登记表。CNB 作者无需 GitHub 账号。两个平台使用相同的分配规则和同一份最终登记表。下文的 eh.py 示例适用于 GitHub。

## 交给 Codex

解压后以工具目录作为 Codex 工作区，把下面这段话连同设计和有权公开的素材发给它。示例中的渠道、英雄和项目短名可以替换。

> 先读 AGENTS.md 和 README.md。用我的 GitHub 身份，为 LB 英雄包制作一个普通兵种特长英雄，项目短名为 forest-rider。先查库并预览占位，向我说明需要公开的信息。严格保留我明确授权的特长原文。按工具说明完成预约、制作、提交前复核和提交后回读。不要覆盖现有英雄，不要改游戏。

若只想演练，告诉 Codex 全程用 `--lab` 和模拟数据。沙盒和开发库都公开，不要提交任何私人文件。GitHub 分支名为 `devkit-104`，独立于正式下载页。

## 第一次使用

需要 Python 3.10 或以上版本，以及用开发者本人账号登录的 [GitHub CLI](https://cli.github.com/)。安装后在工具目录执行下列命令。Windows 可把 python 换成 py -3。登录授权由本人在本机完成，不要把令牌粘贴给 Codex。

```powershell
python -X utf8 -B eh.py doctor
python -X utf8 -B eh.py status
python -X utf8 -B -m unittest discover -s .
```

- `doctor` 返回账号、目标仓库、基底和建议投稿方式。账号有写入权时建议 `--send`，最终以 GitHub 的分支权限为准。
- 普通开发者先在 GitHub 把[原仓库](https://github.com/TonyUB/hota-hero-specialty-patch) Fork 到自己的账号下，保留仓库名。用 `--fork` 提交预约和候选稿两次请求，无需给开发者主库写权限。
- `status` 中 `available_for_planning` 是可预约编号，`playable_new_slots` 是能直接投入游戏的空位。两个列表含义不同。
- `gao` 为老高的 DLC，`lb` 为 LB 英雄包。每个模块只属于其中之一。两个渠道共用编号表。工具没有向游戏本体投稿的开关。

## 新建英雄

在下方命令中，用 doctor 显示的小写 GitHub 登录名替换 `mylogin`。项目短名以英文字母开头，长度 2–40，可用小写英文、数字、短横线。用一个尚不存在的工作目录保存草稿。

```powershell
python eh.py new ../rider --key mylogin/forest-rider --channel lb --kind hero
python eh.py reserve ../rider --prefer 247
```

不加写入开关只会预览，偏好编号可以省略。确认允许公开登记后，按权限**只选一条路径**。

| 操作 | 普通开发者 | 有写权限的维护者 |
|---|---|---|
| 确认预约 | `python eh.py reserve ../rider --prefer 247 --fork` | `python eh.py reserve ../rider --prefer 247 --send` |
| 取回编号 | 等维护者处理后运行 `python eh.py sync ../rider` | 成功后自动写入回执 |
| 制作和预检 | 填写下方文件，运行 pack、verify、submit 预览 | 同左 |
| 提交候选稿 | `python eh.py submit ../rider --fork` | `python eh.py submit ../rider --send` |
| 确认入库 | 等维护者处理后运行 verify --remote | 提交时自动回读，也可再次核验 |

预约记录以 `receipt.json` 为准。未上传的预约保留 7 天，到期后会释放。首次提交成功的模块保留编号。若首选编号被占会顺延到可用编号，所有编号用完会停止。全局功能和修复提案只登记模块，不消耗英雄号。

### 制作文件

工具会生成 `project.json` 和 `hero.json`。把两张有权公开的头像放进同一草稿目录。保留模板字段，使用 UTF-8，不要手写编号、导出结果或回执。

| 内容 | 输入要求 |
|---|---|
| 基本资料 | name 和 biography 上限分别为 12、512 个 GBK 字节。gender 为 0 或 1。race_id 使用 hero.py 的 RACE_IDS。 |
| 阵营与职业 | faction 为 0–11，class_id 为 0–23。职业编号整除 2 后等于阵营编号。 |
| 技能和法术 | 1–2 项不同技能，skill_id 为 0–29，level 为 1–3。spell_id 留空用 null，有魔法时为 0–69。 |
| 开局部队 | army 为 1–3 队，每队 min 和 max 为 1–99。普通兵种编号以 hero.py 的 CREATURE_IDS 为准。 |
| 特长 | 当前支持 creature。特长名、短说明、完整说明上限分别为 24、64、768 个 GBK 字节。禁止擅改。 |
| 头像 | portrait-small.pcx 为 48×32，portrait-large.pcx 为 58×64。PCX v5、8 位索引色、单平面、RLE、256 色。 |
| 授权 | authorization 的 event_id 填写可公开核对的授权编号。hero_name 与 name、short、description 各自对应英雄名与用户明确授权的三段特长原文。 |

授权声明需由本人核准，格式为“本人明确授权本次为「英雄名」使用下列特长名称、短说明和完整说明原文。”其中英雄名换成实际姓名。工具只检查文字一致性，维护者仍需核验真实授权。不要公开私人聊天记录。

```powershell
python eh.py pack ../rider
python eh.py verify ../rider/candidate.json
python eh.py submit ../rider
```

检查预览后，按上表提交。候选稿包含英雄数据、两张头像、92 字节记录草案及 SHA-256 校验信息，头像索引单独留给核心维护者分配。候选文件总计不得超过 192 KiB。项目目录不要混入其他文件。

## 提交全局功能或修复

```powershell
python eh.py new ../fix --key mylogin/preview-fix --channel gao --kind change
python eh.py reserve ../fix
```

预约和投稿与英雄走同一流程。确认预约后填写 `change.json`，kind 选 feature 或 fix，写清现状、提案、回滚方式及开启、关闭、读档三种预期。每条规则用 scope、event、parameter 指明作用位置，before 和 after 写同类型且不同的布尔值或 32 位整数。支持 1–32 条。工具自动生成便于审核的文本差异，通常无需手写 changes.patch。

同一作用位置在另一个已投稿模块出现时，提交会停止并给出冲突项目。不同名字下的同类机制仍要人工复核。这里不分发任意程序，也不把提案自动应用到游戏。

### 不写入的快速演练

```powershell
python eh.py --lab new ../trial --key mylogin/preview-trial --channel gao --kind change --demo
python eh.py --lab reserve ../trial
```

上面只在本地创建模拟输入并查询远端。测试项目始终带 `--lab`，不允许转为正式稿。沙盒已有示例可直接拉取，不需要再占号。

```powershell
python eh.py --lab pull --channel gao --out ../gao-demo
python eh.py --lab pull --channel lb --out ../lb-demo
```

## 取回更新与继续开发

```powershell
python eh.py verify ../rider/candidate.json --remote
python eh.py fetch mylogin/forest-rider --channel lb --out ../checked.json
python eh.py resume mylogin/forest-rider --channel lb --out ../rider-next
python eh.py pull --channel lb --out ../lb-review
```

- fetch 取回单个模块。resume 从远端最新稿重建可编辑目录，带上原编号、上版指纹，版本递增一。修改后再 pack、预检、提交，旧稿保留。
- pull 在同一次提交上获取一个渠道所有已投稿模块，校验通过后写出 index.json 和候选文件。每次用新目录，未投稿的预约不会出现在其中。
- `preview` 只表示预览，`pending_review` 表示已发起请求，`confirmed` 表示开发库已回读确认，`unchanged` 表示已有相同内容。提交超时先查 status 和 verify --remote。
- 占位失效时，先用 reserve 查新号，再根据确认回执重新打包。版本落后时用 resume 取回最新稿，在新目录比对修改。不要强推、改回执或覆盖其他作者。项目标识与实际 GitHub 账号绑定。

## 维护者审核

在可信的本地工具目录运行下列命令。先查看请求并核对作者、文本授权、渠道、素材、规则和测试计划。第二条中的编号和完整提交号必须来自已检查的请求。

```powershell
python eh.py review 123
python eh.py review 123 --accept FULL_PR_HEAD_SHA
```

工具只读取投稿人同名 fork 的单个 JSON 请求，重新校验后写入开发库。确认入库后在 GitHub 关闭 PR，**不要合并该请求分支**。不运行投稿者的脚本。维护者应限制直接写权限，普通作者走 PR。开发工具自身的校验无法约束已获仓库写权限者绕开工具直接改库。

### 兼容和并发

| 编号 | 当前规划 |
|---|---|
| 0–214 | HotA 原有英雄 |
| 215–226 | 史诗英雄 |
| 227–228 | 老高的 DLC |
| 229–246 | LB 英雄包 |
| 247–254 | 仅供预约，共 8 个 |
| 255 | 保留，不分配 |

占位和上传分两次读取公开库。正式候选流程同时比对公开版 ZIP 指纹、开发基底策略、账号、渠道和版本。登记表与候选稿使用同一提交，分支有并发更新会重新读取并尝试分配，最多尝试 5 次。旧回执、跨渠道调换和过期版本均不能覆盖已确认的稿件。实现使用 GitHub 的[非强制引用更新](https://docs.github.com/en/rest/git/refs#update-a-reference)及[创建拉取请求接口](https://docs.github.com/en/rest/pulls/pulls#create-a-pull-request)。

开发基底 Dual104 和当前公开 1.04 的 ZIP 指纹分别记录于 policy.json。英雄总数、选将表、头像与特长帧、酒馆、监狱、官图和战役限制、存档及 DLC 开关均须在游戏核心扩容后验证。**工具不会自动安装稿件，也不会改动玩家当前的开关或存档。**
