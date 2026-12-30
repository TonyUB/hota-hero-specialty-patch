# 史诗英雄 1.04 · 腾讯 CNB 投稿指南

工具版本 0.2.0　适用老高的 DLC（gao）与 LB 英雄包（lb）

**给开发者**　解压工具，交给 Codex 阅读 AGENTS.md 和这份指南。准备 Python 3.10 或更高版本以及 Git。普通投稿人可以仅使用 CNB，登记由维护者在 GitHub 统一确认。开发分支的内容均为审阅数据，不会自动进入游戏。

[国内仓库](https://cnb.cool/HOTA-EpicHeroes/hota-hero-specialty-patch)　·　[CNB 合并请求](https://cnb.cool/HOTA-EpicHeroes/hota-hero-specialty-patch/-/pulls)　·　[GitHub 开发工具与源码](https://github.com/TonyUB/hota-hero-specialty-patch/tree/devkit-104/DeveloperKit)

## 可以直接发给 Codex

> 请读 AGENTS.md、CNB.md 和 README.md。使用腾讯 CNB 投稿，渠道为 LB 英雄包。先检查开发分支和两张登记表，使用我的 CNB 登录用户名新建项目，预约前和上传前各复核一次。未经我确认不要公开内容。预约回执到达后再制稿，特长原文须经我明确授权。报告项目标识、编号、合并请求和实际入库状态。

## 1　检查仓库

```powershell
python cnb.py doctor
python cnb.py status
python cnb.py --lab status
```

也可以用 `python eh.py --cnb` 代替 `python cnb.py`。公开的分支与快照读取无需令牌。doctor 输出 mirror_ready 为 false 时，说明维护者尚未首次同步。不要改用 main 投稿。需要演练时，每条子命令前都加 --lab，演示草稿只能在该模式下使用。

GitHub 只有一套有效登记表，CNB 存放固定 GitHub 提交上的完整快照。开发表和演练表分开验证。当前 0–246 已占用，247–254 仅供规划，255 保留。快照的 source_commit 标识生成它的 GitHub 提交，cnb_commit 标识读到的 CNB 提交。维护者重新核对后才能承诺编号。

## 2　创建和申请

把 MyCnbAccount 替换为个人主页显示的登录用户名，严格保持大小写，不用昵称。forest-rider 换为项目短名。命令在工具目录运行，工作目录放在工具外面。

```powershell
python cnb.py new ../rider --account MyCnbAccount --module forest-rider --kind hero --channel lb
python cnb.py reserve ../rider --prefer 247
```

创建时返回的 key 是项目标识。工具为 CNB 账号生成独立前缀，与 GitHub 同名用户分开。preview 是预检，无法确定编号。全局功能或修复用 --kind change，并省略 --prefer。

确认要公开后，从以下两种途径任选一种发送请求。首次使用请在 CNB 网页将官方仓库 Fork 到自己有写权限的组织，保留开发分支。没有 Fork 权限时请与维护者协调，勿向官方 main 提交。

| 途径 | 预约指令 | 后续操作 |
|---|---|---|
| 本地 Git | `python cnb.py reserve ../rider --prefer 247 --fork MyGroup/hota-hero-specialty-patch` | 给自己的 Fork 新建一条只含请求文件的分支。在 CNB 网页选择该分支向官方 devkit-104 发起合并请求。 |
| 网页 | `python cnb.py reserve ../rider --prefer 247 --export ..` | 将输出的 eh- 开头的 JSON 原样放到自己 Fork 从官方 devkit-104 建立的新分支根目录。仅新增这一个文件，再发起合并请求。 |

有 CNB OpenAPI 身份及建 PR 权限的开发者，可在 --fork 后额外加 --pr。先核对网页是否已经有请求，再重试。上传到自己的分支和发出 PR 都还没有占到正式编号。

## 3　确认、制作、上传

维护者确认后会把最新登记表同步回 CNB。执行 sync，读取 receipt.json 的实际编号。若查不到记录，先确认维护者是否已更新快照。当前预留期为 7 天，编号改动后须使用新回执重新打包。

```powershell
python cnb.py sync ../rider
python cnb.py pack ../rider
python cnb.py verify ../rider/candidate.json
python cnb.py submit ../rider
```

在 sync 之后、pack 之前填写 hero.json 和两张 PCX，或填写 change.json。字段、授权声明与头像尺寸见 README.md。审核材料对外公开，不要放令牌、聊天记录或无权发布的素材。提交时沿用上面任一路径，将 reserve 换成 submit，移除 --prefer。提交会重新打包比对，核对回执和两个渠道已提交的规则。等维护者确认并同步后再执行以下校验。

```powershell
python cnb.py verify ../rider/candidate.json --remote
python cnb.py pull --channel lb --out ../lb-review
```

交付新版本可用 `python cnb.py resume PROJECT_KEY --channel lb --out ../rider-v2`。单独取回可用 `python cnb.py fetch PROJECT_KEY --channel lb --out ../rider-checked.json`。使用 new 输出的完整 key 替换 PROJECT_KEY。续稿要重新核对授权范围。不能从旧稿挪用授权修改特长原文。

## 4　维护者从本机同步

在本机 Git 的密码提示中完成一次授权。CNB 用户名填 cnb，密码只在 Git 本地输入访问令牌。选择指定仓库 HOTA-EpicHeroes/hota-hero-specialty-patch，仅设 repo-code 为 write，建议有限期限。按仓库路径使用已有凭据管理器。不要把令牌写进命令、链接、文件或消息。[CNB 官方 Git 登录说明](https://docs.cnb.cool/zh/guide/git-access.html) · [令牌权限](https://docs.cnb.cool/zh/guide/access-token.html)

```powershell
python cnb.py mirror --dry-run
python cnb.py mirror --push
```

维护者本机还需已登录的 GitHub CLI。首次同步从 CNB main 建立 devkit-104，只新增开发工具 ZIP、校验文件、CNB.md 和 EH104.snapshot.json。后续只更新该开发分支，源自同一次 GitHub 提交。主分支、标签、正式附件不变，不配置云端自动执行。推送完成后逐一回读。备用网页方案用 `python cnb.py mirror --out ../web-upload`，将四个文件放到 CNB 独立开发分支的根目录，勿把外层文件夹一并上传。

只更新数据时用 `python cnb.py mirror --data-only --push`。GitHub 的 reserve/submit --send 和 review --accept 可加 --mirror-cnb，在成功后一次同步。若 GitHub 已确认而国内同步失败，单独重试 mirror，不重新占号。工具无常驻服务，其他人的新提交须在同步后才出现在国内端。

## 5　审核 CNB 合并请求

```powershell
python cnb.py review 123
python cnb.py review 123 --accept REVIEW_DIGEST --mirror
```

先替换编号，审查原文、素材、变更和开关范围，再把 REVIEW_DIGEST 替换为刚核对的完整摘要。使用受信任的本地工具处理，不运行投稿内的代码。只读取一个新增的规范 JSON，以 CNB 返回的作者、账号唯一编号、合并请求、源提交和文件内容绑定审批。若内容变化或身份不符，必须重新检查。确认时再读 GitHub 最新表，遇到并发会重新分配或拦截冲突。确认后关闭请求，勿直接合并。

建 PR 与审阅 PR 接口属于可选的 CNB OpenAPI 操作，单独使用当前进程已有的 CNB_TOKEN。Git 凭据管理器中的代码写权限不会自动授予 API 权限。请按[官方接口定义](https://api.cnb.cool/)启用所需的身份查询、代码读取和 PR 读取权限，程序化建 PR 另需目标仓库相应权限。普通作者可选网页发起 PR。工具不会导出本机 Git 密码。

## 离线核对

`python cnb.py --lab --snapshot EH104.snapshot.json status` 可读取维护者提供的快照，也可离线取回、预检。离线文件只能用来核对数据，不能签发回执、投稿或证明远端当前状态。
