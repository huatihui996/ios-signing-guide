# 苹果个人签和企业签装机测试分析：装得上，为什么还打不开？

同一版 App，测试机 A 在安装阶段报错，员工机 B 已经有图标，点开却提示「未受信任的企业级开发者」。如果把两条工单都归为「掉签」，下一次换包很可能仍然复现。

**A 要先核对这台设备是否在实际交付包的授权范围内。B 已经走过安装阶段，要先查安装渠道和开发者信任状态。** 这两条线索只能决定排查顺序，不能直接判定证书已被撤销。

> 本文分析 Apple 的公开机制，并提供可复现的装机实验和统计脚本。没有采集真机样本。开篇是故障情景，后文数字是为验证统计口径构造的模拟记录，不代表任何签名服务的成功率、速度或可用时长。

## 1. 先问清“个人签”指哪一种

“个人签”是口头叫法。问发包人两个问题就能缩小范围：你是在自己的 Mac 上用 Xcode 运行项目，还是拿到了导出的 IPA？导出时选择的分发方式是什么？

| 观察项 | 免费 Personal Team | 付费开发者账号的 Ad Hoc | 企业 In-House |
| --- | --- | --- | --- |
| 典型任务 | 自己开发、自己真机调试 | 给指定设备交付测试构建，个人或组织会员均可使用 | 合资格企业向员工部署自研内部应用 |
| 设备范围 | Xcode 管理个人测试设备 | 交付时使用的描述文件须覆盖目标设备 | In-House 描述文件无需逐台列出 UDID，企业仍须限制访问 |
| 换一台新手机 | 用自己的开发环境重新配置 | 核对注册和包内授权范围，必要时重新导出 | 核对员工身份、设备策略、安装渠道与信任状态 |
| 时间和数量 | 免费配置的描述文件从签发起 7 天到期，每台设备最多安装 3 个此类 App | 注册额度按会员年度及设备产品系列计算，iPhone 最多 100 台 | 实际可用性还取决于描述文件有效期、签名状态和周期性验证 |
| 测试分组 | 作为开发调试基线，单独报告 | 固定设备测试组 | 手动安装和 MDM 下发分组报告 |

7 天从免费描述文件签发起算。100 台是相应会员年度的 iPhone 注册额度。将这两个数字理解成“所有个人签只能用七天”或“可以同时装一百次”，都会误导排期。企业分发的设备范围也不等于对公众开放的分发许可。

