# iOS 签名与 TestFlight 内测指南

拿到两个同名 IPA，怎么确认哪个是刚导出的构建？旧版能安装，新版却只在部分 iPhone 上失败，先查什么？这里提供一个**离线 IPA 查看与对比工具**，以及一份面向中文开发、测试和交付团队的排查指南。

[分发方式怎么选](GUIDE.md) · [安装失败排查](TROUBLESHOOTING.md) · [交付验收清单](CHECKLIST.md)

## 装机测试 · 个人签与企业签

[苹果个人签和企业签装机测试分析](INSTALL_TEST.md) 对照免费 Personal Team、付费 Ad Hoc 和企业 In-House，分别记录安装、首次启动和业务操作。附真机测试表、可运行的统计脚本与模拟算例。

## 技术实验 · Bundle ID 与发布身份

[com.apple 到底说明了什么？](BUNDLE_ID_LAB.md) 通过 60 组本地黑盒对照，复现旧接口的信息丢失，比较前缀与分段判断。运行 python3 ipa_info.py --identity Example.ipa 可查看单包声明，工具不验证 Apple 身份。[查看测试代码](test_identity.py)

## 先看一个例子

同一款仓储 App 升级后，iOS 16 的测试机装不上，iOS 17 的设备正常。把上次成功安装的包放在前面，新包放在后面。

```bash
python3 ipa_info.py old.ipa new.ipa
```

下面是模拟数据。箭头左边是旧包，右边是新包。

```text
应用名称  仓库助手
Bundle ID  com.example.stock
版本号  1.3.0
构建号  42 → 43
最低系统版本  16.0 → 17.0
内嵌描述文件  无
共 2 项变化。
仅显示包内声明，未验证签名、证书有效性或设备安装资格。
```

两个包的版本号都是 1.3.0，构建号却不同。构建 43 把最低系统版本提高到了 17.0，足以解释 iOS 16 设备不兼容。先让开发者核对部署目标，再决定是否需要重新构建。

## 使用工具

从仓库下载 [ipa_info.py](ipa_info.py)，在文件所在目录打开终端。需要 Python 3.10 或以上版本，使用标准库，无需安装依赖。在 Windows 上可把下面的 `python3` 换成 `py -3`。

> **不想安装 Python 环境？** 可直接使用纯前端浏览器版 **[IPA 在线解析工具（绝不上传文件）](https://signikun.com/tools/ipa-parser/)**，按需本地读取 ZIP 目录，毫秒提取 Bundle ID、Team Name、企业签/超级签 UDID 数量、APNs 推送权限与描述文件到期天数；掉签报错可使用 **[苹果证书掉签排查诊断器](https://signikun.com/tools/cert-check/)**。

| 想做的事 | 命令 |
| --- | --- |
| 查看一个包 | `python3 ipa_info.py "Demo App.ipa"` |
| 比较两次导出 | `python3 ipa_info.py old.ipa new.ipa` |
| 输出可供脚本读取的差异 | `python3 ipa_info.py old.ipa new.ipa --json` |
| 不用真实 IPA 运行测试 | 下载 [测试文件](test_ipa_info.py) 到同一目录，执行 `python3 -m unittest -v` |

工具读取主应用的 [Info.plist](https://developer.apple.com/documentation/bundleresources/information-property-list)，支持 XML 和二进制格式。它不联网、不运行应用，也不将包内文件解压到磁盘。只处理自己有权检查且来源可信的 IPA。

- **Bundle ID** 变了，先检查是否拿错生产包、测试包或其他目标的包。
- **构建号** 变了，可据此核对测试人员收到的版本。显示名称取自主应用声明，设备本地化后显示的名称可能不同。
- **内嵌描述文件** 只检查主应用目录是否存在 `embedded.mobileprovision`，无法据此判断证书是否有效、是否掉签或某台设备能否安装。
- **没有差异** 仅表示这六个字段相同。代码、资源和签名都可能有变化。

JSON 对比结果中，`before` 和 `after` 是两份元数据，`changed` 列出变动的字段名。成功读取返回 0，读取失败或参数错误返回 2。工具要求恰好一个主应用，主应用的 Info.plist 不超过 2 MiB，支持存储或 Deflate 压缩。

## 选一种合适的测试方式

| 当前需求 | 从这里开始 |
| --- | --- |
| 让几台固定测试机运行自有 IPA | [Ad Hoc 与注册设备](GUIDE.md#adhoc) |
| 邀请客户体验尚未正式发布的新版本 | [TestFlight 内测与外测](GUIDE.md#testflight) |
| 向本组织员工部署自研业务 App | [企业签名与 MDM](GUIDE.md#enterprise) |
| 比较服务商所说的超级签 V2、V3 和 TF 签 | [从服务名称问到实际交付](GUIDE.md#terms) |
| 一台设备装不上，或多台设备突然打不开 | [按现象收集证据](TROUBLESHOOTING.md) |

## 维护与反馈

由 [将军苹果签名（Signikun）](https://signikun.com/) 维护（[繁體中文專區 / 台灣香港](https://signikun.com/zh-hant/)）。维护方提供商业 iOS 签名与测试支持，本工具可独立在本地使用。项目与 Apple 无隶属关系。

常用在线参考与免费工具：
- 免费本地工具：[IPA 在线解析工具](https://signikun.com/tools/ipa-parser/) · [苹果证书掉签排查诊断器](https://signikun.com/tools/cert-check/)
- 选型与价格指南：[苹果企业签名](https://signikun.com/enterprise/) · [iOS 超级签名 V2/V3](https://signikun.com/super-sign/) · [2026 苹果签名价格参考表](https://signikun.com/pricing/) · [TestFlight 外测](https://signikun.com/tf/)
- 高频避坑专题：[App Store 4.3/2.1 被拒替代方案](https://signikun.com/app-store-rejected/) · [iOS 18/26 开发者模式开启](https://signikun.com/guide/ios-developer-mode/) · [掉签保留数据覆盖安装](https://signikun.com/guide/keep-data-after-revoke/)

反馈工具问题时，请提供 Python 版本、操作系统、脱敏后的报错和最小复现步骤。请勿在公开 Issue 中上传业务 IPA、描述文件、证书、私钥、完整 UDID、内部下载链接或账号凭据。
