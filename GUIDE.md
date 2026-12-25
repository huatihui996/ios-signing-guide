# 苹果签名与 iOS 应用分发怎么选

先写下一句话，说明谁要安装哪个版本、为了测试还是长期使用、设备由谁管理。下列四个场景的交付方式各有不同。

<a id="adhoc"></a>
## 固定的真机测试

例如，开发团队有 6 台指定的 iPhone，要在仓库现场测扫码和离线同步。采用 Ad Hoc 时，团队需要有匹配的 App ID、分发证书和已注册的设备，并为需要测试的设备生成合适的描述文件。

新增测试机时，核对以下三件事。

1. 新设备是否已登记在正确的开发者团队。
2. 本次导出实际使用的描述文件是否包含新设备。只在后台添加设备，已导出的旧 IPA 不会随之更新。
3. 测试人员拿到的是否为重新导出的包。用 [本地工具](README.md) 核对应用标识和构建号，再向导出人员确认使用的描述文件。

参考 [Apple 的 Ad Hoc 描述文件说明](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile/)；如需了解自动化 UDID 绑定与多账号池隔离方案，延伸阅读 [iOS 超级签名（V2 / V3）原理与选型指南](https://signikun.com/super-sign/)。

<a id="testflight"></a>
## TestFlight 内测与外测

想邀请多家门店的试用人员反馈流程，可以用 TestFlight 发送邀请，无需团队逐台收集测试者的 UDID。

| 项目 | 内部测试 | 外部测试 |
| --- | --- | --- |
| 参与人 | 有相应 App 访问权限的 App Store Connect 用户 | 客户、合作团队或其他受邀测试者 |
| 人数上限 | 100 | 10,000 |
| 开始前要核实 | 角色、App 权限、测试组和构建 | 测试说明、测试组、首个外部构建的审核状态与邀请方式 |

每个构建最多可测试 90 天。后来加入的测试人员使用的是该构建剩余的时间。把过期日期记在交付清单里，预留下一次上传、审核和验证时间。首次外部测试的构建需要审核，后续构建仍可能需要审核。

**外测验收例子**。先请一名不在开发团队里的受邀测试人员打开邀请，安装指定构建并提交一条反馈。负责人在 App Store Connect 核对这条反馈关联的版本，再扩大邀请范围。

参考 [TestFlight 概览](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview/) 与 [Apple 测试邀请说明](https://developer.apple.com/testflight/)；延伸阅读 [TestFlight 外测上架与 90 天续期指南](https://signikun.com/tf/)，若遭遇 4.3 / 2.1 审核受阻可参考 [App Store 审核被拒过渡分发方案](https://signikun.com/app-store-rejected/)。

<a id="enterprise"></a>
## 企业签名与 MDM

企业内部签名适用于符合 Apple Developer Enterprise Program 要求的组织，向本组织员工安全分发自有内部应用。申请条件包括法人资格、至少 100 名员工及相应的内部控制措施，人数达标并不代表一定符合资格。

MDM 是移动设备管理方式。管理员可根据权限安排受管设备上的应用部署。签名用于验证应用来源和完整性，两者可以配合使用。安装管理描述文件前，先由组织 IT 部门确认管理者、权限范围和退出流程。

如果门店属于另一家公司，正式交付给指定客户组织时可评估 Custom Apps。只需要客户在发布前反馈时，可评估外部测试。计划面向公众长期发行时，应选择匹配的正式发布渠道。

参考 [Apple 企业开发者计划](https://developer.apple.com/programs/enterprise/) 与 [企业应用分发选项](https://developer.apple.com/business/get-started/)；关于共享证书、独享隔离与多证书容灾差异，延伸阅读 [苹果企业签名（iOS 企业签）完整指南](https://signikun.com/enterprise/) 与 [MDM 设备管理部署说明](https://signikun.com/mdm/)。

<a id="terms"></a>
## 从服务名称问到实际交付

“苹果超级签”“V2 签名”“V3 签名”和“TF 签”常见于服务报价。不同团队对这些名字的解释可能不同。请对方用同一个测试计划说明具体交付方式。

| 要问的问题 | 可以核实的答案 |
| --- | --- |
| 测试人员怎样安装？ | 是 TestFlight 邀请、受管设备部署，还是已注册设备安装？是否需要登记 UDID？ |
| 哪个团队管理应用？ | 谁负责 App ID、证书、版本更新、撤销和到期提醒？ |
| 怎么计算设备数？ | 同机重装、换机和新增设备分别如何计数？ |
| 试用结束会发生什么？ | 构建何时到期、哪些文件会保留、如何移除测试数据？ |
| 安装失败时怎样定位？ | 是否能按构建号、系统版本和失败步骤给出可复核的结果？ |

假设首批 12 台测试机，有 3 台原机重装，另有 2 人换机。若同机重装免费、换机沿用名额，仍占 12 台。若新机需要新名额且旧名额不能转移，累计就是 14 台。先约定计数方式，再比较报价。

下一步可使用 [交付验收清单](CHECKLIST.md) 记录结果，或对照 [2026 苹果签名市场参考价格表](https://signikun.com/pricing/) 与 [苹果免签封装 WebClip 与原生签名区别](https://signikun.com/webclip-vs-sign/) 核对预算。