依据：[Apple 开发者账号说明](https://developer.apple.com/help/account/basics/about-your-developer-account) · [设备注册额度](https://developer.apple.com/help/account/devices/devices-overview/) · [企业内部应用分发范围](https://support.apple.com/guide/deployment/distribute-proprietary-in-house-apps-depce7cefc4d/web)

## 2. 包里到底有什么证据？

拿到获授权的 IPA 后，先保留原件。让发包人员在交付记录中写明构建号、导出方式和发布文件的 SHA-256。接收方再对实际下载的文件计算摘要。两次摘要相同只能说明文件内容一致，不能证明发布者身份。不同分发方式导出的文件本就可能不同，分别与各自的发布记录比对。

~~~sh
# macOS，在自己的交付目录运行
shasum -a 256 build.ipa
python3 ipa_info.py --identity build.ipa
python3 ipa_info.py previous.ipa build.ipa
~~~

本仓库的 [IPA 查看器](ipa_info.py) 可核对主包 ID、构建号和最低系统版本。它只报告 embedded.mobileprovision 条目是否存在。要回答“这台手机是否包含在内”，还要检查实际描述文件。

### 在 Mac 上只读检查自己的测试包

复制 IPA，将副本扩展名改为 .zip，解压后进入 Payload 目录。找到主应用的 .app，使用“显示包内容”定位 embedded.mobileprovision。将下方路径改为实际路径。命令只输出设备授权方式、设备数与到期字段，不打印 UDID。

~~~sh
PROFILE="Payload/Example.app/embedded.mobileprovision"
security cms -D -i "$PROFILE" | python3 -c '
import plistlib, sys
p = plistlib.loads(sys.stdin.buffer.read())
devices = p.get("ProvisionedDevices")
print("ProvisionsAllDevices:", p.get("ProvisionsAllDevices", "missing"))
print("Device count:", len(devices) if isinstance(devices, list) else "missing")
print("ExpirationDate (UTC):", p.get("ExpirationDate", "missing"))
'
~~~

- **有设备列表**。设备数量相同也可能是两份不同的名单。请授权管理员在本地比对目标设备是否在列表中，只在记录表填写“包含 / 不包含 / 未核实”。开发配置也可能含设备列表，因此单看这一项不能认定是 Ad Hoc。
- **ProvisionsAllDevices 为真**。在这里讨论的 iOS 自研应用场景中，这符合 In-House 的设备范围特征。它不能证明证书此刻有效，也不能替代对使用对象的核验。
- **两个字段都没看到，或者命令报错**。记录“未判定”，回查交付渠道、文件路径和导出记录。缺少设备列表本身不能证明是企业包。
- **有扩展**。若安装日志明确指向 PlugIns 下的某个 .appex，单独核对该扩展的标识与适用描述文件，主应用的结果不代表扩展。

这一步只解读字段，未验证完整代码签名、吊销状态或设备最终判定。参见 [Apple TN3125](https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles)、[Ad Hoc 描述文件](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile/) 和 [本仓库的 Bundle ID 黑盒实验](BUNDLE_ID_LAB.md)。

## 3. 设计能定位原因的装机测试

只使用组织有权测试的应用和设备。没有企业计划资格时，企业组留空。不要借用其他组织的证书补齐样本。面向外部客户的试用需求，另行评估 [TestFlight](https://developer.apple.com/testflight/)。

**固定条件**：同一源码提交、同一业务配置、同一后端环境、相同最低系统要求。记录签名团队、必要权限、构建号和实际安装渠道的差异。两种签名可能来自不同团队，无法把所有差异都归因于证书。不要为做对照强行改变已有生产 App 的身份。

**分层**：按机型、iOS 版本、网络、是否受管、是否曾信任该开发者配对。首次安装使用无旧版残留的专用测试环境。先前已经建立信任的设备另列一组。不要把同一台手机反复重装当作多个独立样本。

| 编号 | 操作 | 主要记录 | 如何解释 |
| --- | --- | --- | --- |
| A1 | 在已注册且包内包含的测试机上安装 Ad Hoc 构建 | 安装结果、首开结果、首个错误提示 | 形成已授权基线 |
| A2 | 新设备登记后，对照登记前的旧文件和重新导出的文件 | 本地核对两份设备名单、构建号与下载摘要 | 只在后台登记不会改写旧 IPA。未获授权的旧包只做文件核对，不纳入成功率 |
| E1 | 员工从企业受限安装页手动安装 | 安装完成时间、信任提示、重启及首次进入时间 | 分开记录安装和建立信任 |
| E2 | 通过组织批准的 MDM 下发同一企业构建 | 下发状态、安装完成时间、首次进入时间 | 若 E1 要求手动信任而 E2 不需要，先考虑渠道差异 |
| U1 | 每条路线分别从自己的旧版升级到新版 | 新构建号、测试数据、登录态、必要功能 | 不做跨团队覆盖安装对照，避免把应用身份变化算作普通升级失败 |
| R1 | 同一构建在约定日期复开 | 系统提示、网络环境、是否更新过包 | 某日正常只能证明该次观察，尚未到访的日期标为待测 |

**区分两类重启提示。** 在受支持的系统上，Xcode 真机运行或通过 Apple Configurator 安装 IPA 等本地开发场景涉及开发者模式。手动安装企业应用时，iOS 18 及以后建立信任可能显示“允许并重新启动”。通过 MDM 安装企业应用时会自动建立信任。后者不能替代企业应用所需的联网验证，系统还可能周期性复验。

依据：[Apple 开发者模式说明](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device) · [Apple 企业应用安装与验证](https://support.apple.com/en-us/118254)

## 4. 先定义终点，再比较装机率

建议在开始前约定验收窗口，例如自点击安装起 10 分钟。这个窗口是本次实验的约定，不是 Apple 的服务承诺。提前定好关键操作，例如在测试环境打开一张样例工单并保存。每台设备在每个条件下只取首轮结果，重试另记。

| 指标 | 分子 | 分母 |
| --- | --- | --- |
| 安装完成率 | 安装完成的设备 | 符合条件并开始首轮安装的设备 |
| 安装后启动率 | 进入目标构建首页的设备 | 安装完成的设备 |
| 端到端通过率 | 窗口内完成指定操作的设备 | 符合条件并开始首轮安装的设备 |

### 模拟演算：为何只看安装会把顺序排反？

以下是**构造的算例，真机样本数为 0**。每组假设 8 台设备，数据完整，所有阶段按同一窗口统计。

| 模拟组 | 开始 | 安装 | 进入首页 | 完成操作 | 安装完成率 | 安装后启动率 | 端到端通过率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ad Hoc | 8 | 7 | 7 | 6 | 87.5% | 100% | 75% |
| 企业手动 | 8 | 8 | 5 | 5 | 100% | 62.5% | 62.5% |

只看安装，企业手动组多装成 1 台。看业务操作，Ad Hoc 组反而多通过 1 台。最值得查的是企业手动组从 8 到 5 的三台设备。先区分它们是否停在信任提示、进程启动后退出，还是一直在等待登录。**仅凭这三个汇总数，无法认定其中任何一台发生了掉签。**

每组只有 8 台，单台就会改变端到端比例 12.5 个百分点。即便换成真实记录，也不能凭这样的单轮差异给分发方式排稳定性名次。

<details>
<summary>展开可运行的 Python 复算脚本（不需要第三方包）</summary>

~~~python
def rates(start, installed, opened, passed):
    counts = (start, installed, opened, passed)
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("需要完整的非负整数计数")
    if not start >= installed >= opened >= passed:
        raise ValueError("后续阶段人数不能超过前一阶段")
    def pct(n, d):
        return f"{n / d:.1%}" if d else "N/A"
    return pct(installed, start), pct(opened, installed), pct(passed, start)

for group, row in [("Ad Hoc", (8, 7, 7, 6)), ("In-House manual", (8, 8, 5, 5))]:
    print(group, *rates(*row))
~~~

只输入观察已经完成的同一批数据。若设备失联、尚未到复测日期或记录不完整，单列缺失数和原因，不要用零填充。分母为零时，该指标显示 N/A。

</details>

## 5. 复制这张表，留下可以复盘的记录

每行代表一次观察。设备代号使用内部临时编号。安装、首开、操作分别填写通过、失败、未到达或待核实。时间从同一开始点计，重试不得覆盖首轮。不要公开设备标识、员工信息、证书、完整描述文件或内部下载链接。

~~~csv
批次,路线,设备代号,机型,iOS版本,网络,是否受管,既有信任,构建号,设备范围核对,首轮或重试,安装,首开,操作,安装耗时秒,进入首页累计秒,复测日期,首个失败阶段,脱敏提示
~~~

拿到记录后，先按首次失败阶段分组，再追查证据。安装前看交付链接和包版本，安装过程中看设备范围与系统兼容性，安装后看信任提示和崩溃日志，能进首页但功能缺失再查应用权限和业务配置。

继续阅读：[交付验收清单](CHECKLIST.md) · [安装失败排查](TROUBLESHOOTING.md) · [企业内部分发清单与 IPA 请求检查](https://signikun.com/guide/enterprise-manifest/)
