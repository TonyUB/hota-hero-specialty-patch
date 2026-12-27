# 全局按钮说明 / Global Options

[返回首页 / Back to the project page](../README.md) · [English](#global-options) · [全局实机图解 / Illustrated guide (PDF)](https://github.com/TonyUB/hota-hero-specialty-patch/releases/download/epic-heroes-v1.04/Epic_Heroes_V1.04_Global_Options.pdf?v=4ccdaba01836) · [老高的DLC 手册 PDF / Gao’s DLC (Chinese)](https://github.com/TonyUB/hota-hero-specialty-patch/releases/download/epic-heroes-v1.04/Epic_Heroes_V1.04_Gao_DLC.pdf?v=f5272343682e)

在 **HotA 1.8.0 中文 HD 版 · 史诗英雄 V1.04**，开随机图或单张场景时进入 **新游戏 → 单人场景 → 其它选项…**。战役选关时左键点难度棋子，右键仍查看难度说明。使用下方箭头调整难度。

十一项扩展功能共用本机设置，点确定保存，点取消放弃本次改动。官图等固定场景也可使用。战役保留原有规则，不写入对战规则。教学模式沿用原限制。新存档会记录建图时的突破阶位、老高的DLC和其他全局选项。读档按该局设置生效，不会改写主菜单偏好。联机玩家之间不自动同步。

![全局选项 / Global Options](../assets/ui/options-104.png)

## 1. 取消养步规则

开启后，人类玩家所有英雄在过夜结算陆地行动力时，兵种速度基数固定按 **11 速（2000 点）**计算。即使队里有慢速兵，也不用为了第二天的基础行动力而临时移走它。后勤术、宝物与英雄特长的行动力加成仍会计入，海上行动力、电脑英雄以及当天已经结算的行动力照旧。

## 2. 经验翻倍

开启后，人类与电脑英雄新获得的经验都会翻倍。战斗、事件、学习石、宝箱等通过正常结算发放的经验均适用。先算学习能力等原有加成，再乘以 2。例如，一次奖励结算后原应得到 1600 点经验，开启后实际得到 3200 点。

已有经验和地图预设的初始经验不会追溯翻倍，原等级上限继续生效。部分奖励窗口仍显示原始数值，可以打开英雄面板核对实际入账经验。

## 3. 组合宝物只占一格

完整组合宝装备后只占一格。你可以把它放在任一普通身体装备格或五个杂物格之一，共 **14 个普通装备格**。魔法书和战争机器使用各自的专用格。组合宝保有原来的属性和特殊效果，拆出的普通组件仍按各自的部位装备。

要拆分组合宝，先把它移入背包，再右键确认。若它还装备在身上，游戏会提示「请先将组合宝物放入背包，再进行拆分。」拆分时所有组件进入背包，组合宝腾出的那一格也计入容量。例如，拆出六件组件只需要再有五个空格。容量不足时显示原提示「你的行囊已满。」，不消耗或拆散宝物。英雄界面和英雄交换界面都适用。

开启「组合宝物只占一格」后，右键身上的组合宝物可以同时查看原有效果和移到包裹后拆分的提示。

## 4. 卷轴学习

有魔法书的英雄可以在英雄界面或英雄交换界面右键装备栏、背包中的魔法卷轴。游戏会显示卷轴的魔法，并询问「是否消耗这张魔法卷轴，永久学会其中的魔法？」确认后消耗选中的一张卷轴，魔法永久加入该英雄的魔法书，不受智慧术或学习等级限制。

取消、没有魔法书或已经永久学会该魔法时，卷轴会保留。关闭选项后，右键恢复原本的查看操作，已经学会的魔法仍保存在存档中。凛冬裁决仍由寒冰之剑授予。

## 5. 升级技能选项加一

英雄升级时，从本职业剩余的合法候选中再抽一项。三个选项各不相同，每次仍只学一项。候选不足三项时，按实际数量显示。在第三项的图标或名称上按住右键，可查看本次可选等级的技能说明。

## 6. 12技能栏

英雄最多可学十二项辅助技能。在英雄详情页向下滑动，可依次查看第 3–10 项和第 5–12 项。关闭选项后，已有的额外技能仍可查看。

## 7. 一键施法

在本地手动战斗中，左键点击左侧空格选择英雄魔法，指向目标按 Shift 加对应数字键绑定。按该数字键或左键点击图标施放。右键单击清空整格，Shift 加右键只清除目标，Shift 加左键更换法术。HD 内部分辨率至少为 1076 × 630。

## 8. 原版技能数值

按初级、中级、高级排列，后勤学增加 10%、20%、30% 陆地移动力，智力提高 25%、50%、100% 魔法值上限，招魂术基础比例为 10%、20%、30%。玩家与电脑共用这三组数值，其他技能保持 HotA 设定。

## 9. 大背包及资源宝叠加

把同名宝物拖在一起，每格最多 99 件。丰收之角、金鹅、这两套组合的七件散件以及木材车、矿石车均可叠加。只有装备在身上的件数计入日产。

- **拆出一件**　按住 Caps Lock，左键点击装备栏或背包里的宝物堆。背包已满时不会扣除。仅点亮大写指示灯不会触发拆分。
- **手动组合**　右键单件材料可使用佩戴的宝物及第 1 至 512 格中的单件。若需要使用叠加材料，先拆出单件再操作。
- **存档与祭坛**　读取没有完整选项记录且已有宝物堆的旧存档时，请保持此项开启。献祭前先拆出单件。

### 背包与战利品

开启后背包容量为 512 格。关闭时通常为 64 格，旧存档若已超过 64 格，保留扩展容量直到物品回落至 64 格以内。打开背包，在 8 × 8 窗口中滚动鼠标滚轮，每次翻一行。按部位筛选的快捷列表只显示当前 64 格，手动组合与换装会检查整个背包。

- **左上「一键整理」**　先排组合宝，再排同一配方的散件和其他道具，最后按魔法 ID 排卷轴。同组按宝物 ID 排序，同款资源宝自动叠加。
- **右上「一键组合」**　只处理背包里的材料，按可合成的套数扣件，不动身上装备。背包里同款散件已有一堆 3 件和另 1 件，其他材料够 2 套时，合出 2 件成品，剩下 2 件散件。同款资源成品自动叠加。合成成功只提示一次，没合出成品则不提示。

开启资源宝叠加后，胜方按堆接收资源宝，玩家与电脑遵循相同规则。背包已满时，某件宝物放不下也会继续检查后面的战利品。商店无法交付宝物时，退还货款并保留库存。

## 10. 加强小地图

显示英雄和城镇标记，默认关闭。大地图上的移动消耗、绿色「已访问」与红色「未访问」提示独立显示。

## 11. 老高的DLC

老高的DLC 已随《史诗英雄》V1.04 整包安装。在「其它选项…」中勾选「老高的DLC」并确认即可开启，无需另装。原有的 12 名 350 金币特长英雄在两阶突破中都留在第二页。「大背包及资源宝叠加」管理 512 格背包和叠加。资源宝只有装备后才产生收益。

[老高的DLC 手册（PDF）](https://github.com/TonyUB/hota-hero-specialty-patch/releases/download/epic-heroes-v1.04/Epic_Heroes_V1.04_Gao_DLC.pdf?v=f5272343682e)

弥瑞尔和沃拉克分别接替麦林德和恩托斯的选将位置。关闭后恢复原将。格鲁、德肯、彼得利与突破名单去重，重复将领只显示一次。莫奈尔、索尔那、费拉、凯尔特的特长分别切换为后勤学、理财术、进攻术、学习能力。薇尔的初始技能预览随开关在鹰眼术和理财术间切换。开启后，薇尔每日获得 1 木材和 1 矿石，取代原有的 350 金币。理财术收入单独计算。

此开关还控制本版收录的兵种改动和四件额外组合宝物。士气与幸运组合宝物仍可独立使用。埃尔芙亲自参战、姬嘉的九项持剑加成、厄瑞玻斯的龙巫妖和墓园罗德-哈特的死亡骑士升级由界限突破Ⅱ控制。冲突的数值采用老高的DLC设定。每只龙巫妖所需的兵力从 5 只骨龙或 3 只幽灵龙提高至 10 只骨龙或 5 只幽灵龙。

![第二页选将 / Second page](../assets/ui/roster-104.png)

## 每名英雄的装备预设

打开己方英雄面板，按左 Ctrl + 主键盘数字 1–9 保存当前装备，按 1–9 换装，按 0 撤回上一次成功换装。每名英雄的 9 套方案独立保存。背包满时仍能记录，换装时会按需拆分或组装组合宝。缺件时会列出缺失物品并尽量穿上现有装备。仍遵循地图的配方限制。若换完后放不下，保留原装备。战前自动存档也会记录套装和扩展背包。

升级前请备份存档。旧存档中的共用方案不会自动转入个人预设，请为各英雄重新保存装备并另存新档。回退时使用原存档。

[查看新版中文手册与实机示例](https://github.com/TonyUB/hota-hero-specialty-patch/releases/download/epic-heroes-v1.04/Epic_Heroes_V1.04_Handbook.pdf?v=75e43b2b1fb6)

## Global Options

In **Epic Heroes V1.04 for Chinese HotA 1.8.0 HD**, open **New Game → Single Scenario → Other Options** for random maps or standalone scenarios. In a campaign, left-click the difficulty piece for settings. Right-click for details and use the arrows to change difficulty.

The eleven options are shared locally. Confirm to save or cancel to discard changes. Campaigns keep their own rules and leave tournament settings unchanged. Tutorial restrictions remain in effect. New saves retain the tier and options chosen at map creation. Loading a game restores its settings without changing menu preferences. Multiplayer settings do not synchronize automatically.

### 1. Ignore slowest troop for land movement

At the overnight land movement refresh, all human-controlled heroes use creature Speed 11 as their baseline, worth 2,000 movement points. Logistics, artifacts, and hero specialty bonuses still apply. Sea movement, AI heroes, and movement points already calculated for the day follow their existing rules.

### 2. Double Experience

New experience awarded to human and AI heroes is doubled after existing bonuses, including Learning. This applies to regular awards such as battles, events, Learning Stones, and treasure chests. An award that would give 1,600 XP after bonuses gives 3,200 XP with the option enabled. Earlier experience, map-defined starting XP, and the original level limit are unaffected. Some reward dialogs still show the base award. Check the hero screen for the actual total.

### 3. One Slot per Combination Artifact

An assembled combination artifact uses one of the 14 regular equipment slots, including all five miscellaneous slots. Spellbook and war machine slots remain reserved. The artifact retains its normal bonuses and special effects. Individual components still use their original equipment slots.

Move the artifact to the backpack before right-clicking to disassemble it. All components go into the backpack, and the slot freed by the combination artifact counts toward the required space. For example, six components require five additional empty slots. If there is insufficient space, the game shows its usual full-backpack message and keeps the combination intact. This also works in the hero exchange screen.

With One Slot per Combination Artifact enabled, right-click an equipped combination artifact to see its original effects and the reminder to move it to the backpack for disassembly.

### 4. Learn from Scrolls

A hero with a spellbook can right-click an equipped scroll or a scroll in the backpack, including in the hero exchange screen. The prompt shows the spell and asks for confirmation. Confirming consumes the selected scroll and teaches its spell permanently to the hero who holds it, regardless of Wisdom or spell level.

Canceling the prompt, lacking a spellbook, or already knowing the spell permanently leaves the scroll intact. Disabling the option restores the standard right-click inspection. Previously learned spells remain in the save. Winter Judgment is still granted by the Sword of Frost.

### 5. One More Skill Choice

At level-up, the game draws one additional legal skill from the hero’s class pool. Choose one of up to three distinct skills. Fewer appear if fewer are eligible. Hold the right mouse button over the third icon or name to read the description for the offered level.

### 6. 12 Secondary Skill Slots

Heroes can learn up to twelve secondary skills. Scroll down on the hero screen to see slots 3–10 or 5–12. Extra skills already learned remain visible if you turn the option off.

### 7. Quick Cast

In manual local battles, click an empty slot on the left to choose a hero spell. Point at a target and press Shift plus the slot number to bind it. Press the number or click the spell to cast. Right-click to clear the slot, Shift + right-click to clear just the target, or Shift + left-click to change the spell. Use an HD internal resolution of at least 1076 × 630.

### 8. Original Skill Values

At Basic, Advanced and Expert, Logistics grants 10%, 20% and 30% more land movement. Intelligence increases maximum mana by 25%, 50% and 100%. Necromancy uses 10%, 20% and 30%. These changes apply to both sides. Other skills keep their HotA values.

### 9. Large Backpack and Resource Artifact Stacking

Drag identical artifacts together to stack up to 99 copies. The Horn of Plenty, Golden Goose, their seven components and both resource carts can stack. Only equipped copies generate income.

- Hold Caps Lock and left-click an equipped or packed stack to split one copy into a free backpack slot.
- Manual assembly can use equipped items and loose components in any of the 512 slots. Split stacked materials first.
- Keep the option enabled when loading older saves that contain stacks and lack saved settings. Split off single items before using the altar.

#### Backpack and battle loot

Enable this option for 512 slots. When off, the normal capacity is 64. If a save holds more than 64 items, the extended capacity remains until the count drops to 64 or fewer. Scroll inside the 8 × 8 grid to move one row at a time. Slot filters show the current 64 slots. Manual assembly and equipment sets check the entire backpack.

- **Sort** in the upper left puts combinations first, then groups components by recipe alongside other items, using artifact IDs within each group. Scrolls come last in spell ID order. Matching resource items stack automatically.
- **Combine** in the upper right uses only backpack materials. If a stack of three and one loose component match two complete sets of the other ingredients, you get two products and keep two spare components. Matching resource products stack. A single confirmation appears only if an item was assembled.

With stacking enabled, both human and AI winners receive stacked artifacts with their counts intact. A full bag no longer stops the search for other loot that can be equipped or merged. Failed shop purchases are refunded and the item stays in stock.

### 10. Enhanced Minimap

Show hero and town markers on the minimap. This option starts off. Travel costs and visit hints on the adventure map are independent. Visited locations appear in green and unvisited ones in red.

### 11. Gao’s DLC

Gao’s DLC is included. Enable it in Other Options and confirm. All 12 original gold specialists stay on page two at both Limit Break tiers. The large backpack provides 512 slots and resource artifact stacking. Only equipped resource artifacts generate income.

The new heroes replace Mirlanda and Inteus in the picker. Turning the option off restores the original choices. Gelu, Dracon and Bidley appear only once. The four revised Conflux specialties are Logistics, Estates, Offense and Learning. The Bulwark preview switches between Eagle Eye and Estates with the option. With the DLC on, the Bulwark gold specialist provides one wood and one ore per day in place of 350 gold. Estates income is separate.

The switch also enables the included creature changes and four additional combination artifacts. The morale and luck combinations remain available independently. The Elf Queen’s combat form, Kija’s nine sword bonuses, Erebus’s Dracolich and Lord Haart’s Death Knight upgrade require Limit Break II. Gao’s DLC takes precedence for conflicting values. It changes the cost of a Dracolich from 5 Bone Dragons or 3 Ghost Dragons to 10 Bone Dragons or 5 Ghost Dragons.

### Per-hero equipment sets

On a hero’s screen, hold Left Ctrl and press 1–9 on the number row to store a set. Press 1–9 to equip it or 0 to undo the last successful switch. Each hero has nine sets. You can record a set with a full backpack. Switching can assemble or split artifacts, subject to map rules. Missing pieces are listed and available items are equipped. Insufficient space cancels the switch. Pre-battle saves retain the sets and extended inventory.

Back up your saves before upgrading. Shared sets from earlier versions do not transfer to individual heroes. Save each hero’s sets again and use a new save file. If you roll back, restore the original save.

[See the updated illustrated handbook in Chinese](https://github.com/TonyUB/hota-hero-specialty-patch/releases/download/epic-heroes-v1.04/Epic_Heroes_V1.04_Handbook.pdf?v=75e43b2b1fb6)
